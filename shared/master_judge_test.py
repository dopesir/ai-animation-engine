"""python shared/master_judge_test.py: an answer that does not teach is refused, a good one is told, the pictures are laid out."""
import os
import sys
import tempfile

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import master_judge as M

ok = {"what": "nose flows into the cheek", "where": "middle", "level": "shape", "cause": "smoothed too often", "next": "crease the side edge of the bridge", "check": "light stops at the edge", "sure": "yes"}
good = {"one_second": "a sad face", "keep": ["the eyes, they are wet"], "reference_secret": "hard turns", "mistakes": [ok], "since_before": {"all_in_all": "better"}, "do_first": "the nose", "leave_for_later": "hair"}
assert M.faults(good, True) == [], M.faults(good, True)
for change in ({"keep": []}, {"mistakes": []}, {"mistakes": [ok | {"next": ""}]}, {"mistakes": [ok | {"where": None}]}, {"mistakes": [ok | {"level": "wow"}]}, {"mistakes": ["bad hair"]}, {"mistakes": [ok] * 7}, {"do_first": ""}, {"since_before": None}):
    assert M.faults(good | change, True), change
assert M.faults(None) and "crease" in M.tell(good) and "DO FIRST: the nose" in M.tell(good)
with tempfile.TemporaryDirectory() as d:
    for s in ("versions", "reference", "proof/one"):
        os.makedirs(os.path.join(d, s))
    for f in ("versions/best_v2_3.4.png", "versions/v3_2.8.png", "reference/00.jpg", "proof/one/one_x_1.0.png"):
        Image.new("RGB", (540, 960), "#803020").save(os.path.join(d, f))
    assert M.best(d).endswith("best_v2_3.4.png") and M.newest(d).endswith("one_x_1.0.png")
    n = M.lay(d, os.path.join(d, "box"), M.newest(d), M.best(d))
    assert n[0] == "NOW.jpg" and len(n) == 13 and {"BEFORE.jpg", "REFERENCE_1.jpg", "NOW_top_left.jpg", "NOW_pairs_middle.jpg", "NOW_ruler.jpg", "NOW_bottom_right.jpg"} <= set(n), n
    q = M.question("BOX", n, "A.json"); assert "\n" not in q and "since_before" in q and len(q) < 7000, len(q)
    assert "since_before" not in M.question("BOX", ["NOW.jpg"], "A.json")
    import json, subprocess
    run = lambda *x: subprocess.run([sys.executable, M.__file__, d, *x], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    first = run("--wish", "a sad face"); f = [x.strip() for x in first.stdout.splitlines() if x.strip().endswith("answer_question.txt")]
    if first.returncode == 2 and f:                                              # nobody answers by itself here: put an answer there, ask something else in between, the first answer must still be there
        a = f[0].replace("_question.txt", ".json"); json.dump(good, open(a, "w", encoding="utf-8")); run()
        again = run("--wish", "a sad face"); assert again.returncode == 0 and "DO FIRST: the nose" in again.stdout, again.stdout + again.stderr
print("master_judge_test: all good")
