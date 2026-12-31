"""Does the acting hold up? Mouth against voice, sliding feet, stiff bodies, eyes that never blink.

    python shared/acting_check.py VIDEO          (reads VIDEO_acting.json, writes VIDEO_acting_check.json; exit 0 = passed)

Pictures alone cannot tell where a drawn mouth or foot is, so the engine writes it down while it draws. One value per
picture, positions in pixels of the finished video, null when the person is not in the picture:

    {"fps": 30, "people": {"owen": {
        "height": 900,                                  body height in pixels
        "mouth": [0.0, 0.3, ...],                       0 closed, 1 wide open: what was really DRAWN
        "mouth_box": [[x, y, w, h], null, ...],
        "feet": {"left": [[x, y, planted], ...], "right": ...},      planted: 1 while it stands on the floor
        "points": {"head": [[x, y], ...], "hand_left": ..., "hand_right": ..., "hip": ...},
        "blinks": [1.2, 4.0]}},                         seconds
     "lines": [{"who": "owen", "start": 0.25, "end": 3.01}],      add "offscreen": true when the speaker is hidden on purpose
     "camera_still": [true, ...],                        false while the camera moves or on a new shot: feet are not judged then
     "shots": ["s01", ...],                              name of the shot in every picture
     "by_hands": [[[thing, x, y, hand, hx, hy, size], ...], ...]}   per picture: every solid thing that is near a hand but NOT in its grip, places without
                                                         the camera, size of the hand (1 = 120 high). The paper theatre writes this by itself.

     "figures": [{"theo": {"size": 460, "body": [x, y], "head": [x, y], "hands": [[x, y], ...]}, "~shadow": [[x, y], ...]}, ...]
                                                         per picture: EVERY figure whose eyes are in the picture, also without a line, places without
                                                         the camera, size = body height. The paper theatre writes this by itself.

The values must come from the drawing code itself. The check compares them with the real picture and the real sound,
so invented numbers are found. A video without any person in it: {"fps": 30, "people": {}, "no_people": "why"}.
"""
import json
import os
import subprocess
import sys

import numpy as np

LAG, FIT = 0.10, 0.45          # seconds the mouth may be early or late; how well opening must follow the voice (0-1)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def voice(path, fps):
    """How strong the voice is in each picture (speech band only, so music and low effects count less)."""
    y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                     capture_output=True, creationflags=NO_WINDOW).stdout, np.float32)
    if len(y) < 16000:
        return np.zeros(0)
    f = np.fft.rfft(y)
    q = np.fft.rfftfreq(len(y), 1 / 16000)
    f[(q < 250) | (q > 3500)] = 0
    y, h = np.fft.irfft(f, len(y)), 16000 / fps
    return np.array([np.log(np.sqrt((y[int(i * h):int((i + 1) * h)] ** 2).mean() + 1e-12) + .003) for i in range(int(len(y) / h))])


def follow(a, b, far):
    """(how many pictures a is later than b, how well they fit at that shift)."""
    best = (0, -1.0)
    for k in sorted(range(-far, far + 1), key=abs):
        x, z = a[max(0, k):len(a) + min(0, k)], b[max(0, -k):len(b) + min(0, -k)]
        n = min(len(x), len(z))
        if n > 8 and np.std(x[:n]) > 1e-6 and np.std(z[:n]) > 1e-6:
            c = float(np.corrcoef(x[:n], z[:n])[0, 1])
            if c > best[1] + .01:
                best = (k, c)
    return best


def grey(path, w):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                       capture_output=True, text=True, creationflags=NO_WINDOW).stdout.strip().split(",")
    W, H = int(r[0]), int(r[1])
    h = int(round(H * w / W / 2) * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-an", "-vf", f"scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, creationflags=NO_WINDOW).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.int16), w / W


def track(rows, n, size):
    """List with gaps -> numbers, gaps as nan, exactly n long."""
    out = np.full((n, size), np.nan)
    for i, r in enumerate((rows or [])[:n]):
        if r is not None:
            out[i] = r
    return out


def longest(mask):
    best = run = end = 0
    for i, m in enumerate(mask):
        run = run + 1 if m else 0
        if run > best:
            best, end = run, i + 1
    return best, end - best


