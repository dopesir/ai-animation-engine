"""Shared helpers, paths, profanity detection, and CPU Whisper wrapper for the clip_engine.

Includes subprocess/formatting helpers adapted from MIT-licensed gta6-stream-clipper & cliprig
(see MIT_LICENSE_gta6_stream_clipper.txt and MIT_LICENSE_cliprig.txt).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any

# Force CPU for faster-whisper on this laptop (missing CUDA shared lib causes float16 hangs/errors)
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "-1")

ENGINE_DIR = Path(__file__).resolve().parent
PROJ = ENGINE_DIR.parent
REPO_ROOT = PROJ.parent
MODELS_DIR = PROJ / "models"
SCRATCH_ROOT = Path((__import__("os").environ.get("ENGINE_WORK", "C:/engine_work") + "/clips_general/clip_engine"))
TESTS_OUT_DIR = PROJ / "clip_engine_tests"
FONT_ANTON = ENGINE_DIR / "assets" / "Anton-Regular.ttf"
SHARED_QUALITY_CHECK = REPO_ROOT / "shared" / "quality_check.py"

SWEAR_ROOTS = (
    "fuck", "fucking", "fucker", "fucked", "motherfucker",
    "shit", "shitty", "bullshit",
    "bitch", "bitches", "bitching",
    "asshole", "dumbass", "jackass",
    "dick", "cock", "pussy", "cunt", "whore", "slut", "bastard", "retard", "retarded",
)
SWEAR_RE = re.compile(r"\b(" + "|".join(re.escape(w) for w in SWEAR_ROOTS) + r")\b", re.I)


def is_swear(word: str) -> bool:
    # Treat model-masked profanity (e.g. "f***ing", "f***", "s***") as swears too
    if re.search(r"[A-Za-z]\*{2,}", word or ""):
        return True
    clean = re.sub(r"[^A-Za-z']", "", word or "").lower()
    if clean in SWEAR_ROOTS:
        return True
    # "fuckin'", "motherfucking", "shits", "assholes": the same word with another ending
    return bool(SWEAR_RE.search(clean) or re.search(r"fuck|shit|bitch|asshole|cunt", clean))


def censor_word(word: str) -> str:
    if not is_swear(word):
        return word
    if re.search(r"[A-Za-z]\*{2,}", word or ""):
        return word
    m = re.match(r"^([^A-Za-z']*)([A-Za-z']+)([^A-Za-z']*)$", word)
    if not m:
        return "***"
    pre, core, post = m.groups()
    if len(core) <= 2:
        return f"{pre}**{post}"
    return f"{pre}{core[0]}{'*' * (len(core) - 1)}{post}"


def find_font(preferred: str | Path | None = None) -> Path:
    cands = [
        Path(preferred) if preferred else FONT_ANTON,
        FONT_ANTON,
        Path((__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/impact.ttf")),
        Path((__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/arialbd.ttf")),
    ]
    for p in cands:
        if p and p.is_file():
            return p
    raise FileNotFoundError("No valid bold font found for clip_engine")


def fmt_ts(sec: float) -> str:
    s = max(0, int(round(sec)))
    h, m = divmod(s, 3600)
    m, s = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def safe_slug(text: str) -> str:
    s = re.sub(r"[^\w-]+", "_", (text or "job").strip()).strip("_")
    return s[:48] or "job"


def is_url(src: str) -> bool:
    return bool(re.match(r"^https?://", src or "", re.I))


def load_json(path: Path, default: Any = None) -> Any:
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def run_cmd(cmd: list[str], timeout: int = 120, check: bool = True) -> subprocess.CompletedProcess:
    res = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if check and res.returncode != 0:
        tail = (res.stderr or res.stdout or "")[-1200:]
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd[:6])}...\n{tail}")
    return res


def ffprobe_info(path: str | Path) -> dict[str, Any]:
    res = run_cmd(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
        timeout=30,
    )
    return json.loads(res.stdout or "{}")


def indexed_audio(path: Path) -> Path:
    """Sound file in which jumping to a time is exact.

    YouTube sometimes gives raw AAC without a time index (named .mp4 all the same). Jumping in it is a guess: 3 s wrong
    after one hour, 12 s after four, so voice and mouth did not match. Times found in such a file are
    wrong too, so an old candidates.json next to it is put aside.
    """
    path = Path(path)
    if str(ffprobe_info(path).get("format", {}).get("format_name")) not in ("aac", "adts", "mp3", "mpegts"):
        return path
    good = path.with_name(path.stem + "_indexed.m4a")
    if not good.is_file():
        tmp = good.with_suffix(".tmp.m4a")
        run_cmd(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-vn", "-c:a", "copy", str(tmp)], timeout=180)
        tmp.replace(good)
        for name in ("candidates.json", "candidates.md", "candidates.html"):
            old = path.with_name(name)
            if old.is_file():
                old.replace(old.with_name("wrong_times_" + name))
    return good


def sync_error(used: "np.ndarray", ref: "np.ndarray", sr: int, pad_s: float) -> tuple[float, float]:
    """(seconds the used sound is off, match 0-1). ref is the picture's own sound and starts pad_s before used."""
    import numpy as np
    n = min(len(used), len(ref) - int(2 * pad_s * sr) + int(0.2 * sr))
    if n < sr:
        return 99.0, 0.0
    a = used[:n] - used[:n].mean()
    size = 1 << int(np.ceil(np.log2(len(ref) + n)))
    c = np.fft.irfft(np.fft.rfft(ref, size) * np.conj(np.fft.rfft(a, size)), size)[: len(ref) - n + 1]
    run = np.concatenate([[0.0], np.cumsum(ref.astype(np.float64) ** 2)])
    e = np.sqrt(np.clip(run[n:] - run[:-n], 1e-9, None))
    s = c / (e * (np.linalg.norm(a) + 1e-9))
    i = int(s.argmax())
    return round(i / sr - pad_s, 3), round(float(s[i]), 3)


