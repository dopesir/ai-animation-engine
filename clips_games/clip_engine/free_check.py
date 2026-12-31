"""The check for clips made with free_edit.py. check.py calls it by itself when the clip was made that way.
It asks only what fits the clip: a face and a voice are checked when there are some, never demanded."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

import numpy as np

QUIET_DB, QUIET_S, SPOKEN = -45.0, 1.2, 8


def sound(video: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, stdin=subprocess.DEVNULL, timeout=60).stdout
    return np.frombuffer(raw, np.float32)


def quiet_places(arr: np.ndarray, sr: int = 16000) -> list[list[float]]:
    """Where the sound is gone for longer than QUIET_S. Shorter silence is a tool of the editor."""
    n = sr // 10
    if len(arr) < n:
        return [[0.0, 0.0]]
    db = 20 * np.log10(np.sqrt((arr[:len(arr) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-9)
    out, a = [], None
    for i, q in enumerate([*(db < QUIET_DB), False]):
        if q and a is None:
            a = i
        elif not q and a is not None:
            if (i - a) / 10 > QUIET_S:
                out.append([a / 10, i / 10])
            a = None
    return out


def text_on_a_face(video: Path, texts: list[dict]) -> list[dict]:
    """Written lines that stand on a face for most of their time. The dark outline of a letter is no fault, a covered face is."""
    import cv2
    from clip_engine.facecam import detect_faces_in_frame
    cap, bad = cv2.VideoCapture(str(video)), []
    for x in texts:
        hits = 0
        for q in (.25, .5, .75):
            cap.set(cv2.CAP_PROP_POS_MSEC, 1000 * (x["a"] + (x["b"] - x["a"]) * q))
            ok, im = cap.read()
            l, t, r, b = x["box"]
            hits += ok and any(fw > 110 and min(r, fx + fw) - max(l, fx) > .2 * fw and min(b, fy + fh) - max(t, fy) > .12 * fh for fx, fy, fw, fh, _ in detect_faces_in_frame(im))
        if hits >= 2:
            bad.append(x)
    cap.release()
    return bad


def check(video: Path, meta: dict[str, Any], shared: tuple[bool, dict], whisper_model: Any = None) -> tuple[dict[str, bool], dict[str, Any]]:
    from clip_engine import check as c
    from clip_engine import free_edit
    from clip_engine.common import ffprobe_info
    from clip_engine.common import get_whisper_model
    dur = float(ffprobe_info(video).get("format", {}).get("duration") or 0)
    lo, hi = float(meta.get("min_dur") or 8), float(meta.get("max_dur") or 60)
    vis = c._check_brightness_and_edges_and_faces(video, {**meta, "shots_out": []})
    cut_words, could_read = c._words_at_the_edge(video, meta)
    # a 'close' picture is meant to cut: only words in the other shots count
    so = meta.get("shots_out") or []
    close = [(s["t"], so[i + 1]["t"] if i + 1 < len(so) else dur) for i, s in enumerate(so) if "close" in s.get("shot", "")]
    cut_words = [w for w in cut_words if not any(a - .05 <= w["t"] < b for a, b in close)]
    heard = c._check_audio_profanity(video, whisper_model or get_whisper_model("base.en"))
    voice = meta.get("voice") == "player"
    plan = meta.get("plan") or {}
    faults = free_edit.faults(plan)
    quiet = quiet_places(sound(video))
    n_words = len(re.findall(r"[a-z']{2,}", str(heard.get("transcript") or "").lower()))
    web = str(meta.get("source_url") or "").startswith("http")
    ps, sy = meta.get("picture_sync") or [], meta.get("sync") or []
    srt = c._check_srt_timestamps(video, dur)
    covered = text_on_a_face(video, meta.get("text_boxes") or [])
    checks = {
        "shared_quality_check": shared[0],
        "duration_in_rule": lo <= dur <= hi,
        "bright_first_frame": vis["first_frame_luma"] >= 45 and vis["avg_brightness"] >= 48,
        "tells_a_story": not faults,                     # want, obstacle, turn, feeling, promise; a reason per shot; the turn is shown; something new all the time
        "sound_matches_picture": bool(sy) and all(x.get("off_s") is not None and abs(x["off_s"]) <= .08 for x in sy),
        "picture_matches_stream": not web or (bool(ps) and all(x.get("off_s") is not None and abs(x["off_s"]) <= .1 for x in ps)),
        "sound_never_gone": not quiet,
        "no_clipped_edge_text": not cut_words if could_read else vis["edge_clip_frames"] <= 1,
        "no_caption_over_face": not vis["face_caption_overlaps"] and not covered,
        "no_profanity_audible": bool(heard["passed"]),
        "srt_timestamps_valid": srt["passed"] and (video.with_suffix(".srt").is_file()),
        # Somebody talks and the plan says nobody does: then his words are missing on the picture
        "voice_is_written_down": voice or meta.get("voice") == "game" or n_words < SPOKEN,
    }
    details: dict[str, Any] = {"voice_sync": sy, "plan_faults": faults, "quiet": quiet, "text_on_face": covered, "words_heard": n_words, "visual_details": {**vis, "words_cut_at_the_edge": cut_words}, "profanity_details": heard, "srt": srt}
    if voice:
        cap = c._check_caption_transcript_sync(video, heard["transcript"], meta, whisper_model)
        checks["caption_matches_speech"] = bool(cap["passed"])
        details["caption_sync_details"] = cap
    return checks, details
