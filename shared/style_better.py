"""Make a style better, one step at a time, and keep only what is really better.

    python shared/any_style.py better 11 "the hands look thin"     1. a work copy, the picture of today, what was tried before
    python shared/any_style.py better 11 look                      2. after every change: your new picture (after.jpg) next to today's (before.jpg)
    python shared/any_style.py better 11 judge "fingers, 4 poses"  3. two fresh eyes compare both without knowing which is new. Both must prefer yours, then it goes into the engine
    python shared/any_style.py better log                          everything that was tried in all styles, also what failed
    python shared/any_style.py better compare OLD.jpg NEW.jpg "aim"   the same blind comparison for any two pictures (styles 1 to 9, Blender, a clip layout). Changes nothing

The aim: ONE thing. Where from: what the user said, a FIX of the strict reviewer that came twice, or the weakest thing you see in before.jpg.
Work in the folder "after" that step 1 prints. Change the toolbox (what every story of this style uses), not only the example story: a better example helps nobody.
Never take a function away or change what its parameters mean: finished stories use them.
Exit 0 = kept, 1 = not better (nothing in the engine was touched), 3 = no answer from the judges (nothing touched, judge again later).
"""
import datetime
import json
import os
import random
import re
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import any_style as A

ROOT = (__import__("os").environ.get("ENGINE_WORK", "C:/engine_work") + "/better")
LOG = os.path.join(A.STYLES, "progress.json")
STRIP = [i / 7 for i in range(8)]


def log():
    try:
        return A.load(LOG)
    except (OSError, ValueError):
        return []


def show(number=None):
    rows = [r for r in log() if number in (None, r["style"])]
    for r in rows:
        print(f"  {r['date']}  style {r['style']:>2}  {'KEPT      ' if r['kept'] else 'not better'}  aim: {r['aim']} | done: {r['done']} | {r['why']}")
    if not rows:
        print("  nothing was tried yet")
    return rows


def functions(folder):
    """Names of the ready functions. A story may use every one of them."""
    names = set()
    for r, _, fs in os.walk(folder):
        for n in fs:
            if n.endswith((".js", ".html")) and "snd" not in r:
                with open(os.path.join(r, n), encoding="utf-8") as f:
                    names |= set(re.findall(r"^(?:export )?(?:async )?(?:function|const|let) (\w+)", f.read(), re.M))
    return names


def split(text):
    """index.html before and after the SCENE mark."""
    m = next((m for m in re.finditer(r"^.*\bSCENE\b\s*[:\"“].*$", text, re.M) if text[:m.start()].count("\n") > 40), None)
    return (text[:m.start()], text[m.start():]) if m else None


def ruler(folder, number):
    """The scene that measures the style: our own example with speech if there is one, else the example of the style. Same scene before and after."""
    root = os.path.join(A.STYLES, "examples")
    ex = next((os.path.join(root, d) for d in sorted(os.listdir(root)) if d.startswith(f"{int(number):02d}_")), None)
    if not ex:
        return folder
    out = folder + "_ruler"
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(folder, out)
    for n in os.listdir(ex):
        p = os.path.join(ex, n)
        if n == "index.html":                                    # toolbox from the style, story from the example
            with open(os.path.join(folder, n), encoding="utf-8") as f, open(p, encoding="utf-8") as g:
                a, b = split(f.read()), split(g.read())
            with open(os.path.join(out, n), "w", encoding="utf-8") as f:
                f.write(a[0] + b[1])
        elif os.path.isdir(p):
            shutil.copytree(p, os.path.join(out, n), dirs_exist_ok=True)
        else:
            shutil.copy(p, out)
    return out


