"""Look after the engine itself: what is realistic today, tuning without breaking it, and the way back.

    python shared/engine.py eyes                 can this AI see pictures? It draws a small test picture ...
    python shared/engine.py eyes 4 RIVER         ... and this is the answer: how many circles, which word
    python shared/engine.py level                what is realistic now. It grows with films that passed, not with promises
    python shared/engine.py page                 builds START.html new (after a new style)

    python shared/engine.py save "why"           a safe copy of today's engine (about 6 MB). Always BEFORE you change something
    python shared/engine.py check                does everything still work? Only what changed is opened, all of it with: check all
    python shared/engine.py keep "what is better"   check, and only if all is well this becomes the new good version
    python shared/engine.py undo [NUMBER]        back to the last good version (or that one). What stood there before is kept too
    python shared/engine.py list                 all good versions and what each one made better

Your films, notes, voices and Python parts are never touched by undo. Tune as long as you like: there is no end and no last version.
"""
import glob, hashlib, json, os, py_compile, random, re, subprocess, sys, tempfile, time, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAFE, STATE, STYLES = os.path.join(ROOT, "safe"), os.path.join(ROOT, "engine_state.json"), os.path.join(ROOT, "shared", "styles")
APART = {".venv", ".git", "tools", "assets", "sources", "my_videos", "safe", "engine_state.json"}
JUDGES = ("shared/quality_check.py", "shared/research.py", "shared/shot_plan.py", "shared/story_test.py", "shared/fresh_review.py", "shared/acting_check.py", "shared/editor_eye.py", "shared/style_better.py", "shared/engine.py", "shared/sculpted/proof.py", "guides/REVIEW.md", "shared/master_judge.py", "guides/MASTER_EYE.md")
KEEP = 9                                       # good versions that stay, and always the very first one


def load(f, other=None):
    try:
        with open(f, encoding="utf-8-sig") as h:
            return json.load(h)
    except (OSError, ValueError):
        return other


def write(f, d):
    with open(f, "w", encoding="utf-8") as h:
        json.dump(d, h, indent=1, ensure_ascii=False)


def files():
    out = []
    for r, ds, fs in os.walk(ROOT):
        if r == ROOT:
            ds[:] = [d for d in ds if d not in APART]
        ds[:] = [d for d in ds if d != "__pycache__"]
        out += [os.path.relpath(os.path.join(r, f), ROOT).replace("\\", "/") for f in fs if not (r == ROOT and f in APART)]
    return sorted(out)


def prints(names):
    d = {}
    for n in names:
        with open(os.path.join(ROOT, n), "rb") as h:
            d[n] = hashlib.sha256(h.read()).hexdigest()[:16]
    return d


def functions():
    """The ready functions of every style: finished films use them, so none may disappear."""
    import style_better
    return {n: sorted(style_better.functions(os.path.join(STYLES, s["folder"]))) for n, s in load(os.path.join(STYLES, "styles.json"))["styles"].items() if s.get("folder")}


def versions():
    return sorted((load(f) for f in glob.glob(SAFE + "/*.json")), key=lambda v: v["number"])


def base():
    """The good version this folder stands on: the newest one, or the one somebody went back to."""
    v, n = versions(), load(STATE, {}).get("good_version")
    return next((x for x in v if x["number"] == n), v[-1] if v else None)


def save(why, name=None):
    os.makedirs(SAFE, exist_ok=True)
    now = files()
    n = name or (versions()[-1]["number"] + 1 if versions() else 1)
    z = os.path.join(SAFE, f"{n}.zip")
    with zipfile.ZipFile(z + ".part", "w", zipfile.ZIP_DEFLATED, compresslevel=5) as h:
        for f in now:
            h.write(os.path.join(ROOT, f), f)
    os.replace(z + ".part", z)
    if name is None:
        write(os.path.join(SAFE, f"{n}.json"), {"number": n, "day": time.strftime("%Y-%m-%d %H:%M"), "why": why, "files": prints(now), "functions": functions()})
        write(STATE, {**load(STATE, {}), "good_version": n})
        for v in versions()[1:-KEEP]:
            for end in (".zip", ".json"):
                os.remove(os.path.join(SAFE, f"{v['number']}{end}"))
        print(f"good version {n} is safe: {why}")
    return n


