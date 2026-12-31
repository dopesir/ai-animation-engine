"""loop.py: goes on, takes another way, asks outside, stops after a day, listens to the person.  python shared/loop_test.py"""
import datetime as dt
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loop as L


def run(f, *a):
    s = io.StringIO()
    with redirect_stdout(s):
        r = f(*a)
    return r, s.getvalue()


def judged(d, *marks, passed=False, whole=False):
    one = [{"passed": passed and i == len(marks) - 1, "faults": [] if passed else ["the hood is rubber"], "points": {"ours": m}} for i, m in enumerate(marks)]
    json.dump({"one": one, "rounds": [{"passed": True, "points": {"ours": 8}}] if whole else []}, open(os.path.join(d, "proof.json"), "w"))


def main():
    with tempfile.TemporaryDirectory() as d:
        L.MINE = d; open(os.path.join(d, "LESSONS.md"), "w").write("- old lesson\n"); f = os.path.join(d, "face"); os.mkdir(f)
        assert run(L.start, f, "a face", "skin; hair; cloth")[0] == 1 and not L.state(f), "three missing things are more than a day"
        assert run(L.start, f, "a face", "skin")[0] == 0 and run(L.start, f, "a face", "skin")[0] == 1
        judged(f, 3.0); r, t = run(L.next_, f); assert r == 2 and "GO ON" in t and "rubber" in t, t
        judged(f, 3.0, 3.3, 3.2); t = run(L.next_, f)[1]; assert "ANOTHER WAY" in t, "a mark that only wobbles is no gain: " + t
        json.dump([{"what": "softer light", "verdict": "keep"}], open(os.path.join(f, "better.json"), "w")); t = run(L.next_, f)[1]; assert "GO ON" in t, "a step both strangers prefer is a gain: " + t
        judged(f, 3.0, 3.3, 3.2, 3.1, 3.0, 3.2, 3.3); t = run(L.next_, f)[1]; assert "research.py" in t, t
        judged(f, *[3.0] * 7, 4.4); t = run(L.next_, f)[1]; assert "GO ON" in t and "4.4" in t, t
        run(L.said, f, "the nose is too big"); t = run(L.next_, f)[1]; assert t.index("nose") < t.index("rubber"), "the person comes before the judge"
        judged(f, 8, passed=True, whole=True); assert run(L.done, f, "x")[0] == 1, "not finished while a wish is open"
        run(L.heard, f, "smaller nose"); assert "PASSED" in run(L.next_, f)[1] and run(L.done, f, "real noses")[0] == 0 and "real noses" in open(os.path.join(d, "LESSONS.md")).read()
        g = os.path.join(d, "cells"); os.mkdir(g); run(L.start, g, "blood", "nothing"); s = L.state(g); s["began"] = (dt.datetime.now() - dt.timedelta(hours=25)).isoformat(); L.write(g, s)
        judged(g, 4.0); assert run(L.next_, g)[0] == 3 and "rubber" in open(os.path.join(g, "PARKED.md")).read() and L.state(g)["state"] == "parked", "after a day it rests"
        assert run(L.next_, g)[0] == 3 and run(L.start, g, "blood", "nothing")[0] == 1 and run(L.start, g, "blood", "nothing", "take the cells again")[0] == 0, "only the person wakes it"
        judged(g, *[4.0] * 7); assert run(L.next_, g)[0] == 3, "six tries without a gain end it before the day is over"
        run(L.start, g, "blood", "nothing", "again"); judged(g, *[4.0] * 7, passed=False); assert run(L.done, g, "x")[0] == 1, "no yes of a judge, no done"
        assert "old lesson" in open(os.path.join(d, "LESSONS.md")).read(); assert "RUNNING" in run(L.list_)[1]
    print("loop_test: all good")


if __name__ == "__main__":
    main()