def not_held(d):
    """Things that travel with a hand without being in its grip: they lie in front of it or float beside it (27 Dec, wine glasses in episode 2)."""
    out, rows, shots, fps = [], d.get("by_hands") or [], d.get("shots") or [], d["fps"]
    start = 0
    for i in range(1, len(rows) + 1):
        if i < len(rows) and shots[i:i + 1] == shots[start:start + 1]:
            continue
        tracks = []                                                # one per thing and hand; two equal glasses stay two tracks
        for f in range(start, i):
            for thing, x, y, hand, hx, hy, s in rows[f]:
                q = min((q for q in tracks if q["key"] == (thing, hand) and q["f"][-1] < f and f - q["f"][-1] < 6),
                        key=lambda q: np.hypot(q["p"][-1][0] - x, q["p"][-1][1] - y), default=None)
                if q is None or np.hypot(q["p"][-1][0] - x, q["p"][-1][1] - y) > 90 * s:
                    q = {"key": (thing, hand), "f": [], "p": [], "s": s}
                    tracks.append(q)
                q["f"].append(f)
                q["p"].append((x, y, hx, hy))
        for q in tracks:
            p, s = np.array(q["p"], float), q["s"]
            if len(p) < .3 * fps:
                continue
            a, b = p[:, :2] - p[0, :2], p[:, 2:] - p[0, 2:]
            marked = q["key"][0].startswith("!")                   # data-thing="lantern": always a thing somebody holds, also when he stands still
            if not marked and (np.hypot(*a.T).max() < 12 * s or np.hypot(*b.T).max() < 14 * s):
                continue                                           # it stands, or the hand does nothing
            u, v = np.diff(p[:, :2], axis=0).ravel(), np.diff(p[:, 2:], axis=0).ravel()
            same = float((u * v).sum() / max(1e-6, np.sqrt((u ** 2).sum() * (v ** 2).sum())))
            # The other way it goes wrong: the thing never follows the leaning body, but it moves in the air and stays at this hand for the whole shot.
            stays = len(p) >= .5 * fps and np.hypot(*(p[:, :2] - p[:, 2:]).T).max() < 110 * s and len(p) > .6 * (i - start)
            if marked or same > .6 or stays:
                out.append({"t": round(q["f"][0] / fps, 2), "fault": "not_held", "what": f"{q['key'][1].split('_')[0]}: a thing travels with the hand for {len(p) / fps:.1f} s but the hand does not hold it "
                            f"(it lies in front of the hand, floats beside it or slides by itself). Put it INTO the hand: hand: 'grip', item: ... in the pose. Only cloth may lie over a hand: data-soft=\"handkerchief\""})
        start = i
    seen, best = set(), []
    for q in sorted(out, key=lambda q: q["t"]):                    # one line per shot and person is enough
        k = (shots[int(round(q["t"] * fps))] if shots else 0, q["what"].split(":")[0])
        if k not in seen:
            seen.add(k)
            best.append(q)
    return best


ACT = 0.10                     # body heights a hand, the head or the body must go in 0.4 s, by somebody, every 2 s


