"""Voice -> how far the mouth is open in every picture."""
from __future__ import annotations

import math

import numpy as np


def compute_viseme_track(vo_48: np.ndarray, sr: int, fps: int, total_frames: int) -> list[dict]:
    """Compute per-frame amplitude + spectral-centroid mouth visemes (rest, closed_m, small_o, wide_ah, ee_smile)."""
    win = int(sr / fps)
    track = []
    for f in range(total_frames):
        a = f * win
        b = min(len(vo_48), a + win)
        seg = vo_48[a:b]
        if len(seg) < 16:
            track.append({"open": 0.0, "viseme": "rest"})
            continue
        rms = float(np.sqrt(np.mean(seg ** 2)))
        amp = min(1.0, (rms * 5.4) ** 0.78)
        if amp < 0.07:
            vis = "rest"
        else:
            spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
            freqs = np.fft.rfftfreq(len(seg), 1.0 / sr)
            low_e = float(np.sum(spec[(freqs >= 120) & (freqs < 650)]))
            mid_e = float(np.sum(spec[(freqs >= 650) & (freqs < 2200)]))
            hi_e = float(np.sum(spec[(freqs >= 2200) & (freqs < 6000)]))
            tot = low_e + mid_e + hi_e + 1e-9
            if amp < 0.16 and (low_e / tot) > 0.55:
                vis = "closed_m"
            elif (hi_e / tot) > 0.28:
                vis = "ee_smile"
            elif amp > 0.48 or (mid_e / tot) > 0.42:
                vis = "wide_ah"
            else:
                vis = "small_o"
        track.append({"open": round(amp, 3), "viseme": vis})
    return track


