"""Last beep pass.

The beeps in picks.json come from the first transcript of the stream. It misses words that are shouted over game noise,
and its times are a little off. So the cutter listens to its own finished sound, with two different listeners, beeps every
swear word that can still be heard, and listens again until none is left. check.py still decides at the end.
"""
from __future__ import annotations

import subprocess
from typing import Any

import numpy as np

from clip_engine.check import _is_beeped, _is_loop, _listen, _quiet_pieces
from clip_engine.common import get_whisper_model, is_swear

HZ = 850.0


def put_beep(mix: np.ndarray, start: float, end: float, sr: int) -> None:
    """Replaces the sound from start to end (seconds) by the beep, with 4 ms soft edges."""
    i0, i1 = max(0, int(start * sr)), min(len(mix), int(end * sr))
    n = i1 - i0
    if n <= 16:
        return
    env = np.minimum(1.0, np.minimum(np.arange(n), np.arange(n)[::-1]) / float(min(int(0.004 * sr), max(1, n // 6))))[:, None]
    tone = (0.12 * np.sin(2.0 * np.pi * HZ * np.arange(n) / sr))[:, None]
    mix[i0:i1] = mix[i0:i1] * (1.0 - env) + env * tone


def _to_16k(mix: np.ndarray, sr: int) -> np.ndarray:
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", str(mix.shape[1]), "-i", "-",
                          "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         input=mix.astype(np.float32).tobytes(), capture_output=True, check=True, timeout=60).stdout
    return np.frombuffer(pcm, dtype=np.float32)


def _heard(arr: np.ndarray, model: Any) -> list[tuple[float, float, str]]:
    words = _listen(arr, model)
    if _is_loop([w for _, _, w in words]):          # stuck listener: short pieces, like check.py
        words = [(a + lo / 16000, b + lo / 16000, w) for lo, hi in _quiet_pieces(arr) for a, b, w in _listen(arr[lo:hi], model)]
    return [(a, b, w) for a, b, w in words if is_swear(w)]


def _is_our_beep(arr: np.ndarray, start: float, end: float) -> bool:
    """A listener writes "F**k" when it hears a beep, with a rough time. If a real beep is within 0.6 s, that is what it heard."""
    return any(_is_beeped(arr, t, t + 0.2) for t in np.arange(max(0.0, start - 0.6), end + 0.4, 0.05))


def beep_what_is_heard(mix: np.ndarray, sr: int, models: list[Any] | None = None, rounds: int = 4) -> dict[str, Any]:
    """Changes mix in place. Returns the beeps it added (seconds in the clip) and what is still heard after the last round."""
    models = models or [get_whisper_model("base.en"), get_whisper_model("small.en")]
    added: list[list[Any]] = []
    left: list[list[Any]] = []
    for k in range(rounds + 1):
        arr = _to_16k(mix, sr)
        left = [[round(a, 2), round(b, 2), w] for m in models for a, b, w in _heard(arr, m)
                if not ("*" in w and _is_our_beep(arr, a, b))]
        if not left or k == rounds:
            break
        for a, b, w in left:
            wide = 0.07 + 0.05 * k                  # heard again: the word is longer than the listener said
            b = min(b, a + 1.2)
            put_beep(mix, a - wide, b + wide, sr)
            added.append([round(a - wide, 2), round(b + wide, 2), w])
    return {"added": added, "still_heard": left}