def nobody_acts(d):
    """Shots in which nobody does anything. 28 Dec 2026: the scene the user chose as the standard has .12 or more in every second, the shots the
    reviewer called frozen .02 to .09, and no check saw them: figures without a line were not written down, and a moving camera switched the others off."""
    fps, figs, out = d["fps"], d.get("figures"), []
    n = len(figs) if figs else max((len(p.get("mouth") or []) for p in d["people"].values()), default=0)
    shots = d.get("shots") or ["film"] * n
    n = min(n, len(shots))
    if not n:
        return out
    if not figs:                                               # other engines: the points of the people, against their own hip
        figs = [{} for _ in range(n)]
        for who, p in d["people"].items():
            pts, size = p.get("points") or {}, float(p.get("height") or 0)
            if not size or not all(pts.get(k) for k in ("head", "hip")):
                continue
            for i in range(n):
                at = {k: (v[i] if i < len(v) else None) for k, v in pts.items()}
                if at["head"] and at["hip"]:
                    figs[i][who] = {"size": size, "body": at["hip"], "head": at["head"], "hands": [at.get("hand_left"), at.get("hand_right")]}
        talk = np.zeros(n, bool)                               # there a thing may be what the shot is about: only a speaker is judged
        for ln in d["lines"]:
            if not ln.get("offscreen"):
                talk[max(0, int(ln["start"] * fps)):int(ln["end"] * fps) + 1] = True
    else:
        talk = np.ones(n, bool)

    def way(a, b):
        """How far the strongest point of anybody goes from picture a to picture b; a shadow that acts counts too."""
        best = 0.0
        for who, p in a.items():
            q = b.get(who)
            if not q:
                continue
            if who == "~shadow":
                if len(p) == len(q):
                    best = max(best, 5 * float(np.hypot(*(np.array(p, float) - np.array(q, float)).T).max()) / 850)
                else:
                    best = 1.0
                continue
            own = lambda f, v: np.array(v, float) - np.array(f["body"], float)
            pairs = [(p["head"], q["head"])] + (list(zip(p["hands"], q["hands"])) if len(p["hands"]) == len(q["hands"]) else [])
            go = [np.hypot(*(own(q, v) - own(p, u))) for u, v in pairs if u and v] + ([np.hypot(*np.subtract(q["body"], p["body"]))] if d.get("figures") else [])
            best = max(best, float(max(go, default=0)) / max(1.0, p["size"]))
        return best
    fast, slow = max(1, round(.4 * fps)), max(2, round(1.2 * fps))
    lim = [0] + [i for i in range(1, n) if shots[i] != shots[i - 1]] + [n]
    for a, b in zip(lim, lim[1:]):
        w = min(b - a, round(2 * fps))
        if w < 1.5 * fps:
            continue
        quick = [way(figs[i], figs[i + fast]) if i + fast < b else 0.0 for i in range(a, b)]
        long = [way(figs[i], figs[i + slow]) / 2 if i + slow < b else 0.0 for i in range(a, b)]      # a slow, big movement is acting too
        for s in range(a, b - w + 1, max(1, round(fps / 5))):
            here = [any(k != "~shadow" for k in figs[i]) for i in range(s, s + w)]
            if np.mean(here) < .8 or talk[s:s + w].mean() < .8:
                continue
            top = max(quick[s - a:s - a + w - fast] + long[s - a:max(s - a, s - a + w - slow)] or [0.0])
            if top < ACT:
                who = ", ".join(sorted({k for i in range(s, s + w) for k in figs[i] if k != "~shadow"}))
                out.append({"t": round(s / fps, 2), "fault": "nobody_acts", "what": f"shot {shots[a]}: for {w / fps:.1f} s nobody does anything ({who}; the biggest movement is {top:.0%} of "
                            f"the body height, needs {ACT:.0%}). Give one of them an action that shows the words: reach, pull back, turn away, point, grab"})
                break
    return out


