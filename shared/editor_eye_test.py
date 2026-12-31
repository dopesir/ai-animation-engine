"""Hides one fault at a time in good videos and asks editor_eye.py to find it. Good files must stay clean.

    python shared/editor_eye_test.py GOOD_VIDEO [GOOD_VIDEO ...]
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import editor_eye as E  # noqa: E402

SR = E.SR


def spoil(name, p, x, fps, cuts, r):
    p, x = p.copy(), x.copy()
    t = float(r.uniform(0.25, 0.75) * len(x) / SR)
    i, k = int(t * SR), int(t * fps)
    if name == "distorted":
        x = np.clip(x * 5, -0.8, 0.8)
    elif name == "one_side":
        x[:, 1] *= 0.15
    elif name == "click":
        x[i] += 0.8
    elif name == "hole":
        lv = np.array([np.sqrt((x[j:j + 2400] ** 2).mean()) for j in range(0, len(x) - 2400, 2400)])
        i = int(np.argsort(lv)[int(len(lv) * r.uniform(0.7, 0.95))]) * 2400
        x[i:i + int(0.07 * SR)] = 0
    elif name == "silence":
        x[i:i + int(1.2 * SR)] = 0
    elif name == "loudness_jump":
        mid = [c for c in cuts if 1.5 < c < len(x) / SR - 1.5]
        if not mid:
            return None
        i = int(r.choice(mid) * SR)
        x[i:] *= 0.1
    elif name == "black_flash":
        p[k:k + 2] = 0
    elif name == "foreign_frame":
        p[k] = 255 - p[k]
    elif name == "frozen":
        p[k:k + int(1.5 * fps)] = p[k]
    elif name == "stutter":
        for j in range(0, len(p) - 3, 3):
            p[j + 1] = p[j]
    elif name == "empty_edge":
        p[:, -16:] = 40
    elif name == "too_short_shot":
        p[k:k + int(0.17 * fps)] = np.roll(p[(k + len(p) // 2) % (len(p) - 6)], 40, 0)[None]
    return p, x


FAULTS = ["distorted", "one_side", "click", "hole", "silence", "loudness_jump", "black_flash", "foreign_frame", "frozen", "stutter", "empty_edge", "too_short_shot"]


def main():
    if not sys.argv[1:]:
        sys.exit("Name at least one good video, without one nothing is tested.\n" + __doc__)
    r = np.random.default_rng(4)
    hit, tried, noise = dict.fromkeys(FAULTS, 0), dict.fromkeys(FAULTS, 0), []
    for v in sys.argv[1:]:
        p, fps, x, ch = E.read(v)

        def kinds(p, x):
            a, cuts = E.picture_faults(p, fps)
            return {q[1] for q in a + E.sound_faults(x, ch, cuts)}, cuts
        clean, cuts = kinds(p, x)
        noise += [(os.path.basename(v), k) for k in clean]
        for name in FAULTS:
            if name in clean:
                continue
            for _ in range(3):
                s = spoil(name, p, x, fps, cuts, r)
                if s:
                    tried[name] += 1
                    hit[name] += name in kinds(*s)[0]
    for name in FAULTS:
        print(f"  {name:15s} found {hit[name]} of {tried[name]}")
    total, n = sum(hit.values()), sum(tried.values())
    print(f"found {total} of {n} hidden faults. Said about the good files: {noise or 'nothing'}")
    return 0 if total >= 0.8 * n and all(hit[k] for k in FAULTS if tried[k]) else 1


if __name__ == "__main__":
    sys.exit(main())
