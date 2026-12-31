"""Step 3 (cut): Render vertical 1080x1920 clips from picks.json in styles split, meme, film, or spotlight.

usage:
    python clips_general/clip_engine/cut.py <picks.json> [--out-dir clips_general/clip_engine_tests]

All moments, words, bleeps, shots, thumps, and face coordinates come from picks.json,
transcript data, and YuNet face detection — never hardcoded in Python.
Caption grouping & audio-thump physics adapted from MIT-licensed gta6-stream-clipper & cliprig
(see MIT_LICENSE_gta6_stream_clipper.txt and MIT_LICENSE_cliprig.txt).
"""
from __future__ import annotations

import argparse
import json
import math
from concurrent.futures import ThreadPoolExecutor
import re
import shutil
import subprocess
import sys
import textwrap
import time
import wave
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ENGINE_DIR = Path(__file__).resolve().parent
if str(ENGINE_DIR.parent) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR.parent))

from clip_engine.common import (
    hls_slice,
    SCRATCH_ROOT,
    TESTS_OUT_DIR,
    censor_word,
    ffprobe_info,
    find_font,
    indexed_audio,
    is_swear,
    is_url,
    load_json,
    save_json,
    sync_error,
    pick_stream,
)
from clip_engine import framing, rhythm
from clip_engine.picture import clip_activity, slice_offset, small_stream
from clip_engine.facecam import detect_faces_in_frame, locate_facecam_from_frames

sys.path.insert(0, str(ENGINE_DIR.parent.parent / "shared"))
from moment_check import why_not  # noqa: E402

W, H = 1080, 1920
FPS = 30
SR = 48000
STYLES = ("split", "meme", "film", "spotlight")
STREAM_VIDEO_FORMAT = (
    "312/bestvideo[height<=1080][protocol^=m3u8]/"
    "best[height<=1080][protocol^=m3u8]/"
    "bestvideo[height<=1080][vcodec^=avc1]/bestvideo[height<=1080]/best[height<=1080]"
)


def _resolve_stream(src: str) -> tuple[str, dict[str, str]]:
    if not is_url(src):
        return str(Path(src).resolve()), {}
    return pick_stream(src, STREAM_VIDEO_FORMAT)


def _sync_reference(src: str, stream_src: str) -> tuple[str, dict[str, str]]:
    """Sound that runs on the same clock as the picture: YouTube's streamed sound, or the local video itself."""
    if not is_url(src):
        return stream_src, {}
    return pick_stream(src, "234/233/bestaudio[protocol^=m3u8]")


def _measure_sync(arr: np.ndarray, ref: tuple[str, dict[str, str]], a: float, dur: float, pad: float = 1.0) -> dict[str, Any]:
    lead = min(pad, a)
    src, at, hdr, tmp_ts = ref[0], a - lead, [], None
    if ref[1]:
        tmp_ts = SCRATCH_ROOT / f"sync_ref_{a:.2f}.ts"
        try:
            at, src = hls_slice(ref[0], ref[1], at, dur + lead + pad, tmp_ts), str(tmp_ts)
        except ValueError:
            hdr = ["-headers", "".join(f"{k}: {v}\r\n" for k, v in ref[1].items())]
    try:
        raw = subprocess.run(["ffmpeg", "-v", "error", *hdr, "-ss", f"{at:.3f}", "-t", f"{dur + lead + pad:.3f}", "-i", src,
                              "-vn", "-ac", "1", "-ar", "8000", "-f", "f32le", "-"], capture_output=True, timeout=180).stdout
    finally:
        if tmp_ts is not None:
            tmp_ts.unlink(missing_ok=True)
    off, match = sync_error(arr.mean(axis=1)[::SR // 8000].copy(), np.frombuffer(raw, np.float32), 8000, lead)
    return {"off_s": off, "match": match}


def _sync_patient(*args: Any) -> dict[str, Any]:
    """99 means "got no data", not "out of sync": ask again, up to three times. A real shift is reported at once."""
    for wait in (2, 6, 0):
        got = _measure_sync(*args)
        if got.get("off_s") != 99.0:
            return got
        time.sleep(wait)
    return got


def _fetch_video_slice(stream_src: str, headers: dict[str, str], start_s: float, dur_s: float, dst_mp4: Path) -> None:
    if dst_mp4.is_file() and dst_mp4.stat().st_size > 10000:
        return
    src, at, args, limit = stream_src, max(0.0, start_s), [], 300
    if headers:
        ts = dst_mp4.with_suffix(".ts")
        try:
            at, src = hls_slice(stream_src, headers, at, dur_s, ts), str(ts)
        except ValueError:  # not an HLS list: let ffmpeg read the address itself
            args, limit = ["-headers", "".join(f"{k}: {v}\r\n" for k, v in headers.items())], 900
    part = dst_mp4.with_name(dst_mp4.stem + ".part.mp4")  # a broken-off download must never look finished
    # Joined pieces: -ss before -i jumps to the wrong picture (2 s off, measured 24 Dec), so the voice would miss the lips. trim is exact.
    take = (["-i", src, "-vf", f"trim=start={at:.3f}:duration={dur_s:.3f},setpts=PTS-STARTPTS"] if src.endswith(".ts")
            else ["-ss", f"{at:.3f}", "-t", f"{dur_s:.3f}", "-i", src])
    cmd = ["ffmpeg", "-y", "-v", "error", "-threads", "4", *args, *take,
           "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "14", "-pix_fmt", "yuv420p", str(part)]
    subprocess.run(cmd, stdin=subprocess.DEVNULL, timeout=limit, check=True)
    part.replace(dst_mp4)
    dst_mp4.with_suffix(".ts").unlink(missing_ok=True)


def _trim_dark_open(seg_mp4: Path, base_t0: float, clip_start_t: float, min_luma: float = 46.0, max_trim_s: float = 1.5) -> float:
    """Return additional seconds to skip after clip_start_t if initial frame is dark."""
    cap = cv2.VideoCapture(str(seg_mp4))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, int(round(fps * 0.1)))
    start_f = max(0, int(round(fps * (clip_start_t - base_t0))))
    limit = start_f + int(round(fps * max_trim_s))
    f_idx = start_f
    best_offset = 0.0
    while f_idx <= limit:
        cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
        ok, frame = cap.read()
        if not ok:
            break
        fh, fw = frame.shape[:2]
        roi = frame[int(fh * 0.15):int(fh * 0.85), int(fw * 0.22):int(fw * 0.78)]
        small = cv2.resize(roi if roi.size else frame, (160, 90))
        y = 0.0722 * small[:, :, 0] + 0.7152 * small[:, :, 1] + 0.2126 * small[:, :, 2]
        if float(np.mean(y)) >= min_luma:
            best_offset = max(0.0, (f_idx - start_f) / fps)
            break
        f_idx += step
    cap.release()
    return best_offset


def _group_captions(words: list[dict[str, Any]], segs: list[tuple[float, float]]) -> list[tuple[list[tuple[float, str]], float]]:
    if not words:
        return []
    clean = []
    for w in words:
        s = float(w["s"])
        txt = censor_word(str(w["w"]).strip())
        if txt and not (clean and abs(s - clean[-1][0]) < 0.01 and txt.lower() == clean[-1][1].lower()):
            clean.append((s, txt))
    groups: list[list[tuple[float, str]]] = []
    cur: list[tuple[float, str]] = []
    for t, tok in clean:
        if cur and (
            len(cur) >= 5
            or (t - cur[-1][0] > 0.75)
            or (t < cur[-1][0] - 0.1)
            or cur[-1][1][-1:] in ".!?,"
            or (sum(len(x[1]) + 1 for x in cur) + len(tok) > 30)
        ):
            groups.append(cur)
            cur = []
        cur.append((t, tok))
    if cur:
        groups.append(cur)

    max_end = segs[-1][1]
    out: list[tuple[list[tuple[float, str]], float]] = []
    for i, g in enumerate(groups):
        nxt = groups[i + 1][0][0] if i + 1 < len(groups) else max_end
        end_t = min(nxt, g[-1][0] + 0.85) if nxt > g[-1][0] else (g[-1][0] + 0.85)
        out.append((g, end_t))
    return out


def _draw_caption_group(
    draw: ImageDraw.ImageDraw,
    font_cache: dict[int, ImageFont.FreeTypeFont],
    font_path: Path,
    cap_groups: list[tuple[list[tuple[float, str]], float]],
    t_src: float,
    y_center: int,
    base_size: int,
    hi_color: tuple[int, int, int],
    upper: bool,
    box_bg: bool,
    avoid_rects: list[tuple[int, int, int, int]] | None = None,
) -> tuple[int, int, int, int] | None:
    def _F(sz: int) -> ImageFont.FreeTypeFont:
        if sz not in font_cache:
            font_cache[sz] = ImageFont.truetype(str(font_path), sz)
        return font_cache[sz]

    for grp, g_end in cap_groups:
        if grp[0][0] - 0.03 <= t_src < g_end:
            wds = [w.upper() if upper else w for _, w in grp]
            active_i = max(i for i, (ts, _) in enumerate(grp) if ts - 0.03 <= t_src)
            pop = 1.0 + 0.10 * max(0.0, 1.0 - (t_src - grp[0][0] + 0.03) / 0.12)
            sz = int(base_size * pop)
            f = _F(sz)
            sp = draw.textlength(" ", font=f) * 1.15
            lengths = [draw.textlength(w, font=f) for w in wds]
            tot = sum(lengths) + sp * (len(wds) - 1)
            while tot > W * 0.82 and sz > 58:
                sz -= 4
                f = _F(sz)
                sp = draw.textlength(" ", font=f) * 1.15
                lengths = [draw.textlength(w, font=f) for w in wds]
                tot = sum(lengths) + sp * (len(wds) - 1)

            x0 = (W - tot) / 2.0
            # Caption line height stays fixed for the whole clip; never jump vertically over faces
            cy = y_center
            box_h_half = sz * 0.72

            rect = (int(x0 - 28), int(cy - box_h_half), int(x0 + tot + 28), int(cy + box_h_half))
            if box_bg:
                draw.rounded_rectangle(list(rect), 20, fill=(14, 14, 18))

            cx = x0
            for i, w in enumerate(wds):
                draw.text(
                    (cx, cy),
                    w,
                    font=f,
                    fill=hi_color if i == active_i else (255, 255, 255),
                    anchor="lm",
                    stroke_width=0 if box_bg else 9,
                    stroke_fill=(0, 0, 0),
                )
                cx += lengths[i] + sp
            return rect
    return None


_DARK_LUT = np.clip(((np.arange(256, dtype=np.float32) / 255.0) ** (1.0 / 1.25)) * 255.0, 0, 255).astype(np.uint8)


def _lift_dark(im: np.ndarray, thresh: float = 52.0) -> np.ndarray:
    """Gently lift crushed shadows on naturally dark game corridors so action stays visible on phones."""
    return cv2.LUT(im, _DARK_LUT) if float(np.mean(im)) < thresh else im


def _banner_pop(im: np.ndarray, y0: float, y1: float) -> np.ndarray:
    """Dark red words of the game ("YOU DIED") glow, the rest of that strip goes darker: readable on a phone."""
    h = im.shape[0]
    a, b = max(0, int(y0 * h)), min(h, int(y1 * h))
    part = im[a:b].astype(np.float32)
    blue, green, red = part[..., 0], part[..., 1], part[..., 2]
    m = np.clip((red - 1.9 * np.maximum(green, blue) - 8.0) / 30.0, 0.0, 1.0)
    m = cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3), np.uint8)), (0, 0), 1.2)[..., None]
    hot = np.stack([blue * 0.9, green * 0.9, red * 2.6 + 30.0], axis=-1)
    edge = np.minimum(1.0, np.minimum(np.arange(b - a), np.arange(b - a)[::-1]) / max(1.0, 0.18 * (b - a)))[:, None, None]
    done = part * 0.72 * (1.0 - m) + hot * m
    out = im.copy()
    out[a:b] = np.clip(part * (1.0 - edge) + done * edge, 0, 255).astype(np.uint8)
    return out


