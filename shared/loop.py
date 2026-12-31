"""THE LOOP. Look, repair, compare, again, until it is good. One day for one style, then an honest stop. (31 December 2026)

    python shared/loop.py start FOLDER "what it shall become" --missing "cloth that hangs; wet eyes"     begin. --missing = what the engine can not do yet, "nothing" is an answer too
    python shared/loop.py said FOLDER "their exact words"       the person said something about it: that comes first from now on
    python shared/loop.py heard FOLDER "what I changed for it"  their wish is done and was looked at
    python shared/loop.py next FOLDER                           after EVERY judged try: go on, another way, ask the researcher, or stop
    python shared/loop.py park FOLDER "why"                     stop now, with everything the next one has to know
    python shared/loop.py done FOLDER "what the engine can do now that it could not do before"
    python shared/loop.py list                                  what is running, what rests

Why: a face was worked on for two days and the rest of the engine stood still. An open end is not perseverance.
A style that is not good after its day RESTS: it is not built into the engine, nobody polishes it, until the PERSON wants it again (start ... --yes "their words").
The numbers come out of proof.json, better.json and improve.json. This program judges nothing and changes no mark.
`next` ends with 0 = passed, 2 = go on, 3 = it rests. None of these is an error.
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MINE = os.path.join(ROOT, "my_videos")
DAY, WAY, ASK, STOP, STEP = 24, 2, 4, 6, .5      # hours for one style; judged tries without a gain until: another way, the researcher, the end; a mark wobbles, so only this much more is a gain


def load(f, other=None):
    try:
        with open(f, encoding="utf-8-sig") as h:
            return json.load(h)
    except (OSError, ValueError):
        return other


def write(folder, s):
    with open(os.path.join(folder, "loop.json"), "w", encoding="utf-8") as h:
        json.dump(s, h, indent=1, ensure_ascii=False)


def state(folder):
    return load(os.path.join(folder, "loop.json"), {})


def now():
    return dt.datetime.now()


def book(folder):
    """What the judges wrote: marks, what is still wrong, which steps helped, which did not, and whether the whole proof passed."""
    p = load(os.path.join(folder, "proof.json"), {}); one = [x for x in p.get("one", []) if "passed" in x]; rounds = [x for x in p.get("rounds", []) if x.get("passed") is not None]
    marks = [x["points"]["ours"] for x in one + rounds if (x.get("points") or {}).get("ours") is not None]
    pairs = [(x.get("what", ""), x.get("verdict")) for x in load(os.path.join(folder, "better.json"), [])]
    films = load(os.path.join(folder, "improve.json"), []); pairs += [(x.get("changed", ""), {"BETTER": "keep", "WORSE": "back"}.get(x["verdict"], "unclear")) for x in films if x.get("verdict")]
    last = (rounds or one or [{}])[-1]; wrong = list(last.get("faults") or [])
    if films and not wrong:
        wrong = [s for v in films[-1].get("votes", []) for s in v.get("still", [])] or [f"second {x['second']}: {x['what']}" for x in films[-1].get("broken", [])]
    return {"marks": marks, "best": max(marks, default=0), "helped": [w for w, v in pairs if v == "keep"], "not": [w for w, v in pairs if v == "back"], "tries": len(one) + len(rounds) + len(pairs),
            "wrong": wrong, "one": bool(one and one[-1]["passed"]), "all": bool(rounds and rounds[-1]["passed"])}


def dry(looks):
    """Judged tries since the last gain. A gain: a clearly better mark, or a step that both strangers preferred."""
    if not looks:
        return 0
    best, helped, at = looks[0]["best"], looks[0]["helped"], looks[0]["tries"]
    for x in looks[1:]:
        if x["best"] >= best + STEP or x["helped"] > helped:
            at = x["tries"]
        best, helped = max(best, x["best"]) if x["best"] >= best + STEP else best, max(helped, x["helped"])
    return looks[-1]["tries"] - at


def start(folder, goal, missing, yes=""):
    s = state(folder); parts = [x.strip() for x in missing.split(";") if x.strip() and x.strip().lower() not in ("nothing", "none")]
    if s.get("state") == "running":
        print("It is running already: loop.py next"); return 1
    if s and not yes:
        print(f"This one {'rests' if s['state'] == 'parked' else 'is finished'} since {s['ended'][:10]}: {s.get('why') or s.get('learned')}\nOnly the person takes it up again: --yes \"their exact words\". Read PARKED.md first and begin with what was missing."); return 1
    if len(parts) > 2 and not yes:
        print(f"TOO BIG FOR ONE DAY: {len(parts)} things the engine can not do yet ({'; '.join(parts)}).\nTake the ONE that the look lives on, build it alone in a small folder of its own (one thing, one light, one picture), and start that. When it has passed, it belongs to the engine and the big one is a day smaller.\nTell the person this in your own words. They want all of it at once anyway: --yes \"their exact words\"."); return 1
    b = book(folder)
    write(folder, {"goal": goal, "missing": parts, "yes": yes, "state": "running", "began": now().isoformat(timespec="minutes"), "said": s.get("said", []), "looks": [{k: b[k] if k != "helped" else len(b[k]) for k in ("tries", "best", "helped")}], "before": [*s.get("before", []), {k: s.get(k) for k in ("began", "ended", "state", "why", "best")}] if s else []})
    print(f"Started. It has {DAY} hours, until {(now() + dt.timedelta(hours=DAY)).strftime('%d %B, %H:%M')}. " + (f"First build what is missing, alone and small: {parts[0]}." if parts else "Everything it needs is there: build ONE picture first.") + "\nAfter every judged try: python shared/loop.py next " + folder); return 0


def need(folder):
    s = state(folder)
    if not s:
        sys.exit("not started yet: python shared/loop.py start FOLDER \"what it shall become\" --missing \"...\"")
    return s


def said(folder, words):
    s = need(folder); s["said"].append({"words": words, "at": now().isoformat(timespec="minutes"), "done": ""}); write(folder, s)
    print("Written down. It comes before every judge and before your own plan. Rests this style? Then ask whether they want it taken up again."); return 0


def heard(folder, what):
    s = need(folder); x = next((x for x in s["said"] if not x["done"]), None)
    if not x:
        print("There is no open wish."); return 1
    x["done"] = what; write(folder, s); print(f"\"{x['words']}\" -> {what}\nShow them the old and the new picture and ask whether that is what they meant."); return 0


def next_(folder):
    s = need(folder)
    if s["state"] != "running":
        print(f"It {'RESTS' if s['state'] == 'parked' else 'IS FINISHED'}: {s.get('why') or s.get('learned')}. Leave it alone and take the next work."); return 3
    b = book(folder); snap = {"tries": b["tries"], "best": b["best"], "helped": len(b["helped"])}
    if snap != s["looks"][-1]:
        s["looks"].append(snap); write(folder, s)
    wish = [x["words"] for x in s["said"] if not x["done"]]; n = dry(s["looks"]); left = DAY - (now() - dt.datetime.fromisoformat(s["began"])).total_seconds() / 3600
    print(f"Best mark {b['best'] or '-'}, judged tries {b['tries']}, {n} of them since the last gain, {max(0, left):.0f} hours left.")
    if wish:
        print("THE PERSON SAID, and that comes first:\n" + "\n".join(f"  \"{w}\"" for w in wish) + "\nDone and looked at? python shared/loop.py heard " + folder + " \"what you changed\"")
    if b["all"] and not wish:
        print("PASSED. Show it with old and new, then: python shared/loop.py done " + folder + " \"what the engine can do now\""); return 0
    if left <= 0 or n >= STOP:
        return park(folder, "its day is over" if left <= 0 else f"{n} tries in a row brought nothing")
    if b["wrong"]:
        print("STILL WRONG\n" + "\n".join(f"  - {w}" for w in b["wrong"][:3]))
    if n >= ASK:
        print("ASK OUTSIDE, before the next picture. You do not know enough about the weakest thing, more tries will not help:\n  python shared/research.py find \"THE WEAKEST THING IN THREE PLAIN WORDS\"\n  then look at the two best, write down what is new (research.py note), and build it in the way you found.")
    elif n >= WAY:
        print("ANOTHER WAY, not other numbers. Build the weakest thing out of something else, or show it differently (angle, light, hide it)." + (f" Already tried without gain: {'; '.join(b['not'][-3:])}." if b["not"] else "") + "\nThe teacher names the cause: python shared/master_judge.py " + folder)
    else:
        print("GO ON" + (" with the whole film: flow, then proof" if b["one"] else "") + ". Start from the BEST version, not from the last one, change ONE thing (the biggest), draw, compare with better.py, judge.")
    print("Tell the person in two sentences what came out and what you do now. Then go on, without waiting."); return 2


def end(folder, s, how, **more):
    s.update(state=how, ended=now().isoformat(timespec="minutes"), **more); write(folder, s)


def lesson(line):
    p = os.path.join(MINE, "LESSONS.md")
    if os.path.exists(p):
        with open(p, encoding="utf-8-sig") as h:
            t = h.read()
        with open(p, "w", encoding="utf-8") as h:
            h.write(t.rstrip() + f"\n- {line}\n")


def park(folder, why):
    s = need(folder); b = book(folder); name = os.path.basename(os.path.abspath(folder))
    if s["state"] != "running":
        print("It is not running."); return 1
    end(folder, s, "parked", why=why, best=b["best"])
    lines = lambda head, L: [f"\n## {head}", *(f"- {x}" for x in L or ["nothing written down"])]
    with open(os.path.join(folder, "PARKED.md"), "w", encoding="utf-8") as h:
        h.write("\n".join([f"# {name} rests since {s['ended'][:10]}", f"It should become: {s['goal']}", f"Why it rests: {why}. Best mark {b['best'] or '-'} after {b['tries']} judged tries. It is NOT part of the engine and nobody works on it until the person wants it again.",
                           *lines("Still wrong", b["wrong"]), *lines("What helped, keep it", b["helped"]), *lines("What did not help, do not try it again", b["not"]), *lines("What the engine could not do at the start", s["missing"]),
                           *lines("What the person said and what is still open", [x["words"] for x in s["said"] if not x["done"]]), "\n## Before the next try", "- write here what you would do differently, and what knowledge is missing (->)"]) + "\n")
    lesson(f"{name} rests ({s['ended'][:10]}, best {b['best'] or '-'}): {why}. Details: my_videos/{name}/PARKED.md")
    print(f"IT RESTS NOW: {why}. PARKED.md is written, fill in its last line.\nStop everything that still draws for it. Any piece that did pass alone may go into the engine, the style itself may not.\nTell the person plainly: how far it came, what is wrong, why you stop, what you would try next time. Then take work that fits into one day."); return 3


def done(folder, learned):
    s = need(folder); b = book(folder)
    if s["state"] != "running":
        print("It is not running."); return 1
    wish = [x["words"] for x in s["said"] if not x["done"]]
    if wish or not (b["all"] or (b["helped"] and os.path.exists(os.path.join(folder, "improve.json")))):
        print("Not yet: " + (f"the person's wish is open: \"{wish[0]}\"" if wish else "no judge has said yes (proof PASSED, or improve.py says BETTER). loop.py next tells you how to go on")); return 1
    end(folder, s, "done", learned=learned, best=b["best"]); lesson(f"{os.path.basename(os.path.abspath(folder))}: new in the engine: {learned}")
    print("Finished. Now make it part of the engine: engine.py save, put the new piece into the tool of that style (or make.py keep after the person's yes), engine.py keep. Then say in one sentence what the engine can do now that it could not do before."); return 0


def rows():
    return sorted(((os.path.basename(os.path.dirname(f)), load(f, {})) for f in glob.glob(os.path.join(MINE, "*", "loop.json"))), key=lambda x: x[1].get("began", ""), reverse=True)


def list_():
    for n, s in rows():
        print(f"{ {'running': 'RUNNING', 'parked': 'rests', 'done': 'finished'}[s['state']]:9}{n}: " + (s["goal"] if s["state"] == "running" else f"best {s.get('best') or '-'}, {s.get('why') or s.get('learned')}"))
    print("" if rows() else "nothing yet"); return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace"); p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("do", choices=("start", "said", "heard", "next", "park", "done", "list")); p.add_argument("folder", nargs="?"); p.add_argument("text", nargs="?"); p.add_argument("--missing"); p.add_argument("--yes", default=""); a = p.parse_args()
    if a.do == "list":
        sys.exit(list_())
    if not a.folder or not os.path.isdir(a.folder):
        sys.exit("which folder? It has to exist: my_videos/NAME")
    if a.do != "next" and not (a.text or "").strip():
        sys.exit("the words are missing, see: python shared/loop.py --help")
    if a.do == "start" and a.missing is None:
        sys.exit("--missing: name what the engine can not do yet for this, separated by ; (or \"nothing\"). Look into the tools before you say so.")
    sys.exit({"start": lambda: start(a.folder, a.text, a.missing, a.yes), "said": lambda: said(a.folder, a.text), "heard": lambda: heard(a.folder, a.text), "next": lambda: next_(a.folder), "park": lambda: 0 if park(a.folder, a.text) == 3 else 1, "done": lambda: done(a.folder, a.text)}[a.do]())
