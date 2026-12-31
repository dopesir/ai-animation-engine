"""Carries out ANY edit: the editor (an AI or a person) decides, this file only does it. With or without a face, with or without a voice.

    python CHANNEL/clip_engine/free_edit.py PLAN.json [--out-dir DIR] [--look]

--look makes only the pictures of every cut (about 20 s): look at them BEFORE the render.
How to think: guides/STORY.md. What a plan can say: free_edit_example.json and FIELDS below. There are no styles in here
on purpose: a plan is a list of shots, and every shot says why it is there. The way of working (a written cutting list, a tool that
only executes, a look at every cut afterwards) follows browser-use/video-use (MIT); all code here is our own.
"""
from __future__ import annotations

import argparse
import math
import shutil
import subprocess
import sys
import wave
from itertools import combinations
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ENGINE_DIR = Path(__file__).resolve().parent
sys.path[:0] = [str(ENGINE_DIR.parent), str(ENGINE_DIR.parent.parent / "shared")]
from clip_engine import cut, framing, rhythm  # noqa: E402
from clip_engine.common import SCRATCH_ROOT, TESTS_OUT_DIR, censor_word, find_font, indexed_audio, is_swear, is_url, load_json, save_json  # noqa: E402
from clip_engine.facecam import detect_faces_in_frame, locate_facecam_from_frames  # noqa: E402
from clip_engine.picture import black_screen, frames, slice_offset, small_stream  # noqa: E402

W, H, FPS, SR = 1080, 1920, 30, 48000
FIELDS = {
    "plan": {"id", "source", "work", "audio", "candidate_id", "story", "payoff", "voice", "camera", "words", "bleep", "look", "shots", "min_dur", "max_dur"},
    "story": {"want", "obstacle", "turn", "feeling", "promise"},
    "look": {"accent", "text", "font", "size", "upper"},
    "shot": {"from", "to", "why", "frame", "corner", "speed", "freeze", "text", "text_at", "text_from", "mark", "punch", "sound", "game_sound", "sound_lead", "hold"},
    "panel": {"show", "h", "zoom", "at", "from", "above"},
}
SHOWS = ("follow", "close", "whole", "face")
BANDS = {"top": (250, 560), "middle": (760, 1120), "low": (1260, 1600)}
NEW_S, HOLD_S = 3.5, 6.5
LOST = .18                # a crop set by eye may show this much less of the action than following it, for half a second (28 Dec, 14 real shots: misses .22 and .27, all others up to .13)


# ---------- the plan ----------
def panels(shot: dict) -> list[dict]:
    f = shot.get("frame") or "follow"
    ps = [{"show": f}] if isinstance(f, str) else [dict(f)] if isinstance(f, dict) else [dict(p) for p in f]
    free = [p for p in ps if not p.get("h")]
    for p in free:
        p["h"] = (1 - sum(float(q.get("h") or 0) for q in ps if q not in free)) / len(free)
    return ps


def speeds(shot: dict) -> tuple[float, float]:
    s = shot.get("speed", 1)
    return (float(s[0]), float(s[1])) if isinstance(s, (list, tuple)) else (float(s), float(s))


def lengths(shot: dict) -> tuple[float, float]:
    """(moving, frozen) seconds of a shot in the finished clip."""
    s0, s1 = speeds(shot)
    return (float(shot["to"]) - float(shot["from"])) * 2 / (s0 + s1), float(shot.get("freeze") or 0)


def src_at(shot: dict, u: float) -> float:
    """Second of the source shown u seconds into the shot; the speed changes evenly from the first to the second number."""
    s0, s1 = speeds(shot)
    d = lengths(shot)[0]
    if u <= 0:
        return float(shot["from"]) + u * s0
    if u >= d:
        return float(shot["to"])
    return float(shot["from"]) + s0 * u + (s1 - s0) * u * u / (2 * d)


def out_at(plan: dict, t: float) -> float | None:
    """When a second of the source is seen in the finished clip (first time)."""
    acc = 0.0
    for s in plan["shots"]:
        d, fr = lengths(s)
        if float(s["from"]) - .02 <= t <= float(s["to"]) + .02:
            lo, hi = 0.0, d
            for _ in range(40):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if src_at(s, m) < t else (lo, m)
            return acc + lo
        acc += d + fr
    return None


def news(plan: dict) -> list[float]:
    """Every second at which the viewer gets something new: a cut, a text, a hit, a change of speed, a freeze, a spoken word."""
    out, acc = [0.0], 0.0
    for s in plan["shots"]:
        d, fr = lengths(s)
        out.append(acc)
        if s.get("text"):
            out.append(acc + float(s.get("text_from") or 0))
        out += [acc + float(p) for p in s.get("punch") or []] + ([acc + d] if fr else [])
        if s.get("mark"):
            out.append(acc + float((s["mark"] or {}).get("from") or 0))
        if speeds(s)[0] != speeds(s)[1]:
            out.append(acc + d / 2)
        acc += d + fr
    for w in plan.get("words") or []:
        t = out_at(plan, float(w["s"]))
        if t is not None:
            out.append(t)
    return sorted(out) + [acc]


