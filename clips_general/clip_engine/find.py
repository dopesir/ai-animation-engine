"""Step 1 (find): Sound-first moment finder for the clip_engine.

usage:
    python clips_general/clip_engine/find.py <url_or_file> [--top 14] [--work <dir>] [--max-minutes 150]

Pipeline:
1. Read metadata (licence proof, replay heatmap, subtitle availability, live chat replay).
2. Download sound only (never multi-GB full video) and measure per-second loudness excess.
3. Combine loudness excess + YouTube replay heatmap + chat velocity -> 12-15 non-overlapping candidates.
   Places where somebody reacts AND something is decided (shared/stream_look.py) always come along and rank first.
4. Run TWO transcripts on each candidate window:
   - Transcript A: CPU int8 Whisper (word timestamps)
   - Transcript B: YouTube English captions (or Whisper small.en fallback for local files)
   Mark where the two transcripts disagree.
5. Grab ONLY 3 frames per candidate via direct stream seek (no full VOD download) and locate facecam via YuNet.
6. Write ONE HTML page (candidates.html) + candidates.md + candidates.json for human/agent picking.

Signal scoring & chat parser adapted from MIT-licensed gta6-stream-clipper
(see MIT_LICENSE_gta6_stream_clipper.txt).
"""
from __future__ import annotations

import argparse
import collections
import difflib
import html
import json
import math
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import cv2
import numpy as np

ENGINE_DIR = Path(__file__).resolve().parent
if str(ENGINE_DIR.parent) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR.parent))

from clip_engine.common import (
    SCRATCH_ROOT,
    ffprobe_info,
    fmt_ts,
    get_whisper_model,
    indexed_audio,
    is_swear,
    is_url,
    load_json,
    safe_slug,
    save_json,
    download_sound,
    pick_stream,
    ydl_opts_base,
)
from clip_engine import picture

sys.path.append(str(ENGINE_DIR.parent.parent / "shared"))
import stream_look  # noqa: E402
from clip_engine.facecam import locate_facecam_from_frames

AUDIO_FORMAT = "234/233/bestaudio[protocol^=m3u8]/bestaudio[ext=m4a]/bestaudio/worstvideo+bestaudio/best"
STREAM_VIDEO_FORMAT = (
    "312/bestvideo[height<=1080][protocol^=m3u8]/"
    "best[height<=1080][protocol^=m3u8]/"
    "bestvideo[height<=1080][vcodec^=avc1]/bestvideo[height<=1080]/best[height<=1080]"
)
# For finding only: 360p opens in 13 s, 720p and 1080p in 60 s or never (24 Dec). The face box came out the same within 14 px.
FIND_FORMAT = "bestvideo[height<=480][protocol^=m3u8]/bestvideo[height<=480]/" + STREAM_VIDEO_FORMAT
HYPE_WORDS = {
    "kekw": 2.0, "lul": 1.5, "lol": 1.0, "lmao": 2.0, "omegalul": 2.5,
    "pog": 1.5, "poggers": 1.5, "w": 1.0, "wtf": 2.0, "omg": 1.5, "holy": 1.5,
    "clip": 3.0, "no way": 2.0,
}


# ---------- Signal math (adapted from MIT gta6-stream-clipper signals.py) ----------
def _moving_mean(x: np.ndarray, k: int) -> np.ndarray:
    if k <= 1 or len(x) == 0:
        return x.astype(np.float32)
    return np.convolve(x, np.ones(k, dtype=np.float32) / k, mode="same").astype(np.float32)


def _rolling_median(x: np.ndarray, k: int = 300, stride: int = 10) -> np.ndarray:
    n = len(x)
    if n == 0:
        return x
    half = k // 2
    idx = np.arange(0, n, stride)
    med = np.array([np.median(x[max(0, i - half): i + half + 1]) for i in idx], dtype=np.float32)
    return np.interp(np.arange(n), idx, med).astype(np.float32)


def _robust_z(x: np.ndarray) -> np.ndarray:
    if len(x) == 0:
        return x
    med = float(np.median(x))
    mad = float(np.median(np.abs(x - med))) * 1.4826
    if mad < 1e-6:
        mad = float(np.std(x)) or 1.0
    return np.clip((x - med) / mad, -3.0, 15.0).astype(np.float32)


