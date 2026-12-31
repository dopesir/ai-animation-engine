"""Does the proof still find what it was built for? python shared/sculpted/proof_test.py (a few seconds, no Blender)"""
import contextlib
import io
import json
import os
import sys
import tempfile

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import proof as P


def pic(d, n, a):
    p = os.path.join(d, n); Image.fromarray(np.uint8(np.clip(a, 0, 255))).save(p); return p


def main():
    d = tempfile.mkdtemp(); r = np.random.default_rng(1); full = np.kron(r.integers(40, 200, (32, 18, 3)), np.ones((20, 20, 1))) + r.normal(0, 9, (640, 360, 3)); hole = full.copy(); hole[60:420] = 0; ref = [pic(d, "r.png", full)]
    assert not P.against([("a", pic(d, "a.png", full[:, ::-1]))], ref) and len(P.against([("a", pic(d, "h.png", hole))], ref)) == 2, "a black hole must be found, a full picture must pass"
    a, b = pic(d, "m0.png", full), pic(d, "m1.png", np.roll(full, 6, 1)); assert P.moves([("x", a, a)]) and not P.moves([("x", a, b)]), "a frozen film must be found"
    flat = lambda n, c: pic(d, n, np.ones((640, 360, 3)) * c + r.normal(0, 6, (640, 360, 3))); red = [flat(f"red{i}.png", (150, 30, 10)) for i in range(4)]; brown = [("x", flat(f"br{i}.png", (140, 70, 15))) for i in range(4)]; mixed = [flat("g.png", (30, 150, 30)), flat("bl.png", (30, 60, 160)), red[0], flat("y.png", (160, 150, 20))]
    assert "main colour" in P.colour(brown, red) and P.colour([("x", p) for p in red], red) is None and P.colour(brown, mixed) is None, "brown instead of red must be said; a reference with many colours says nothing"
    q = lambda v, **k: {x: v for x in P.POINTS} | {"weakest": "w"} | k; who = {"A": "ref", "B": "first", "C": "last"}
    assert not P.verdict({"A": q(8), "B": q(8), "C": q(8)}, who)[0], "as good as the reference passes"
    assert P.verdict({"A": q(8), "B": q(10), "C": q(6)}, who)[0], "one weak sample stops the film, however good the others are"
    assert P.verdict({"A": q(9), "B": q(8), "C": q(8)}, who)[0], "weaker than the reference stops the film"
    assert P.verdict({"A": q(8), "B": q(9), "C": q(9, clean=4)}, who)[0], "one bad fault is not outweighed by the rest"
    assert P.verdict({"A": q(3), "B": q(4), "C": q(4)}, who)[0], "a weak reference is no excuse"
    assert P.verdict({"A": q(5.7), "B": q(6), "C": q(5.6)}, who)[0] == [], "the real marks of 29 December: better than the reel passes"
    assert P.verdict({"A": q(8), "B": q(8)}, who)[0], "a missing answer is never a yes"
    assert [len(P.seconds(x, 0)) for x in (7, 20, 48, 49, 120, 121, 900)] == [4, 4, 4, 5, 10, 11, 20], "ten samples for two minutes"
    for x in (7, 20, 120):
        for r_ in range(6):
            q_ = P.seconds(x, r_); assert q_ == sorted(set(q_)) and q_[-1] < x, "samples in order, none twice"
    assert P.seconds(20, 0)[1:3] != P.seconds(20, 1)[1:3] and P.seconds(20, 0)[0] == 0 and P.seconds(20, 0)[3] < 20
    for n in ("scene.py", "style.json"):
        open(os.path.join(d, n), "w").write("{}")
    def stopped():
        try:
            return not P.may_film(d)
        except SystemExit:
            return True
    assert stopped(), "no proof, no film"
    k = P.key(d); P.write(d, {"rounds": [{"key": k, "stage": "3 eyes", "passed": True, "faults": []}]}); assert not stopped()
    open(os.path.join(d, "scene.py"), "a").write("#"); assert stopped(), "a changed scene needs a new proof"
    k = P.key(d); P.write(d, {"rounds": [{"key": "x", "stage": "1 build", "passed": False, "faults": []}] * 9 + [{"key": k, "stage": "1 build", "passed": False, "faults": []}]}); assert stopped(), "failing the cheap stage often is no way through"
    P.write(d, {"rounds": [{"key": "x", "stage": "3 eyes", "passed": False, "faults": []}] * 4 + [{"key": k, "stage": "3 eyes", "passed": False, "faults": ["weak"]}]}); assert not stopped(), "after five honest rounds the person decides"
    e = tempfile.mkdtemp(); f = os.path.join(e, "scene.py"); write = lambda n: open(f, "w").write("\n".join(f"line {n} {i}" for i in range(50))); write(1); far = {"key": "a", "points": {"ours": 2.9, "reference": 5.67}}; b = {"rounds": [far]}
    P.drop(e, b, far, far["points"]); assert far.get("dropped") and os.path.exists(os.path.join(e, "versions", far["dropped"])), "clearly weaker: dropped"
    open(f, "a").write("\nx = 2"); assert P.too_near(e, b), "a few changed lines are no new version"
    write(2); assert not P.too_near(e, b)
    n = lambda *v: [{"key": str(i), "points": {"ours": o, "reference": 5.7}} for i, o in enumerate(v)]
    for v, want in (((4.6,), False), ((4.6, 4.7), True), ((4.6, 5.0), False), ((5.4, 5.5), False)):
        L = n(*v); P.drop(e, {"rounds": L}, L[-1], L[-1]["points"]); assert bool(L[-1].get("dropped")) == want, v
    L = [far] + n(4.5); P.drop(e, {"rounds": L}, L[-1], L[-1]["points"]); assert not L[-1].get("dropped"), "a new version is not measured by the old one"
    k = P.key(d); P.write(d, {"rounds": [{"key": k, "stage": "3 eyes", "passed": False, "faults": [], "why": "3 against 6", "dropped": "v.py"}] * 9}); assert stopped(), "a dropped version is never filmed, not even after many rounds"
    g = os.path.join(d, "ask"); os.makedirs(g); s_ = [("x", ref[0])]; assert P.question(g, s_, ref, "k1")[2] != P.question(g, s_, ref, "k2")[2] and P.question(g, s_, ref, "k1")[2] == P.question(g, s_, ref, "k1")[2], "a new picture is a new question: on 29 December an old answer gave a picture the points of the reference"
    real, asked = P.ask, []                                                       # one pair of eyes is not steady: a yes needs a second pair, a no stays a no, also a near one
    def fake(*marks):
        asked.clear()
        def f(folder, title, text, ans):
            asked.append(ans); v = marks[len(asked) - 1]; box = os.path.join(g, "proof", "mixed" + ("2" if len(asked) == 2 else ""))
            return None if v is None else {c[0]: q(6 if np.asarray(Image.open(os.path.join(box, c)).convert("L")).std() > 20 else v) for c in os.listdir(box)}
        P.ask = lambda: f
    s2 = [("ours", pic(d, "plain.png", np.ones((640, 360, 3)) * 90))]
    for marks, n, ok in (((3, 9), 1, False), ((7, 7), 2, True), ((7, 4), 2, False), ((4.8, 9), 1, False), ((4.5, 9), 1, False)):
        fake(*marks); _, _, bad, pts = P.eyes(g, s2, ref, "k", "t"); assert len(asked) == n and (not bad) == ok and len(set(asked)) == n, (marks, len(asked), bad, pts)
    fake(7, None); assert P.eyes(g, s2, ref, "k", "t") is None and len(asked) == 2, "one yes alone is not a yes"
    P.ask = real
    f = os.path.join(d, "new"); os.makedirs(os.path.join(f, "reference")); open(os.path.join(f, "reference", "0.jpg"), "w").close(); W = lambda *p, ok=False: {"one": [{"passed": ok and i == len(p) - 1, "points": {"ours": x, "reference": 6}, "faults": ["f"]} for i, x in enumerate(p)]}
    assert P.wait_for_one(f, {}) and P.wait_for_one(f, W(3, 3)) and not P.wait_for_one(f, W(3, 6, ok=True)) and not P.wait_for_one(f, W(*[3] * P.TRIES)) and not P.wait_for_one(d, {}), "a new style needs one good picture first; a known style does not"
    old = {"one": W(3, 7, ok=True)["one"] + W(4.4)["one"]}; assert P.wait_for_one(f, old), "an old pass does not count once a newer picture failed"
    old["one"] += W(*[4] * P.TRIES)["one"]; assert not P.wait_for_one(f, old), "after TRIES failures in a row the way is open"
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        P.tell_one(W(3, 3.1, 3.2)["one"]); P.tell_one(W(3, 4)["one"])
    assert out.getvalue().count("ANOTHER way") == 1 and out.getvalue().count("Build nothing else yet") == 1, "tries that bring nothing must lead to another way"
    print("proof_test: all good")


if __name__ == "__main__":
    main()
