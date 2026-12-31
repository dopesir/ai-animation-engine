"""Faults of the ENGINE (not of one video). Found once, repaired once, proved.

    python shared/engine_faults.py add   --file FOLDER/clip_engine/cut.py --what "pushes the action off the edge" --seen "bg3 clip, 0:04"
    python shared/engine_faults.py next                  what is open, most often seen first (exit 1 = something is open)
    python shared/engine_faults.py fixed ID --test "python -c \\"import clip_engine.test_checks as T; T.test_new()\\""

27 Dec 2026: an agent wrote "the engine pushes the picture off the edge" into its lessons and threw the clip away. Nobody repaired the engine,
so the next clip would have failed the same way. Now: `add` BEFORE you repair (it keeps the file as it was), repair, write a test, `fixed`.
`fixed` believes nothing: the test must FAIL with the old file and PASS with the new one. It runs inside your channel folder, at most 5 minutes.
The first open fault is the first work of a run. A fault in shared/ is listed too, but only somebody who may change shared/ repairs it.
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEEP = (__import__("os").environ.get("ENGINE_WORK", "C:/engine_work") + "/engine_faults")
TWINS = {"clips_general": "clips_games", "clips_games": "clips_general"}
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def book(channel):
    return os.path.join(ROOT, channel, "storage", "engine_faults.json")


def load(channel):
    try:
        with open(book(channel), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def save(channel, rows):
    with open(book(channel), "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1, ensure_ascii=False)


def old_copy(channel, row):
    return os.path.join(KEEP, channel, str(row["id"]), "old_" + os.path.basename(row["file"]))


def put_back(channel):
    """A proof that was cut off (laptop closed) left the old file in place: bring the repaired one back."""
    for row in load(channel):
        new = old_copy(channel, row).replace("old_", "new_", 1)
        if os.path.exists(new):
            shutil.copy2(new, os.path.join(ROOT, row["file"]))
            os.remove(new)
            print("brought back the repaired", row["file"])


def add(channel, file, what, seen):
    rel = os.path.relpath(os.path.join(ROOT, file) if not os.path.isabs(file) else file, ROOT).replace("\\", "/")
    if not os.path.isfile(os.path.join(ROOT, rel)):
        return print("no such file:", rel) or 2
    if not rel.startswith((channel + "/", "shared/")):
        return print("only your own folder or shared/") or 2
    rows = load(channel)
    row = next((r for r in rows if r["state"] == "open" and r["file"] == rel and r["what"] == what), None)
    if row:
        row["times"] += 1
        row["seen"].append(seen)
    else:
        row = {"id": max([r["id"] for r in rows], default=0) + 1, "at": dt.datetime.now().isoformat(timespec="minutes"), "file": rel, "what": what, "seen": [seen], "times": 1, "state": "open"}
        rows.append(row)
        os.makedirs(os.path.dirname(old_copy(channel, row)), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, rel), old_copy(channel, row))
    save(channel, rows)
    print(f"fault {row['id']} is on the list, seen {row['times']}x. " + ("Now repair it, write a test, then: fixed" if not rel.startswith("shared/") else "It is in shared/: put one line on my_videos/LESSONS.md."))
    return 0


def open_ones(channel, own=True):
    return sorted((r for r in load(channel) if r["state"] == "open" and (not own or not r["file"].startswith("shared/"))), key=lambda r: (-r["times"], r["at"]))


def run(channel, test):
    try:
        r = subprocess.run(test, shell=True, cwd=os.path.join(ROOT, channel), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, creationflags=NO_WINDOW,
                           stdin=subprocess.DEVNULL, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8"))
        return r.returncode, (r.stdout + r.stderr)[-600:]
    except subprocess.TimeoutExpired:
        return 124, "longer than 5 minutes"


def fixed(channel, no, test):
    rows = load(channel)
    row = next((r for r in rows if r["id"] == no and r["state"] == "open"), None)
    if not row:
        return print("no open fault with this number") or 2
    now, old = os.path.join(ROOT, row["file"]), old_copy(channel, row)
    new = old.replace("old_", "new_", 1)
    code, said = run(channel, test)
    if code:
        return print("NOT FIXED: the test does not pass now\n" + said) or 1
    if not os.path.exists(old):
        return print("NOT FIXED: the old file is gone, so nothing proves the repair. Add the fault again.") or 1
    shutil.copy2(now, new)
    try:
        shutil.copy2(old, now)
        os.utime(now)
        code, said = run(channel, test)
    finally:
        shutil.copy2(new, now)
        os.utime(now)
        os.remove(new)
    if not code:
        return print("NOT FIXED: the test passes with the old file too, so it does not see this fault. Make the test show the fault.") or 1
    if code == 124 or re.search(r"SyntaxError|ModuleNotFoundError|ImportError|has no attribute 'test_|can't open file", said):
        return print("NOT FIXED: with the old file the test did not even run. It must run and find the fault.\n" + said) or 1
    row.update(state="fixed", fixed_at=dt.datetime.now().isoformat(timespec="minutes"), test=test)
    save(channel, rows)
    shutil.rmtree(os.path.dirname(old), ignore_errors=True)
    print(f"FIXED: fault {no}. The test finds it in the old file and passes with the new one.")
    twin = row["file"].replace(channel, TWINS.get(channel, channel), 1)        # the two clip engines are copies: what was wrong here is probably wrong there
    if twin != row["file"] and "clip_engine/" in twin and not row.get("from_twin") and os.path.isfile(os.path.join(ROOT, twin)):
        add(TWINS[channel], twin, f"{row['what']} (repaired in {row['file']}, look there; test: {test})", "found by the other clip channel")
        theirs = load(TWINS[channel])
        theirs[-1]["from_twin"] = True
        save(TWINS[channel], theirs)
    return 0


def unlisted(channel):
    """Lessons of the last three days that blame a piece of the engine, but name no test and stand on no list."""
    days = {(dt.date.today() - dt.timedelta(d)).isoformat() for d in range(3)}
    try:
        with open(os.path.join(ROOT, channel, "LESSONS.md"), encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return []
    listed, out = " ".join(r["file"] + " " + r["what"] for r in load(channel)), []
    for line in lines:
        if not any(d in line for d in days):
            continue
        for part in re.split(r"(?<=[.;:])\s+", line):
            for code in re.findall(r"`((?:\w+\.)?_?\w+(?:\.(?:py|js))?)`", part):
                blamed = re.search(r"\b(pushes|stale|false|wrong|misses|fails? to|breaks|crash\w*|cannot|bug)\b", part, re.I)
                if blamed and re.search(r"\.(py|js)$|\._|^_", code) and not re.search(r"test_|\bfixed\b|repaired|verified|stopped|\bPASS\b", part, re.I) and code.split(".")[-2 if code.endswith((".py", ".js")) else -1] not in listed:
                    out.append((code, part.strip()[:140]))
    return list(dict.fromkeys(out))


def problems(channel):
    """For the end of a run (tests_page.py --check)."""
    bad = [f"your lessons blame the engine ({c}: \"{p}\"), but it is neither repaired nor listed: python shared/engine_faults.py add ..., or write the name of the test into that line" for c, p in unlisted(channel)[:2]]
    late = [r for r in open_ones(channel) if (dt.datetime.now() - dt.datetime.fromisoformat(r["at"])).days >= 2]
    return bad + [f"engine fault {r['id']} ({r['file']}) is open for more than two days: repair it before the next video" for r in late[:1]]


def order(channel):
    """One sentence for the start of a run, or nothing."""
    try:
        put_back(channel)
        rows = open_ones(channel)
    except Exception:  # the run is more important than this line
        return ""
    if not rows:
        return ""
    return (f"Your own engine has {len(rows)} open fault(s). Before new work repair the first one, as DAILY_RUN_COMMON.md step 7 point 4 says: "
            f"number {rows[0]['id']}, {rows[0]['file']}, seen {rows[0]['times']} times. All of them: python shared/engine_faults.py next --channel {channel}. ")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("do", choices=["add", "next", "fixed"])
    ap.add_argument("id", nargs="?", type=int)
    ap.add_argument("--channel", required=True)
    for k in ("file", "what", "seen", "test"):
        ap.add_argument("--" + k, default="")
    a = ap.parse_args()
    a.channel = a.channel.strip("/\\")
    put_back(a.channel)
    if a.do == "add":
        return add(a.channel, a.file, a.what, a.seen) if a.file and a.what and a.seen else ap.error("add needs --file, --what and --seen")
    if a.do == "fixed":
        return fixed(a.channel, a.id, a.test) if a.id and a.test else ap.error("fixed needs the number and --test")
    rows = open_ones(a.channel, own=False)
    for r in rows:
        print(f"{r['id']}  {r['file']}  seen {r['times']}x  {r['what']}  ({'; '.join(r['seen'][-3:])})")
    print("nothing open" if not rows else "Repair, write a test, then: fixed")
    return 1 if rows else 0


if __name__ == "__main__":
    sys.exit(main())