def _crop_bgr(im: np.ndarray, cx: float, cy: float, w_crop: float, h_crop: float, ow: int, oh: int) -> np.ndarray:
    fh, fw = im.shape[:2]
    wc = min(float(fw), max(64.0, w_crop))
    hc = min(float(fh), max(64.0, h_crop))
    x0 = int(round(min(max(0.0, cx - wc / 2.0), fw - wc)))
    y0 = int(round(min(max(0.0, cy - hc / 2.0), fh - hc)))
    sub = im[y0:y0 + int(round(hc)), x0:x0 + int(round(wc))]
    return cv2.resize(sub, (ow, oh), interpolation=cv2.INTER_CUBIC)


def _off_the_camera(cx: float, cy: float, w: float, h: float, cam: list[float], face: list[float], fw: int, fh: int, keep: bool = False) -> tuple[float, float, float]:
    """Where the game picture must go so that the streamer is not in it a second time: new middle and size (1 = as asked).
    25 Dec: a camera at the bottom middle of the stream was shown big on top and small again below. A crop that touches the camera box only a little stays as it is.
    keep (27 Dec, the axe man in Baldur's Gate): the wanted place is where the action is and must stay well inside; rather a closer picture above the camera than one without the head."""
    w, h = min(w, float(fw)), min(h, float(fh))
    x0, y0 = min(max(0.0, cx - w / 2), fw - w), min(max(0.0, cy - h / 2), fh - h)
    def seen(b: list[float]) -> float:  # how much of a box lies in the crop
        return max(0.0, min(x0 + w, b[0] + b[2]) - max(x0, b[0])) * max(0.0, min(y0 + h, b[1] + b[3]) - max(y0, b[1])) / (b[2] * b[3])

    if seen(cam) <= 0.12 and seen(face) <= 0.02:
        return cx, cy, 1.0
    bx, by, bw, bh = cam
    want_x, want_y = x0 + w / 2, min(cy, y0 + h / 2)
    mx, my, best = 40.0, 80.0, None  # goal bars and arrows sit around the camera; also room for the shake of a hit
    for ax0, ay0, ax1, ay1 in ((0, 0, bx - mx, fh), (bx + bw + mx, 0, fw, fh), (0, 0, fw, by - my), (0, by + bh + my, fw, fh)):
        s = min(1.0, (ax1 - ax0) / w, (ay1 - ay0) / h)
        if s <= 0.4:
            continue
        nw, nh = w * s, h * s
        nx = min(max(cx, ax0 + nw / 2), ax1 - nw / 2)
        ny = min(max(cy, ay0 + nh / 2), ay1 - nh / 2)
        score = s - 0.5 * abs(nx - cx) / fw - abs(ny - cy) / fh  # up or down costs more: the own character stands low
        if keep and (abs(nx - want_x) > .28 * nw or abs(ny - want_y) > .34 * nh):
            score -= 2.0
        if best is None or score > best[0]:
            best = (score, nx, ny, s)
    return (best[1], best[2], best[3]) if best else (cx, cy, 1.0)