def faults(plan: dict) -> list[str]:
    """What is wrong with the plan itself, said before anything is downloaded."""
    bad = [f"unknown field {k!r} in the {n}" for n, d in (("plan", plan), ("story", plan.get("story") or {}), ("look", plan.get("look") or {})) for k in d if k not in FIELDS[n] and k[0] != "_"]
    story = plan.get("story") or {}
    bad += [f"story.{k} is empty: {q}" for k, q in (("want", "what does the player try to do?"), ("obstacle", "what stands in the way?"), ("turn", "what changes?"),
                                                  ("feeling", "what shall the viewer feel at the turn?"), ("promise", "what do the first 2 seconds promise?")) if len(str(story.get(k) or "").strip()) < 8]
    if not plan.get("shots"):
        return bad + ["no shots"]
    if plan.get("payoff") is None:
        bad.append("payoff (second of the source where the turn is SEEN) is missing")
    whys = [str(s.get("why") or "").strip() for s in plan["shots"]]
    for i, s in enumerate(plan["shots"], 1):
        bad += [f"shot {i}: unknown field {k!r}" for k in s if k not in FIELDS["shot"]]
        if float(s.get("to", 0)) - float(s.get("from", 0)) < .15:
            bad.append(f"shot {i}: 'to' must come after 'from'")
            continue
        if len(whys[i - 1]) < 12 or whys.count(whys[i - 1]) > 1:
            bad.append(f"shot {i}: 'why' must say, in its own words, what the viewer learns or feels in this shot. No reason: take the shot out")
        if not all(.3 <= v <= 6 for v in speeds(s)):
            bad.append(f"shot {i}: speed must lie between 0.3 and 6")
        for p in panels(s):
            bad += [f"shot {i}: unknown field {k!r} in a panel" for k in p if k not in FIELDS["panel"]]
            if p.get("show", "follow") not in SHOWS:
                bad.append(f"shot {i}: show must be one of {', '.join(SHOWS)}")
            if not .4 <= float(p.get("above") or 1) <= 1:
                bad.append(f"shot {i}: 'above' is a height of the game picture, 0.4 to 1")
            if p.get("show") == "whole" and float(p["h"]) > .45:
                bad.append(f"shot {i}: the whole game picture alone leaves most of the phone empty. Give it a panel of h 0.32 and show the action in the other one")
            if p.get("show") == "close" and not p.get("at"):
                bad.append(f"shot {i}: a close picture needs 'at': [x, y] from 0 to 1 in the game picture")
        text, d = str(s.get("text") or ""), sum(lengths(s))
        shown = d - float(s.get("text_from") or 0)
        j = i
        while text and j < len(plan["shots"]) and plan["shots"][j].get("text") == text:
            shown += sum(lengths(plan["shots"][j]))
            j += 1
        n = len(text.split())
        if text and not (i > 1 and plan["shots"][i - 2].get("text") == text) and shown < .5 + .25 * n:
            bad.append(f"shot {i}: {n} words need {.5 + .25 * n:.1f} s to be read, they stand for {shown:.1f} s")
        if n > 9:
            bad.append(f"shot {i}: {n} words of text, at most 9. Let the picture say the rest")
        if s.get("sound") and any(x.get("kind") not in SOUNDS for x in s["sound"]):
            bad.append(f"shot {i}: sound kinds are {', '.join(SOUNDS)}")
    if bad:
        return bad
    at = news(plan)
    holds, acc = [], 0.0
    for s in plan["shots"]:
        d = sum(lengths(s))
        if s.get("hold"):
            holds.append((acc, acc + d))
        acc += d
    for a, b in zip(at, at[1:]):
        held = any(a >= h0 - .05 and b <= h1 + .05 for h0, h1 in holds)
        if b - a > (HOLD_S if held else NEW_S):
            bad.append(f"{a:.1f} to {b:.1f} s: nothing new for {b - a:.1f} s (at most {NEW_S}; up to {HOLD_S} in a shot whose 'hold' says why waiting is stronger)")
    if len(holds) > 1:
        bad.append("only one shot may be a 'hold': two waits are a slow clip")
    p = out_at(plan, float(plan["payoff"]))
    if p is None:
        bad.append(f"the turn at {plan['payoff']} s is in no shot: the viewer never sees what the clip is about")
    elif not .2 * acc <= p <= .93 * acc:
        bad.append(f"the turn comes at {p:.1f} of {acc:.1f} s: " + ("nothing builds up to it" if p < .5 * acc else "there is no time left to feel it"))
    lo, hi = float(plan.get("min_dur") or 8), float(plan.get("max_dur") or 60)
    if not lo <= acc <= hi:
        bad.append(f"the clip is {acc:.1f} s long, allowed {lo:.0f} to {hi:.0f}")
    if plan.get("words") and plan.get("voice") == "none":
        bad.append("voice is 'none' but there are words")
    return bad


# ---------- sounds, all made here ----------
def _noise(n: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).normal(0, 1, n).astype(np.float32)


def _band(x: np.ndarray, lo: np.ndarray | float, hi: float) -> np.ndarray:
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(np.fft.rfft(x) * ((f > lo) & (f < hi)), len(x)).astype(np.float32)


def _hit() -> np.ndarray:
    q = np.arange(int(.38 * SR)) / SR
    return (.55 * np.exp(-q * 13) * np.sin(2 * np.pi * (46 * q + 30 * (1 - np.exp(-q * 28)) / 28)) + .10 * np.exp(-q * 90) * _band(_noise(len(q), 1), 900, 6000)).astype(np.float32)


def _whoosh() -> np.ndarray:
    n = int(.36 * SR)
    q = np.linspace(0, 1, n)
    x = _noise(n, 2)
    return (.16 * np.sin(np.pi * q) ** 2 * (_band(x, 250, 1400) * (1 - q) * 2.2 + _band(x, 1200, 7000) * q * 1.6)).astype(np.float32)


def _rise() -> np.ndarray:
    n = int(1.1 * SR)
    q = np.linspace(0, 1, n)
    return (.13 * q ** 2.2 * (np.sin(2 * np.pi * np.cumsum(120 + 420 * q ** 2) / SR) * .7 + _band(_noise(n, 3), 600, 5000) * .9) * np.minimum(1, (1 - q) * 40)).astype(np.float32)


def _drop() -> np.ndarray:
    n = int(.8 * SR)
    q = np.arange(n) / SR
    return (.34 * np.exp(-q * 4.2) * np.sin(2 * np.pi * np.cumsum(150 * np.exp(-q * 3.2) + 34) / SR)).astype(np.float32)


def _tick() -> np.ndarray:
    q = np.arange(int(.05 * SR)) / SR
    return (.20 * np.exp(-q * 110) * np.sin(2 * np.pi * 1700 * q)).astype(np.float32)


SOUNDS = {"hit": _hit, "whoosh": _whoosh, "rise": _rise, "drop": _drop, "tick": _tick}


