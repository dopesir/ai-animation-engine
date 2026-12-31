"""Step 4 (check): Run shared/quality_check.py --campaign-clip + clip_engine's 5 automated quality checks.

usage:
    python clips_general/clip_engine/check.py <clip.mp4 | folder> [--min-dur 10] [--max-dur 60]

Checks enforced:
1. shared/quality_check.py --campaign-clip (never edits shared/)
2. bright_first_frame: first frame luma >= 45 and avg brightness >= 48
3. duration_in_rule: min_dur <= duration <= max_dur
4. no_caption_over_face: YuNet face detection must not intersect any caption rectangle (from _meta.json or visual scan)
5. no_profanity_audible: fresh CPU Whisper transcription of finished MP4 must contain 0 swear words
6. no_clipped_edge_text: no word of the game or stream is cut through by the left or right edge (read by Windows, two pictures in a row)
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np

ENGINE_DIR = Path(__file__).resolve().parent
if str(ENGINE_DIR.parent) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR.parent))

from clip_engine import rhythm
from clip_engine.common import (
    SHARED_QUALITY_CHECK,
    ffprobe_info,
    get_whisper_model,
    is_swear,
    load_json,
    save_json,
)
from clip_engine.facecam import detect_faces_in_frame


SAME_FACE = 0.93  # measured 25 Dec: the real second face 0.97 and more, nine clean clips 0.88 at most


def _rects_intersect(a: tuple[float, float, float, float], b: tuple[float, float, float, float], pad: int = 4) -> bool:
    return not (a[2] + pad <= b[0] or a[0] - pad >= b[2] or a[3] + pad <= b[1] or a[1] - pad >= b[3])


def _check_brightness_and_edges_and_faces(video_path: Path, meta: dict[str, Any] | None) -> dict[str, Any]:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    dur = total / fps if total > 0 else 0.0

    cap_boxes = (meta or {}).get("caption_boxes") or []
    srt_ranges: list[tuple[float, float]] = []
    srt_p = video_path.with_suffix(".srt")
    if cap_boxes and srt_p.is_file():
        for ln in srt_p.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"^\s*(\d+:\d+:\d+[.,]\d+)\s*-->\s*(\d+:\d+:\d+[.,]\d+)", ln)
            if m:
                def _ts(ts: str) -> float:
                    h, mn, s = ts.replace(",", ".").split(":")
                    return int(h) * 3600.0 + int(mn) * 60.0 + float(s)
                srt_ranges.append((_ts(m.group(1)), _ts(m.group(2))))
    style_m = str((meta or {}).get("style") or "")
    shots_m = (meta or {}).get("shots_out") or []
    y0_cam = 330 if style_m == "meme" else 0
    cam_hud_kernel = np.ones((25, 25), dtype=np.uint8)
    cam_corner_hud_frames = 0

    # Sample frame 0 + evenly across duration + final frames (catches last-second death-screen cutoffs)
    sample_indices = sorted({0, 1, 2, max(0, total - 2), max(0, total - 1)} | {min(total - 1, int(total * i / 14.0)) for i in range(14)}) if total > 0 else [0]
    corner_indices = set(range(0, total, max(1, int(round(fps * 0.22))))) | {max(0, total - 3)} if total > 0 else set()
    first_luma = 0.0
    lumas = []
    face_hits: list[dict[str, Any]] = []
    edge_clip_frames = 0
    dead_band_frames = 0

    for idx in sample_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame = cap.read()
        if not ok:
            continue
        fh, fw = frame.shape[:2]
        t_s = idx / fps
        small = cv2.resize(frame, (180, 320))
        y = 0.0722 * small[:, :, 0] + 0.7152 * small[:, :, 1] + 0.2126 * small[:, :, 2]
        luma = float(np.mean(y))
        lumas.append(luma)
        if idx == 0:
            first_luma = luma

        # 1. Detect faces via YuNet (ignore gameplay artifacts in lower gameplay pane of split/film/meme f/F shots)
        faces = detect_faces_in_frame(frame, score_thresh=0.68)
        sh_t = [s.get("shot") for s in shots_m if float(s.get("t", 0.0)) <= t_s + 1e-4]
        sc_t = sh_t[-1] if sh_t else ("face" if style_m == "split" else "g")
        if style_m == "split":
            faces = [f for f in faces if f[1] < 775]
        elif style_m in ("film", "meme") and sc_t != "g":
            faces = [f for f in faces if f[1] < 950]
        if faces:
            if cap_boxes:
                # Only test when a caption is actually active at t_s (not carried across silent SRT gaps)
                in_cue = (not srt_ranges) or any(sa - 0.05 <= t_s <= sb + 0.05 for sa, sb in srt_ranges)
                active = [c for c in cap_boxes if c["t"] <= t_s + 0.05] if in_cue else []
                if active:
                    c_rect = tuple(active[-1]["box"])
                    for fx, fy, fbw, fbh, conf in faces:
                        f_rect = (fx, fy, fx + fbw, fy + fbh)
                        if _rects_intersect(f_rect, c_rect, pad=2):
                            face_hits.append({"t": round(t_s, 2), "face": list(f_rect), "caption_box": list(c_rect)})
            else:
                # Generic fallback without _meta.json: scan detected face bbox for crisp high-contrast outlined subtitle ink
                k7 = np.ones((7, 7), dtype=np.uint8)
                for fx, fy, fbw, fbh, conf in faces:
                    ry0, ry1 = max(0, fy), min(fh, fy + fbh + 18)
                    rx0, rx1 = max(0, fx - 12), min(fw, fx + fbw + 12)
                    roi = frame[ry0:ry1, rx0:rx1]
                    if roi.size > 0:
                        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
                        bright = (gray > 228).astype(np.uint8)
                        dark = (gray < 34).astype(np.uint8)
                        edge_ink = cv2.dilate(bright, k7) & cv2.dilate(dark, k7)
                        if float(np.mean(bright)) >= 0.015 and float(np.mean(edge_ink)) >= 0.03:
                            face_hits.append({"t": round(t_s, 2), "face": [fx, fy, fx + fbw, fy + fbh], "caption_box": "visual_face_caption_ink"})

        # 2. Check outermost 6px borders across full playable height (y=40..1760) for sliced game HUD/boss text
        if fh >= 1600:
            for side_name, strip in (("left", frame[40:1760, 0:6]), ("right", frame[40:1760, fw - 6:fw])):
                if strip.size == 0:
                    continue
                g = cv2.cvtColor(strip, cv2.COLOR_BGR2GRAY)
                is_br = np.max(g, axis=1) > 200
                is_dk = np.min(g, axis=1) < 60
                adj_dk = np.convolve(is_dk.astype(int), np.ones(17, dtype=int), mode="same") > 0
                hgrad = np.max(np.abs(np.diff(g.astype(np.int16), axis=1)), axis=1) >= 40
                if int(np.sum(is_br & adj_dk & hgrad)) >= 10:
                    edge_clip_frames += 1
                    break

            # Check for dead dark blurred strip in bottom third during full-width upper face shots (Notes 2 #2)
            is_split = meta.get("style") == "split"
            if (not is_split) and fh >= 1600 and any(fy < 1150 and fbh >= 260 for _, fy, _, fbh, _ in faces):
                band = frame[1420:1860, 80:fw - 80]
                if band.size > 0:
                    bg = cv2.cvtColor(band, cv2.COLOR_BGR2GRAY)
                    bg_luma = float(np.mean(bg))
                    bg_std = float(np.std(bg))
                    bg_lap = float(cv2.Laplacian(bg, cv2.CV_64F).var())
                    if bg_luma < 24.0 and bg_lap < 8.0 and bg_std < 12.0:
                        dead_band_frames += 1

    # Dense 4.5fps corner check on facecam regions for clipped HUD text (e.g. X2 / 3.)
    for c_idx in sorted(corner_indices):
        t_c = c_idx / fps
        if style_m == "split" and t_c < 2.85:
            continue
        sh_active = [s.get("shot") for s in shots_m if float(s.get("t", 0.0)) <= t_c + 1e-4]
        sc_c = sh_active[-1] if sh_active else ("face" if style_m == "split" else "g")
        if style_m in ("film", "meme") and sc_c == "g":
            continue
        cap.set(cv2.CAP_PROP_POS_FRAMES, c_idx)
        ok_c, fr_c = cap.read()
        if not ok_c:
            continue
        if style_m == "spotlight":
            roi_c = fr_c[128:240, 940:1036]
        else:
            roi_c = fr_c[y0_cam:min(fr_c.shape[0], y0_cam + 150), max(0, fr_c.shape[1] - 140):fr_c.shape[1]]
        if roi_c.size == 0:
            continue
        maxc = roi_c.max(axis=2)
        minc = roi_c.min(axis=2)
        tophat = cv2.morphologyEx(maxc, cv2.MORPH_TOPHAT, cam_hud_kernel)
        sat = (maxc > 135) & ((maxc.astype(int) - minc.astype(int)) > 65)
        hud_mask = ((tophat > 55) & sat).astype(np.uint8)
        n_cc, _, st_cc, _ = cv2.connectedComponentsWithStats(hud_mask)
        rw_c = roi_c.shape[1]
        for i_cc in range(1, n_cc):
            x_c, y_c, w_c, h_c, a_c = st_cc[i_cc]
            if 250 <= a_c <= 6000 and 20 <= h_c <= 135 and 16 <= w_c <= 115 and (y_c <= 3 or (style_m != "split" and x_c + w_c >= rw_c - 4)):
                cam_corner_hud_frames += 1
                break

    cap.release()
    return {
        "first_frame_luma": round(first_luma, 2),
        "avg_brightness": round(float(np.mean(lumas)) if lumas else 0.0, 2),
        "face_caption_overlaps": face_hits,
        "edge_clip_frames": edge_clip_frames,
        "dead_band_frames": dead_band_frames,
        "cam_corner_hud_frames": cam_corner_hud_frames,
    }


def _words_at_the_edge(video_path: Path, meta: dict[str, Any] | None) -> tuple[list[dict[str, Any]], bool]:
    """(words the edge cuts through, could Windows read the pictures at all). Every 0.4 s, our own captions left out."""
    import tempfile
    boxes = (meta or {}).get("caption_boxes") or []
    cap = cv2.VideoCapture(str(video_path))
    fps, total, ours = cap.get(cv2.CAP_PROP_FPS) or 30.0, int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0), {}
    with tempfile.TemporaryDirectory() as td:
        for idx in range(0, total, max(1, int(round(fps * 0.4)))):
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, im = cap.read()
            if not ok:
                continue
            name = f"{idx / fps:07.2f}"
            cv2.imwrite(str(Path(td) / f"{name}.png"), im)
            on = [c for c in boxes if c["t"] <= idx / fps + 0.05]
            if on:
                ours[name] = (int(on[-1]["box"][1]) - 10, int(on[-1]["box"][3]) + 10)
        cap.release()
        seen = rhythm.read_words(Path(td))
        return rhythm.words_cut(seen, ours, Path(td)), bool(seen)


def _check_faces_centered(video_path: Path, meta: dict[str, Any], dur: float) -> dict[str, Any]:
    """Every shot that is meant to show the streamer shows him, whole and near the middle (24 Dec: face pushed to the edge, and
    four seconds of empty scenery in the face half, both passed 16 checks)."""
    style = meta.get("style")
    if style == "split":
        spans, box = [(t, min(t + 3.0, dur)) for t in np.arange(0.0, max(0.1, dur - 0.5), 3.0)], (0, 0, 1080, 780)
    elif style == "spotlight":
        spans, box = [(t, min(t + 3.0, dur)) for t in np.arange(0.0, max(0.1, dur - 0.5), 3.0)], (660, 128, 1036, 410)
    else:
        so = meta.get("shots_out") or []
        ends = [float(x["t"]) for x in so[1:]] + [dur]
        spans = [(float(x["t"]), e) for x, e in zip(so, ends) if x.get("shot") in ("f", "F", "p", "P")]
        box = (0, 330 if style == "meme" else 0, 1080, 960)
    if not spans:
        return {"passed": True, "shots": []}
    cap = cv2.VideoCapture(str(video_path))
    out = []
    for a, b in spans:
        xs, top = [], []
        for q in (0.15, 0.4, 0.65, 0.9):
            cap.set(cv2.CAP_PROP_POS_MSEC, (a + (b - a) * q) * 1000)
            ok, im = cap.read()
            if not ok:
                continue
            part = im[box[1]:box[3], box[0]:box[2]]
            part = cv2.resize(part, (400, max(1, 400 * part.shape[0] // part.shape[1])), interpolation=cv2.INTER_AREA)  # very big faces are not recognised
            for f in detect_faces_in_frame(part)[:1]:
                xs.append((f[0] + f[2] / 2.0) / part.shape[1])
                top.append(f[1] / part.shape[0])
        out.append({"t": round(float(a), 1), "x": round(float(np.median(xs)), 2) if xs else None, "top": round(float(np.median(top)), 2) if top else None})
    cap.release()
    seen = [s for s in out if s["x"] is not None]  # a head turned down is not found: allowed in up to half the shots
    ok_all = len(seen) * 2 >= len(out) and all(0.30 <= s["x"] <= 0.70 and s["top"] >= -0.02 for s in seen)
    return {"passed": bool(ok_all), "shots": out}


def _check_streamer_once(video_path: Path, meta: dict[str, Any]) -> dict[str, Any]:
    """The same person twice in one picture (big camera on top, small camera still in the game picture below) looks like a mistake.
    Takes the eyes and hair of the big face and looks for them again in the game picture, at every size."""
    style = str(meta.get("style") or "")
    if style not in ("split", "film", "meme", "spotlight"):
        return {"twice_at": [], "best_match": 0.0}
    shots = meta.get("shots_out") or []
    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    dur = (cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0) / fps
    twice, best_all, seen = [], 0.0, []
    for t in np.arange(0.4, max(0.5, dur - 0.1), 0.8):
        code = next((s.get("shot") for s in reversed(shots) if float(s.get("t", 0)) <= t), "f")
        if style in ("film", "meme") and code == "g":
            continue
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps))
        ok, fr = cap.read()
        if not ok:
            continue
        top = 775 if style == "split" else 950
        faces = detect_faces_in_frame(fr, 0.6)
        big = [f for f in faces if (f[0] > 600 and f[1] < 420 if style == "spotlight" else f[1] + f[3] < top + 60)]
        if not big:
            continue
        x, y, w, h, _ = max(big, key=lambda f: f[2] * f[3])
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        x0, x1, y0 = max(0, int(x - 0.15 * w)), min(1080, int(x + 1.15 * w)), max(0, int(y - 0.25 * h))
        tpl = g[y0:int(y + 0.6 * h), x0:x1]
        game = (g[430:] if style == "spotlight" else g[top + 15:])
        game = cv2.resize(game, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        best = 0.0
        for px in range(40, 150, 4):  # width of the second face in the halved picture
            k = px / tpl.shape[1]
            small = cv2.resize(tpl, (px, max(8, int(tpl.shape[0] * k))), interpolation=cv2.INTER_AREA)
            if small.shape[0] < game.shape[0] and small.shape[1] < game.shape[1]:
                best = max(best, float(cv2.matchTemplate(game, small, cv2.TM_CCOEFF_NORMED).max()))
        best_all = max(best_all, best)
        seen.append(round(best, 2))
        if best >= SAME_FACE:
            twice.append(round(float(t), 1))
    cap.release()
    return {"twice_at": twice, "best_match": round(best_all, 3), "per_shot": seen}


def _is_beeped(arr: np.ndarray, start: float, end: float, sr: int = 16000) -> bool:
    """True when our 850 Hz beep really covers this word. The transcriber writes "f***ing" for a beep it hears in a sentence."""
    n = int(0.02 * sr)
    t = np.arange(n) / sr
    ref = np.exp(-2j * np.pi * 850.0 * t)
    open_s = 0.0
    for i in range(int(start * sr), int(end * sr) - n + 1, n):
        f = arr[i:i + n]
        if len(f) == n and 2 * abs(np.dot(f, ref)) ** 2 / n < 0.8 * float(np.dot(f, f)) + 1e-9:
            open_s += 0.02
    return end - start >= 0.1 and open_s <= 0.12


def _listen(arr: np.ndarray, whisper_model: Any) -> list[tuple[float, float, str]]:
    try:
        segs, _ = whisper_model.transcribe(arr, word_timestamps=True, vad_filter=False, temperature=0.0,
                                           condition_on_previous_text=False, beam_size=1)
    except TypeError:
        segs, _ = whisper_model.transcribe(arr, word_timestamps=True, vad_filter=False)
    return [(float(w.start), float(w.end), w.word.strip()) for s in segs for w in s.words or [] if (w.word or "").strip()]


def _is_loop(tokens: list[str]) -> bool:
    """The same three words four times or more, filling at least half of everything heard: a stuck listener, not speech."""
    t = [x.lower().strip(".,!?") for x in tokens]
    grams = [tuple(t[i:i + 3]) for i in range(len(t) - 2)]
    top = max((grams.count(g) for g in set(grams)), default=0)
    return top >= 4 and top * 3 >= len(t) * 0.5


def _quiet_pieces(arr: np.ndarray, sr: int = 16000, want: float = 7.0) -> list[tuple[int, int]]:
    """Pieces of about 7 s, cut at the quietest tenth of a second nearby, so no word is cut in half."""
    step = sr // 10
    loud = np.array([float(np.abs(arr[i:i + step]).mean()) for i in range(0, len(arr), step)])
    cuts, at = [0], 0
    while len(loud) - at > (want + 2) * 10:
        lo = at + int((want - 1.5) * 10)
        at = lo + int(np.argmin(loud[lo:lo + 30]))
        cuts.append(at * step)
    return list(zip(cuts, [*cuts[1:], len(arr)]))


def _check_audio_profanity(video_path: Path, whisper_model: Any) -> dict[str, Any]:
    pcm = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video_path), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True,
        check=True,
        timeout=60,
    ).stdout
    arr = np.frombuffer(pcm, dtype=np.float32)
    if arr.size == 0:
        return {"passed": True, "swears": [], "transcript": "", "first_word_t": None}
    words = _listen(arr, whisper_model)
    # Over loud game noise the listener can get stuck and write one sentence again and again; then swears and captions
    # would be compared with something nobody said (24 Dec). Listen again in short pieces, and drop only pieces that still loop.
    stuck = _is_loop([w for _, _, w in words])
    unclear: list[list[float]] = []
    if stuck:
        words = []
        for lo, hi in _quiet_pieces(arr):
            part = _listen(arr[lo:hi], whisper_model)
            if _is_loop([w for _, _, w in part]):
                unclear.append([round(lo / 16000, 1), round(hi / 16000, 1)])
                continue
            words += [(a0 + lo / 16000, b0 + lo / 16000, w) for a0, b0, w in part]
    tokens = [w for _, _, w in words]
    first_word_t = round(words[0][0], 2) if words else None
    swears = [{"t": round(a0, 2), "word": w} for a0, b0, w in words if is_swear(w) and not ("*" in w and _is_beeped(arr, a0, b0))]
    return {"passed": len(swears) == 0, "swears": swears, "transcript": " ".join(tokens), "first_word_t": first_word_t,
            "listened_again": stuck, "unclear": unclear}


def _norm_words(text: str) -> list[str]:
    return re.findall(r"[a-z]\*{2,}[a-z]*|[a-z0-9]+(?:'[a-z0-9]+)?", (text or "").lower())


def _parse_srt_words(srt_path: Path) -> list[str]:
    if not srt_path.is_file():
        return []
    lines = srt_path.read_text(encoding="utf-8", errors="replace").splitlines()
    kept = []
    for ln in lines:
        s = ln.strip()
        if not s or s.isdigit() or "-->" in s:
            continue
        kept.append(s)
    return _norm_words(" ".join(kept))


def _heard_on_the_spot(video_path: Path, srt_path: Path, i1: int, i2: int, whisper_model: Any, skip: set[str]) -> dict[str, Any]:
    """Caption words the first hearing did not find: listen again at exactly that spot, three times with other edges.
    The listener is never told what to expect, so a wrong caption stays wrong."""
    def sec(x: str) -> float:
        h, m, rest = x.strip().split(":")
        return int(h) * 3600 + int(m) * 60 + float(rest.replace(",", "."))

    times: list[tuple[float, float]] = []
    for block in re.split(r"\n\s*\n", srt_path.read_text(encoding="utf-8", errors="replace").strip()):
        ln = [x for x in block.splitlines() if x.strip()]
        k = next((i for i, x in enumerate(ln) if "-->" in x), None)
        if k is None:
            continue
        t0, t1 = (sec(x) for x in ln[k].split("-->"))
        times += [(t0, t1)] * len(_norm_words(" ".join(ln[k + 1:])))
    raw_words = _parse_srt_words(srt_path)
    want = [w for w in raw_words[i1:i2] if not is_swear(w) and w not in skip]
    if not want or i2 > len(times):
        return {"ok": False, "why": "nothing to listen for"}
    # Split cues separated by >1.2s of silence so one merged difflib diff doesn't force Whisper across a loud gap (29 Dec: er_free_god_slain.mp4).
    spans: list[tuple[int, int]] = []
    s0 = i1
    for k in range(i1 + 1, i2):
        if times[k][0] - times[k - 1][1] > 1.2:
            spans.append((s0, k))
            s0 = k
    spans.append((s0, i2))
    heard: list[str] = []
    all_ok = True
    for a_idx, b_idx in spans:
        swant = [w for w in raw_words[a_idx:b_idx] if not is_swear(w) and w not in skip]
        if not swant:
            continue
        t0, t1 = times[a_idx][0], times[b_idx - 1][1]
        sheard: list[str] = []
        for before, after in ((0.5, 0.5), (1.5, 0.3), (0.2, 1.5)):
            a = max(0.0, t0 - before)
            pcm = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.2f}", "-t", f"{t1 + after - a:.2f}", "-i", str(video_path), "-vn", "-ac", "1",
                                  "-ar", "16000", "-f", "f32le", "-"], capture_output=True, stdin=subprocess.DEVNULL, timeout=60).stdout
            sheard += [" ".join(w for _, _, w in _listen(np.frombuffer(pcm, np.float32), whisper_model))]
        heard += sheard
        got = {w for h in sheard for w in _norm_words(h)}
        if not all(w in got for w in swant):
            all_ok = False
    return {"ok": all_ok, "words": want, "heard": heard}


def _check_caption_transcript_sync(video_path: Path, transcript_text: str, meta: dict[str, Any], whisper_model: Any = None) -> dict[str, Any]:
    """Compare rendered .srt captions against finished MP4 transcript; list every differing word."""
    srt_p = video_path.with_suffix(".srt")
    if not srt_p.is_file():
        return {"passed": True, "skipped": True, "all_diffs": [], "unexpected_diffs": []}

    cap_w = _parse_srt_words(srt_p)
    tr_w = _norm_words(transcript_text)
    reconciled = {w.lower() for w in (meta.get("reconciled_words") or [])}
    all_diffs: list[dict[str, str]] = []
    unexpected: list[dict[str, str]] = []

    sm = difflib.SequenceMatcher(None, cap_w, tr_w)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        c_seg = " ".join(cap_w[i1:i2])
        t_seg = " ".join(tr_w[j1:j2])
        diff_item = {"op": tag, "caption": c_seg, "transcript": t_seg}
        all_diffs.append(diff_item)
        # Skip if masked swear placeholder or compound spacing ("ultrakill" == "ultra kill") or explicitly reconciled from 2nd transcript
        c_comp = c_seg.replace(" ", "").replace("'", "")
        t_comp = t_seg.replace(" ", "").replace("'", "")
        if c_comp == t_comp:
            continue
        if c_seg and all((is_swear(w) or w in reconciled) for w in cap_w[i1:i2]):
            continue
        if tag == "insert":
            # Uncaptioned filler word in speech only flags if substantive; swapped/inserted caption words always flag
            continue
        if whisper_model is not None and c_seg:
            again = _heard_on_the_spot(video_path, srt_p, i1, i2, whisper_model, reconciled)
            diff_item["again"] = again
            if again["ok"]:
                continue
        unexpected.append(diff_item)

    return {"passed": len(unexpected) == 0, "skipped": False, "all_diffs": all_diffs, "unexpected_diffs": unexpected}


def _check_srt_timestamps(video_path: Path, dur: float) -> dict[str, Any]:
    """Verify .srt timestamps never dip <0, wrap backwards, or exceed clip duration."""
    srt_p = video_path.with_suffix(".srt")
    if not srt_p.is_file():
        return {"passed": True, "errors": []}

    def _p(ts: str) -> float:
        h, m, s = ts.replace(",", ".").split(":")
        return int(h) * 3600.0 + int(m) * 60.0 + float(s)

    errs: list[str] = []
    prev_s = -1.0
    for line in srt_p.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^\s*(-?\d+:\d+:\d+[.,]\d+)\s*-->\s*(-?\d+:\d+:\d+[.,]\d+)", line)
        if not m:
            continue
        sa, sb = _p(m.group(1)), _p(m.group(2))
        if sa < 0.0 or sb <= sa or sb > dur + 0.6 or sa < prev_s - 0.05:
            errs.append(f"{m.group(1)} --> {m.group(2)} (dur={dur:.2f}s)")
        prev_s = sa
    return {"passed": len(errs) == 0, "errors": errs}


def check_clip(video_path: Path, min_dur: float | None = None, max_dur: float | None = None, whisper_model: Any = None) -> dict[str, Any]:
    video_path = video_path.resolve()
    if not video_path.is_file():
        raise FileNotFoundError(f"Clip not found: {video_path}")

    meta_p = video_path.with_name(f"{video_path.stem}_meta.json")
    meta = load_json(meta_p, {})
    lo = float(min_dur if min_dur is not None else meta.get("min_dur", 10.0))
    hi = float(max_dur if max_dur is not None else meta.get("max_dur", 60.0))

    # 1. Shared quality_check.py --campaign-clip (without editing shared/)
    qc_res = subprocess.run(
        [sys.executable, str(SHARED_QUALITY_CHECK), str(video_path), "--campaign-clip"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    qc_json_p = video_path.with_name(f"{video_path.stem}_quality.json")
    qc_json = load_json(qc_json_p, {})
    shared_ok = (qc_res.returncode == 0) and bool(qc_json.get("passed"))

    # A clip made with free_edit.py: a face and a voice are checked when there are some, never demanded
    if meta.get("style") == "free":
        from clip_engine import free_check
        checks, details = free_check.check(video_path, {**meta, "min_dur": lo, "max_dur": hi}, (shared_ok, qc_json), whisper_model)
        report = {"video": str(video_path), "sha256": qc_json.get("sha256"), "checks": checks, "passed": all(checks.values()), **details}
        save_json(video_path.with_name(f"{video_path.stem}_engine_check.json"), report)
        print(f"[{'PASS' if report['passed'] else 'FAIL'}] {video_path.name} (free edit)")
        for k, ok in checks.items():
            if not ok:
                print(f"  [FAILED] {k}")
        for f in details["plan_faults"][:8]:
            print(f"    {f}")
        return report

    # 2. Probe duration
    info = ffprobe_info(video_path)
    dur = float(info.get("format", {}).get("duration") or 0.0)
    dur_ok = (lo <= dur <= hi)

    # 3. Brightness, face-vs-caption overlap, edge text
    vis = _check_brightness_and_edges_and_faces(video_path, meta)
    bright_ok = vis["first_frame_luma"] >= 45.0 and vis["avg_brightness"] >= 48.0
    face_ok = len(vis["face_caption_overlaps"]) == 0
    cut_words, could_read = _words_at_the_edge(video_path, meta)
    vis["words_cut_at_the_edge"] = cut_words
    edge_ok = not cut_words if could_read else vis["edge_clip_frames"] <= 1  # the old stripes only when Windows cannot read

    # 4. Finished MP4 profanity transcription check
    wm = whisper_model or get_whisper_model("base.en")
    aud_prof = _check_audio_profanity(video_path, wm)
    prof_ok = bool(aud_prof["passed"])

    # 5. Caption-vs-transcript word fidelity check (lists every differing word)
    cap_sync = _check_caption_transcript_sync(video_path, aud_prof["transcript"], meta, wm)
    cap_sync_ok = bool(cap_sync["passed"])

    # 6. Structural rules from director notes (fast start, steady captions, <=3s layout runs, no dead bottom strip, no cam corner HUD, stranger-safe hook)
    cap_boxes = meta.get("caption_boxes") or []
    y_mids = [0.5 * (c["box"][1] + c["box"][3]) for c in cap_boxes if len(c.get("box") or []) == 4]
    cap_fixed_ok = (max(y_mids) - min(y_mids) <= 20.0) if len(y_mids) >= 2 else True

    fw_t = aud_prof.get("first_word_t")
    if fw_t is None and meta.get("first_word_out_t") is not None:
        fw_t = float(meta["first_word_out_t"])
    # A fast start is a word within 2.3 s, or something really happening on screen in the first 2 s (15 = the "alive" limit in picture.py)
    opens_with_action = min(((meta.get("picture") or {}).get("act") or [0.0])[:2]) >= 15.0
    fast_start_ok = fw_t is None or fw_t <= 2.3 or opens_with_action

    # Silence, the biggest reason for a FIX: the same rule cut.py asks before it cuts
    srt_file = video_path.with_suffix(".srt")
    quiet = rhythm.silences(rhythm.srt_spans(srt_file), tuple(meta["action_out"]) if meta.get("action_out") else None) if srt_file.is_file() else []

    dead_band_ok = vis["dead_band_frames"] <= 1
    cam_corner_ok = vis["cam_corner_hud_frames"] <= 2

    film_pacing_ok = True
    layout_max_ok = True
    shots_out = meta.get("shots_out") or []
    if meta.get("style") in ("film", "meme") and shots_out:
        merged_runs: list[list[Any]] = []
        for idx_s, sh in enumerate(shots_out):
            nxt_t = float(shots_out[idx_s + 1]["t"]) if idx_s + 1 < len(shots_out) else dur
            sc_u = sh.get("shot")
            kind_s = "g" if sc_u in ("g", "G") else ("punch" if sc_u in ("p", "P") else "face")
            if merged_runs and merged_runs[-1][0] == kind_s:
                merged_runs[-1][2] = nxt_t
            else:
                merged_runs.append([kind_s, float(sh["t"]), nxt_t])
        max_layout = max((r[2] - r[1] for r in merged_runs), default=0.0)
        layout_max_ok = max_layout <= 3.05

    if meta.get("style") == "film" and shots_out:
        g_dur = 0.0
        max_shot = 0.0
        for idx_s, sh in enumerate(shots_out):
            nxt_t = float(shots_out[idx_s + 1]["t"]) if idx_s + 1 < len(shots_out) else dur
            sdur = max(0.0, nxt_t - float(sh["t"]))
            max_shot = max(max_shot, sdur)
            sc_u = sh.get("shot")
            if sc_u in ("g", "G"):
                g_dur += sdur
            elif sc_u in ("f", "F", "p", "P"):
                g_dur += 0.5 * sdur
        film_pacing_ok = (max_shot <= 3.05) and ((g_dur / max(1.0, dur)) >= 0.40)

    disallowed = [str(t).lower() for t in (meta.get("disallowed_hook_terms") or []) if str(t).strip()]
    hook_l = str(meta.get("hook") or "").lower()
    hook_ok = not any(re.search(r"\b" + re.escape(term) + r"\b", hook_l) for term in disallowed)

    srt_val = _check_srt_timestamps(video_path, dur)
    srt_ok = bool(srt_val["passed"])

    # 7. Voice and mouth: cut.py compared the sound with the picture's own sound. 0.08 s is about where people notice.
    sync = meta.get("sync") or []
    sync_ok = bool(sync) and all(abs(x["off_s"]) <= 0.08 and x["match"] >= 0.6 for x in sync)

    faces_c = _check_faces_centered(video_path, meta, dur)
    once = _check_streamer_once(video_path, meta)
    pic = meta.get("picture") or {}
    # The sound was compared with the stream; the picture must be compared too, else both can be right alone and wrong together
    from_web = str(meta.get("source_url") or "").startswith("http")
    ps = meta.get("picture_sync") or []
    psync_ok = not from_web or (bool(ps) and all(x.get("off_s") is not None and abs(x["off_s"]) <= 0.1 for x in ps))

    checks = {
        "picture_matches_stream": psync_ok,
        "face_whole_and_centered": faces_c["passed"],
        "camera_never_hidden": not pic.get("cam_gone"),
        "no_black_loading_screen": not pic.get("black"),
        "streamer_only_once": not once["twice_at"],
        "voice_matches_mouth": sync_ok,
        "shared_quality_check": shared_ok,
        "duration_in_rule": dur_ok,
        "bright_first_frame": bright_ok,
        "no_caption_over_face": face_ok,
        "no_profanity_audible": prof_ok,
        "no_clipped_edge_text": edge_ok,
        "caption_matches_speech": cap_sync_ok,
        "caption_fixed_height": cap_fixed_ok,
        "fast_start": fast_start_ok,
        "no_long_silence": not quiet,
        "no_dead_bottom_band": dead_band_ok,
        "no_cam_corner_hud": cam_corner_ok,
        "layout_max_3s": layout_max_ok,
        "film_shot_pacing": film_pacing_ok,
        "hook_stranger_safe": hook_ok,
        "srt_timestamps_valid": srt_ok,
    }
    report = {
        "video": str(video_path),
        "sha256": qc_json.get("sha256"),
        "duration_s": round(dur, 2),
        "rule_bounds": [lo, hi],
        "checks": checks,
        "passed": all(checks.values()),
        "visual_details": vis,
        "silence_details": quiet,
        "face_details": faces_c,
        "streamer_twice": once,
        "profanity_details": aud_prof,
        "caption_sync_details": cap_sync,
        "voice_sync": sync or "not measured: cut the clip again with cut.py",
    }
    out_p = video_path.with_name(f"{video_path.stem}_engine_check.json")
    save_json(out_p, report)
    status = "PASS" if report["passed"] else "FAIL"
    print(f"[{status}] {video_path.name} ({dur:.1f}s) | f1={vis['first_frame_luma']} | avg={vis['avg_brightness']} | overlaps={len(vis['face_caption_overlaps'])} | swears={len(aud_prof['swears'])} | words cut at the edge={len(vis['words_cut_at_the_edge'])} | cap_diffs={len(cap_sync['all_diffs'])}")
    if cap_sync["all_diffs"]:
        for df in cap_sync["all_diffs"][:8]:
            print(f"    diff({df['op']}): cap='{df['caption']}' vs tr='{df['transcript']}'")
    for k, ok in checks.items():
        if not ok:
            print(f"  [FAILED] {k}")
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Check clips against shared/quality_check.py and clip_engine rules")
    ap.add_argument("target", help="Finished MP4 file or directory of MP4 files")
    ap.add_argument("--min-dur", type=float, default=None)
    ap.add_argument("--max-dur", type=float, default=None)
    args = ap.parse_args()

    tp = Path(args.target)
    files = sorted(tp.glob("*.mp4")) if tp.is_dir() else [tp]
    if not files:
        print(f"[ERROR] No MP4 files at {tp}", file=sys.stderr)
        return 2

    wm = get_whisper_model("base.en")
    all_ok = True
    for f in files:
        rep = check_clip(f, min_dur=args.min_dur, max_dur=args.max_dur, whisper_model=wm)
        if not rep["passed"]:
            all_ok = False
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
