"""WHICH OF THE TWO IS BETTER?  Did this one change help? (31 December 2026)

    python shared/sculpted/better.py FOLDER OLD.png NEW.png ["what was changed"]

Why: the points of `proof` wobble. The same three reel pictures got 5.7 to 6.8 on one day, and a try in which only the eyebrows had changed (1.6 % of the picture, clearly better) fell from 3.2 to 2.4.
Points say how far the way still is. Whether ONE step helped is said by two pictures side by side: two pairs of eyes, who know nothing of each other, see them in opposite order.
    both say the new one    KEEP the change and build the next try on it, whatever the points say
    both say the old one    TAKE IT BACK
    they do not agree       the change is too small to be seen: keep it only if it repaired the named fault, and take a bigger step next
It never says "passed": only `proof` does. The answer is kept in FOLDER/better.json.
"""
import hashlib
import json
import os
import random
import shutil
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import proof as P

SAME = .002                                                                     # less than this part of the picture changed: nothing to ask


def changed(a, b):
    """How much of the picture is different: 0 to 1."""
    x, y = (np.asarray(Image.open(p).convert("RGB").resize((270, 480)), float) for p in (a, b))
    return float((np.abs(x - y).max(2) > 12).mean())


def question(folder, old, new, k, turn):
    """The two pictures side by side as A and B, the second eyes get them the other way round, with one reel picture as the goal."""
    box = os.path.join(folder, "proof", f"pair{turn}"); shutil.rmtree(box, ignore_errors=True); os.makedirs(box)
    first = random.Random(k).random() < .5; first = first if turn == 1 else not first; who = {"A": "old" if first else "new", "B": "new" if first else "old"}
    ref = P.reference(folder); L = [(c, old if w == "old" else new) for c, w in who.items()] + ([("GOAL", ref[0])] if ref else []); w = min([1080] + [Image.open(p).width for _, p in L])
    for c, p in L:
        im = Image.open(p).convert("RGB"); im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(os.path.join(box, c + ".jpg"), quality=93)
    ans = os.path.join(folder, "proof", f"pair_answer{turn}.json")
    return who, ans, (f"Look at A.jpg and B.jpg in the folder {box}, each one big. Read nothing else in that folder or beside it. " + ("GOAL.jpg shows the quality it should reach; the person in it may be another one. " if ref else "")
                      + "A and B are two tries of the same picture. You are a strict art director with a trained eye for 3D films. Which one is better as a picture, or are they equally good? Do not guess which is newer. Go through material, light, shapes, hair, eyes and feeling, and look at the places where they differ. "
                      f'(Question {k}, eyes {turn}.) Write only this JSON to {ans}: {{"better": "A" or "B" or "same", "why": "what is better, and where in the picture", "worse": "what this better one does worse than the other, or nothing"}}')


def verdict(said):
    """said: what the pairs of eyes chose, 'old', 'new' or 'same' -> keep, back or unclear"""
    return "keep" if set(said) == {"new"} else "back" if set(said) == {"old"} else "unclear"


def better(folder, old, new, what=""):
    part = changed(old, new)
    if part < SAME:
        print(f"Only {part:.2%} of the picture changed: nobody can see that. Look whether the change was built in at all."); return "nothing"
    k = hashlib.sha1(open(old, "rb").read() + open(new, "rb").read()).hexdigest()[:10]; said, words = [], []
    for turn in (1, 2):
        who, ans, text = question(folder, old, new, k, turn); a = P.ask()(os.path.basename(folder), f"Which is better, eyes {turn}", text, ans)
        if a is None:
            print("better: nobody has answered yet" + (" for the second eyes" if turn == 2 else "") + ". Let somebody who did not make it answer, then the same command again."); return None
        c = str(a.get("better", "")).strip().upper()
        if c not in ("A", "B", "SAME"):
            print(f'better: the answer in {ans} has to say "A", "B" or "same".'); return None
        said.append(who.get(c, "same")); words.append({"eyes": turn, "says": said[-1], "why": a.get("why", ""), "worse": a.get("worse", "")})
    v = verdict(said); p = os.path.join(folder, "better.json"); L = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []
    L = [x for x in L if x["key"] != k] + [{"key": k, "old": os.path.basename(old), "new": os.path.basename(new), "what": what, "changed": round(part, 4), "verdict": v, "eyes": words}]
    json.dump(L, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print({"keep": "THE NEW ONE IS BETTER: keep it, the next try is built on it, whatever the points say.", "back": "THE OLD ONE IS BETTER: take the change back.",
           "unclear": "NOT CLEAR: the eyes do not agree. Keep it only if it repaired the named fault, and take a bigger step next."}[v])
    for x in words:
        print(f"  eyes {x['eyes']} ({x['says']}): {x['why']} | worse: {x['worse']}")
    return v


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    better(os.path.abspath(sys.argv[1]), *sys.argv[2:5])