def sound_of(plan: dict, pcm: dict[int, tuple[float, np.ndarray]]) -> np.ndarray:
    """The game's own sound on the same clock as the picture. sound_lead: this shot is heard before it is seen (J cut), negative: the last one rings on (L cut)."""
    shots = plan["shots"]
    starts = np.cumsum([0.0] + [sum(lengths(s)) for s in shots])
    out = np.zeros((int(round(starts[-1] * SR)), 2), np.float32)
    x = int(.015 * SR)
    lead = [0.0] + [min(max(float(s.get("sound_lead") or 0), -.6 * sum(lengths(s))), .6 * sum(lengths(shots[i]))) for i, s in enumerate(shots[1:])] + [0.0]
    for i, s in enumerate(shots):
        a, b = int((starts[i] - lead[i]) * SR) - (x if i else 0), int((starts[i + 1] - lead[i + 1]) * SR) + (x if i + 1 < len(shots) else 0)
        a, b = max(0, a), min(len(out), b)
        u = np.arange(a, b, dtype=np.float64) / SR - starts[i]
        s0, s1 = speeds(s)
        d, fr = lengths(s)
        t = np.where(u < 0, float(s["from"]) + u * s0, np.where(u > d, float(s["to"]) + (u - d) * s1, float(s["from"]) + s0 * u + (s1 - s0) * u * u / (2 * d)))
        base, arr = pcm[i]
        k = np.clip((t - base) * SR, 0, len(arr) - 2)
        j = k.astype(np.int64)
        f = (k - j)[:, None].astype(np.float32)
        y = arr[j] * (1 - f) + arr[j + 1] * f
        rate = np.where(u < 0, s0, np.where(u > d, s1, s0 + (s1 - s0) * u / d))
        gain = np.where(rate > 1.3, .45, 1.0) * float(s.get("game_sound", 1.0))
        if fr:                                           # a frozen picture: the game falls away, a low tone holds the breath
            gone = np.clip((u - d) / .12, 0, 1) * (u <= d + fr + .05)
            gain = gain * (1 - .94 * gone)
            y = y + (gone * .03 * np.sin(2 * np.pi * 62 * u))[:, None].astype(np.float32)
        env = np.minimum(1, np.minimum(np.arange(b - a) + 1, np.arange(b - a)[::-1] + 1) / (2 * x))
        out[a:b] += (y * (gain * env)[:, None]).astype(np.float32)
        for e in s.get("sound") or []:
            w = SOUNDS[e["kind"]]() * float(e.get("loud", 1))
            p = int((starts[i] + float(e.get("at") or 0)) * SR) - (len(w) if e["kind"] == "rise" else 0)   # a rise ENDS at its second
            lo, hi = max(0, p), min(len(out), p + len(w))
            if hi > lo:
                out[lo:hi] += w[lo - p:hi - p, None]
    for w in [q for q in plan.get("words") or [] if is_swear(str(q["w"]))]:
        a = out_at(plan, float(w["s"]) - .04)
        if a is None:
            a = out_at(plan, float(w["s"]))
        if a is not None:
            _beep(out, a, a + float(w["e"]) - float(w["s"]) + .09)
    for b0, b1 in plan.get("bleep") or []:
        a = out_at(plan, float(b0))
        if a is not None:
            _beep(out, a, a + float(b1) - float(b0))
    n = int(.012 * SR)
    out[:n] *= np.linspace(0, 1, n)[:, None]
    out[-3 * n:] *= np.linspace(1, 0, 3 * n)[:, None]
    return out


def _beep(out: np.ndarray, a: float, b: float) -> None:
    i, j = max(0, int(a * SR)), min(len(out), int(b * SR))
    if j - i > 64:
        env = np.minimum(1, np.minimum(np.arange(j - i), np.arange(j - i)[::-1]) / 190)[:, None]
        out[i:j] = out[i:j] * (1 - env) + env * (.12 * np.sin(2 * np.pi * 850 * np.arange(j - i) / SR))[:, None]


def loud(wav: Path, dst: Path) -> None:
    """-14 LUFS, peak below -1.5 dB: gently tame scream spikes, measure, then set."""
    comp = "acompressor=threshold=-26dB:ratio=4:attack=3:release=120:makeup=3"
    m = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(wav), "-af", f"{comp},ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL, timeout=60).stderr
    now = float(m.rsplit("I:", 1)[1].split("LUFS")[0])
    gain = max(-20.0, min(24.0, -14.0 - now))
    for _ in range(4):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-af", f"{comp},volume={gain:.2f}dB,alimiter=limit=0.80:level=disabled:attack=3:release=60", "-ar", str(SR), str(dst)], check=True, stdin=subprocess.DEVNULL, timeout=60)
        m = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(dst), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL, timeout=60).stderr
        off = -14.0 - float(m.rsplit("I:", 1)[1].split("LUFS")[0])
        if abs(off) < .25:
            break
        gain += off


