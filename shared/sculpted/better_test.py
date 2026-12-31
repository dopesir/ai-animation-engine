"""Does `better` tell a step forward from a step back? python shared/sculpted/better_test.py (a second, no Blender, no AI)"""
import json
import os
import sys
import tempfile

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import better as B


def main():
    ok = []; d = tempfile.mkdtemp(); g = np.random.default_rng(1).integers(0, 255, (480, 270, 3)).astype(np.uint8); old, new, twin = (os.path.join(d, n) for n in ("old.png", "new.png", "twin.png"))
    h = g.copy(); h[100:200, 50:200] = 255 - h[100:200, 50:200]; Image.fromarray(g).save(old); Image.fromarray(h).save(new); Image.fromarray(g).save(twin)
    os.makedirs(os.path.join(d, "reference")); Image.fromarray(g[:, ::-1]).save(os.path.join(d, "reference", "00.png"))
    seen = []

    def eyes(choose):
        """Eyes that really look at the files and not at the letters: they find the new picture by its content."""
        def f(name, title, text, ans):
            box = os.path.join(d, "proof", "pair" + title[-1]); pics = {c: np.asarray(Image.open(os.path.join(box, c + ".jpg")).convert("RGB"), float) for c in "AB"}
            is_new = min("AB", key=lambda c: np.abs(pics[c] - h).mean()); seen.append(is_new); c = choose(is_new, "B" if is_new == "A" else "A", title[-1])
            return None if c is None else {"better": c, "why": "x", "worse": "nothing"}
        B.P.ask = lambda: f
    eyes(lambda n, o, t: n); ok.append(("both choose the new one", B.better(d, old, new, "brows") == "keep"))
    ok.append(("the two eyes get the opposite order", len(seen) == 2 and seen[0] != seen[1]))
    eyes(lambda n, o, t: o); ok.append(("both choose the old one", B.better(d, old, new) == "back"))
    eyes(lambda n, o, t: "A"); ok.append(("somebody who always says A decides nothing", B.better(d, old, new) == "unclear"))
    eyes(lambda n, o, t: "same"); ok.append(("equally good is not clear", B.better(d, old, new) == "unclear"))
    eyes(lambda n, o, t: n if t == "1" else None); ok.append(("half an answer is no answer", B.better(d, old, new) is None))
    eyes(lambda n, o, t: "maybe"); ok.append(("a strange answer is refused", B.better(d, old, new) is None))
    ok.append(("the same picture is not asked about", B.better(d, old, twin) == "nothing"))
    L = json.load(open(os.path.join(d, "better.json"), encoding="utf-8")); ok.append(("one pair stands in the book once", len(L) == 1))
    for n, good in ok:
        print("PASS" if good else "FAIL", n)
    print("better_test:", "all good" if all(g for _, g in ok) else "NOT good"); return 0 if all(g for _, g in ok) else 1


if __name__ == "__main__":
    sys.exit(main())
