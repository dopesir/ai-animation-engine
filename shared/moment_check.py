"""Is there a real moment here? Asked BEFORE anything is cut, so no hour goes into a dull clip.

    python shared/moment_check.py WORK_FOLDER

WORK_FOLDER is the folder of one stream made by clip_engine/find.py (candidates.json, strips). One fresh
conversation looks at all candidates once and writes moments.json there. cut.py cuts only what got a YES.
Exit 0 = at least one YES, 1 = none (take another stream), 3 = no answer (nothing may be cut yet).
"""
import argparse
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _print_of(work: str) -> str:
    with open(os.path.join(work, "candidates.json"), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def write_list(work: str) -> str:
    """The candidates without the maker's own numbers: what is said and when, and where the pictures are."""
    with open(os.path.join(work, "candidates.json"), encoding="utf-8") as f:
        cands = json.load(f)
    lines = []
    for c in cands:
        lines += [f"## {c['id']}: {c['start']} to {c['end']} s", f"Pictures: {c.get('strip')}"]
        line = []
        for w in c.get("words") or []:
            line.append(w)
            if w["w"].rstrip().endswith((".", "?", "!")) or len(line) >= 14:
                lines.append(f"- {line[0]['s']:.1f}-{line[-1]['e']:.1f}: " + " ".join(x["w"].strip() for x in line))
                line = []
        if line:
            lines.append(f"- {line[0]['s']:.1f}-{line[-1]['e']:.1f}: " + " ".join(x["w"].strip() for x in line))
        lines.append("")
    path = os.path.join(work, "moments_to_judge.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


def why_not(work: str, pick: dict):
    """None if this pick may be cut, else the reason in one line."""
    try:
        with open(os.path.join(work, "moments.json"), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return "nobody has judged this moment yet: run shared/moment_check.py on the work folder first"
    if d.get("candidates_sha256") != _print_of(work):
        return "the candidates changed after they were judged: run shared/moment_check.py again"
    m = next((x for x in d.get("moments", []) if x.get("id") == pick.get("candidate_id")), None)
    if not m:
        return f"candidate_id {pick.get('candidate_id')!r} was not judged: use one from moments.json"
    if str(m.get("verdict", "")).strip().upper() != "YES":
        return f"judged NO: {m.get('why', '')}"
    try:
        see = float(m["payoff_s"])
    except (KeyError, TypeError, ValueError):
        return "the judge named no second for the pay-off: run shared/moment_check.py again"
    # The judge reads the second from pictures that lie up to 3 s apart
    if not any(float(a) - 2 <= see <= float(b) + 2 for a, b in pick["seg"]):
        return f"the pay-off at {see:.0f} s is not in the cut: that is the second the judge said YES to"
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("work")
    ap.add_argument("--channel", required=True)
    ap.add_argument("--wait", type=float, default=10, help="minutes")
    a = ap.parse_args()
    from ask_llm import ROOT, ask
    work = os.path.abspath(a.work)
    sha, todo, answer = _print_of(work), write_list(work), os.path.join(work, "moments.json")
    d = ask(a.channel, "ROOT moments",
            f"You choose moments for {a.channel}. Nothing is cut yet. Read {ROOT}\\guides\\REVIEW.md, only the part 'Moment', then read {todo} "
            f"and open every picture file named in it. Judge every candidate. Write your answer as JSON to {answer} with exactly one key: moments, "
            f"a list with one entry per candidate, best first. Each entry has exactly these keys: id, verdict (YES or NO), "
            f"story (one sentence: what a stranger sees happen), start_s, payoff_s, end_s (seconds of the stream as in the list), why (one short line). "
            f"Change no other file, start no other agent, render nothing, upload nothing. Then reply with only the word DONE.", answer, a.wait)
    if d is None or not isinstance(d.get("moments"), list):
        return 3
    d.update(candidates_sha256=sha, at=time.strftime("%Y-%m-%dT%H:%M"))
    with open(answer, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
    yes = 0
    for m in d["moments"]:
        ok = str(m.get("verdict", "")).strip().upper() == "YES"
        yes += ok
        print("YES" if ok else "NO ", m.get("id"), f"{m.get('start_s')}-{m.get('end_s')} s, pay-off {m.get('payoff_s')}:", m.get("story"), "|", m.get("why"))
    print(f"{yes} of {len(d['moments'])} may be cut." + ("" if yes else " Take another stream."))
    return 0 if yes else 1


if __name__ == "__main__":
    sys.exit(main())