def _replayed_peaks(heat: list, loud: np.ndarray, n: int, top: int = 6) -> list[int]:
    """The seconds viewers replayed most (YouTube's own curve); inside each piece the loudest second. The start is left out: everybody sees it."""
    rows = [h for h in heat or [] if 45 <= h["start_time"] < n - 5]
    if not rows or not len(loud):
        return []
    mid, out = float(np.median([h["value"] for h in rows])) or 0.01, []
    for h in sorted(rows, key=lambda h: -h["value"]):
        a, b = int(h["start_time"]), min(n, max(int(h["end_time"]), int(h["start_time"]) + 1))
        t = a + int(np.argmax(loud[a:b]))
        if h["value"] / mid >= 1.5 and all(abs(t - x) > 30 for x in out):
            out.append(t)
        if len(out) == top:
            break
    return out


def _pick_peaks(score: np.ndarray, n: int, min_gap: int = 75, skip_start: int = 90, skip_end: int = 25) -> list[int]:
    hi = max(skip_start + 1, len(score) - skip_end)
    if len(score) <= skip_start + skip_end + 10:
        skip_start = min(10, len(score) // 6)
        hi = max(skip_start + 1, len(score) - 5)
    picked: list[int] = []
    for i in map(int, np.argsort(-score, kind="stable")):
        if len(picked) >= n:
            break
        if skip_start <= i < hi and all(abs(i - p) >= min_gap for p in picked):
            picked.append(i)
    return sorted(picked)


# ---------- Chat & YouTube VTT helpers ----------
def _parse_chat_jsonl(path: Path) -> list[tuple[float, str]]:
    if not path.is_file():
        return []
    msgs: list[tuple[float, str]] = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.strip().startswith("{"):
            continue
        try:
            obj = json.loads(line)
            act = obj.get("replayChatItemAction") or {}
            t = int(act.get("videoOffsetTimeMsec", obj.get("videoOffsetTimeMsec"))) / 1000.0
            for a in act.get("actions", []):
                r = ((a.get("addChatItemAction") or {}).get("item") or {}).get("liveChatTextMessageRenderer")
                if r:
                    txt = "".join(
                        x.get("text") or ((x.get("emoji") or {}).get("shortcuts") or [""])[0]
                        for x in (r.get("message") or {}).get("runs", [])
                    ).strip()
                    if txt:
                        msgs.append((t, txt))
        except Exception:
            continue
    return sorted(msgs, key=lambda m: m[0])


def _chat_series(msgs: list[tuple[float, str]], n: int, lag: int = 6) -> np.ndarray | None:
    if not msgs:
        return None
    s = np.zeros(n, dtype=np.float32)
    for t, text in msgs:
        idx = int(t)
        if 0 <= idx < n:
            low = text.lower()
            w = 1.0 + min(3.0, sum(val for k, val in HYPE_WORDS.items() if k in low))
            s[idx] += w
    c = _moving_mean(s, 10)
    return np.concatenate([c[lag:], np.zeros(lag, dtype=np.float32)])


def _vtt_ts_to_sec(ts: str) -> float:
    parts = ts.strip().replace(",", ".").split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    return int(parts[0]) * 60 + float(parts[1])


def _parse_vtt(path: Path) -> list[tuple[float, float, str]]:
    """Parse VTT into clean deduplicated [(start_s, end_s, line_text), ...]."""
    if not path.is_file():
        return []
    raw = path.read_text(encoding="utf-8", errors="ignore")
    out: list[tuple[float, float, str]] = []
    blocks = re.split(r"\n\s*\n", raw.replace("\r", ""))
    seen_last = ""
    for b in blocks:
        m = re.search(r"(\d+:\d+[:\d.,]*)\s*-->\s*(\d+:\d+[:\d.,]*)", b)
        if not m:
            continue
        t0, t1 = _vtt_ts_to_sec(m.group(1)), _vtt_ts_to_sec(m.group(2))
        lines = b[m.end():].splitlines()
        cleaned = " ".join(re.sub(r"<[^>]+>", "", ln).strip() for ln in lines if ln.strip()).strip()
        cleaned = re.sub(r"\s+", " ", cleaned)
        if not cleaned or cleaned == seen_last:
            continue
        if out and cleaned.startswith(out[-1][2]) and abs(t0 - out[-1][0]) < 1.5:
            out[-1] = (out[-1][0], max(out[-1][1], t1), cleaned)
        else:
            out.append((t0, t1, cleaned))
        seen_last = cleaned
    return out


# ---------- Audio & frame extraction (zero full-VOD download) ----------
def _loudness_per_second(audio_path: Path, max_sec: int, sr: int = 8000) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-t", str(max_sec), "-i", str(audio_path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    out, buf, step = [], b"", sr * 2
    assert p.stdout is not None
    while chunk := p.stdout.read(step * 120):
        buf += chunk
        n = len(buf) // step
        if n:
            a = np.frombuffer(buf[: n * step], dtype="<i2").astype(np.float32).reshape(n, sr) / 32768.0
            out.append(10.0 * np.log10(np.mean(a * a, axis=1) + 1e-10))
            buf = buf[n * step:]
    p.wait(timeout=180)
    return np.concatenate(out).astype(np.float32) if out else np.zeros(0, np.float32)


def _read_pcm_16k(audio_path: Path, start: float, dur: float) -> np.ndarray:
    res = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", str(audio_path),
         "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True,
        check=True,
        timeout=60,
    )
    return np.frombuffer(res.stdout, dtype=np.float32)