def ydl_opts_base() -> dict[str, Any]:
    return {"quiet": True, "no_warnings": True, "noprogress": True}


def _host_answers(url: str, headers: dict[str, str]) -> bool:
    """Does the server that holds the picture itself answer? For a streamed list that is the server of its first piece."""
    import socket
    import urllib.request
    from urllib.parse import urljoin, urlsplit
    try:
        if ".m3u8" in url or "/hls_playlist/" in url:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:
                text = r.read().decode("utf-8", "replace")
            url = urljoin(url, next(ln.strip() for ln in text.splitlines() if ln.strip() and not ln.startswith("#")))
        socket.create_connection((urlsplit(url).hostname or "", 443), timeout=8).close()
        return True
    except (OSError, StopIteration):
        return False


def pick_stream(src: str, fmt: str, tries: int = 6) -> tuple[str, dict[str, str]]:
    """Address and headers of the picture (or sound) of a web video, from a server that answers.
    YouTube hands out a server with every question. On 25 Dec one of them was dead and the engine knocked on it for 25 minutes:
    ask again instead, the next answer is usually another server."""
    import yt_dlp
    why = ""
    for n in range(tries):
        if n:
            time.sleep(min(30, 4 * n))
        try:
            with yt_dlp.YoutubeDL({**ydl_opts_base(), "format": fmt, "socket_timeout": 15, "retries": 2}) as ydl:
                info = ydl.extract_info(src, download=False)
        except yt_dlp.utils.DownloadError as err:
            why = str(err)[:200]
            continue
        fmts = info.get("requested_formats") or [info]
        f = next((x for x in fmts if x.get("vcodec") not in (None, "none")), fmts[0])
        headers = f.get("http_headers") or {}
        if _host_answers(f["url"], headers):
            return f["url"], headers
        why = "the video server does not answer"
        print(f"[net] {why}, asking YouTube for another one ({n + 1}/{tries})", flush=True)
    raise RuntimeError(f"no stream after {tries} tries: {why}")