def check(everything=False, judges_may=False):
    """Everything that is broken, in plain words. Empty = all is well."""
    old, bad = base(), []
    now = prints(files())
    was = old["files"] if old else {}
    new = sorted(f for f in now if now[f] != was.get(f)) if old and not everything else sorted(now)
    print(f"{len(new)} files " + (f"changed since good version {old['number']}" if old and not everything else "to check"))
    for f in new:
        try:
            if f.endswith(".py"):
                py_compile.compile(os.path.join(ROOT, f), cfile=os.path.join(tempfile.gettempdir(), "engine_check.pyc"), doraise=True)
            elif f.endswith(".json"):
                with open(os.path.join(ROOT, f), encoding="utf-8-sig") as h:
                    json.load(h)
        except (py_compile.PyCompileError, ValueError, SyntaxError) as e:
            bad.append(f"{f} can not be read any more: {str(e).strip().splitlines()[-1][:160]}")
    bad += [f"{f} is gone" for f in was if f not in now and not f.startswith("shared/styles/progress/")]
    if old and not judges_may:
        bad += [f"{f} was changed. It judges the films: a softer judge is not a better engine. Put it back, or, when the person has read the change and said yes: keep \"...\" --judges" for f in JUDGES if now.get(f) != was.get(f) and f in now]
    if any(b.startswith("shared/styles/styles.json") for b in bad):
        return bad
    styles = load(os.path.join(STYLES, "styles.json"))["styles"]
    for n, s in styles.items():
        miss = [k for k in ("name", "kind", "good_for", "ready", "feel", "when", "not_when") if not s.get(k)]
        if miss:
            bad.append(f"style {n} in styles.json lacks: {', '.join(miss)}")
        if s.get("folder") and not os.path.exists(os.path.join(STYLES, s["folder"], "index.html")):
            bad.append(f"style {n} has no index.html in {s['folder']}")
    if bad:
        return bad                             # first the simple faults, opening everything takes longer
    if old:
        have = functions()
        bad += [f"style {n}: these functions are gone, finished films need them: {', '.join(gone)}" for n, f in old["functions"].items() if n in have and (gone := sorted(set(f) - set(have[n])))]
        bad += [f"style {n} is gone from styles.json" for n in old["functions"] if n not in have]
    common = everything or not old or any(f.startswith("shared/styles/common/") or f == "shared/any_style.py" for f in new)
    todo = [n for n, s in styles.items() if s.get("folder") and (common or any(f.startswith(f"shared/styles/{s['folder']}/") for f in new))]
    if todo:
        print(f"opening {len(todo)} styles ...", flush=True)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "shared", "any_style.py"), "test", *todo], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT, stdin=subprocess.DEVNULL)
        if r.returncode:
            bad += [f"style {x}" for x in r.stdout.splitlines() if re.match(r"\d+ .+ (BROKEN:|EMPTY)", x)] or ["the styles could not be tested: " + (r.stderr or r.stdout).strip()[-300:]]
    if everything or not old or any(f.startswith("paper_theatre/") for f in new):
        print("one short film in paper theatre ...", flush=True)
        sys.path.insert(0, ROOT)
        try:
            import setup
            with tempfile.TemporaryDirectory() as d:
                setup.test_film(d, quiet=True)
        except (subprocess.CalledProcessError, OSError, SystemExit) as e:
            bad.append(f"paper theatre makes no film any more: {str(e)[:200]}")
    if any(f.startswith("room_3d/") for f in new) and not everything:
        print("NOTE: the 3D rooms were changed. Only their files were read. Make one picture yourself: python room_3d/run.py look (see room_3d/HOWTO.md)")
    return bad


def keep(what, judges=False):
    bad = check(judges_may=judges)
    if bad:
        print("NOT KEPT. Broken:\n  - " + "\n  - ".join(bad) + "\nRepair it, or go back: python shared/engine.py undo")
        return 1
    save(what)
    print("ALL WELL. This is the new good version.")