def _diff_transcripts(whisper_text: str, alt_text: str) -> list[dict[str, str]]:
    """Highlight spans where Transcript A (Whisper) and Transcript B (YouTube/second pass) disagree."""
    if not alt_text.strip():
        return []
    a = re.findall(r"[a-z0-9']+", whisper_text.lower())
    b = re.findall(r"[a-z0-9']+", alt_text.lower())
    sm = difflib.SequenceMatcher(None, a, b)
    diffs: list[dict[str, str]] = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("replace", "delete", "insert"):
            wa = " ".join(a[i1:i2])
            wb = " ".join(b[j1:j2])
            if wa != wb and (len(wa) >= 3 or len(wb) >= 3):
                diffs.append({"whisper": wa or "—", "alt": wb or "—"})
    return diffs[:8]


def _resolve_video_stream(src: str, fmt: str = STREAM_VIDEO_FORMAT) -> tuple[str, dict[str, str]]:
    if not is_url(src):
        return src, {}
    return pick_stream(src, fmt)


def _grab_frame(stream_src: str, headers: dict[str, str], t_s: float) -> np.ndarray | None:
    args = []
    if headers:
        args += ["-headers", "".join(f"{k}: {v}\r\n" for k, v in headers.items())]
    args += ["-ss", f"{max(0.0, t_s):.3f}", "-i", stream_src, "-an", "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"]
    try:
        res = subprocess.run(["ffmpeg", "-v", "error", *args], capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
    except subprocess.TimeoutExpired:
        return None
    if res.returncode != 0 or not res.stdout:
        return None
    im = cv2.imdecode(np.frombuffer(res.stdout, np.uint8), cv2.IMREAD_COLOR)
    if im is not None and headers and im.shape[0] < 1080 and im.shape[1] * 9 == im.shape[0] * 16:
        im = cv2.resize(im, (1920, 1080), interpolation=cv2.INTER_CUBIC)  # every box in the engine is in 1920x1080
    return im


# ---------- HTML/Markdown review page builder ----------
def _write_candidates_html(work: Path, state: dict[str, Any], cands: list[dict[str, Any]], facecam: dict[str, Any] | None) -> Path:
    cards_html = []
    for c in cands:
        imgs = []
        for idx, fp in enumerate(c["frames"]):
            rel = Path(fp).relative_to(work).as_posix()
            lbl = "PEAK"
            imgs.append(f'<div class="frame"><img src="{html.escape(rel)}" alt="{lbl}"><span>{lbl}</span></div>')

        diff_badges = "".join(
            f'<span class="diff">[{html.escape(d["whisper"])} vs {html.escape(d["alt"])}]</span> '
            for d in c.get("disagreements", [])
        ) or '<span class="ok">Transcripts agree</span>'

        swears = ", ".join(c.get("swears_found", [])) or "none"
        chat_str = ", ".join(f'"{m}" x{cnt}' for m, cnt in c.get("chat_top", [])) or "no chat"
        sig_str = ", ".join(f"{k}: {v:+.2f}" for k, v in c["signals"].items())

        cards_html.append(f'''
        <section class="card">
          <header>
            <h2>{html.escape(c["id"])} &middot; {fmt_ts(c["start"])}&ndash;{fmt_ts(c["end"])} ({c["start"]}s&ndash;{c["end"]}s, peak {fmt_ts(c["peak"])})</h2>
            <div class="meta">Score: <b>{c["score"]:.2f}</b> ({html.escape(sig_str)}) &middot; Swears flagged: <b>{html.escape(swears)}</b> &middot; Chat: {html.escape(chat_str)}</div>
          </header>
          <div class="frames">{''.join(imgs)}</div>
          <img style="width:100%" src="strips/{Path(c["strip"]).name}" alt="what happens on screen">
          <div class="tx">
            <div><b>Transcript A (Whisper):</b> {html.escape(c["transcript_whisper"])}</div>
            <div><b>Transcript B (YouTube / 2nd pass):</b> {html.escape(c["transcript_alt"] or "(unavailable)")}</div>
            <div class="diffs"><b>Disagreements:</b> {diff_badges}</div>
          </div>
        </section>''')

    cam_txt = json.dumps(facecam) if facecam else "None detected"
    doc = f'''<!doctype html>
<html><head><meta charset="utf-8"><title>Candidates: {html.escape(state.get("title", ""))}</title>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 24px; background: #141418; color: #f2f2f4; max-width: 1200px; }}
  .hdr {{ background: #1e1f26; padding: 16px; border-radius: 10px; margin-bottom: 20px; border: 1px solid #30323d; }}
  .card {{ background: #1c1d24; border: 1px solid #2f313c; border-radius: 10px; padding: 14px; margin-bottom: 18px; }}
  .frames {{ display: grid; grid-template-columns: 1fr 2fr; gap: 10px; margin: 10px 0; }}
  .frame {{ position: relative; }}
  .frame img {{ width: 100%; border-radius: 6px; display: block; }}
  .frame span {{ position: absolute; top: 6px; left: 6px; background: rgba(0,0,0,.78); color: #ffd43b; padding: 2px 7px; font-size: 12px; border-radius: 4px; font-weight: 700; }}
  .tx {{ font-size: 14px; line-height: 1.45; display: grid; gap: 6px; }}
  .diff {{ display: inline-block; background: #4a3700; color: #ffe066; padding: 1px 6px; border-radius: 4px; font-size: 12px; margin-right: 4px; }}
  .ok {{ color: #69db7c; font-size: 13px; }}
  .meta {{ font-size: 13px; color: #b5b8c5; margin-top: 4px; }}
</style></head>
<body>
  <div class="hdr">
    <h1>{html.escape(state.get("title", ""))}</h1>
    <div><b>Uploader:</b> {html.escape(state.get("uploader", ""))} &middot; <b>Licence:</b> {html.escape(state.get("license") or "unknown")} &middot; <b>Duration:</b> {fmt_ts(state.get("duration", 0))}</div>
    <div><b>Source:</b> {html.escape(state.get("url") or state.get("path", ""))}</div>
    <div><b>Detected Facecam (YuNet):</b> <code>{html.escape(cam_txt)}</code></div>
  </div>
  {''.join(cards_html)}
</body></html>'''
    out = work / "candidates.html"
    out.write_text(doc, encoding="utf-8")
    return out


def find_moments(
    source: str,
    top_n: int = 14,
    work_dir: Path | None = None,
    max_minutes: int = 150,
    pre_s: int = 28,
    post_s: int = 14,
    min_gap_s: int = 75,
    chosen: list[int] | None = None,
) -> Path:
    import yt_dlp

    info: dict[str, Any] = {}
    if is_url(source):
        with yt_dlp.YoutubeDL(ydl_opts_base()) as ydl:
            info = ydl.extract_info(source, download=False)
        vid = safe_slug(str(info.get("id") or "vod"))
        work = Path(work_dir) if work_dir else (SCRATCH_ROOT / vid)
        work.mkdir(parents=True, exist_ok=True)
        audio_m4a = next(iter(sorted(p for p in work.glob("audio.*") if p.suffix not in (".part", ".ytdl"))), None)
        if not audio_m4a:
            print(f"[find] Downloading sound only for {vid} ...", flush=True)
            download_sound(source, AUDIO_FORMAT, str(work / "audio.%(ext)s"))
            audio_m4a = next(p for p in work.glob("audio.*") if p.suffix not in (".part", ".ytdl"))
        audio_m4a = indexed_audio(audio_m4a)

        # Pull live chat & English captions (sound/text only)
        has_chat = "live_chat" in (info.get("subtitles") or {})
        has_en_sub = ("en" in (info.get("subtitles") or {})) or ("en" in (info.get("automatic_captions") or {}))
        if has_chat and not list(work.glob("chat*.live_chat.json")):
            print("[find] Downloading live chat replay...", flush=True)
            try:
                with yt_dlp.YoutubeDL({**ydl_opts_base(), "skip_download": True, "writesubtitles": True, "subtitleslangs": ["live_chat"], "outtmpl": str(work / "chat")}) as ydl:
                    ydl.download([source])
            except Exception as err:
                print(f"[find] Live chat download skipped ({err})", flush=True)
        if has_en_sub and not list(work.glob("yt_caps*.vtt")):
            print("[find] Downloading YouTube English captions...", flush=True)
            try:
                with yt_dlp.YoutubeDL({**ydl_opts_base(), "skip_download": True, "writesubtitles": True, "writeautomaticsub": True, "subtitleslangs": ["en"], "subtitlesformat": "vtt", "outtmpl": str(work / "yt_caps")}) as ydl:
                    ydl.download([source])
            except Exception as err:
                print(f"[find] YouTube captions download skipped ({err}); using 2nd-pass Whisper", flush=True)

        state = {
            "url": info.get("webpage_url") or source,
            "id": vid,
            "title": info.get("title") or vid,
            "uploader": info.get("uploader") or info.get("channel") or "",
            "license": info.get("license") or "unknown",
            "duration": float(info.get("duration") or 0),
            "heatmap": info.get("heatmap") or [],
            "audio": str(audio_m4a),
        }
    else:
        src_p = Path(source).resolve()
        if not src_p.is_file():
            raise FileNotFoundError(f"Source not found: {src_p}")
        probe = ffprobe_info(src_p)
        vid = safe_slug(src_p.stem)
        work = Path(work_dir) if work_dir else (SCRATCH_ROOT / vid)
        work.mkdir(parents=True, exist_ok=True)
        state = {
            "path": str(src_p),
            "id": vid,
            "title": src_p.stem,
            "uploader": "local",
            "license": "local",
            "duration": float(probe.get("format", {}).get("duration") or 0),
            "heatmap": [],
            "audio": str(src_p),
        }

    audio_p = Path(state["audio"])
    max_sec = int(min(max_minutes * 60, max(60, state["duration"] or max_minutes * 60)))
    print(f"[find] Measuring per-second loudness across {max_sec}s...", flush=True)
    loud_np = _loudness_per_second(audio_p, max_sec)
    n = len(loud_np)
    state["duration"] = state["duration"] or float(n)

    # Combine available signals
    fill = float(np.median(loud_np)) if n else -60.0
    smooth_loud = _moving_mean(loud_np, 3)
    sig_loud = smooth_loud - _rolling_median(smooth_loud, 300)

    chat_file = next(iter(sorted(work.glob("chat*.live_chat.json"))), None)
    msgs = _parse_chat_jsonl(chat_file) if chat_file else []
    sig_chat = _chat_series(msgs, n)

    sig_heat = None
    if state.get("heatmap"):
        xs = [(h["start_time"] + h["end_time"]) / 2.0 for h in state["heatmap"]]
        sig_heat = np.interp(np.arange(n), xs, [h["value"] for h in state["heatmap"]]).astype(np.float32)

    parts: dict[str, tuple[np.ndarray, float]] = {"loud": (sig_loud, 0.45)}
    if sig_chat is not None and np.ptp(sig_chat) > 0:
        parts["chat"] = (sig_chat, 0.35)
    if sig_heat is not None and np.ptp(sig_heat) > 0:
        parts["heat"] = (sig_heat, 0.30)
    w_tot = sum(w for _, w in parts.values())
    score = sum(_robust_z(arr[:n]) * (w / w_tot) for arr, w in parts.values())
    z_map = {k: _robust_z(arr[:n]) for k, (arr, _) in parts.items()}

    # Sound proposes three times as many moments as needed, the picture decides which ones stay (picture.py)
    loud_peaks = _pick_peaks(score, n=top_n * 3, min_gap=min_gap_s)
    # What viewers replayed most is always looked at, loud or not (25 Dec: 67 moments chosen by sound alone gave 2 good ones)
    replayed = _replayed_peaks(state.get("heatmap"), sig_loud, n)
    # Where somebody reacts and something is decided (27 Dec: every YES we could compare was in the top 5 percent of its stream there, by sound they were in the middle)
    told: dict[int, float] = {}
    if is_url(source):
        try:
            for m in ((stream_look.judge(str(info.get("id"))) or {}).get("moments") or []):
                if m["at"] < n - 5:
                    told[int(m["at"])] = float(m["value"])
        except Exception as err:
            print(f"[find] stream_look skipped ({err})", flush=True)
    replayed = [p for p in replayed if all(abs(p - q) > 40 for q in told)]
    loud_peaks = sorted(list(told) + replayed + [p for p in loud_peaks if all(abs(p - q) > min_gap_s for q in [*told, *replayed])])
    chosen = sorted({min(max(0, n - 2), max(0, int(t))) for t in chosen or []})
    if chosen:      # moments the editor saw himself on the pages of overview.py: quiet ones count too, sound has no say
        loud_peaks = chosen
        print(f"[find] Only the moments you chose yourself: {', '.join(fmt_ts(p) for p in chosen)}", flush=True)
    print(f"[find] Somebody reacts and something is decided: {', '.join(fmt_ts(p) for p in sorted(told)) or 'nowhere, or no words to read'}", flush=True)
    print(f"[find] Viewers replayed most: {', '.join(fmt_ts(p) for p in replayed) or 'no curve for this video'}", flush=True)
    small, small_h = picture.small_stream(state.get("url") or state.get("path"))
    stream_src, headers = _resolve_video_stream(state.get("url") or state.get("path"), FIND_FORMAT)
    with ThreadPoolExecutor(5) as pool:
        probe = [f for f in pool.map(lambda t: _grab_frame(stream_src, headers, float(t)), loud_peaks[:: max(1, len(loud_peaks) // 6)][:7]) if f is not None]
    early_cam = locate_facecam_from_frames(probe) if probe else None
    strips = work / "strips"
    strips.mkdir(parents=True, exist_ok=True)
    print(f"[find] Looking at the game picture of {len(loud_peaks)} loud moments...", flush=True)
    seen: dict[int, dict[str, Any]] = {}
    with ThreadPoolExecutor(6) as pool:
        def _look(p: int) -> None:
            s = max(0, p - pre_s)
            try:
                seen[p] = picture.look(small, small_h, s, min(n, p + post_s) - s, early_cam, strips / f"p{p}.jpg")
            except subprocess.TimeoutExpired:
                pass
        list(pool.map(_look, loud_peaks))
    for _ in range(2):  # a slow line is not a dull video: ask again, two at a time
        missing = [p for p in loud_peaks if p not in seen]
        if not missing:
            break
        print(f"[net] {len(missing)} pictures did not arrive, asking again...", flush=True)
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(_look, missing))
    missing = [p for p in loud_peaks if p not in seen]
    if len(missing) * 3 > len(loud_peaks):
        raise RuntimeError(f"INTERNET TOO SLOW: {len(missing)} of {len(loud_peaks)} moments could not be looked at. That says nothing about the video. "
                           "Keep it on the list, do something that needs no internet, and try it again later.")
    alive = [p for p in loud_peaks if seen.get(p, {}).get("passed") or (p in chosen and p in seen)]
    if loud_peaks and not seen:
        raise RuntimeError("The picture of this stream could not be read, so nothing can be judged. Try again or take another stream.")
    # The first four clips of 24 Dec were loud and dull, so what can be seen counts more than how loud it is
    rank = {p: 0.35 * min(4.0, float(score[p])) + min(1.5, seen[p]["middle"] / 35.0) + 1.3 * seen[p]["spectacle"] + (0.5 if p in replayed else 0.0) + min(2.5, 0.25 * told.get(p, 0.0)) for p in alive}
    peaks = sorted(sorted(alive, key=lambda p: -rank[p])[:top_n])
    for p in loud_peaks:
        print(f"   {fmt_ts(p)} sound {float(score[p]):.1f} movement {seen.get(p, {}).get('middle')} spectacle {seen.get(p, {}).get('spectacle')} {'KEPT' if p in peaks else '-'}", flush=True)
    print(f"[find] {len(alive)} of {len(loud_peaks)} loud moments also have something happening on screen", flush=True)
    if len(alive) < 3 and not chosen:
        print("[find] WEAK STREAM: fewer than 3 usable moments. Take another stream instead of forcing clips out of this one.", flush=True)
    print(f"[find] Running Whisper CPU int8 on {len(peaks)} candidate windows...", flush=True)
    whisper_model = get_whisper_model("base.en")

    vtt_file = next(iter(sorted(work.glob("yt_caps*.vtt"))), None)
    vtt_cues = _parse_vtt(vtt_file) if vtt_file else []
    alt_whisper = None if vtt_cues else get_whisper_model("small.en")

    frames_dir = work / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    with ThreadPoolExecutor(5) as pool:                      # one full-size picture per moment; the strip shows the rest (33 of them cost 5 minutes on 24 Dec)
        want = [(p, fi, min(float(min(n, p + post_s)) - 0.5, max(float(max(0, p - pre_s)), p + off))) for p in peaks for fi, off in enumerate((0.0,))]
        grabbed = dict(zip([(p, fi) for p, fi, _ in want], pool.map(lambda w: _grab_frame(stream_src, headers, w[2]), want)))

    cands: list[dict[str, Any]] = []
    all_frames_bgr: list[np.ndarray] = list(probe)
    for idx, p_sec in enumerate(peaks, 1):
        cid = f"c{idx:02d}"
        a_s = max(0, p_sec - pre_s)
        b_s = min(n, p_sec + post_s)
        pcm = _read_pcm_16k(audio_p, a_s, b_s - a_s)
        words = []
        txt_parts = []
        for use_vad in (True, False):
            try:
                segs, _ = whisper_model.transcribe(pcm, word_timestamps=True, vad_filter=use_vad)
                words, txt_parts = [], []
                for s in segs:
                    txt_parts.append(s.text.strip())
                    for w in s.words or []:
                        tok = (w.word or "").strip()
                        if tok:
                            words.append({"s": round(a_s + w.start, 2), "e": round(a_s + w.end, 2), "w": tok})
                break
            except IndexError:
                words, txt_parts = [], []
        w_text = " ".join(txt_parts).strip()

        if vtt_cues:
            alt_text = " ".join(c[2] for c in vtt_cues if c[1] >= a_s and c[0] <= b_s).strip()
        else:
            segs_alt, _ = alt_whisper.transcribe(pcm, word_timestamps=False, vad_filter=True)
            alt_text = " ".join(s.text.strip() for s in segs_alt).strip()

        diffs = _diff_transcripts(w_text, alt_text)
        swears = sorted({w["w"] for w in words if is_swear(w["w"])})

        c_frames = []
        for fi in range(1):
            img = grabbed[(p_sec, fi)]
            fp = frames_dir / f"{cid}_{fi}.jpg"
            if img is not None:
                cv2.imwrite(str(fp), img, [cv2.IMWRITE_JPEG_QUALITY, 88])
                c_frames.append(str(fp))
                all_frames_bgr.append(img)

        top_chat = []
        if msgs:
            cnt = collections.Counter(
                m[:36].lower() for t, m in msgs if p_sec - 4 <= t <= p_sec + 18 and m.strip()
            )
            top_chat = cnt.most_common(4)

        cands.append({
            "id": cid,
            "peak": p_sec,
            "start": a_s,
            "end": b_s,
            "score": round(rank[p_sec], 2),
            "signals": {k: round(float(z_map[k][p_sec]), 2) for k in z_map},
            "transcript_whisper": w_text,
            "transcript_alt": alt_text,
            "disagreements": diffs,
            "swears_found": swears,
            "chat_top": top_chat,
            "words": words,
            "frames": c_frames,
            "picture": seen[p_sec],
            "strip": str(strips / f"p{p_sec}.jpg"),
        })
        print(f"  [{cid}] {fmt_ts(a_s)}-{fmt_ts(b_s)} score={cands[-1]['score']} diffs={len(diffs)} frames={len(c_frames)}", flush=True)

    print("[find] Running YuNet facecam locator across extracted candidate frames...", flush=True)
    facecam = locate_facecam_from_frames(all_frames_bgr)

    save_json(work / "state.json", state)
    save_json(work / "facecam.json", facecam or {})
    save_json(work / "candidates.json", cands)

    md_lines = [
        f"# Candidates: {state['title']}",
        f"- **Source:** {state.get('url') or state.get('path')}",
        f"- **Uploader:** {state.get('uploader')} | **Licence:** {state.get('license')} | **Duration:** {fmt_ts(state['duration'])}",
        f"- **Facecam (YuNet):** `{json.dumps(facecam)}`",
        "",
    ]
    for c in cands:
        md_lines += [
            f"## {c['id']} ({c['start']}s-{c['end']}s, peak {fmt_ts(c['peak'])}) score={c['score']}",
            f"- **Whisper:** {c['transcript_whisper']}",
            f"- **Alt (YT/2nd):** {c['transcript_alt']}",
            f"- **Disagree:** {c['disagreements']}",
            f"- **Swears:** {c['swears_found']} | **Frames:** {c['frames']}",
            f"- **On screen:** movement {c['picture']['middle']}, spectacle {c['picture']['spectacle']} of 3, liveliest from {c['picture']['best_from']}s | **LOOK AT:** {c['strip']}",
            f"- **Camera hidden (cut these seconds out):** {c['picture'].get('cam_gone') or 'never'}",
            f"- **Black loading screen (cut these seconds out):** {c['picture'].get('black') or 'never'}",
            "",
        ]
    (work / "candidates.md").write_text("\n".join(md_lines), encoding="utf-8")
    html_path = _write_candidates_html(work, state, cands, facecam)
    print(f"[OK] Wrote {html_path} ({len(cands)} candidates)")
    return html_path


def main() -> int:
    ap = argparse.ArgumentParser(description="Find 12-15 clip candidates (sound first, dual transcripts, 3 frames each)")
    ap.add_argument("source", help="YouTube URL or local MP4 path")
    ap.add_argument("--top", type=int, default=14, help="Number of candidates (12-15 recommended)")
    ap.add_argument("--work", default=None, help="Scratch work directory")
    ap.add_argument("--max-minutes", type=int, default=150)
    ap.add_argument("--at", default="", help="your own moments from overview.py, for example 12:34,1:02:10 (then only these are prepared)")
    args = ap.parse_args()
    chosen = [sum(float(x) * 60 ** i for i, x in enumerate(reversed(t.strip().split(":")))) for t in args.at.split(",") if t.strip()]
    find_moments(args.source, top_n=args.top, work_dir=Path(args.work) if args.work else None, max_minutes=args.max_minutes, chosen=[int(c) for c in chosen])
    return 0


if __name__ == "__main__":
    sys.exit(main())
