"""What a professional editor would hear and see at once: finds faults in the finished file and says where.

    python shared/editor_eye.py VIDEO [VIDEO ...]      writes NAME_editor.json next to each, exit 1 when a fault is found

For clips and for animation (Brief 18). It measures only. Whether a piece is good is for shared/fresh_review.py.
A fault somebody points out later becomes a new function here, with a spoiled file in editor_eye_test.py that must fail.
"""
import json
import os
import subprocess
import sys

import numpy as np

SR = 48000
W, H = 160, 160


def db(x):
    return 20 * np.log10(np.maximum(x, 1e-6))


def read(video):
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", video],
                                     capture_output=True, text=True, encoding="utf-8").stdout)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    n, d = map(int, v["avg_frame_rate"].split("/"))
    raw = subprocess.Popen(["ffmpeg", "-v", "error", "-i", video, "-an", "-vf", f"scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    snd = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    pic = np.frombuffer(raw.stdout.read(), np.uint8)
    raw.wait()
    channels = next((s.get("channels", 2) for s in info["streams"] if s["codec_type"] == "audio"), 0)
    return pic[: len(pic) // (W * H) * W * H].reshape(-1, H, W), n / max(1, d), np.frombuffer(snd, np.float32).reshape(-1, 2), channels


def runs(flags):
    """[(start, length)] of each stretch of True."""
    f = np.concatenate([[0], np.asarray(flags, np.int8), [0]])
    e = np.flatnonzero(np.diff(f))
    return [(int(a), int(b - a)) for a, b in zip(e[::2], e[1::2])]


def sound_faults(x, channels, cuts):
    out = []
    if len(x) < SR:
        return [(0.0, "no_sound", "there is no sound")]
    mono = x.mean(1)
    peak = float(np.abs(x).max())
    # Flat tops: several samples in a row stuck at the same extreme value.
    top = (np.abs(x[:, 0]) > 0.97 * peak) & (np.abs(np.diff(x[:, 0], prepend=0)) < 1e-3)
    flat = [r for r in runs(top) if r[1] >= 4]
    if len(flat) > 12:
        out.append((flat[0][0] / SR, "distorted", f"the sound is cut off at the top in {len(flat)} places"))
    left, right = db(np.sqrt((x[:, 0] ** 2).mean())), db(np.sqrt((x[:, 1] ** 2).mean()))
    if channels == 2 and abs(left - right) > 9:
        out.append((0.0, "one_side", f"{'right' if left > right else 'left'} side is {abs(left - right):.0f} dB quieter"))
    # A click: a jump between two samples far above what the sound around it does.
    d = np.abs(np.diff(mono, 2))
    n = SR // 100
    k = len(d) // n
    block = d[: k * n].reshape(k, n)
    typical = np.sort(block, 1)[:, int(n * 0.9)]
    around = np.maximum.reduce([np.roll(typical, 1), typical, np.roll(typical, -1)])
    for i in np.flatnonzero((block.max(1) > 0.12) & (block.max(1) > 14 * around + 0.02)):
        out.append((i * n / SR, "click", "a click or pop"))
    # Holes: the sound falls to nothing and comes back, faster than anything natural does.
    m = SR // 200
    lv = db(np.sqrt((mono[: len(mono) // m * m].reshape(-1, m) ** 2).mean(1)))
    usual = float(np.percentile(lv, 50))
    for a, ln in runs(lv < -75):
        t, s = a * m / SR, ln * m / SR
        if a < 4 or a + ln > len(lv) - 4:
            continue
        if s >= 0.8:
            out.append((t, "silence", f"{s:.1f} s of complete silence"))
        elif s >= 0.02 and lv[a - 3:a].max() > usual - 15 and lv[a + ln:a + ln + 3].max() > usual - 15:
            out.append((t, "hole", f"the sound drops out for {s * 1000:.0f} ms"))
    # Loudness that jumps at a picture cut: two pieces mixed differently.
    q = SR // 10
    lq = db(np.sqrt((mono[: len(mono) // q * q].reshape(-1, q) ** 2).mean(1)))
    for c in cuts:
        i = int(round(c * 10))
        if 12 <= i <= len(lq) - 12:
            # A shout lifts only the loud part. Another mix lifts the quiet background by as much.
            loud, quiet = (np.percentile(lq[i:i + 25], w) - np.percentile(lq[max(0, i - 25):i], w) for w in (80, 20))
            if abs(loud) > 16 or (loud * quiet > 0 and min(abs(loud), abs(quiet)) > 12):
                out.append((c, "loudness_jump", f"the sound jumps {abs(loud):.0f} dB at the cut"))
    return out


def picture_faults(p, fps, on_twos=False):
    """on_twos: drawn on purpose with every picture shown twice (stop-motion feel). Then only uneven repeats are a stutter."""
    out = []
    f = p.astype(np.int16)
    mean = f.mean((1, 2))
    step = np.abs(np.diff(f, axis=0)).mean((1, 2))
    dark = np.percentile(f, 99.5, axis=(1, 2)) < 45      # really black: no light spot left (a dark game scene is not a fault)
    for a, ln in runs((mean < 12) & dark):
        if 0 < a and a + ln < len(f) and ln <= 0.4 * fps:
            out.append((a / fps, "black_flash", f"{ln} black frame(s)"))
    # One to three foreign frames: the picture jumps away and straight back.
    for ln in (1, 2, 3):
        if len(f) > ln + 2:
            back = np.abs(f[ln + 1:] - f[: -ln - 1]).mean((1, 2))
            away = np.minimum(step[: len(back)], step[ln: ln + len(back)])
            for i in np.flatnonzero((away > 18) & (back < 0.3 * away)):
                if mean[i + 1] >= 12:
                    out.append(((i + 1) / fps, "foreign_frame", f"{ln} frame(s) of another picture"))
    for a, ln in runs(step < 0.05):
        if ln >= 1.0 * fps:
            out.append((a / fps, "frozen", f"the picture stands still for {ln / fps:.1f} s"))
    # Stutter: in moving parts, every second or third frame is a copy of the one before.
    same = step < 0.05
    w = int(fps)
    for a in range(0, max(1, len(step) - w), w):
        s, moving = same[a:a + w], step[a:a + w]
        r = [ln for _, ln in runs(s)]
        if len(r) >= 0.2 * w and max(r) <= 4 and np.percentile(moving, 90) > 1.5:
            at = np.flatnonzero(s)
            if on_twos and max(r) == 1 and max(np.mean(at % 2 == 0), np.mean(at % 2 == 1)) >= 0.9:
                continue
            out.append((a / fps, "stutter", f"{int(s.sum())} of {w} frames are repeats"))
    # An empty edge: a black bar anywhere, or a bottom strip that stays one flat colour. A plain sky at the top is fine.
    if step.mean() > 0.5:
        for name, strip in (("top", f[:, :12]), ("bottom", f[:, -12:]), ("left", f[:, :, :12]), ("right", f[:, :, -12:])):
            if np.percentile(strip.std((1, 2)), 90) < 1.2 and (name == "bottom" or np.median(strip) < 20):
                out.append((0.0, "empty_edge", f"nothing but one colour along the {name} edge"))
    cuts = [(i + 1) / fps for i in np.flatnonzero(step > 22) if step[max(0, i - 3):i].max(initial=0) < 0.6 * step[i]]
    short = [(a, b) for a, b in zip(cuts, cuts[1:]) if b - a < 0.2]
    for a, b in short:
        out.append((a, "too_short_shot", f"a shot of only {b - a:.2f} s"))
    return out, cuts


def look(video):
    p, fps, x, ch = read(video)
    try:  # the drawing engine says in VIDEO_acting.json that it draws on twos; the repeats must then really be even
        with open(os.path.splitext(video)[0] + "_acting.json", encoding="utf-8") as f:
            twos = bool(json.load(f).get("on_twos"))
    except (OSError, ValueError):
        twos = False
    pf, cuts = picture_faults(p, fps, twos)
    try:  # a clip from the clip engine: its planned cuts are known, an explosion in the game is not a cut
        with open(os.path.splitext(video)[0] + "_meta.json", encoding="utf-8") as f:
            meta = json.load(f)
        plan = [s["t"] for s in meta["shots_out"]]
        if meta.get("kind") == "edit":  # white hits of one to three pictures are the point of an edit; check_edit.py limits them
            pf = [q for q in pf if q[1] != "foreign_frame"]
            cuts = plan  # a flash in the game is not a cut
        pf = [q for q in pf if q[1] != "too_short_shot"]
        pf += [(a, "too_short_shot", f"a shot of only {b - a:.2f} s") for a, b in zip(plan, plan[1:] + [len(p) / fps]) if b - a < 0.3]
    except (OSError, ValueError, KeyError):
        pass
    sf = sound_faults(x, ch, cuts)
    dur_p, dur_s = len(p) / fps, len(x) / SR
    if abs(dur_p - dur_s) > 0.25:
        pf.append((min(dur_p, dur_s), "ends_differ", f"picture {dur_p:.2f} s, sound {dur_s:.2f} s"))
    seen, faults = {}, []
    for t, kind, what in sorted(pf + sf):
        if kind in seen and t - seen[kind] < 0.5:
            continue
        seen[kind] = t
        faults.append({"t": round(t, 2), "fault": kind, "what": what})
    return {"video": os.path.basename(video), "passed": not faults, "faults": faults, "cuts": [round(c, 2) for c in cuts]}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    bad = False
    for v in sys.argv[1:]:
        r = look(v)
        with open(os.path.splitext(v)[0] + "_editor.json", "w", encoding="utf-8") as f:
            json.dump(r, f, indent=1)
        print("PASS" if r["passed"] else "FAULTS", r["video"])
        for q in r["faults"][:15]:
            print(f"  {q['t']:7.2f} s  {q['fault']}: {q['what']}")
        bad |= not r["passed"]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
