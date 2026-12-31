"""improve.py: does it find the shots, refuse lazy answers, tell the plan, and compare without telling which film is new?  python shared/improve_test.py"""
import io
import json
import os
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import improve as I


def film(to, second):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=540x960:d=3:r=24", "-f", "lavfi", "-i", f"color={second}:s=540x960:d=3:r=24", "-filter_complex", "[0][1]concat=n=2", "-pix_fmt", "yuv420p", to], check=True)


def quiet(f, *a):
    s = io.StringIO()
    with redirect_stdout(s):
        r = f(*a)
    return r, s.getvalue()


ok = lambda name, x: (print("PASS" if x else "FAIL", name), x)[1]
good = True
with tempfile.TemporaryDirectory() as d:
    old, new = os.path.join(d, "old.mp4"), os.path.join(d, "new.mp4"); film(old, "navy"); film(new, "orange")
    ts, cuts, facts = I.moments(old, 6.0)
    good &= ok("the cut at second 3 is found", any(abs(c - 3) < .3 for c in cuts) and any(t < 3 for t in ts) and any(t > 3 for t in ts))
    good &= ok("a picture that stands still is measured", any("still" in f for f in facts))
    row = {k: "ok" for k in I.LOOK}; fault = {"second": "3 - 6", "what": "only a blue wall", "cause": "nothing was drawn", "repair": "draw the shop", "check": "the shop is there"}
    full = {"moments": [{"second": t, **row} for t in ts], "keep": ["the colours"], "broken": [fault], "weak": [], "story_complete": False}
    good &= ok("a full answer counts", not I.bad_answer(full, len(ts)))
    good &= ok("lazy answers do not", all(I.bad_answer(x, len(ts)) for x in (None, {}, {**full, "moments": full["moments"][:1]}, {**full, "broken": []}, {**full, "broken": [{"what": "ugly"}]}, {**full, "keep": []})))
    r, out = quiet(I.look, old, "", True); q = os.path.join(d, "improve", I.digest(old))
    good &= ok("without an answer it goes no further", r == 2 and "LOOK YOURSELF" in out)
    json.dump(full, open(os.path.join(q, "answer.json"), "w")); r, out = quiet(I.look, old, "", True)
    good &= ok("mistake, repair, missing end and the person are named", r == 0 and all(x in out for x in ("only a blue wall", "draw the shop", "THE STORY HAS NO END", "tell the person", "Only you have looked")))
    r, out = quiet(I.after, old, old, "nothing"); good &= ok("the same film is no improvement", r == 1)

    votes = []
    def stranger(better):                                    # looks at the pictures, as a real one would: the new film has an orange wall
        def answer(film_, title, text, ans, own):
            box = os.path.dirname(ans); turn = os.path.basename(ans)[7]
            red = {t: max(I.np.asarray(I.Image.open(os.path.join(box, f)).convert("RGB")).reshape(-1, 3).mean(0)[0] for f in os.listdir(box) if f.startswith(f"{turn}_{t}_") and "whole" not in f) for t in "AB"}
            n = max(red, key=red.get); votes.append(n); assert "new" not in text.replace("newer", ""), "the question gives it away"
            return {"better": n if better(turn) else "AB".replace(n, ""), "why": "the wall", "worse_in_the_better_one": "", "still_broken_in_A": [], "still_broken_in_B": []}
        return answer
    I.own_or_ask = stranger(lambda t: True); r, out = quiet(I.after, new, old, "a wall"); good &= ok("both for the new one: better", out.startswith("BETTER") and "only a blue wall" in out)
    good &= ok("the two strangers got them in opposite order", set(votes) == {"A", "B"})
    I.own_or_ask = stranger(lambda t: False); _, out = quiet(I.after, new, old, "a wall"); good &= ok("both for the old one: worse, go back", out.startswith("WORSE") and "Go back" in out)
    I.own_or_ask = stranger(lambda t: t == "0"); _, out = quiet(I.after, new, old, "a wall"); good &= ok("one of each: not sold as better", out.startswith("NOT CLEARLY BETTER"))
print("improve_test: all good" if good else "improve_test: FAULT"); sys.exit(not good)