def download_sound(src: str, fmt: str, outtmpl: str, tries: int = 6) -> None:
    """The whole sound, or an error. Never a file with holes: yt-dlp leaves out missing pieces by default, and then every time
    in the clip list is wrong. Each try asks for a new server and goes on where the last one stopped."""
    import yt_dlp
    for n in range(tries):
        try:
            with yt_dlp.YoutubeDL({**ydl_opts_base(), "format": fmt, "outtmpl": outtmpl, "socket_timeout": 12, "retries": 2,
                                   "fragment_retries": 2, "skip_unavailable_fragments": False, "concurrent_fragment_downloads": 6}) as ydl:
                ydl.download([src])
            return
        except yt_dlp.utils.DownloadError as err:
            print(f"[net] sound broke off, asking YouTube for another server ({n + 1}/{tries}): {str(err)[:120]}", flush=True)
            if n == tries - 1:
                raise
            time.sleep(min(30, 4 * (n + 1)))


def get_whisper_model(model_size: str = "base.en"):
    from faster_whisper import WhisperModel
    local_dir = MODELS_DIR / f"faster-whisper-{model_size}"
    ref = str(local_dir) if (local_dir / "model.bin").is_file() else model_size
    return WhisperModel(ref, device="cpu", compute_type="int8", cpu_threads=1)


def hls_slice(url: str, headers: dict[str, str], start_s: float, dur_s: float, dst: Path, workers: int = 4) -> float:
    """Download only the pieces of a YouTube HLS stream that cover start..start+dur, side by side, into dst.
    Returns how far start_s lies inside dst. YouTube slows every single connection: one after another, 36 s of 1080p did not
    arrive in 2 minutes (24 Dec). Pieces that arrived are kept beside dst, so a weak Wi-Fi never starts from zero again.
    Raises when something is missing; never leaves half a file behind."""
    import urllib.request
    from concurrent.futures import ThreadPoolExecutor
    from urllib.parse import urljoin

    keep = SCRATCH_ROOT / "hls_pieces"  # outside the work folder: that one is emptied at every new try
    keep.mkdir(parents=True, exist_ok=True)
    for old in keep.iterdir():
        if time.time() - old.stat().st_mtime > 2 * 86400:
            old.unlink(missing_ok=True)
    who = "_".join(re.findall(r"/(?:id|itag)/([^/]+)", url)) or hashlib.md5(url.encode()).hexdigest()
    who = re.sub(r"[^A-Za-z0-9_-]", "", who)[:60]

    def get(u: str, name: str = "", ttl: float = 0.0) -> bytes:
        if name and (keep / name).is_file() and (not ttl or time.time() - (keep / name).stat().st_mtime < ttl):
            return (keep / name).read_bytes()
        for attempt in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers=headers), timeout=35) as r:
                    data = r.read()
                    want = r.headers.get("Content-Length")
                    if data and (not want or int(want) == len(data)):
                        if name:
                            (keep / (name + ".part")).write_bytes(data)
                            (keep / (name + ".part")).replace(keep / name)
                        return data
            except OSError:
                pass
            time.sleep(2 + attempt)
        raise RuntimeError("a piece of the stream could not be downloaded")

    pl_name = f"{who}_{hashlib.md5(url.encode()).hexdigest()[:8]}.m3u8"
    text = get(url, pl_name, ttl=1800.0).decode("utf-8", "replace")
    if "#EXTINF" not in text or "#EXT-X-BYTERANGE" in text:
        raise ValueError("not a plain HLS list")
    t, segs, length, init = 0.0, [], 0.0, None
    for ln in text.splitlines():
        ln = ln.strip()
        if ln.startswith("#EXT-X-MAP"):
            init = urljoin(url, ln.split('URI="', 1)[1].split('"', 1)[0])
        elif ln.startswith("#EXTINF:"):
            length = float(ln[8:].split(",")[0])
        elif ln and not ln.startswith("#"):
            segs.append((t, t + length, urljoin(url, ln)))
            t += length
    need = [s for s in segs if s[1] > start_s and s[0] < start_s + dur_s]
    if not need:
        raise ValueError("that time is not in the stream")
    with ThreadPoolExecutor(workers) as pool:
        parts = ([get(init)] if init else []) + list(pool.map(lambda s: get(s[2], f"{who}_{s[0]:.2f}.ts"), need))
    part = dst.with_name(dst.name + ".part")
    part.write_bytes(b"".join(parts))
    part.replace(dst)
    return max(0.0, start_s - need[0][0])