def picture(folder, number, out):
    """Six pictures and one second of movement on one sheet. (Milliseconds per picture, sheet)"""
    import io
    from PIL import Image
    s = A.styles()[str(number)]
    f = ruler(folder, number)
    data = A.voice(f)
    T = [data["total"] * (i + .6) / 6.4 for i in range(6)]
    move = [data["total"] * .45 + d for d in STRIP]
    a = time.time()
    with ThreadPoolExecutor(2) as ex:
        still, strip = ex.map(lambda t: A.shoot((f, data, s["size"], t, None)), (T, move))
    each = (time.time() - a) / 7
    if f != folder:                                              # the style's own example must still run too
        A.shoot((folder, A.voice(folder), s["size"], [1.0, 3.0], None))
    W, H = s["size"]
    cols, w = (6, 330) if W < H else (3, 660)
    h, sw = w * H // W, cols * w // 8
    sh = sw * H // W
    im = Image.new("RGB", (w * cols, h * (6 // cols) + sh + 12), "#222")
    for i, (_, j, _) in enumerate(still):
        im.paste(Image.open(io.BytesIO(j)).resize((w - 6, h - 6), Image.LANCZOS), (i % cols * w + 3, i // cols * h + 3))
    for i, (_, j, _) in enumerate(strip):
        im.paste(Image.open(io.BytesIO(j)).resize((sw - 4, sh), Image.LANCZOS), (i * sw + 2, h * (6 // cols) + 8))
    im.save(out, quality=92)
    return each


def start(number, aim):
    s = A.styles()[number]
    if s.get("own"):
        sys.exit(f"Style {number} is our own: change it in its kit ({s['with']}), render the same scene before and after, then: better compare OLD.jpg NEW.jpg \"aim\"")
    d = os.path.join(ROOT, number)
    if os.path.exists(os.path.join(d, "aim.json")):
        print(f"There is unfinished work ({A.load(os.path.join(d, 'aim.json'))['aim']}). Go on with it, or delete {d} and start again.")
        return
    shutil.rmtree(d, ignore_errors=True)
    for n in ("before", "after"):
        shutil.copytree(os.path.join(A.STYLES, s["folder"]), os.path.join(d, n))
    ms = picture(os.path.join(d, "before"), number, os.path.join(d, "before.jpg"))
    with open(os.path.join(d, "aim.json"), "w", encoding="utf-8") as f:
        json.dump({"aim": aim, "ms": ms}, f)
    print(f"Style {number}, {s['name']}. Aim: {aim}\nTried before:")
    lost = [r for r in show(int(number)) if not r["kept"]]
    if len(lost) >= 3 and all(not r["kept"] for r in log() if r["style"] == int(number) and r in lost[-3:]):
        print("  Three tries were not better. Read why. Take a really different way, or another style.")
    print(f"""Today's picture: {d}/before.jpg (top: six moments, below: one second of movement). Look at it first.
Change ONE thing in {d}/after, then: any_style.py better {number} look
What usually helps most, in this order:
  1. the first glance: is the main thing big, bright and clear against what is behind it?
  2. movement: does it start before it moves, go a little too far, settle? Do parts follow later (hair, sleeves)? Does nothing stand quite still?
  3. faces: eyes look at something, brows and mouth say the same feeling, a feeling has steps
  4. light and depth: one side lit, a soft shadow where things touch, something near, something far
  5. fewer colours, one accent; the same line width everywhere
  6. small true things: dirt, folds, steam, a crooked picture. Not more things: better ones""")


def look(number):
    d = os.path.join(ROOT, number)
    gone = functions(os.path.join(d, "before")) - functions(os.path.join(d, "after"))
    if gone:
        raise RuntimeError(f"these functions are gone, finished stories need them: {', '.join(sorted(gone))}")
    ms = picture(os.path.join(d, "after"), number, os.path.join(d, "after.jpg"))
    old = A.load(os.path.join(d, "aim.json"))["ms"]
    if ms > 2.5 * old + .5:
        raise RuntimeError(f"drawing takes {ms / old:.1f} times as long as before: too slow for whole films")
    with open(os.path.join(d, "before.jpg"), "rb") as f, open(os.path.join(d, "after.jpg"), "rb") as g:
        if f.read() == g.read():
            raise RuntimeError("the pictures are exactly the same: your change is not used by the scene that measures")
    print(f"look at both: {d}/before.jpg and {d}/after.jpg")


def blind(old, new, aim, channel="engine", wait=8, keep="", shows="Each sheet shows six moments and below them one second of movement in eight pictures."):
    """(kept, why) or (None, why). Two fresh conversations, each sees the two in another order: a judge likes one place more than the other."""
    import fresh_review
    d = os.path.dirname(os.path.abspath(new))
    same = f", same_style (true or false: do both still look like this one style, only better or worse made: {keep}?)" if keep else ""
    jobs = []
    for k, new_first in enumerate(random.sample((True, False), 2)):
        w = os.path.join(d, f"judge{k + 1}")
        shutil.rmtree(w, ignore_errors=True)
        os.makedirs(w)
        p = [os.path.join(w, n + os.path.splitext(new)[1]) for n in ("picture_1", "picture_2")]
        shutil.copy(new, p[0 if new_first else 1])
        shutil.copy(old, p[1 if new_first else 0])
        jobs.append((new_first, p, os.path.join(w, "answer.json")))

    def one(job):
        _, p, answer = job
        return fresh_review.ask(channel, "compare", f"Two versions of the same animated scene: {p[0]} and {p[1]}. {shows} "
                                f"Open both pictures and look at them carefully. One version tries to improve this: {aim}. You are not told which, do not guess. As a viewer on a phone: which one looks better made, clearer and more alive? "
                                f"Look at faces, hands, body joints, edges and readable words in both: a new fault such as a broken limb, a cut head or something floating weighs more than a nicer detail. "
                                f"Write JSON to {answer} with exactly these keys: better (1, 2, or 0 when there is no real difference), why (one sentence, what you saw), fault (one sentence about a fault that only one version has, and which, or an empty string){same}. "
                                f"Use no program, open no other file, change nothing else, start no other agent. Then reply with only the word DONE.", answer, wait)
    with ThreadPoolExecutor(2) as ex:
        got = list(ex.map(one, jobs))
    if any(not isinstance(g, dict) or g.get("better") not in (0, 1, 2) for g in got):
        return None, "no clear answer"
    votes = [g["better"] and (g["better"] == 1) == j[0] for g, j in zip(got, jobs)]
    why = " / ".join(f"{'new' if v else 'no difference' if not g['better'] else 'old'}: {g['why']}" + (f" ({g['fault']})" if g.get("fault") else "") for g, v in zip(got, votes))
    if keep and not all(g.get("same_style") is True for g in got):
        return False, "it does not look like the chosen style any more. " + why
    return all(votes), why


def judge(number, done):
    look(number)
    d, s = os.path.join(ROOT, number), A.styles()[number]
    aim = A.load(os.path.join(d, "aim.json"))["aim"]
    kept, why = blind(os.path.join(d, "before.jpg"), os.path.join(d, "after.jpg"), aim)
    if kept is None:
        print("NOT JUDGED:", why)
        return 3
    day = datetime.date.today().isoformat()
    rows = log() + [{"date": day, "style": int(number), "aim": aim, "done": done, "kept": kept, "why": why}]
    if kept:
        from PIL import Image
        home = os.path.join(A.STYLES, s["folder"])
        shutil.copytree(os.path.join(d, "after"), home, dirs_exist_ok=True)
        a, b = (Image.open(os.path.join(d, n)) for n in ("before.jpg", "after.jpg"))
        im = Image.new("RGB", (a.width, a.height + b.height + 10), "#d33")
        im.paste(a, (0, 0))
        im.paste(b, (0, a.height + 10))
        os.makedirs(os.path.join(A.STYLES, "progress"), exist_ok=True)
        im.resize((im.width * 2 // 3, im.height * 2 // 3)).save(os.path.join(A.STYLES, "progress", f"{int(number):02d}_{day}_{len(rows)}.jpg"), quality=82)
    with open(LOG, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1, ensure_ascii=False)
    shutil.rmtree(d, ignore_errors=True)
    print(("KEPT, it is in the engine now: " if kept else "NOT BETTER, the engine stays as it was: ") + why)
    return 0 if kept else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or (a[0] not in ("log", "compare") and a[0] not in A.styles()):
        sys.exit(__doc__)
    try:
        if a[0] == "log":
            show()
        elif a[0] == "compare":
            k, w = blind(a[1], a[2], a[3])
            print({True: "THE NEW ONE IS BETTER", False: "NOT BETTER", None: "NOT JUDGED"}[k] + ": " + w)
            sys.exit({True: 0, False: 1, None: 3}[k])
        elif a[1:] == ["look"]:
            look(a[0])
        elif len(a) == 3 and a[1] == "judge":
            sys.exit(judge(a[0], a[2]))
        elif len(a) == 2 and a[1] != "judge":
            start(a[0], a[1])
        else:
            sys.exit(__doc__)
    except RuntimeError as e:
        sys.exit(f"THE STYLE HAS A FAULT: {e}")