# ---------- the picture ----------
class Eye:
    """Finds the part of the game picture each panel shows, and remembers where it stood on the canvas."""

    def __init__(self, plan: dict, files: list[dict], cam: dict | None):
        c = cv2.VideoCapture(str(files[0]["mp4"]))
        self.size = (int(c.get(3)), int(c.get(4)))
        if cam and cam.get("source_size") and tuple(cam["source_size"]) != self.size:
            kx, ky = self.size[0] / cam["source_size"][0], self.size[1] / cam["source_size"][1]
            cam = {**cam, "source_size": list(self.size), "cam_box": [int(round(cam["cam_box"][0] * kx)), int(round(cam["cam_box"][1] * ky)), int(round(cam["cam_box"][2] * kx)), int(round(cam["cam_box"][3] * ky))]}
            if cam.get("face_median"):
                cam["face_median"] = [cam["face_median"][0] * kx, cam["face_median"][1] * ky, cam["face_median"][2] * kx, cam["face_median"][3] * ky]
        self.plan, self.cam = plan, cam
        c.release()
        self.f = framing.Follow([(f["mp4"], f["base"], f["a"], f["b"]) for f in files], cam["cam_box"] if cam else None, self.size, detect_faces_in_frame,
                                jumps=[float(v) for s in plan.get("shots") or [] for v in (s["from"], s["to"])])

    def place(self, fw: int, fh: int, p: dict, t: float, u: float, w: int, h: int, punch: float) -> tuple[float, float, float, float]:
        """Which part of the game picture (x, y, width, height) the panel shows."""
        z = p.get("zoom") or (2.0 if p.get("show") == "close" else 1.0)
        z0, z1 = z if isinstance(z, (list, tuple)) else (z, z)
        e = u * u * (3 - 2 * u)                          # nothing moves at an even speed
        z = (z0 + (z1 - z0) * e) * punch
        if p.get("show") == "face" and self.cam:
            bx, by, bw, bh = self.cam["cam_box"]
            x, y, a, b = self.cam.get("face_median") or (bx + bw * .3, by + bh * .2, bw * .4, bh * .5)
            hh = min(bh, max(b * 1.7, 200) / z, bw * h / w)
            ww = hh * w / h
            cx, cy = min(max(bx + ww / 2, x + a / 2), bx + bw - ww / 2), min(max(by + hh / 2, y + b * .55), by + bh - hh / 2)
        elif p.get("show") == "whole":
            ww, hh = fw / z, fw / z * h / w
            cx, cy = fw / 2, fh / 2
        else:
            floor = fh * float(p.get("above") or 1)      # 'above' keeps the game's own bars and names below that line out of the picture
            hh = min(floor, fw * h / w) / z
            ww = hh * w / h
            if p.get("at"):
                q0, q1 = p["at"] if isinstance(p["at"][0], (list, tuple)) else (p["at"], p["at"])   # two places: the picture glides from one to the other
                cx, cy = (q0[0] + (q1[0] - q0[0]) * e) * fw, (q0[1] + (q1[1] - q0[1]) * e) * fh
            else:
                m = self.f.at(t, min(.98, ww / fw))
                v = self.f.at(t, min(.98, hh / fh), "y") if hh < .85 * floor else None
                cx, cy = fw * (.5 if m is None else m), floor / 2 if v is None else fh * v
            cy = min(cy, floor - hh / 2)
            if self.cam:
                cx, cy, s = cut._off_the_camera(cx, cy, ww, hh, self.cam["cam_box"], self.cam.get("face_median") or self.cam["cam_box"], fw, fh, keep=True)
                ww, hh = ww * s, hh * s
        return min(max(0, cx - ww / 2), max(0, fw - ww)), min(max(0, cy - hh / 2), fh - hh) if hh <= fh else (fh - hh) / 2, ww, hh

    def shows(self, box: tuple, t: float) -> float | None:
        """How much of what matters (framing.weights) lies in this box at second t of the source."""
        q = next((q for q in self.f.p if q["a"] - .1 <= t <= q["b"] + .1 and len(q["m"]) > 2), None)
        if q is None:
            return None
        m = q["m"][min(len(q["m"]) - 1, max(0, int((t - q["a"]) * framing.FPS)))]
        y, x = (np.arange(m.shape[0]) + .5) / m.shape[0] * self.size[1], (np.arange(m.shape[1]) + .5) / m.shape[1] * self.size[0]
        inside = np.outer((y >= box[1]) & (y <= box[1] + box[3]), (x >= box[0]) & (x <= box[0] + box[2]))
        return float((m * inside).sum() / (m.sum() + 1e-9))

    def left_out(self, shots: list[dict]) -> list[dict]:
        """Shots whose place was set by eye ('at') and that lose the action, although following it would show it (28 Dec 2026: the villager,
        the killing blow and the raised axe stood beside the crop, and all checks passed). A panel with a mark means something else on purpose."""
        out = []
        for i, s in enumerate(shots, 1):
            ps, d = panels(s), lengths(s)[0]
            game = [(j, p) for j, p in enumerate(ps) if p.get("show") != "face"]
            if not game or any(p.get("show") == "whole" or not p.get("at") for _, p in game) or s.get("mark"):
                continue                                     # one panel already follows, or shows everything
            rows = []
            for u in np.arange(0, d, .1):
                ts, e, lost = src_at(s, float(u)), min(1.0, float(u) / max(.01, d)), []
                for _, p in game:
                    t = float(p["from"]) + ts - float(s["from"]) if p.get("from") is not None else ts
                    h = int(round(H * float(p["h"])))
                    a = self.shows(self.place(*self.size, p, t, e, W, h, 1.0), t)
                    b = self.shows(self.place(*self.size, {k: v for k, v in p.items() if k != "at"}, t, e, W, h, 1.0), t)
                    if a is not None and b is not None:
                        lost.append(b - a)
                rows.append(min(lost) if lost else 0.0)
            n = min(5, len(rows))
            worst = max((float(np.mean(rows[k:k + n])), k) for k in range(len(rows) - n + 1)) if rows else (0.0, 0)
            out.append({"shot": i, "lost": round(worst[0], 2), "at": round(worst[1] / 10, 1)})
        return out

    def view(self, im: np.ndarray, p: dict, t: float, u: float, w: int, h: int, punch: float) -> tuple[np.ndarray, tuple]:
        fh, fw = im.shape[:2]
        x0, y0, ww, hh = self.place(fw, fh, p, t, u, w, h, punch)
        if hh > fh:                                      # the whole picture is flatter than its place: it stands on the colour of the clip
            k = w / ww
            small = cv2.resize(im[:, int(x0):int(x0 + ww)], (w, int(fh * k)), interpolation=cv2.INTER_AREA)
            out = np.full((h, w, 3), self.card, np.uint8)
            top = (h - len(small)) // 2
            out[top:top + len(small)] = small
            return out, (x0, y0, ww, hh)
        m = np.float32([[w / ww, 0, -x0 * w / ww], [0, h / hh, -y0 * h / hh]])
        return cut._lift_dark(cv2.warpAffine(im, m, (w, h), flags=cv2.INTER_CUBIC if w > ww else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)), (x0, y0, ww, hh)

    card = (30, 22, 18)