def undo(number=None):
    v = next((x for x in versions() if str(x["number"]) == str(number)), None) if number else base()
    if not v:
        sys.exit("There is no such safe version. python shared/engine.py list shows them.")
    z = os.path.join(SAFE, f"{v['number']}.zip")
    with zipfile.ZipFile(z) as h:
        if h.testzip():
            sys.exit(f"{z} is damaged, nothing was changed. Take an older one: undo NUMBER")
        save("before undo", "before_undo")
        good = set(h.namelist())
        for f in files():
            if f not in good:
                os.remove(os.path.join(ROOT, f))
        h.extractall(ROOT)
    write(STATE, {**load(STATE, {}), "good_version": v["number"]})
    print(f"Back at good version {v['number']} ({v['day']}: {v['why']}). What stood here a minute ago is in safe/before_undo.zip.")


def passed():
    return sum(1 for f in glob.glob(ROOT + "/my_videos/**/*_quality.json", recursive=True) if (load(f) or {}).get("passed"))


def level():
    subprocess.run([sys.executable, os.path.join(ROOT, "setup.py"), "missing"], stdin=subprocess.DEVNULL)        # something gone since last time? The AI says it, nobody has to find out
    n, eyes = passed(), (load(STATE) or {}).get("eyes")
    if eyes is not True:
        print("EYES: " + ("this AI could not read the test picture. It must not judge pictures: another model, or the person looks at every still." if eyes is False else "not tested yet: python shared/engine.py eyes"))
    print(f"{n} film{'s' * (n != 1)} passed the checks so far.")
    if n < 2:
        print("LEVEL 1, first steps. Realistic: up to 20 seconds, one style, one place, at most two people, one story moment. Best start: a sculpted style (shared/sculpted/make.py), because its example already works and looks good: keep its place and light, change the story, the people, the words, then place by place. Or a flat style with ready figures (1, 4, 11, 22, 33, 34) or a narrator style (10, 16, 36, 37).\n"
              "Not yet: a place built from nothing, mixing styles, fights, crowds, films over 20 seconds. Say this to the person before you start. Level 2 after two passed films.")
    elif n < 5:
        print("LEVEL 2. Realistic: up to 60 seconds, two or three places, own things and rooms in the style, own sculpted people and places, a new style from reference pictures (shared/sculpted/NEW_STYLE.md), one guest style or a material. Not yet: fights, crowds, films of several minutes in one go. Level 3 after five passed films.")
    else:
        print("LEVEL 3. Everything the styles can do; longer films scene by scene, each scene checked for itself. Still weak for everybody: crowds, fights, walking sideways in the flat styles.")


def eyes(*answer):
    st = load(STATE, {})
    pic = os.path.join(ROOT, "my_videos", "eye_test.png")
    if not answer:
        from PIL import Image, ImageDraw, ImageFont
        n, word = random.randint(3, 8), random.choice("RIVER CANDLE WINDOW GARDEN SILVER BRIDGE POCKET THUNDER".split())
        im = Image.new("RGB", (640, 420), "#f3ead6")
        d, font = ImageDraw.Draw(im), ImageFont.truetype(os.path.join(STYLES, "common", "fonts", "Poppins-Bold.ttf"), 54)
        spots = random.sample([(x, y) for x in range(60, 600, 90) for y in (70, 160)], 12)
        for i, (x, y) in enumerate(spots):
            (d.ellipse if i < n else d.rectangle)((x - 26, y - 26, x + 26, y + 26), fill=random.choice(("#e2362b", "#2f5fd0", "#3f9f5a", "#f6a92a")))
        d.text((random.randint(60, 260), 290), word, font=font, fill="#1c1822")
        os.makedirs(os.path.dirname(pic), exist_ok=True)
        im.save(pic)
        write(STATE, {**st, "eye_test": hashlib.sha256(f"{n} {word}".encode()).hexdigest()})
        print(f"Open {pic} and LOOK at it. How many circles (not squares), which word? Then: python shared/engine.py eyes NUMBER WORD\nDo not calculate it with a program, that would only fool the person.")
        return
    ok = hashlib.sha256(" ".join(answer).upper().encode()).hexdigest() == st.pop("eye_test", None)
    write(STATE, {**st, "eyes": ok})
    print("RIGHT. This AI can look at its own pictures." if ok else "WRONG. Try once more with a new picture (eyes). Wrong again: tell the person that this AI model can not see well enough to check faces and hands, and that a stronger one is needed.")
    return 0 if ok else 1