def cut_pick(
    pick: dict[str, Any],
    source_url: str,
    audio_source: Path,
    default_facecam: dict[str, Any] | None,
    cands_map: dict[str, Any],
    out_dir: Path,
    stream_src: str,
    headers: dict[str, str],
    sync_ref: tuple[str, dict[str, str]],
) -> dict[str, Any]:
    pid = pick["id"]
    style = pick["style"]
    if style not in STYLES:
        raise ValueError(f"Unknown style '{style}'; expected one of {STYLES}")
    if not str(pick.get("stranger_reason") or "").strip():
        raise ValueError(f"Pick '{pid}' missing mandatory stranger_reason sentence")
    if pick.get("action_t") is None or pick.get("payoff_t") is None:
        raise ValueError(f"Pick '{pid}' missing mandatory action_t or payoff_t timestamps (picking-step rule)")

    raw_segs = [(float(a), float(b)) for a, b in pick["seg"]]
    segs = list(raw_segs)
    if not segs:
        raise ValueError(f"Pick '{pid}' has empty seg list")

    hook = str(pick.get("hook") or "").strip()
    thumps = [float(x) for x in pick.get("thump") or []]
    raw_words = list(pick.get("words") or [])
    if not raw_words and pick.get("candidate_id") in cands_map:
        raw_words = cands_map[pick["candidate_id"]].get("words", [])
    words = [
        w for a, b in segs for w in raw_words
        if a - 0.1 <= float(w["s"]) <= b + 0.1
    ]

    # Silence kills a clip: said BEFORE anything is downloaded (counted 26 Dec: 9 of 11 refused clips)
    def _clip_t(t: float) -> float:
        acc = 0.0
        for a, b in segs:
            if a - 0.15 <= t <= b + 0.15:
                return acc + min(b - a, max(0.0, t - a))
            acc += b - a
        return acc

    act_src = sorted((float(pick["action_t"]), float(pick["payoff_t"])))
    act_shown = [t for t in act_src if any(a - 0.05 <= t <= b + 0.05 for a, b in segs)]
    action_out = (round(_clip_t(act_shown[0]), 2), round(_clip_t(act_shown[-1]), 2)) if act_shown else None
    quiet = rhythm.silences([(_clip_t(g[0][0]), _clip_t(e)) for g, e in _group_captions(words, segs)], action_out)
    if quiet:
        def _stream_t(t: float) -> float:
            for a, b in segs:
                if t <= b - a:
                    return a + t
                t -= b - a
            return segs[-1][1]
        raise ValueError(f"Pick '{pid}' refused: " + "; ".join(f"{q['why']}, stream second {_stream_t(q['from']):.1f} to {_stream_t(q['to']):.1f}" for q in quiet)
                         + ". Leave the silent seconds out of seg (cut to his next sentence), or take another moment. If he does talk there, the words of the pick are not complete.")

    # Auto-detect swear bleeps from words + merge explicit pick bleeps
    bleeps = [(float(a), float(b)) for a, b in (pick.get("bleep") or [])]
    for w in words:
        if is_swear(str(w.get("w", ""))):
            ba, bb = float(w["s"]) - 0.04, float(w["e"]) + 0.05
            if not any(abs(ba - xa) < 0.2 for xa, _ in bleeps):
                bleeps.append((ba, bb))

    work = SCRATCH_ROOT / f"cut_tmp_{pid}"
    if work.exists():
        shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    seg_files: list[dict[str, Any]] = []
    picture_sync: list[dict[str, Any]] = []
    # Check pieces against the original stream one at a time so slow Wi-Fi does not starve parallel ffmpeg reads.
    side_jobs = ThreadPoolExecutor(max_workers=1)
    offset_jobs: list[Any] = []
    sync_jobs: list[Any] = []
    for si, (a, b) in enumerate(segs):
        t_fetch = max(0.0, a - 0.5)
        dur_fetch = (b - a) + 1.0
        mp4_p = work / f"seg_{si}.mp4"
        print(f"[{pid}] Fetching video slice {si+1}/{len(segs)} ({a:.1f}s..{b:.1f}s)...", flush=True)
        _fetch_video_slice(stream_src, headers, t_fetch, dur_fetch, mp4_p)
        if headers:
            if si == 0:
                small_src, small_h = small_stream(source_url)
            offset_jobs.append((si, mp4_p, t_fetch, dur_fetch, side_jobs.submit(slice_offset, str(mp4_p), small_src, small_h, t_fetch, dur_fetch)))
        if si == 0:
            trim = _trim_dark_open(mp4_p, t_fetch, a, min_luma=36.0 if style == "meme" else 46.0)
            if trim > 0.05 and (b - (a + trim)) >= 8.0:
                a = a + trim
                segs[0] = (a, b)
        seg_files.append({"a": a, "b": b, "base_t": t_fetch, "mp4": mp4_p})

    # Re-locate or load facecam strictly from clip/VOD pixels (never hardcoded)
    sample_bgr = []
    for si, mp4_p, t_fetch, dur_fetch, job in offset_jobs:
        so = job.result()
        if so["off_s"] is not None and abs(so["off_s"]) > 0.1 and so.get("miss", 0) > 0.7 * max(1.0, so.get("usual_miss", 1.0)):
            small_src, small_h = small_stream(source_url)
            so = slice_offset(str(mp4_p), small_src, small_h, t_fetch, dur_fetch)
        print(f"[{pid}] piece {si+1}: picture against the original stream {so}", flush=True)
        if so["off_s"] is not None and abs(so["off_s"]) > 0.1:
            raise RuntimeError(f"[{pid}] the picture piece begins {so['off_s']} s off. Engine fault: do not use this cut.")
        picture_sync.append(so)

    for sf in seg_files:
        cap_s = cv2.VideoCapture(str(sf["mp4"]))
        tot_f = int(cap_s.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        for frac in (0.15, 0.50, 0.85):
            cap_s.set(cv2.CAP_PROP_POS_FRAMES, min(tot_f - 1, int(tot_f * frac)))
            ok, im = cap_s.read()
            if ok:
                sample_bgr.append(im)
        cap_s.release()

    cam_info = locate_facecam_from_frames(sample_bgr) or default_facecam
    if not cam_info or not cam_info.get("cam_box"):
        raise RuntimeError(f"[{pid}] there is no camera of the player, and this form needs one. Play without a face is told with free_edit.py (guides/STORY.md)")
    bx, by, bw, bh = cam_info["cam_box"]
    cam_cx, cam_cy = cam_info["cam_center"]
    game_cx, game_cy = cam_info["game_center"]

    # Does anything happen in the game while this plays? Measured, not declared (picture.py)
    lively = clip_activity([(str(sf["mp4"]), sf["a"] - sf["base_t"], sf["b"] - sf["a"]) for sf in seg_files], cam_info)
    print(f"[{pid}] game picture: middle {lively['middle']} (needs {lively['needed']}) {lively['act']}", flush=True)
    if not lively["passed"]:
        shutil.rmtree(work, ignore_errors=True)
        raise ValueError(f"Pick '{pid}' refused: too little happens in the game picture ({lively['middle']}, needs {lively['needed']}). Take another moment, do not repair this one.")

    if lively["cam_gone"] or lively["black"]:
        where, spans = [], lively["cam_gone"] + lively["black"]
        for g0, g1 in spans:  # back to stream seconds
            acc = 0.0
            for a, b in segs:
                lo, hi = max(g0, acc), min(g1, acc + b - a)
                if hi - lo >= 0.25:
                    where.append(f"{a + lo - acc:.1f} to {a + hi - acc:.1f}")
                acc += b - a
        shutil.rmtree(work, ignore_errors=True)
        raise ValueError(f"Pick '{pid}' refused: camera not on the picture, or a black loading screen, at {', '.join(where)} s. "
                         "Leave exactly these seconds out of seg and keep the reaction after them.")

    # Where the action is in the game picture, moment by moment
    follow = framing.Follow([(sf["mp4"], sf["base_t"], sf["a"], sf["b"]) for sf in seg_files], cam_info["cam_box"], cam_info.get("source_size") or (1920, 1080), detect_faces_in_frame)
    told: dict[Any, bool] = {}
    shown: list[tuple[float, float]] = []

    def _game_x(t: float, w_crop: float, fw_: int, said: Any, old: float, seg_i: int) -> float:
        """Middle of the game crop. `said` = game_cx / seg_cx of the pick: kept only when it shows nearly as much as following the action."""
        share = min(1.0, w_crop / fw_)
        if said is not None:
            key = (round(float(said)), round(share, 2), seg_i)
            if key not in told:
                a_, b_ = segs[min(seg_i, len(segs) - 1)]
                hand, auto = follow.seen_at(a_, b_, share, float(said) / fw_), follow.seen_at(a_, b_, share)
                told[key] = pick.get("framing") == "by hand" or hand is None or auto is None or hand >= 0.85 * auto
                if not told[key]:
                    print(f"[{pid}] game_cx {float(said):.0f} cuts the action off (shows {hand}, following shows {auto}): the engine follows the action instead", flush=True)
            if told[key]:
                shown.append((t, float(said) / fw_))
                return float(said)
        m = follow.at(t, share)
        if m is not None:
            shown.append((t, m))
        return old if m is None else m * fw_

    # Where the face really is, shot by shot: people lean and move
    def _face_at(t0: float, t1: float) -> list[float] | None:
        found = []
        for sf in seg_files:
            lo, hi = max(t0, sf["a"]), min(t1, sf["b"])
            if hi - lo < 0.05:
                continue
            cap_f = cv2.VideoCapture(str(sf["mp4"]))
            for q in (0.15, 0.4, 0.65, 0.9):
                cap_f.set(cv2.CAP_PROP_POS_MSEC, max(0.0, lo + (hi - lo) * q - sf["base_t"]) * 1000)
                ok, im_f = cap_f.read()
                if not ok:
                    continue
                x0f, y0f = max(0, bx - 60), max(0, by - 60)
                near = im_f[y0f:by + bh + 60, x0f:bx + bw + 60]
                for f in detect_faces_in_frame(near)[:1]:
                    found.append([f[0] + x0f, f[1] + y0f, f[2], f[3]])
            cap_f.release()
        return [float(v) for v in np.median(np.array(found, np.float32), axis=0)] if found else None

    # Map timeline functions
    def to_out_t(src_t: float) -> float:
        acc = 0.0
        for a, b in segs:
            if a - 0.15 <= src_t <= b + 0.15:
                return acc + min(b - a, max(0.0, src_t - a))
            acc += (b - a)
        return acc

    def to_src_frame(out_k: int) -> tuple[int, float]:
        t = out_k / float(FPS)
        for si, sf in enumerate(seg_files):
            seg_len = sf["b"] - sf["a"]
            if t < seg_len or si == len(seg_files) - 1:
                return si, min(sf["b"] - 0.03, sf["a"] + max(0.0, t))
            t -= seg_len
        return 0, seg_files[0]["a"]

    total_dur = sum(b - a for a, b in segs)
    n_frames = max(1, int(round(total_dur * FPS)))

    # Build audio per segment from sound-only source, apply thumps before bleeps (clean mute), fade edges -> 2-pass loudnorm
    aud_chunks = []
    fade_n = int(0.015 * SR)
    bleep_ramp = int(0.004 * SR)
    q_th = np.arange(int(0.22 * SR), dtype=np.float32) / float(SR)
    thump_wave = (0.28 * np.exp(-q_th * 17.0) * np.sin(2.0 * math.pi * (48.0 * q_th + 22.0 * (1.0 - np.exp(-q_th * 30.0)) / 30.0)))[:, None]
    for sf in seg_files:
        a, b = sf["a"], sf["b"]
        dur = b - a
        pcm = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{dur:.3f}", "-i", str(audio_source),
             "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
            capture_output=True, check=True, timeout=60,
        ).stdout
        arr = np.frombuffer(pcm, dtype=np.float32).reshape(-1, 2).copy()
        sync_jobs.append(side_jobs.submit(_sync_patient, arr.copy(), sync_ref, a, dur))  # copy: the thump below changes arr
        for th_t in thumps:
            if a - 0.20 <= th_t <= b:
                idx0 = int((th_t - a) * SR)
                src0 = max(0, -idx0)
                dst0 = max(0, idx0)
                n_t = min(len(thump_wave) - src0, len(arr) - dst0)
                if n_t > 0:
                    arr[dst0:dst0 + n_t] += thump_wave[src0:src0 + n_t]
        for ba, bb in bleeps:
            oa = max(0.0, ba - a)
            ob = min(dur, bb - a)
            if ob > oa:
                i0, i1 = int(oa * SR), min(len(arr), int(ob * SR))
                n_b = i1 - i0
                if n_b > 16:
                    r_b = min(bleep_ramp, max(1, n_b // 6))
                    env = np.minimum(1.0, np.minimum(np.arange(n_b), np.arange(n_b)[::-1]) / float(r_b))[:, None]
                    tone = (0.12 * np.sin(2.0 * math.pi * 850.0 * np.arange(n_b) / SR))[:, None]
                    arr[i0:i1] = arr[i0:i1] * (1.0 - env) + env * tone
        if len(arr) > fade_n * 2:
            arr[:fade_n] *= np.linspace(0.0, 1.0, fade_n)[:, None]
            arr[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)[:, None]
        aud_chunks.append(arr)

    mix = np.concatenate(aud_chunks, axis=0)

    # The transcript misses shouted swears: listen to the finished sound and beep what is still heard
    from clip_engine.beeper import beep_what_is_heard
    late = beep_what_is_heard(mix, SR)
    if late["added"] or late["still_heard"]:
        print(f"  Beeped by ear: {late['added']} | still heard: {late['still_heard'] or 'nothing'}")

    raw_wav = work / "mix.wav"
    pk = max(1.0, float(np.abs(mix).max()))
    with wave.open(str(raw_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((mix / pk * 30000.0).astype("<i2").tobytes())

    norm_wav = work / "norm.wav"
    norm_probe = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(raw_wav), "-af", "adeclick,loudnorm=I=-14.0:TP=-2.5:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, errors="replace", check=True, timeout=60,
    ).stderr
    stats = json.loads(norm_probe[norm_probe.rindex("{"):norm_probe.rindex("}") + 1])
    af_norm = (
        f"adeclick,loudnorm=I=-14.0:TP=-2.5:LRA=11:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:linear=false,alimiter=limit=0.88:level=disabled"
    )
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(raw_wav), "-af", af_norm, "-ac", "2", "-ar", str(SR), str(norm_wav)],
        check=True, timeout=60,
    )
    post_probe = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(norm_wav), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, errors="replace", check=True, timeout=60,
    ).stderr
    lufs_vals = re.findall(r"I:\s+(-?[\d.]+) LUFS", post_probe)
    meas_i = float(lufs_vals[-1]) if lufs_vals else -14.0
    if abs(meas_i - (-14.0)) > 0.3:
        gain_db = max(-12.0, min(12.0, -14.0 - meas_i))
        trim_wav = work / "norm_trim.wav"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(norm_wav), "-af", f"volume={gain_db:.2f}dB,alimiter=limit=0.88:level=disabled", str(trim_wav)],
            check=True, timeout=60,
        )
        norm_wav = trim_wav

    cap_groups = _group_captions(words, segs)
    shots = [(float(st), str(code)) for st, code in (pick.get("shots") or [])]
    if not shots:
        # Pacing: never stay on one shot longer than ~2.8s; show gameplay setup first (>= 55% gameplay)
        t_cursor = segs[0][0]
        end_src = segs[-1][1]
        step_pattern = [("g", 2.8), ("f", 2.0), ("g", 2.6), ("F", 2.0)]
        pi_idx = 0
        while t_cursor < end_src - 0.8:
            sc_code, sc_len = step_pattern[pi_idx % len(step_pattern)]
            shots.append((t_cursor, sc_code))
            t_cursor += sc_len
            pi_idx += 1

    shots_pre = sorted(
        [{"t": round(to_out_t(st), 2), "shot": sc} for st, sc in shots if any(a - 0.05 <= st <= b + 0.05 for a, b in segs)],
        key=lambda x: x["t"],
    )
    if style in ("film", "meme") and shots_pre:
        merged_p: list[list[Any]] = []
        g_time = 0.0
        for si_p, sh_p in enumerate(shots_pre):
            nxt_p = shots_pre[si_p + 1]["t"] if si_p + 1 < len(shots_pre) else total_dur
            sc_u = sh_p["shot"]
            k_p = "g" if sc_u in ("g", "G") else ("p" if sc_u in ("p", "P") else "f")
            if k_p == "g":
                g_time += max(0.0, nxt_p - sh_p["t"])
            elif sc_u not in ("c", "C"):
                g_time += 0.5 * max(0.0, nxt_p - sh_p["t"])
            if merged_p and merged_p[-1][0] == k_p:
                merged_p[-1][2] = nxt_p
            else:
                merged_p.append([k_p, sh_p["t"], nxt_p])
        if max((r[2] - r[1] for r in merged_p), default=0.0) > 3.05:
            raise ValueError(f"Pick '{pid}' holds one shot > 3.0 s without a picture change")
        if ("meet" in pid.lower() or pick.get("is_meet_the_game")) and (g_time / max(1.0, total_dur)) < 0.60:
            raise ValueError(f"Meet-the-game pick '{pid}' shows play {100 * g_time / total_dur:.1f}% (< 60% required)")

    font_path = find_font(pick.get("font"))
    font_cache: dict[int, ImageFont.FreeTypeFont] = {}
    caps_objs = [cv2.VideoCapture(str(sf["mp4"])) for sf in seg_files]
    next_idx = [0] * len(caps_objs)
    last_im: np.ndarray | None = None
    caps_fps = [(c.get(cv2.CAP_PROP_FPS) or 30.0) for c in caps_objs]

    out_mp4 = out_dir / f"{pid}.mp4"
    print(f"[{pid}] Rendering {n_frames} frames in style='{style}' -> {out_mp4.name}...", flush=True)
    proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-v", "error", "-threads", "4",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", str(norm_wav),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", f"{n_frames / FPS:.3f}", "-movflags", "+faststart",
            str(out_mp4),
        ],
        stdin=subprocess.PIPE,
    )
    assert proc.stdin is not None

    caption_events_meta: list[dict[str, Any]] = []
    last_cap_box: tuple[int, int, int, int] | None = None
    cached_faces: list[tuple[int, int, int, int]] = []
    prev_s_code: str | None = None
    shot_faces: dict[float, list[float]] = {}

    bot_caps = [cv2.VideoCapture(str(sf["mp4"])) for sf in seg_files]
    def _read_at_src(target_t: float) -> np.ndarray:
        for bsi, bsf in enumerate(seg_files):
            if bsf["a"] - 0.1 <= target_t <= bsf["b"] + 0.1:
                bc = bot_caps[bsi]
                fidx = max(0, int(round((target_t - bsf["base_t"]) * caps_fps[bsi])))
                bc.set(cv2.CAP_PROP_POS_FRAMES, fidx)
                bok, bim = bc.read()
                if bok:
                    for bn in pick.get("banner") or []:
                        if float(bn[0]) <= target_t <= float(bn[1]):
                            bim = _banner_pop(bim, float(bn[2]), float(bn[3]))
                    return bim
        return im

    # First every tenth picture without captions: where do the game's own words stand? Then the whole clip with the free height
    look_dir = work / "look"
    look_dir.mkdir(exist_ok=True)
    look_faces: dict[str, list] = {}
    usual_y = int(pick.get("cap_y") or 1600) if style == "film" else (1600 if style == "meme" else 1550)
    cap_y, cap_info = usual_y, {}
    for k in [-1 - j for j in range(0, n_frames, 10)] + list(range(n_frames)):
        look = k < 0
        if look:
            k = -1 - k
        elif k == 0:
            read = rhythm.read_words(look_dir)
            cut_off = rhythm.words_cut(read, None, look_dir)
            if cut_off:                                  # found here it costs seconds, after the render 5 minutes
                proc.stdin.close()
                proc.wait()
                Path(out_mp4).unlink(missing_ok=True)
                where = "; ".join(dict.fromkeys(f"{c['word']!r} {c['side']}, source second {to_src_frame(int(round(c['t'] * FPS)))[1]:.1f}" for c in cut_off[:8]))
                raise ValueError(f"Pick '{pid}' refused before the render, the edge cuts through words: {where}. Look at the seconds around them too and change only those: "
                                 "a wider panel_y (split), another shot (\"f\" or \"c\"), or leave them out of seg.")
            cap_info = rhythm.caption_height(read, look_faces, usual_y)
            cap_y = cap_info["y"]
            print(f"[{pid}] captions: {cap_info}", flush=True)
            prev_s_code, cached_faces, last_im = None, [], None
        si, src_t = to_src_frame(k)
        sf = seg_files[si]
        cobj = caps_objs[si]
        frame_idx = int(round((src_t - sf["base_t"]) * caps_fps[si]))
        frame_idx = max(0, frame_idx)
        if not 0 <= frame_idx - next_idx[si] <= 30:  # read on; jump only when it is really far (a jump per picture made renders 5x slower)
            cobj.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            next_idx[si] = frame_idx
        while next_idx[si] < frame_idx:
            cobj.grab()
            next_idx[si] += 1
        ok, im = cobj.read()
        next_idx[si] += 1
        if ok:
            last_im = im
        elif last_im is not None:  # the very last picture of a piece can be missing: hold the one before
            ok, im = True, last_im
        if not ok:
            break
        for bn in pick.get("banner") or []:  # [from second, to second, top, bottom (0 to 1)]
            if float(bn[0]) <= src_t <= float(bn[1]):
                im = _banner_pop(im, float(bn[2]), float(bn[3]))
        fh, fw = im.shape[:2]
        out_t = k / float(FPS)

        z = 1.0
        shx, shy = 0, 0
        for h_t in thumps:
            u = src_t - h_t
            if 0.0 <= u < 0.35:
                z = 1.0 + 0.07 * math.exp(-u * 11.0)
                shx = int(9 * math.sin(u * 90.0) * math.exp(-u * 14.0))
                shy = int(7 * math.cos(u * 80.0) * math.exp(-u * 14.0))

        TH = 780
        if style == "split":
            canvas = np.zeros((H, W, 3), dtype=np.uint8)
            fmed_s = cam_info.get("face_median") or [cam_cx - 90, cam_cy - 110, 180, 220]
            h_cam = min(float(bh) * 0.85, max(210.0, fmed_s[3] * 1.42)) / z
            w_cam = min(float(bw) * 0.78, h_cam * W / TH)
            cx_cam = min(max(bx + w_cam * 0.5, fmed_s[0] + fmed_s[2] * 0.5), bx + bw - w_cam * 0.5)
            cy_cam = min(max(by + h_cam * 0.5, fmed_s[1] + fmed_s[3] * 0.52), by + bh - h_cam * 0.5)
            canvas[:TH] = _crop_bgr(im, cx_cam + shx * 0.5, cy_cam + shy * 0.5, w_cam, h_cam, W, TH)
            gy0, gy1 = pick.get("panel_y") or (0.11, 0.89)   # wider, for example [0.03, 0.965], when a big banner of the game is cut at the sides
            h_game = min(float(fh), max(640.0, fh * (gy1 - gy0)))
            cx_g_s = fw * 0.5 if abs(game_cx - fw * 0.5) < fw * 0.08 else game_cx
            cx_g_s = _game_x(src_t, h_game * W / (H - TH), fw, pick.get("game_cx"), cx_g_s, si)
            gx, gy, gs = _off_the_camera(cx_g_s, fh * (gy0 + gy1) / 2, h_game * W / (H - TH), h_game, cam_info["cam_box"], fmed_s, fw, fh)
            canvas[TH:] = _lift_dark(_crop_bgr(im, gx, gy, gs * h_game * W / (H - TH), gs * h_game, W, H - TH))
            canvas[TH - 5:TH + 5] = (0, 212, 255)
            cached_faces = []  # Face stays strictly inside top 0..780; captions sit cleanly below at y=930!
        elif style == "spotlight":
            h_game = min(float(fh), fh * 0.93) / (1.0 + 0.04 * (z - 1.0))
            cx_spot = (game_cx + 55.0) if cam_cx < fw * 0.45 else (game_cx - 45.0)
            cx_spot = _game_x(src_t, fh * 0.93 * W / H, fw, pick.get("game_cx"), cx_spot, si)
            gx, gy, gs = _off_the_camera(cx_spot, fh / 2.0, fh * 0.93 * W / H, fh * 0.93, cam_info["cam_box"],
                                         cam_info.get("face_median") or cam_info["cam_box"], fw, fh)
            canvas = _lift_dark(_crop_bgr(im, gx + shx * 0.6, gy + shy * 0.6, gs * h_game * W / H, gs * h_game, W, H))
            # Picture-in-Picture facecam card in upper-right with gold frame + drop shadow
            pip_w, pip_h = 376, 282
            pip_x, pip_y = W - pip_w - 44, 128
            h_pip = max(220.0, bh * 0.92) / z  # 1.15 showed a strip of game beside the camera
            pip_crop = _crop_bgr(im, cam_cx, cam_cy, h_pip * pip_w / pip_h, h_pip, pip_w, pip_h)
            canvas[pip_y + 10:pip_y + pip_h + 10, pip_x + 10:pip_x + pip_w + 10] = (
                canvas[pip_y + 10:pip_y + pip_h + 10, pip_x + 10:pip_x + pip_w + 10] * 0.35
            ).astype(np.uint8)
            cv2.rectangle(canvas, (pip_x - 6, pip_y - 6), (pip_x + pip_w + 6, pip_y + pip_h + 6), (46, 184, 245), -1)
            canvas[pip_y:pip_y + pip_h, pip_x:pip_x + pip_w] = pip_crop
            cached_faces = [(pip_x, pip_y, pip_x + pip_w, pip_y + pip_h)]
        else:
            sf_cur = seg_files[si]
            active_shot = [x for x in shots if sf_cur["a"] - 0.05 <= x[0] <= src_t + 1e-6]
            s_t0, s_code = active_shot[-1] if active_shot else next((x for x in shots if sf_cur["a"] - 0.05 <= x[0] <= sf_cur["b"] + 0.05), shots[0])
            drift = 1.0 + 0.035 * min(1.0, (src_t - s_t0) / 3.0)
            TOP = 330 if style == "meme" else 0
            oh = H - TOP
            fmed = cam_info.get("face_median") or [cam_cx - 90, cam_cy - 110, 180, 220]
            if s_code in ("f", "F", "p", "P", "c", "C"):
                if s_t0 not in shot_faces:
                    nxt = min([x[0] for x in shots if x[0] > s_t0 + 1e-6], default=sf_cur["b"])
                    shot_faces[s_t0] = _face_at(s_t0, nxt) or fmed
                fx_now, fy_now, fw_now, fh_now = shot_faces[s_t0]
            fx_m, fy_m, fw_m, fh_m = fmed
            if s_code in ("f", "F", "p", "P"):
                # Balanced facecam above live gameplay (never oversized face over a thin strip of ground)
                cam_bottom = 960
                oh_cam = cam_bottom - TOP
                face_mult = 1.22 if s_code in ("p", "P") else (1.80 if s_code == "f" else 1.58)
                hh = max(195.0, fh_m * face_mult) / (z * drift)
                hh = min(hh, float(bh), float(bw) * oh_cam / W)
                wv_cam = hh * W / oh_cam
                cx_s = min(max(bx + wv_cam * 0.5, fx_now + fw_now * 0.5), bx + bw - wv_cam * 0.5)
                cy_s = min(max(by + hh * 0.5, fy_now + fh_now * 0.5 + hh * 0.04), by + bh - hh * 0.5)
                bot_h = H - cam_bottom
                # panel_y / seg_panel_y in the pick: which part of the game picture (top, bottom, 0 to 1) the lower half shows; use it when a name or number is cut
                seg_pys = pick.get("seg_panel_y") or []
                py0, py1 = (seg_pys[si] if si < len(seg_pys) and seg_pys[si] is not None else pick.get("panel_y")) or (0.14, 0.86)
                hh_bot = min(float(fh), fh * (py1 - py0))
                wv_bot = hh_bot * W / bot_h
                cx_bot = float(pick["game_cx"]) if pick.get("game_cx") is not None else ((fw * 0.48) if cam_cx > fw * 0.5 else (fw * 0.52))
                seg_bts = pick.get("seg_bottom_t") or []
                im_bot = _read_at_src(float(seg_bts[si]) + (src_t - sf["a"])) if (si < len(seg_bts) and seg_bts[si] is not None) else im
                canvas = np.full((H, W, 3), (222, 240, 247), dtype=np.uint8)
                canvas[TOP:cam_bottom] = _crop_bgr(im, cx_s + shx, cy_s + shy, wv_cam, hh, W, oh_cam)
                t_bot = float(seg_bts[si]) + (src_t - sf["a"]) if (si < len(seg_bts) and seg_bts[si] is not None) else src_t
                cx_bot = _game_x(t_bot, wv_bot, fw, pick.get("game_cx"), cx_bot, si)
                cy_bot = fh * (py0 + py1) / 2
                if not (pick.get("panel_y") or pick.get("seg_panel_y")):   # up or down as well: no head without a forehead
                    up = follow.at(t_bot, hh_bot / fh, "y")
                    cy_bot = fh * up if up is not None else cy_bot
                gx, gy, gs = _off_the_camera(cx_bot, cy_bot, wv_bot, hh_bot, cam_info["cam_box"], fmed, fw, fh)
                canvas[cam_bottom:] = _lift_dark(_crop_bgr(im_bot, gx, gy, gs * wv_bot, gs * hh_bot, W, bot_h))
                canvas[cam_bottom - 2:cam_bottom + 2] = (0, 212, 255) if style == "meme" else (46, 184, 245)
            elif s_code in ("c", "C"):
                hh = float(bh) * 0.85 / (z * drift)
                wv_cam = hh * W / oh
                cx_s = min(max(bx + wv_cam * 0.5, fx_now + fw_now * 0.5), bx + bw - wv_cam * 0.5)
                cy_s = by + hh * 0.5
                canvas[TOP:] = _crop_bgr(im, cx_s + shx * 0.5, cy_s + shy * 0.5, wv_cam, hh, W, oh)
                cached_faces = []
            else:
                hh = (float(fh) * (0.90 if style == "meme" else 0.93)) / (z * drift * float(pick.get("game_zoom") or 1.0))
                # Keep near-center gameplay centered unless pick overrides game_cx/seg_cx; shift meme slightly upward so top boss bars clear header banner
                seg_cxs = pick.get("seg_cx") or []
                pick_cx = seg_cxs[si] if si < len(seg_cxs) and seg_cxs[si] is not None else pick.get("game_cx")
                cx_s = float(pick_cx) if pick_cx is not None else (fw * 0.5 if abs(game_cx - fw * 0.5) < fw * 0.08 else game_cx)
                seg_cys = pick.get("seg_cy") or []
                pick_cy = seg_cys[si] if si < len(seg_cys) and seg_cys[si] is not None else None
                cy_s = fh * (float(pick_cy) if pick_cy is not None else (0.465 if style == "meme" else 0.5))
                wv = hh * W / oh
                canvas = np.full((H, W, 3), (222, 240, 247), dtype=np.uint8)
                h0 = float(fh) * (0.90 if style == "meme" else 0.93) / float(pick.get("game_zoom") or 1.0)
                cx_s = _game_x(src_t, h0 * W / oh, fw, pick_cx, cx_s, si)
                gx, gy, gs = _off_the_camera(cx_s, cy_s, h0 * W / oh, h0, cam_info["cam_box"], fmed, fw, fh)
                canvas[TOP:] = _lift_dark(_crop_bgr(im, gx + shx, gy + shy, gs * wv, gs * hh, W, oh))
            if style == "film":
                vy = np.linspace(0.0, 1.0, H)[:, None, None]
                canvas = (canvas * (1.0 - 0.16 * np.clip((vy - 0.80) / 0.20, 0.0, 1.0))).astype(np.uint8)
            if s_code in ("f", "F", "p", "P", "c", "C"):
                if s_code != prev_s_code:
                    det_fs = detect_faces_in_frame(canvas[:1600 if s_code in ("c", "C") else 980])
                    cached_faces = [(fx, fy, fx + fw_d, fy + fh_d) for fx, fy, fw_d, fh_d, _ in det_fs]
            else:
                cached_faces = []
            prev_s_code = s_code

        if look:
            cv2.imwrite(str(look_dir / f"{out_t:07.2f}.png"), canvas)
            look_faces[f"{out_t:07.2f}"] = list(cached_faces)
            continue
        pi = Image.fromarray(canvas[:, :, ::-1])
        d = ImageDraw.Draw(pi)
        if style == "split":
            cap_rect = _draw_caption_group(d, font_cache, font_path, cap_groups, src_t, cap_y, 98, (255, 212, 0), True, False)
            if out_t < 2.8 and hook:
                fh_p = font_cache.setdefault(68, ImageFont.truetype(str(font_path), 68))
                L = d.textlength(hook, font=fh_p)
                while L > W * 0.84:
                    sz_h = max(46, fh_p.size - 4)
                    fh_p = font_cache.setdefault(sz_h, ImageFont.truetype(str(font_path), sz_h))
                    L = d.textlength(hook, font=fh_p)
                hy = TH + 74  # just under the line between the two pictures: never on his head
                d.rounded_rectangle([(W - L) / 2 - 32, hy - 52, (W + L) / 2 + 32, hy + 52], 20, fill=(255, 255, 255))
                d.text((W / 2, hy), hook, font=fh_p, fill=(0, 0, 0), anchor="mm")
        elif style == "meme":
            hook_cards = pick.get("hook_cards") or []
            active_card = hook
            for hc_t, hc_txt in hook_cards:
                if out_t >= float(hc_t):
                    active_card = str(hc_txt)
            wrapped_hook = "\n".join(textwrap.wrap(active_card, width=25)) if "\n" not in active_card else active_card
            fh_p = font_cache.setdefault(72, ImageFont.truetype(str(font_path), 72))
            while max((d.textlength(ln, font=fh_p) for ln in wrapped_hook.splitlines()), default=0) > W * 0.88 and fh_p.size > 46:
                sz_m = fh_p.size - 4
                fh_p = font_cache.setdefault(sz_m, ImageFont.truetype(str(font_path), sz_m))
            d.multiline_text((W / 2, 170), wrapped_hook, font=fh_p, fill=(20, 18, 16), anchor="mm", align="center", spacing=12)
            cap_rect = _draw_caption_group(d, font_cache, font_path, cap_groups, src_t, cap_y, 90, (255, 212, 0), False, True)
        elif style == "spotlight":
            if out_t < 2.8 and hook:
                wrapped_sp = "\n".join(textwrap.wrap(hook, width=20)) if "\n" not in hook else hook
                fh_p = font_cache.setdefault(52, ImageFont.truetype(str(font_path), 52))
                while max((d.textlength(ln, font=fh_p) for ln in wrapped_sp.splitlines()), default=0) > 540 and fh_p.size > 34:
                    sz_s = fh_p.size - 4
                    fh_p = font_cache.setdefault(sz_s, ImageFont.truetype(str(font_path), sz_s))
                d.rounded_rectangle([38, 142, 620, 290], 18, fill=(14, 14, 18))
                d.multiline_text((329, 216), wrapped_sp, font=fh_p, fill=(255, 212, 0), anchor="mm", align="center", spacing=10)
            cap_rect = _draw_caption_group(d, font_cache, font_path, cap_groups, src_t, cap_y, 98, (255, 212, 0), True, False)
        else:  # film
            cap_rect = _draw_caption_group(d, font_cache, font_path, cap_groups, src_t, cap_y, 96, (255, 196, 64), False, False)
            first_face_out = next((to_out_t(st) for st, sc in shots if sc in ("f", "F") and st >= segs[0][0]), 2.2)
            if out_t < min(float(pick.get("hook_s") or 2.2), max(1.0, first_face_out - 0.05)) and hook:
                fh_p = font_cache.setdefault(64, ImageFont.truetype(str(font_path), 64))
                L = d.textlength(hook, font=fh_p)
                while L > W * 0.84:
                    sz_h = max(44, fh_p.size - 4)
                    fh_p = font_cache.setdefault(sz_h, ImageFont.truetype(str(font_path), sz_h))
                    L = d.textlength(hook, font=fh_p)
                d.rounded_rectangle([(W - L) / 2 - 28, 310 - 46, (W + L) / 2 + 28, 310 + 46], 18, fill=(14, 14, 18))
                d.text((W / 2, 310), hook, font=fh_p, fill=(255, 255, 255), anchor="mm")

        if cap_rect and cap_rect != last_cap_box:
            caption_events_meta.append({"t": round(out_t, 2), "box": list(cap_rect)})
            last_cap_box = cap_rect

        proc.stdin.write(np.asarray(pi)[:, :, ::-1].tobytes())

    for cobj in caps_objs + bot_caps:
        cobj.release()
    proc.stdin.close()
    ret = proc.wait(timeout=300)
    if ret != 0:
        raise RuntimeError(f"[{pid}] ffmpeg encode failed ({ret})")

    # Verify finished MP4 loudness via ebur128 (same filter as shared/quality_check.py) and trim if off by >0.4 LU
    for _pass in range(2):
        eb = subprocess.run(
            ["ffmpeg", "-hide_banner", "-nostats", "-i", str(out_mp4), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
            capture_output=True, text=True, errors="replace", check=True, timeout=60,
        ).stderr
        il = re.findall(r"I:\s+(-?[\d.]+) LUFS", eb)
        if not il:
            break
        cur_i = float(il[-1])
        if abs(cur_i + 14.0) <= 0.4:
            break
        adj = max(-10.0, min(10.0, -14.0 - cur_i))
        tmp_remux = work / f"remux_{_pass}.mp4"
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y", "-i", str(out_mp4),
                "-c:v", "copy", "-af", f"volume={adj:.2f}dB,alimiter=limit=0.85:level=disabled",
                "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-movflags", "+faststart", str(tmp_remux),
            ],
            check=True, timeout=60,
        )
        shutil.move(str(tmp_remux), str(out_mp4))

    def _srt_t(x: float) -> str:
        ms = int(round(max(0.0, x) * 1000))
        return f"{ms // 3600000:02d}:{(ms // 60000) % 60:02d}:{(ms // 1000) % 60:02d},{ms % 1000:03d}"

    srt_lines = []
    out_idx = 0
    prev_tb = 0.0
    for g, e in cap_groups:
        seg_hits = [(a, b) for a, b in segs if a - 0.05 <= g[0][0] <= b + 0.05]
        s_a, s_b = seg_hits[0] if seg_hits else (segs[0][0], segs[-1][1])
        g_s = max(s_a, g[0][0])
        g_e = min(s_b, e)
        if g_e <= s_a + 0.02:
            continue
        t_a = max(prev_tb, to_out_t(g_s))
        t_b = to_out_t(g_e)
        if t_b <= t_a + 0.04:
            t_b = t_a + 0.08
        prev_tb = t_b
        out_idx += 1
        srt_lines.append(f"{out_idx}\n{_srt_t(t_a)} --> {_srt_t(t_b)}\n{' '.join(w for _, w in g)}\n")
    srt_p = out_dir / f"{pid}.srt"
    srt_p.write_text("\n".join(srt_lines), encoding="utf-8")

    sheet_p = out_dir / f"{pid}_sheet.jpg"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(out_mp4), "-vf", f"fps={12 / max(1.0, total_dur):.4f},scale=240:-1,tile=12x1", "-frames:v", "1", str(sheet_p)],
        check=True,
        timeout=60,
    )

    shots_out = shots_pre
    first_word_out = round(to_out_t(float(words[0]["s"])), 2) if words else None
    meta_p = out_dir / f"{pid}_meta.json"
    save_json(meta_p, {
        "id": pid,
        "style": style,
        "action_t": pick.get("action_t"),
        "payoff_t": pick.get("payoff_t"),
        "seg": [list(x) for x in segs],
        "payoff_out": round(_clip_t(float(pick["payoff_t"])), 2),
        "picture": lively,
        "action_out": action_out,
        "captions_place": cap_info,
        "framing": {"followed": bool(shown), "ignored_game_cx": sum(1 for v in told.values() if not v), "from": round(min((m for _, m in shown), default=0.5), 3), "to": round(max((m for _, m in shown), default=0.5), 3)},
        "hook": hook,
        "stranger_reason": pick["stranger_reason"],
        "source_url": source_url,
        "duration_s": round(total_dur, 2),
        "first_word_out_t": first_word_out,
        "shots_out": shots_out,
        "disallowed_hook_terms": pick.get("disallowed_hook_terms") or [],
        "bleeps": bleeps,
        "beeped_by_ear": late,
        "reconciled_words": pick.get("reconciled_words") or [],
        "cam_box": cam_info.get("cam_box"),
        "caption_boxes": caption_events_meta,
        "sync": [j.result() for j in sync_jobs],
        "picture_sync": picture_sync,
        "min_dur": pick.get("min_dur", 10.0),
        "max_dur": pick.get("max_dur", 60.0),
    })

    shutil.rmtree(work, ignore_errors=True)
    print(f"[OK] Rendered {out_mp4} ({total_dur:.1f}s) + sheet + srt", flush=True)
    return {"id": pid, "video": str(out_mp4), "sheet": str(sheet_p), "srt": str(srt_p), "meta": str(meta_p)}