class Film:
    """Reads the downloaded pieces picture by picture; jumps only when it is really far."""

    def __init__(self, files: list[dict]):
        self.f = files
        self.c = [cv2.VideoCapture(str(x["mp4"])) for x in files]
        self.fps = [c.get(cv2.CAP_PROP_FPS) or 30.0 for c in self.c]
        self.n, self.last = [0] * len(files), [None] * len(files)
        self.pair, self.dis = {}, cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)

    def at(self, t: float) -> np.ndarray:
        i = next((k for k, x in enumerate(self.f) if x["a"] - .2 <= t <= x["b"] + .2), 0)
        want = max(0, int(round((t - self.f[i]["base"]) * self.fps[i])))
        if self.last[i] is not None and want == self.n[i] - 1:
            return self.last[i]
        if not 0 <= want - self.n[i] <= 40:
            self.c[i].set(cv2.CAP_PROP_POS_FRAMES, want)
            self.n[i] = want
        while self.n[i] < want:
            self.c[i].grab()
            self.n[i] += 1
        ok, im = self.c[i].read()
        self.n[i] += 1
        if ok:
            self.last[i] = im
        return self.last[i]

    def between(self, t: float) -> np.ndarray:
        """For slow motion: the picture that lies BETWEEN two real ones, so it glides instead of stuttering (26 Dec: 12 of 30 were repeats)."""
        t = float(t)                                      # a numpy number would make the maps float64, which remap refuses
        i = next((k for k, x in enumerate(self.f) if x["a"] - .2 <= t <= x["b"] + .2), 0)
        pos = max(0.0, (t - self.f[i]["base"]) * self.fps[i])
        k, a = int(pos), pos - int(pos)
        if a < .06 or a > .94:
            return self.at(self.f[i]["base"] + round(pos) / self.fps[i])
        if self.pair.get("k") != (i, k):
            old = self.pair
            p = old["b"] if old.get("k") == (i, k - 1) else self.at(self.f[i]["base"] + k / self.fps[i])
            q = self.at(self.f[i]["base"] + (k + 1) / self.fps[i])
            g = [cv2.cvtColor(cv2.resize(x, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY) for x in (p, q)]
            flow = cv2.resize(self.dis.calc(g[0], g[1], None), (p.shape[1], p.shape[0])) * 2
            y, x = np.mgrid[0:p.shape[0], 0:p.shape[1]].astype(np.float32)
            still = (cv2.absdiff(p, q).max(axis=2) < 12).astype(np.uint8)
            still = cv2.GaussianBlur(cv2.erode(still, np.ones((3, 3), np.uint8)).astype(np.float32), (5, 5), 0)[..., None]
            self.pair = {"still": still, "k": (i, k), "a": p, "b": q, "flow": flow, "x": x, "y": y, "cut": float(np.abs(g[0].astype(np.int16) - g[1]).mean()) > 45}
        d = self.pair
        if d["cut"]:                                       # a cut inside the source: nothing lies between two different scenes
            return d["a"] if a < .5 else d["b"]
        fx, fy = d["flow"][..., 0], d["flow"][..., 1]
        one = cv2.remap(d["a"], d["x"] - a * fx, d["y"] - a * fy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        two = cv2.remap(d["b"], d["x"] + (1 - a) * fx, d["y"] + (1 - a) * fy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        mix = cv2.addWeighted(one, 1 - a, two, a, 0)       # what stands still (names, bars of the game) stays exactly as it is
        return (d["a"] * d["still"] + mix * (1 - d["still"]) + .5).astype(np.uint8)


def _rgb(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return tuple(int(c[k:k + 2], 16) for k in (0, 2, 4))


def break_lines(text: str, wide, most: float) -> list[str]:
    """As few lines as possible, all about equally long: never one lonely word below."""
    w = text.split()
    for n in range(1, len(w) + 1):
        best = None
        for cuts in combinations(range(1, len(w)), n - 1):
            rows = [" ".join(w[a:b]) for a, b in zip((0, *cuts), (*cuts, len(w)))]
            long = max(map(wide, rows))
            if long <= most and (best is None or long < best[0]):
                best = (long, rows)
        if best:
            return best[1]
    return w


def put_text(d: ImageDraw.ImageDraw, text: str, y: int, look: dict, fonts: dict, font: Path, age: float, left: float) -> tuple:
    """In with a small push from below, out faster than in."""
    size, up = int(look.get("size") or 84), bool(look.get("upper"))
    text = text.upper() if up else text
    while True:
        f = fonts.setdefault(size, ImageFont.truetype(str(font), size))
        lines = text.split("\n") if "\n" in text else break_lines(text, lambda x: d.textlength(x, font=f), W * .84)
        if (len(lines) <= 3 and max(d.textlength(x, font=f) for x in lines) <= W * .84) or size <= 46:
            break
        size -= 4
    a = min(1.0, max(0.0, age / .17))
    a, o = 1 - (1 - a) ** 3, min(1.0, max(0.0, left / .10))
    y += int(34 * (1 - a))
    al = int(255 * min(a * 1.4, 1) * o)
    wid, step = max(d.textlength(x, font=f) for x in lines), size * 1.16
    top = y - step * (len(lines) - 1) / 2
    accent, kind = _rgb(look.get("accent") or "#ffd43b"), look.get("text") or "outline"
    box = (int(W / 2 - wid / 2 - 34), int(top - size * .72), int(W / 2 + wid / 2 + 34), int(top + step * (len(lines) - 1) + size * .72))
    if kind == "card":
        d.rounded_rectangle(box, 22, fill=(*accent, al))
    for i, x in enumerate(lines):
        if kind == "card":
            d.text((W / 2, top + i * step), x, font=f, fill=(16, 16, 20, al), anchor="mm")
        else:
            d.text((W / 2, top + i * step), x, font=f, fill=(255, 255, 255, al), anchor="mm", stroke_width=max(5, size // 11) if kind == "outline" else 3, stroke_fill=(8, 8, 12, al))
    return box


def put_mark(d: ImageDraw.ImageDraw, mark: dict, rect: tuple, place: tuple, size: tuple, age: float, accent: tuple) -> None:
    """A ring or an arrow that draws itself around a thing in the game picture. at: x, y from 0 to 1 of the source picture."""
    x0, y0, ww, hh = rect
    px, py, pw, ph = place
    x, y = px + (mark["at"][0] * size[0] - x0) / ww * pw, py + (mark["at"][1] * size[1] - y0) / hh * ph
    a = 1 - (1 - min(1.0, max(0.0, age / .28))) ** 3
    r = float(mark.get("size") or .07) * size[0] / ww * pw
    if mark.get("kind", "ring") == "arrow":
        n = 150 * a
        for wd, col in ((30, (10, 10, 14)), (18, accent)):
            d.line([(x, y - r - 24 - n), (x, y - r - 24)], fill=(*col, 255), width=wd)
            q = 10 if wd == 30 else 0
            d.polygon([(x - 38 - q, y - r - 46 - q), (x + 38 + q, y - r - 46 - q), (x, y - r + q)], fill=(*col, 255))
    else:
        for wd, col in ((18, (10, 10, 14)), (10, accent)):
            d.arc([x - r - wd / 2, y - r - wd / 2, x + r + wd / 2, y + r + wd / 2], -90, -90 + 360 * a, fill=(*col, 255), width=wd)


def heights(plan: dict, seen: dict[str, list], used: set[str], faces: dict[str, list]) -> dict[str, int]:
    """One height per band for the whole clip: where the fewest words and faces of the game are covered."""
    out = {}
    for b in used:
        lo, hi = BANDS[b]
        mid = lo + 80 if b == "top" else (lo + hi) // 2    # high up it stands clear of the action
        rate = lambda y: (sum(any(w[2] < y + 100 and w[4] > y - 100 and len(w[0]) >= 4 and w[1] < 980 and w[3] > 100 for w in ws) for ws in seen.values()) // 3
                          + 2 * sum(any(f[1] < y + 110 and f[3] > y - 110 for f in fs) for fs in faces.values()), abs(y - mid))
        out[b] = min(range(lo, hi + 1, 20), key=rate)
    return out


def _fmt_srt_time(t: float) -> str:
    """Format seconds as HH:MM:SS,mmm without losing the carry from 999.9 ms into the next second."""
    ms = int(round(max(0.0, t) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def _sync_shot_for_part(shots: list[dict], a: float, b: float) -> int | None:
    """Pick the longest shot inside joined part [a, b] so sync_error gets >= 1.0 s of audio when available."""
    return max((k for k, s in enumerate(shots) if a - .01 <= float(s["from"]) <= b), key=lambda k: float(shots[k]["to"]) - float(shots[k]["from"]), default=None)


# ---------- make it ----------
def make(plan: dict, out_dir: Path, look_only: bool = False) -> Path:
    pid, src, work_c = plan["id"], plan["source"], Path(plan["work"]) if plan.get("work") else None
    bad = faults(plan)
    if bad:
        raise ValueError(f"Plan '{pid}' refused:\n  - " + "\n  - ".join(bad))
    if is_url(src):
        from moment_check import why_not
        if not work_c:
            raise ValueError("the plan needs 'work': the folder find.py made for this video")
        no = why_not(str(work_c), {"candidate_id": plan.get("candidate_id"), "seg": [[s["from"], s["to"]] for s in plan["shots"]]})
        if no:
            raise ValueError(f"Not cut, no real moment: {no}")
    shots, out_dir = plan["shots"], Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    work = SCRATCH_ROOT / f"free_{pid}"
    work.mkdir(parents=True, exist_ok=True)

    # Which seconds are needed (shots, second pictures, sound that comes early or rings on), joined where they are close
    need = []
    for s in shots:
        need.append((float(s["from"]), float(s["to"])))
        need += [(float(p["from"]), float(p["from"]) + float(s["to"]) - float(s["from"])) for p in panels(s) if p.get("from") is not None]
    parts: list[list[float]] = []
    for a, b in sorted(need):
        if parts and a - parts[-1][1] < 3:
            parts[-1][1] = max(parts[-1][1], b)
        else:
            parts.append([a, b])
    stream, headers = cut._resolve_stream(src)
    files, off = [], []
    for a, b in parts:
        f = work / f"p_{a:.2f}_{b:.2f}.mp4"              # kept until the clip is done: a second render downloads nothing
        base = max(0.0, a - .5)
        print(f"[{pid}] picture {a:.1f} to {b:.1f} s", flush=True)
        cut._fetch_video_slice(stream, headers, base, b - base + .5, f)
        if headers:
            small, sh = small_stream(src)
            q = slice_offset(str(f), small, sh, base, b - base + .5)
            off.append(q)
            if q["off_s"] is not None and abs(q["off_s"]) > .1:
                f.unlink(missing_ok=True)
                raise RuntimeError(f"[{pid}] the piece begins {q['off_s']} s off. Run it again; if it stays, engine fault")
        files.append({"mp4": f, "base": base, "a": a, "b": b})

    cam = None
    if plan.get("camera", "auto") not in (False, "none"):
        cam = (load_json(work_c / "facecam.json") if work_c else None) or None
        if not cam:
            film0, pics = Film(files), []
            for f in files:
                pics += [film0.at(f["a"] + (f["b"] - f["a"]) * q) for q in (.1, .5, .9)]
            cam = locate_facecam_from_frames([p for p in pics if p is not None])
        if not (cam or {}).get("cam_box"):
            cam = None
    if cam is None and any(p.get("show") == "face" for s in shots for p in panels(s) + ([{"show": s["corner"]}] if s.get("corner") else [])):
        raise ValueError(f"Plan '{pid}' refused: there is no camera of the player in this video. Tell it with the game picture")
    for f in files:
        dark = black_screen(frames(str(f["mp4"]), {}, f["a"] - f["base"], f["b"] - f["a"]), 0.0, cam)
        for g0, g1 in dark:
            for i, s in enumerate(shots, 1):
                lo, hi = max(float(s["from"]), f["a"] + g0), min(float(s["to"]), f["a"] + g1)
                if hi - lo > .3:
                    raise ValueError(f"Plan '{pid}' refused: shot {i} shows a black screen at {lo:.1f} to {hi:.1f} s of the source")

    eye, film = Eye(plan, files, cam), Film(files)
    lost = [x for x in eye.left_out(shots) if x["lost"] > LOST]
    if lost:
        raise ValueError(f"Plan '{pid}' refused before the render, the action stands beside the crop: " + "; ".join(
            f"shot {x['shot']}, {float(shots[x['shot'] - 1]['from']) + x['at']:.1f} s of the source ({x['lost']:.0%} of it lost)" for x in lost)
            + ". Take 'at' out of these shots, then the crop follows the action by itself. Two things far apart: two panels, or 'whole' h 0.32 with "
            "'follow'. Only if the shot really means something else, put a 'mark' on it")
    look = plan.get("look") or {}
    accent = _rgb(look.get("accent") or "#ffd43b")
    Eye.card = tuple(int(v * .16 + 12) for v in accent[::-1])
    font, fonts = find_font(look.get("font")), {}
    starts = np.cumsum([0.0] + [sum(lengths(s)) for s in shots])
    total = float(starts[-1])
    n_frames = int(round(total * FPS))
    words = [w for w in plan.get("words") or [] if out_at(plan, float(w["s"])) is not None]
    spoken = [{**w, "s": out_at(plan, float(w["s"])), "e": out_at(plan, float(w["s"])) + float(w["e"]) - float(w["s"])} for w in words]
    groups = cut._group_captions(spoken, [(0.0, total)])
    used = {s.get("text_at") or "top" for s in shots if s.get("text")}

    def picture(k: int):
        """Canvas of picture k without words, and what the drawing on top needs."""
        t = k / FPS
        i = min(len(shots) - 1, int(np.searchsorted(starts, t + 1e-6, side="right")) - 1)
        s, u = shots[i], t - starts[i]
        d = lengths(s)[0]
        ts, punch, shake = src_at(s, min(u, d - .5 / FPS)), 1.0, 0
        for q in s.get("punch") or []:
            v = u - float(q)
            if 0 <= v < .4:
                punch += .08 * math.exp(-v * 10)
                shake += int(9 * math.sin(v * 90) * math.exp(-v * 13))
        im, canvas, y, rects = (film.between if min(speeds(s)) < .95 else film.at)(ts), np.zeros((H, W, 3), np.uint8), 0, []
        ps = panels(s)
        for j, p in enumerate(ps):
            h = H - y if j == len(ps) - 1 else int(round(H * float(p["h"]) / 2)) * 2
            t2 = float(p["from"]) + ts - float(s["from"]) if p.get("from") is not None else ts
            part, r = eye.view(film.at(t2) if t2 != ts else im, p, t2, min(1.0, u / max(.01, d)), W, h, punch)
            canvas[y:y + h] = np.roll(part, shake, 1) if shake else part
            rects.append((r, (0, y, W, h)))
            if j:
                canvas[y - 4:y + 4] = accent[::-1]
            y += h
        if s.get("corner"):
            part, _ = eye.view(im, {"show": s["corner"]}, ts, 0, 380, 300, 1)
            canvas[126:438, W - 430:W - 38] = accent[::-1]
            canvas[132:432, W - 424:W - 44] = part
        return t, i, u, canvas, rects

    # Look first: the game's own words, faces, and every cut, before minutes go into a render
    lookd = work / "look"
    shutil.rmtree(lookd, ignore_errors=True)
    lookd.mkdir()
    faces: dict[str, list] = {}
    for k in range(0, n_frames, 10):
        t, i, u, canvas, _ = picture(k)
        name = f"{t:07.2f}"
        cv2.imwrite(str(lookd / f"{name}.png"), canvas)
        faces[name] = [(x, y, x + a, y + b) for x, y, a, b, _ in detect_faces_in_frame(canvas) if a > 110]
    seen = rhythm.read_words(lookd)
    gone = [c for c in rhythm.words_cut(seen, None, lookd) if panels(shots[min(len(shots) - 1, int(np.searchsorted(starts, c["t"] + 1e-6, side="right")) - 1)])[0].get("show") != "close"]
    if gone:
        where = "; ".join(dict.fromkeys(f"{c['word']!r} {c['side']} at {c['t']:.1f} s of the clip" for c in gone[:6]))
        raise ValueError(f"Plan '{pid}' refused before the render, the edge cuts through words of the game: {where}. Show these seconds 'whole', in two panels, "
                         "or 'close' on something else")
    y_of = heights(plan, seen, used, faces)
    cap = rhythm.caption_height(seen, faces, 1560) if groups else {"y": 1560}
    print(f"[{pid}] text at {y_of} | captions {cap if groups else 'none, nobody speaks'}", flush=True)

    boxes: list[dict] = []
    texts: list[dict] = []

    def finish(k: int) -> np.ndarray:
        t, i, u, canvas, rects = picture(k)
        s = shots[i]
        im = Image.fromarray(canvas[:, :, ::-1]).convert("RGBA")
        top = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(top)
        m = s.get("mark")
        if m and u >= float(m.get("from") or 0):
            put_mark(d, m, *rects[int(m.get("panel") or 0)], eye.size, u - float(m.get("from") or 0), accent)
        if s.get("text") and u >= float(s.get("text_from") or 0):
            a = b = i
            while a and shots[a - 1].get("text") == s["text"]:
                a -= 1
            while b + 1 < len(shots) and shots[b + 1].get("text") == s["text"]:
                b += 1
            r = put_text(d, str(s["text"]), y_of[s.get("text_at") or "top"], look, fonts, font, t - starts[a] - float(shots[a].get("text_from") or 0) + 1 / FPS, starts[b + 1] - t)
            if not texts or texts[-1]["i"] != i:
                texts.append({"i": i, "a": round(t, 2), "b": round(t, 2), "box": list(r)})
            texts[-1].update(b=round(t, 2), box=list(r))
        im = Image.alpha_composite(im, top).convert("RGB")
        if groups:
            r = cut._draw_caption_group(ImageDraw.Draw(im), fonts, font, groups, t, cap["y"], 92, accent, bool(look.get("upper")), False)
            if r and (not boxes or boxes[-1]["box"] != list(r)):
                boxes.append({"t": round(t, 2), "box": list(r)})
        return np.asarray(im)[:, :, ::-1]

    def cuts_sheet(read) -> Path:
        """Every cut as an editor looks at it: the last picture before, the first after, and one second later."""
        rows = []
        for i, s in enumerate(shots):
            ks = [int(starts[i] * FPS) - 1, int(starts[i] * FPS) + 1, int(starts[i] * FPS) + 8, int((starts[i] + sum(lengths(s)) * .6) * FPS)]
            row = []
            for k in ks:
                p = cv2.resize(read(min(n_frames - 1, max(0, k))), (216, 384), interpolation=cv2.INTER_AREA)
                row.append(cv2.copyMakeBorder(p, 0, 0, 3, 3, cv2.BORDER_CONSTANT))
            bar = np.zeros((34, 888, 3), np.uint8)
            cv2.putText(bar, f"{i + 1}: {starts[i]:.1f}s before | cut | +0.3s | later   {str(s['why'])[:52]}", (6, 23), 0, .47, (90, 230, 255), 1, cv2.LINE_AA)
            rows.append(np.vstack([bar, np.hstack(row)]))
        while len(rows) % 2:
            rows.append(np.zeros_like(rows[0]))
        f = out_dir / f"{pid}_cuts.jpg"
        cv2.imwrite(str(f), np.vstack([np.hstack(rows[k:k + 2]) for k in range(0, len(rows), 2)]), [cv2.IMWRITE_JPEG_QUALITY, 82])
        return f

    if look_only:
        f = cuts_sheet(finish)
        print(f"[LOOK] {f}  {total:.1f} s, {len(shots)} shots, the turn at {out_at(plan, float(plan['payoff'])):.1f} s. Look at every cut before you render.")
        return f

    # Sound: exactly the seconds of the pictures, measured against the stream
    audio = Path(plan["audio"]) if plan.get("audio") else next(iter(sorted(p for p in work_c.glob("audio.*") if p.suffix != ".part")), None) if work_c else None
    audio = indexed_audio(audio or Path(src))
    ref, pcm, sync = cut._sync_reference(src, stream), {}, []
    for i, s in enumerate(shots):
        base = max(0.0, float(s["from"]) - 3)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{base:.3f}", "-t", f"{float(s['to']) - base + 3:.3f}", "-i", str(audio), "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                             capture_output=True, check=True, stdin=subprocess.DEVNULL, timeout=60).stdout
        pcm[i] = (base, np.frombuffer(raw, np.float32).reshape(-1, 2))
    for a, b in parts:
        i = _sync_shot_for_part(shots, a, b)
        if i is not None:
            base, arr = pcm[i]
            lo, hi = int((float(shots[i]["from"]) - base) * SR), int((float(shots[i]["to"]) - base) * SR)
            sync.append(cut._sync_patient(arr[lo:hi].copy(), ref, float(shots[i]["from"]), (hi - lo) / SR))
    mix, late = sound_of(plan, pcm), {"added": [], "still_heard": []}
    if words:
        from clip_engine.beeper import beep_what_is_heard
        late = beep_what_is_heard(mix, SR)
    raw_w, wav = work / "mix.wav", work / "loud.wav"
    with wave.open(str(raw_w), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((mix / max(1.0, float(np.abs(mix).max())) * 30000).astype("<i2").tobytes())
    loud(raw_w, wav)

    mp4 = out_dir / f"{pid}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-threads", "4", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264",
                          "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", f"{n_frames / FPS:.3f}", "-movflags", "+faststart", str(mp4)], stdin=subprocess.PIPE)
    for k in range(n_frames):
        p.stdin.write(finish(k).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError(f"[{pid}] ffmpeg failed")

    stamp = _fmt_srt_time
    lines = [(g[0][0], e, " ".join(censor_word(x) for _, x in g)) for g, e in groups] if groups else []
    if not lines:                                        # nobody speaks: the written lines are the captions
        i = 0
        while i < len(shots):
            j = i
            while j + 1 < len(shots) and shots[i].get("text") and shots[j + 1].get("text") == shots[i]["text"]:
                j += 1
            if shots[i].get("text"):
                lines.append((starts[i] + float(shots[i].get("text_from") or 0), float(starts[j + 1]), str(shots[i]["text"]).replace("\n", " ")))
            i = j + 1
    (out_dir / f"{pid}.srt").write_text("\n".join(f"{n}\n{stamp(a)} --> {stamp(b)}\n{x}\n" for n, (a, b, x) in enumerate(lines, 1)), encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-vf", f"fps={12 / total:.4f},scale=240:-1,tile=12x1", "-frames:v", "1", str(out_dir / f"{pid}_sheet.jpg")], check=True, stdin=subprocess.DEVNULL, timeout=60)
    done = cv2.VideoCapture(str(mp4))

    def finished(k: int) -> np.ndarray:
        done.set(cv2.CAP_PROP_POS_FRAMES, k)
        ok, im = done.read()
        return im if ok else np.zeros((H, W, 3), np.uint8)

    sheet = cuts_sheet(finished)
    save_json(out_dir / f"{pid}_meta.json", {
        "id": pid, "style": "free", "voice": plan.get("voice") or ("player" if words else "none"), "camera_used": cam is not None and any(q.get("show") == "face" for s in shots for q in panels(s)) or any(s.get("corner") for s in shots),
        "story": plan["story"], "source_url": src, "duration_s": round(total, 2), "payoff_t": plan["payoff"], "payoff_out": round(out_at(plan, float(plan["payoff"])), 2),
        "seg": [[s["from"], s["to"]] for s in shots], "plan": plan, "news": [round(x, 2) for x in news(plan)], "plan_faults": faults(plan), "picture_sync": off, "sync": sync,
        "beeped_by_ear": late, "caption_boxes": boxes, "text_boxes": texts, "text_heights": y_of, "min_dur": float(plan.get("min_dur") or 8), "max_dur": float(plan.get("max_dur") or 60),
        "shots_out": [{"t": round(float(starts[i]), 2), "shot": "+".join(q.get("show", "follow") for q in panels(s)), "why": s["why"]} for i, s in enumerate(shots)]})
    print(f"[OK] {mp4} ({total:.1f} s, {len(shots)} shots). NOW LOOK at every cut: {sheet}")
    if is_url(src) or not plan.get("keep"):
        shutil.rmtree(lookd, ignore_errors=True)
    return mp4


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--out-dir", default=str(TESTS_OUT_DIR))
    ap.add_argument("--look", action="store_true")
    a = ap.parse_args()
    plan = load_json(Path(a.plan))
    try:
        make(plan, Path(a.out_dir), a.look)
    except ValueError as err:
        print(err)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
