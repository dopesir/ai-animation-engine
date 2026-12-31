"""The fault list must believe nothing without proof.   python shared/engine_faults_test.py"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine_faults as F  # noqa: E402

OLD, NEW = "def put(x):\n    return x + 500\n", "def put(x):\n    return min(x, 100)\n"
RUN = f'"{sys.executable}" t.py '


def main():
    d = tempfile.mkdtemp()
    F.ROOT, F.KEEP = d, os.path.join(d, "keep")
    os.makedirs(os.path.join(d, "ch", "storage"))
    eng, w = os.path.join(d, "ch", "cut.py"), lambda p, s: open(p, "w", encoding="utf-8").write(s)
    w(eng, OLD)
    w(os.path.join(d, "ch", "t.py"), "import sys, cut\nif sys.argv[1] == 'good': assert cut.put(400) <= 100, 'pushed out'\nif sys.argv[1] == 'broken': import nothing_here\n")
    ok = []
    ok.append(("a missing file is refused", F.add("ch", "ch/none.py", "x", "y") == 2))
    ok.append(("another folder is refused", F.add("ch", "keep/../other/cut.py", "x", "y") == 2))
    F.add("ch", "ch/cut.py", "pushes the picture out", "clip 1")
    F.add("ch", "ch/cut.py", "pushes the picture out", "clip 2")
    ok.append(("seen twice is one fault", [r["times"] for r in F.open_ones("ch")] == [2]))
    ok.append(("the start of a run says so", "1 open fault" in F.order("ch")))
    ok.append(("not repaired is not believed", F.fixed("ch", 1, RUN + "good") == 1))
    w(eng, NEW)
    ok.append(("a test that sees nothing is not believed", F.fixed("ch", 1, RUN + "empty") == 1))
    ok.append(("a broken test is not believed", F.fixed("ch", 1, RUN + "broken") == 1))
    ok.append(("the repaired file is back after every try", open(eng).read() == NEW))
    keep = F.old_copy("ch", F.load("ch")[0])
    w(keep.replace("old_", "new_", 1), NEW)
    w(eng, OLD)                                                    # the laptop was closed in the middle of the proof
    F.order("ch")
    ok.append(("a cut off proof is put right", open(eng).read() == NEW))
    ok.append(("a real repair is believed", F.fixed("ch", 1, RUN + "good") == 0 and not F.open_ones("ch")))
    F.TWINS = {"ch": "tw", "tw": "ch"}
    for c in ("ch", "tw"):
        os.makedirs(os.path.join(d, c, "clip_engine"))
        os.makedirs(os.path.join(d, c, "storage"), exist_ok=True)
        w(os.path.join(d, c, "clip_engine", "cut.py"), OLD)
        w(os.path.join(d, c, "t2.py"), "import sys; sys.path.insert(0, 'clip_engine')\nimport cut\nassert cut.put(400) <= 100\n")
    F.add("ch", "ch/clip_engine/cut.py", "pushes it out", "clip 3")
    w(os.path.join(d, "ch", "clip_engine", "cut.py"), NEW)
    done = F.fixed("ch", 2, RUN.replace("t.py", "t2.py")) == 0
    ok.append(("the other clip engine gets it on its list", done and [r["file"] for r in F.open_ones("tw")] == ["tw/clip_engine/cut.py"]))
    w(os.path.join(d, "tw", "clip_engine", "cut.py"), NEW)
    ok.append(("and it does not come back from there", F.fixed("tw", 1, RUN.replace("t.py", "t2.py")) == 0 and not F.open_ones("ch")))
    today = F.dt.date.today().isoformat()
    w(os.path.join(d, "ch", "LESSONS.md"), f"- {today}: dropped x: `cut._off_the_camera` pushes the picture off-edge. Note: `check.py` checks stale boxes.\n- {today}: `loud.py` was wrong, fixed, `test_loud`.\n- 2026-01-01: `old.py` is wrong.\n- {today}: chat is loud and wrong for `Baldur` clips.\n")
    ok.append(("lessons that blame the engine are found", [c for c, _ in F.unlisted("ch")] == ["cut._off_the_camera", "check.py"]))
    for name, good in ok:
        print("PASS" if good else "FAIL", name)
    return 0 if all(g for _, g in ok) else 1


if __name__ == "__main__":
    sys.exit(main())