def page():
    """START.html: every style as a picture, with the honest words beside it. Styles without a picture are drawn once."""
    d, pics = load(os.path.join(STYLES, "styles.json"))["styles"], os.path.join(STYLES, "menu")
    os.makedirs(pics, exist_ok=True)
    cards = []
    for n, s in d.items():
        f = os.path.join(pics, f"{int(n):02d}.jpg")
        if not os.path.exists(f) and s.get("folder"):
            import io
            import any_style as A
            from PIL import Image
            p = os.path.join(STYLES, s["folder"])
            im = Image.open(io.BytesIO(A.shoot((p, A.voice(p), s["size"], [3.0], None))[0][1]))
            im.resize((360, 360 * im.height // im.width)).save(f, quality=84)
        cards.append({"n": n, "name": s["name"], "kind": s["kind"], "ready": s["ready"], "when": s["when"], "not": s["not_when"], "example": s.get("example", ""), "care": s.get("care", ""), "good": s["good_for"],
                      "pics": [f"shared/styles/menu/{os.path.basename(x)}" for x in [f] + sorted(glob.glob(f[:-4] + "_*.jpg")) if os.path.exists(x)]})
    import ast
    ex, own = os.path.join(ROOT, "shared", "sculpted", "examples"), []
    for n, f in [(str(int(os.path.basename(f)[:2])), f) for f in sorted(glob.glob(ex + "/[0-9][0-9].py"))] + [(k, os.path.join(ex, k + ".py")) for k in (load(os.path.join(ex, "own_styles.json")) or {})]:
        with open(f, encoding="utf-8") as h:
            said = " ".join((ast.get_docstring(ast.parse(h.read())) or "").split())
        name, _, rest = said.partition(": "); about, _, story = rest.partition("Story: "); makes = about.partition("What makes it")[2].lstrip(": ") or about; pics_ = [f"shared/sculpted/examples/{os.path.basename(x)}" for x in sorted(glob.glob(f[:-3] + "_[1-9].jpg"))]
        own.append({"n": "S" + n if n.isdigit() else "S*", "say": n, "name": name.lstrip("0123456789 ").capitalize(), "kind": "sculpted", "ready": "sculpted", "when": (about.partition(". What makes")[0] or makes).strip(), "not": "", "example": story.strip(), "care": makes.strip(), "good": "", "pics": pics_})
    cards = own + cards
    with open(os.path.join(ROOT, "shared", "start_page.html"), encoding="utf-8") as h:
        t = h.read()
    with open(os.path.join(ROOT, "START.html"), "w", encoding="utf-8", newline="\n") as h:
        h.write(t.replace("/*STYLES*/[]", json.dumps(cards, ensure_ascii=False).replace("</", "<\\/")).replace("{COUNT}", str(len(cards))))
    print(f"START.html: {len(cards)} styles")


def main():
    a = sys.argv[1:]
    if a == ["check"] or a == ["check", "all"]:
        bad = check(len(a) == 2)
        print("ALL WELL" if not bad else "BROKEN:\n  - " + "\n  - ".join(bad))
        return len(bad)
    if a[:1] == ["keep"] and len(a) > 1:
        return keep(a[1], "--judges" in a)
    if a[:1] == ["save"]:
        save(a[1] if len(a) > 1 else "saved by hand")
    elif a[:1] == ["undo"]:
        undo(*a[1:2])
    elif a[:1] == ["list"]:
        now = (base() or {}).get("number")
        print("\n".join(f"{v['number']:>4}  {v['day']}  {v['why']}" + ("   <- here" if v["number"] == now else "") for v in versions()) or "nothing saved yet: python shared/engine.py save \"first\"")
    elif a[:1] == ["eyes"]:
        return eyes(*a[1:])
    elif a in (["level"], ["page"]):
        {"level": level, "page": page}[a[0]]()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    sys.exit(main())