def judge(d, sound, pic=None, scale=1.0):
    """Returns the list of faults. d = the acting file, sound = voice(), pic = small grey pictures of the video."""
    fps, out = d["fps"], []
    say = lambda t, kind, what: out.append({"t": round(float(t), 2), "fault": kind, "what": what})
    n = max((len(p.get("mouth") or []) for p in d["people"].values()), default=0)
    if not n or not d.get("lines"):
        return [{"t": 0, "fault": "no_data", "what": "no mouth values or no lines written by the engine"}]
    if pic is not None and abs(len(pic) - n) > fps * .25:
        say(0, "no_data", f"{n} values for {len(pic)} pictures: this file belongs to another version of the video")
    still = np.array((d.get("camera_still") or [True] * n)[:n] + [False] * max(0, n - len(d.get("camera_still") or [True] * n)))
    for ln in d["lines"]:                                          # 24 Dec: two of six speakers were in no list, so nobody checked them
        if ln["who"] not in d["people"] and not ln.get("offscreen"):
            say(ln["start"], "speaker_not_seen", f"{ln['who']} speaks, but the engine wrote nothing about this person (hidden on purpose: \"offscreen\": true in the line)")
    for who, p in d["people"].items():
        m = track([None if v is None else [v] for v in p.get("mouth") or []], n, 1)[:, 0]
        size = float(p.get("height") or 0)
        seen = ~np.isnan(m)
        mine = np.zeros(n, bool)
        for ln in (x for x in d["lines"] if x["who"] == who):
            a, b = max(0, int(ln["start"] * fps)), min(n, int(ln["end"] * fps) + 1)
            mine[max(0, a - 2):b + 3] = True
            ok = seen[a:b]
            a, b = max(0, a - fps // 3), min(n, b + fps // 3, len(sound))
            while a < b and not seen[a]:                           # 27 Dec: a cut in the middle of a sentence. The voice goes on, the mouth is not in the picture: only pictures with the mouth count
                a += 1
            while b > a and not seen[b - 1]:
                b -= 1
            if not len(ok) or ok.mean() < .6:                                     # speaks outside the picture: only when it is meant so
                if not ln.get("offscreen"):
                    say(ln["start"], "speaker_not_seen", f"{who} speaks, but no mouth was written down: not in the picture, or the engine forgot it (hidden on purpose: \"offscreen\": true in the line)")
                continue
            lag, fit = follow(np.nan_to_num(m[a:b]), sound[a:b], int(.4 * fps))
            if fit < FIT:
                say(ln["start"], "mouth_not_the_words", f"{who}: the mouth does not follow the voice (fit {fit:.2f}, needs {FIT})")
            elif abs(lag) / fps > LAG:
                say(ln["start"], "mouth_off", f"{who}: the mouth is {abs(lag) / fps:.2f} s too {'late' if lag > 0 else 'early'}")
        if pic is not None and seen.any():                         # 24 Dec: a clip passed with the face at the edge
            H_, W_ = pic.shape[1] / scale, pic.shape[2] / scale
            bx = track(p.get("mouth_box"), n, 4)
            hd = track((p.get("points") or {}).get("head") or [], n, 2)
            cx, cy = (bx[:, 0] + bx[:, 2] / 2) / W_, (bx[:, 1] + bx[:, 3] / 2) / H_
            with np.errstate(invalid="ignore"):
                cut = mine & seen & ((cx < .06) | (cx > .94) | (cy < .06) | (cy > .94) | (hd[:, 1] < 0) | (hd[:, 0] < .03 * W_) | (hd[:, 0] > .97 * W_))
            r, a = longest(cut)
            if r > .4 * fps:
                say(a / fps, "face_cut_off", f"{who}: the face is cut off or at the very edge for {r / fps:.1f} s while speaking")
        r, a = longest(seen & ~mine & (np.nan_to_num(m) > .25))
        if r > .35 * fps:
            say(a / fps, "mouth_open_in_silence", f"{who}: mouth open for {r / fps:.1f} s without speaking")
        # is the mouth in the picture the mouth in the file?
        box = track(p.get("mouth_box"), n, 4)
        if pic is not None and seen.any() and any(x["who"] == who for x in d["lines"]):     # 27 Dec: a figure without a single line (narrator film) has no words to prove; an open mouth is still found above
            k = min(n, len(pic))
            move, want, held = [], [], []
            for i in range(1, k):
                if still[i] and still[i - 1] and mine[i] and not np.isnan(box[i]).any() and not np.isnan(box[i - 1]).any():
                    x, y, w, h = (box[i] * scale).round().astype(int)
                    c = pic[i, max(0, y):y + max(2, h), max(0, x):x + max(2, w)]
                    e = pic[i - 1, max(0, y):y + max(2, h), max(0, x):x + max(2, w)]
                    # only pictures where something changes: with held poses head and mouth step together, and that alone is no proof
                    if c.size and c.shape == e.shape and (m[i] != m[i - 1] or (box[i] != box[i - 1]).any()):
                        move.append(float(np.abs(c - e).mean()))
                        want.append(abs(m[i] - m[i - 1]))
                        if want[-1] > .08 and np.abs(box[i] - box[i - 1]).max() * scale < .05:
                            held.append(move[-1])                 # head exactly still: whatever changes here is the mouth itself
            big, none = [v for v, w in zip(move, want) if w > .08], [v for v, w in zip(move, want) if w < .03]
            clear = len(big) > 5 and len(none) > 5 and np.mean(big) > 2.2 * max(.5, np.mean(none))      # picture changes much more when the mouth moves
            clear = clear or (len(held) >= 6 and np.median(held) > 4)
            if len(move) < 10:
                say(0, "no_data", f"{who}: no usable mouth_box, so nobody can prove the drawn mouth moves")
            elif not clear and np.std(want) > 1e-6 and (np.std(move) < 1e-6 or np.corrcoef(move, want)[0, 1] < .2):
                say(0, "mouth_not_drawn", f"{who}: the file says the mouth moves, the picture does not show it")
        if not size:
            say(0, "no_data", f"{who}: body height missing")
            continue
        for foot, rows in (p.get("feet") or {}).items():
            f = track(rows, n, 3)
            on = np.nan_to_num(f[:, 2]) > .5
            i = 0
            while i < n:
                if not (on[i] and still[i]):
                    i += 1
                    continue
                j = i
                while j + 1 < n and on[j + 1] and still[j + 1]:
                    j += 1
                gone = np.hypot(*(f[i:j + 1, :2] - np.median(f[i:j + 1, :2], axis=0)).T)
                if j > i and gone.max() > .012 * size:
                    say((i + int(gone.argmax())) / fps, "foot_slides", f"{who}: the {foot} foot moves {gone.max() / size:.1%} of the body height while it stands")
                i = j + 1
        pts = [track(r, n, 2) for r in (p.get("points") or {}).values()]
        if len(pts) < 3:
            say(0, "no_data", f"{who}: write at least head, both hands and hip")
            continue

        def alive(a, b):                                           # largest way any body point goes inside a..b, in body heights
            return max((float(np.nanmax(np.hypot(*(q[a:b] - q[a]).T))) if not np.isnan(q[a:b]).all() and not np.isnan(q[a]).any() else 0) for q in pts) / size
        there = ~np.isnan(np.stack([q[:, 0] for q in pts])).all(0)
        for need, win, only, kind, what in ((.02, 1.0, mine, "stiff_speaker", "speaks for a second and hardly moves"), (.004, 2.0, there, "frozen_body", "stands completely still for 2 s")):
            w = int(win * fps)
            for a in range(0, n - w, max(1, fps // 5)):
                if only[a:a + w].all() and there[a:a + w].all() and still[a:a + w].all() and alive(a, a + w) < need:
                    say(a / fps, kind, f"{who} {what}")
                    break
        t, last = int(there.sum()), 0.0
        if t > 5 * fps:
            ts = [0.0, *sorted(p.get("blinks") or []), n / fps]
            gap, last = max((b - a, a) for a, b in zip(ts, ts[1:]))
            if gap > 6:
                say(last, "never_blinks", f"{who}: {gap:.1f} s without a blink")
    return sorted(out + nobody_acts(d), key=lambda x: x["t"])


def check(video):
    stem = os.path.splitext(video)[0]
    try:
        with open(stem + "_acting.json", encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return {"video": os.path.basename(video), "passed": False, "faults": [{"t": 0, "fault": "no_data", "what": "the engine wrote no _acting.json"}]}
    if not d.get("people") and len(str(d.get("no_people") or "")) > 9:
        return {"video": os.path.basename(video), "passed": True, "faults": [], "no_people": d["no_people"]}
    pic, scale = grey(video, 480)
    faults = sorted(judge(d, voice(video, d["fps"]), pic, scale) + not_held(d), key=lambda q: q["t"])
    return {"video": os.path.basename(video), "passed": not faults, "faults": faults}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    r = check(sys.argv[1])
    with open(os.path.splitext(sys.argv[1])[0] + "_acting_check.json", "w", encoding="utf-8") as f:
        json.dump(r, f, indent=1)
    print("PASS" if r["passed"] else "FAULTS", r["video"])
    for q in r["faults"][:20]:
        print(f"  {q['t']:6.2f} s  {q['fault']}: {q['what']}")
    return 0 if r["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