def cut_picks_file(picks_path: Path, out_dir: Path | None = None, ids_filter: set[str] | None = None) -> list[dict[str, Any]]:
    data = load_json(picks_path)
    if not isinstance(data, dict) or not data.get("picks"):
        raise ValueError(f"Invalid picks file: {picks_path}")

    source = data.get("source") or data.get("url") or data.get("path")
    work_cand_dir = Path(data["work"]) if data.get("work") else None
    cands_list = load_json(work_cand_dir / "candidates.json", []) if work_cand_dir else []
    cands_map = {c["id"]: c for c in cands_list if isinstance(c, dict) and "id" in c}
    facecam = load_json(work_cand_dir / "facecam.json") if work_cand_dir else None
    if is_url(source):
        # Judged before the work, not after it (25 December: four hours of clean clips of dull moments)
        if not work_cand_dir:
            raise ValueError("picks.json needs 'work': the folder find.py made for this stream")
        refused = {p["id"]: why_not(str(work_cand_dir), p) for p in data["picks"] if not ids_filter or p["id"] in ids_filter}
        refused = {k: v for k, v in refused.items() if v}
        if refused:
            raise ValueError("Not cut, no real moment. " + "; ".join(f"{k}: {v}" for k, v in refused.items()))
    audio_src = Path(data["audio"]) if data.get("audio") else None
    if not audio_src or not audio_src.is_file():
        if work_cand_dir:
            audio_src = next(iter(sorted(p for p in work_cand_dir.glob("audio.*") if p.suffix != ".part")), None)
        if not audio_src:
            if is_url(source):
                raise FileNotFoundError(f"The sound of this stream is gone from {work_cand_dir}. Run find.py on {source} again, then cut.")
            audio_src = Path(source)

    audio_src = indexed_audio(audio_src)
    stream_src, headers = _resolve_stream(source)
    sync_ref = _sync_reference(source, stream_src)
    target_out = out_dir or TESTS_OUT_DIR
    results = []
    for p in data["picks"]:
        if ids_filter and p["id"] not in ids_filter:
            continue
        results.append(cut_pick(p, source, audio_src, facecam, cands_map, target_out, stream_src, headers, sync_ref))
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description="Cut vertical Shorts from picks.json (styles: split, meme, film, spotlight)")
    ap.add_argument("picks", help="Path to picks.json")
    ap.add_argument("--out-dir", default=str(TESTS_OUT_DIR), help="Directory to write finished MP4 clips")
    ap.add_argument("--ids", default=None, help="Optional comma-separated subset of pick IDs")
    args = ap.parse_args()
    ids_f = set(args.ids.split(",")) if args.ids else None
    res = cut_picks_file(Path(args.picks), Path(args.out_dir), ids_f)
    print(json.dumps({"rendered": res}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
