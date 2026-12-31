"""Films with sculpted people: twelve styles, each with its own people, its own place and its own little story. All our own, calculated in Blender. No picture AI.

    python shared/sculpted/make.py styles                    the twelve styles
    python shared/sculpted/make.py new STYLE FOLDER          a finished example to change: scene.py, sound_scene.json, style.json
    python shared/sculpted/make.py cast FOLDER               everybody big, three sides, four feelings, on one sheet (about 30 s). Design people HERE
    python shared/sculpted/make.py sound FOLDER              voices that act + sounds + the time of every word -> FOLDER/snd ("language": "hi" for Hindi)
    python shared/sculpted/make.py check FOLDER              the whole film without drawing it: cut or covered heads, and does anybody act (about a minute)
    python shared/sculpted/make.py stills FOLDER [1.2,3.5]   pictures on one sheet; without times: the middle of every sentence
    python shared/sculpted/make.py learn FOLDER PICTURE ...  A NEW STYLE from reference pictures: measures them, starts from our nearest style, writes STYLE_CARD.md (guide: NEW_STYLE.md)
    python shared/sculpted/make.py beside FOLDER             the reference and ours side by side, and what is still different
    python shared/sculpted/make.py keep FOLDER NAME          the user said yes: the new style belongs to the engine from now on
    python shared/sculpted/make.py blocks FOLDER             draws every mood of light and every material once (ready made: examples/blocks.jpg, examples/looks.jpg)
    python shared/sculpted/make.py proof FOLDER one 1.0      a NEW style: ONE picture of the film first, until it stands beside the reference. Only then the other places
    python shared/sculpted/make.py flow FOLDER               a tiny MOVING preview: does every sentence happen in the picture, does it move enough? Before `proof`; without it `film` does not start
    python shared/sculpted/make.py proof FOLDER              SAMPLES in full quality before the film: one for every 12 seconds, never fewer than four (2 minutes = 10). All must pass, a stranger judges them mixed with the reference
    python shared/sculpted/make.py film FOLDER [720]         the whole film with captions (720 = quick test); goes on where it stopped

12 new pictures a second, as in real stop motion; "pps": 24 in style.json for a world that shall look real. FOLDER lies in C:/engine_work/<name>. Read HOWTO.md first.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.stdout.reconfigure(encoding="utf-8", errors="replace")           # Windows cannot print Hindi otherwise
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); KIT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "paper_theatre", "sound")
STYLES = {1: ("paper theatre", "paper"), 2: ("doll's house", ""), 3: ("look inside a thing", ""), 4: ("flat comic", "comic"), 5: ("you are ...", ""), 6: ("table from above", ""), 22: ("toy figures", ""), 23: ("life game house", ""),
          24: ("science film", ""), 25: ("moving icons", ""), 26: ("paper and clay", ""), 27: ("a hand draws it", "pencil")}
CAPTION = {3: .86, 4: .885}                                                    # how high the words stand (0 = below, 1 = above); .21 if nothing is said here. The words must never cover the thing the film is about
PPS = 12


def blender():
    own = shutil.which("blender")                                                # the one in tools/ of the kit
    if own:
        return own
    f = sorted(glob.glob("C:/Program Files/Blender Foundation/*/blender.exe"))
    if not f:
        sys.exit("TELL THE PERSON, in their language: Blender is not on this computer (free, blender.org). It builds the sculpted people, without it only the drawn styles work. I can install it: python setup.py yes")
    return f[-1]


def room(where, stop=True):
    """GB free on the drive, and refuses under the limit. A heavy scene lets Windows blow up its swap file: on 30 December a render of a few MB took 7 GB of the drive."""
    d = shutil.disk_usage(os.path.splitdrive(os.path.abspath(where))[0] + os.sep); free, least = d.free / 1e9, min(20, d.total * .05 / 1e9)
    if stop and free < least:
        sys.exit(f"Only {free:.1f} GB free on this drive, {least:.0f} GB have to stay free: nothing is rendered. Clean up first (show the user what you would delete), or make the scene lighter: fewer faces, shared meshes, smaller pictures")
    return free >= least


def guarded(cmd, stdout, stderr, timeout):
    """Runs our own Blender and looks at the drive every 5 seconds; too full for half a minute: stops this one render, finished pictures stay."""
    p = subprocess.Popen(cmd, stdout=stdout, stderr=stderr); t0, low = time.time(), 0
    while True:
        try:
            p.wait(5); return p
        except subprocess.TimeoutExpired:
            low = 0 if room(cmd[-3], False) else low + 1
            if low > 5 or time.time() - t0 > timeout:
                p.kill(); p.wait()
                if low > 5:
                    room(cmd[-3]); sys.exit("The drive was nearly full while rendering, so this render was stopped. Make the scene lighter: fewer faces, shared meshes")
                raise


def run(folder, job, times, out, percent, samples, wait=3600, again=2):
    os.makedirs(out, exist_ok=True); log = os.path.join(out, "blender.log"); room(out)
    with open(log, "w", encoding="utf-8") as f:
        r = guarded([blender(), "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(HERE, "stage.py"), "--", folder, job, ",".join(f"{i}:{t:.4f}" for i, t in times), out, str(percent), str(samples)], stdout=f, stderr=subprocess.STDOUT, timeout=wait)
    text = open(log, encoding="utf-8", errors="replace").read()
    if (r.returncode or "DONE" not in text) and "Traceback" not in text and again:                       # the laptop was too busy, not our mistake: finished pictures stay
        print("Blender broke off (memory busy?), I wait 20 s and go on", flush=True); time.sleep(20); return run(folder, job, times, out, percent, samples, wait, again - 1)
    if r.returncode or "DONE" not in text:
        sys.exit("Blender stopped:\n" + "\n".join(text.splitlines()[-14:]))
    for q in sorted({x for x in text.splitlines() if x.startswith("MIND")}):
        print(q)
    return json.load(open(os.path.join(out, "seen.json"), encoding="utf-8"))


def cast(folder, samples="40"):
    """Everybody of the scene big, from three sides, with feelings: one sheet."""
    if "CAST = {}" in open(os.path.join(folder, "scene.py"), encoding="utf-8").read():
        return print("this style has no people")
    from PIL import Image
    out = os.path.join(folder, "cast"); shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    r = subprocess.run([blender(), "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(HERE, "cast.py"), "--", folder, out, samples], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1200)
    if r.returncode or "DONE" not in r.stdout:
        sys.exit("Blender stopped:\n" + "\n".join((r.stdout + r.stderr).splitlines()[-14:]))
    who = list(dict.fromkeys(os.path.basename(f).rsplit("_", 1)[0] for f in sorted(glob.glob(os.path.join(out, "*.png"))))); names = ("front", "three", "talk", "side", "body")
    sheet = Image.new("RGB", (540 * len(names), 700 * len(who)))
    for y, w in enumerate(who):
        for x, n in enumerate(names):
            sheet.paste(Image.open(os.path.join(out, f"{w}_{n}.png")).convert("RGB"), (540 * x, 700 * y))
    sheet.save(os.path.join(folder, "cast.jpg"), quality=92); print("LOOK at", os.path.join(folder, "cast.jpg"), "- would you know each one by the shadow alone?")


def style(folder):
    return json.load(open(os.path.join(folder, "style.json"), encoding="utf-8"))


def speed(folder):
    """Pictures a second and fineness of this film, from style.json: "pps": 12 (puppets, stop motion, the usual) or 24 (looks filmed: water, flight, inside a body); "samples": 64 is usual, 192 for wet, see-through, very fine things."""
    global PPS
    s = style(folder); PPS = int(s.get("pps", 12))
    if PPS not in (12, 24):
        sys.exit('style.json: "pps" is 12 or 24')
    return max(16, min(512, int(s.get("samples", 24 if s.get("look") else 64))))


def timeline(folder):
    p = os.path.join(folder, "snd", "timeline.json")
    if not os.path.exists(p):
        sys.exit("first: make.py sound " + folder)
    return json.load(open(p, encoding="utf-8"))


def finish(src, dst, look, done=1.0):
    """Drawn looks: .exr -> picture."""
    if look:
        import draw
        draw.draw(look, src, dst, **({"done": done} if look == "pencil" else {}))
        os.remove(src)
    elif src != dst:
        os.replace(src, dst)


def pencil_done(t, T):
    """The hand needs the first 60 % of the film for the drawing."""
    return min(1.2, .10 + t / (T["duration_s"] * .60)) if T else 1.2                    # over 1: the hand goes away


def dark_faces(pic, rec):
    """A face that nobody can see is a fault, even if nothing covers it."""
    from PIL import Image
    im = Image.open(pic).convert("L"); w, h = im.size; out = []
    for n, p in rec["people"].items():
        x0, y0, x1, y1 = p["box"]
        if p["front"] > .3 and p["inside"] > .8 and (y1 - y0) > .10:
            b = im.crop((int((x0 + (x1 - x0) * .25) * w), int((y0 + (y1 - y0) * .35) * h), int((x1 - (x1 - x0) * .25) * w), int((y0 + (y1 - y0) * .80) * h))); m = sum(i * n for i, n in enumerate(b.histogram())) / max(1, b.width * b.height)
            if m < 52:
                out.append(f"{n}: the face is dark ({m:.0f} of 255): put place.faces_light() or a lamp there")
    return out


def caption_on_face(seen, T, up):
    """The words may stand on a coat or on the ground, never on a face."""
    for r in seen.values():
        if any(c["start"] <= r["t"] < c["end"] for c in T["captions"]):
            for n, p in r["people"].items():
                x0, y0, x1, y1 = p["box"]; over = min(y1, 1 - up) - max(y0 + (y1 - y0) * .25, 1 - up - .048)
                if p["front"] > .1 and p["inside"] > .6 and over > .015 and x1 > .12 and x0 < .88:
                    r["bad"].append(f"{n}: the words stand on the face; put another \"caption\" height into style.json (now {up})")
    return seen


def words_on(pic, t, ass):
    """Burn the words of second t into one still, so that you see what the viewer sees."""
    tmp = pic + ".w.png"; w = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.basename(pic), "-vf", f"setpts=PTS+{t:.3f}/TB,ass={os.path.basename(ass)}:shaping=complex", "-frames:v", "1", "-update", "1", os.path.basename(tmp)], cwd=os.path.dirname(pic), capture_output=True, text=True)
    if w.returncode == 0 and os.path.exists(tmp):
        os.replace(tmp, pic)
    else:
        print("the words could not be drawn:", w.stderr[-200:])


def tell(seen, name=""):
    bad = {}
    for i in sorted(seen, key=lambda k: seen[k]["t"]):
        for b in seen[i]["bad"]:
            bad.setdefault(b.split(":")[0] + ":" + "".join(c for c in b.split(":", 1)[1] if not c.isdigit()), []).append((seen[i]["t"], b))
    for v in bad.values():
        print(f"  WRONG {v[0][0]:.1f}-{v[-1][0]:.1f} s  {v[0][1]}")
    print(f"{name} {'nothing wrong found' if not bad else str(len(bad)) + ' kinds of faults: repair scene.py first'}")
    return not bad


def captions(T, path, w=1080, h=1920, up=.21):
    """Words appear as they are spoken; the word that is said now is yellow. Long lines wrap cleanly with \\N so captions stay inside 82% frame width. Hindi needs shaping=complex in the ffmpeg filter, otherwise the letters stand wrong."""
    tc = lambda s: f"{int(s // 3600)}:{int(s // 60 % 60):02d}:{s % 60:05.2f}"
    hindi = any("\u0900" <= c <= "\u097f" for q in T["captions"] for c in q["text"]); font = ("Kohinoor Devanagari" if hindi else "Arial Black") if __import__("sys").platform == "darwin" else "Nirmala UI" if hindi else "Segoe UI Black"; fsize = 84 if hindi else 78
    head = f"[Script Info]\nPlayResX: {w}\nPlayResY: {h}\nWrapStyle: 2\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: C,{font},{fsize},&H00FFFFFF,&H00FFFFFF,&H00140C08,&H80000000,-1,0,0,0,100,100,0,0,1,7,3,2,70,70,{int(h * up)},1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    try:
        from PIL import ImageFont
        pf = ImageFont.truetype(os.path.join(__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts"), "nirmalab.ttf" if hindi else "arialbd.ttf"), fsize)
        wide = lambda txt: (pf.getlength(txt) + 14) / w > 0.80
    except Exception:
        wide = lambda txt: len(txt) > 22
    out, W = [], T["words"]; k = 0
    for c in T["captions"]:
        n = len(c["text"].split()); q = W[k:k + n]; k += n
        br = n // 2 if n > 1 and wide(" ".join(y["t"] for y in q)) else None
        for j, x in enumerate(q):
            a, b = c["start"] if j == 0 else x["s"], q[j + 1]["s"] if j + 1 < n else c["end"]
            if b > a:
                parts = [("{\\c&H3FD2FF&}" + y["t"] + "{\\c&HFFFFFF&}") if m == j else y["t"] for m, y in enumerate(q)]
                text = (" ".join(parts[:br]) + "\\N" + " ".join(parts[br:])) if br else " ".join(parts)
                out.append(f"Dialogue: 0,{tc(a)},{tc(b)},C,,0,0,0,,{text}")
    open(path, "w", encoding="utf-8").write(head + "\n".join(out) + "\n")


def own_styles():
    p = os.path.join(HERE, "examples", "own_styles.json"); return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def name_of(n):
    return STYLES[int(n)][0] if str(n).isdigit() else own_styles()[n]["name"]


def new(n, folder):
    """n = a number of the twelve or the name of a style that was learned (`keep`)."""
    n, own = str(n), own_styles()
    if n.isdigit() and int(n) in STYLES:
        f, s = f"{int(n):02d}", {"style": int(n), "name": STYLES[int(n)][0], "look": STYLES[int(n)][1], "caption": CAPTION.get(int(n), .21)}
    elif n in own:
        f, s = n, {"style": n, **own[n]}
    else:
        sys.exit(f"TELL THE PERSON: there is no sculpted style \"{n}\" here. There are: " + ", ".join([f"{k} {v[0]}" for k, v in sorted(STYLES.items())] + sorted(own)) + ". A new one can be learned from their pictures (NEW_STYLE.md): about a day, and it does not always succeed.")
    os.makedirs(folder, exist_ok=True); shutil.copy(os.path.join(HERE, "examples", f + ".py"), os.path.join(folder, "scene.py")); shutil.copy(os.path.join(HERE, "examples", f + ".json"), os.path.join(folder, "sound_scene.json"))
    json.dump(s, open(os.path.join(folder, "style.json"), "w"), indent=1); print("ready:", folder, "- now change scene.py and sound_scene.json, then: sound, check, stills, film")


HINDI = {n: w for n, w in enumerate("शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस".split())} | {25: "पच्चीस", 30: "तीस", 40: "चालीस", 50: "पचास", 60: "साठ", 70: "सत्तर", 80: "अस्सी", 90: "नब्बे", 99: "निन्यानवे", 100: "सौ", 180: "एक सौ अस्सी", 200: "दो सौ", 400: "चार सौ", 500: "पाँच सौ", 1000: "हज़ार"}


def sound(folder):
    p = os.path.join(folder, "sound_scene.json"); s = json.load(open(p, encoding="utf-8")); takes = os.path.join(folder, "takes")
    sys.path.insert(0, KIT); import act
    if not os.path.exists(os.path.join(act.TOOL, ".venv", "Scripts", "python.exe")):
        print("The voices that ACT are not installed here, so the simple voices speak now (clear, but flat). For acting voices, once, about 9 GB (ask the person first): python setup.py yes")
    elif any("act" in q and not q.get("wav") for q in s["phrases"]):
        import difflib
        left = [i for i, q in enumerate(s["phrases"]) if "act" in q and not q.get("wav")]; best = {}
        for again in range(3):                                                                          # what was not clear is spoken again by itself: calmer, slower, without dots at the end
            if not left:
                break
            t, out, f = json.loads(json.dumps(s)), os.path.join(takes, "again%d" % again if again else ""), p
            if again:
                for i in left:
                    q = t["phrases"][i]; q["act"] = {**q["act"], "feeling": max(.3, q["act"].get("feeling", .6) - .2 * again), "pace": .5, "temperature": .8 - .15 * again, "takes": 3}; q["say"] = q.get("say", q["text"]).replace("...", "").replace("\u2026", "").strip()
                f = os.path.join(takes, "again.json"); json.dump(t, open(f, "w", encoding="utf-8"), ensure_ascii=False)
            subprocess.run([sys.executable, os.path.join(KIT, "act.py"), f, out, *map(str, left)], check=True); got = json.load(open(os.path.join(out, "takes.json"), encoding="utf-8"))
            for x in got:                                                                               # the listener writes 40 where the voice said "forty" in Hindi: that is clear, not a fault
                said = re.sub(r"\d+", lambda m: HINDI.get(int(m[0]), m[0]), x["heard"])
                flat = lambda q: re.sub(r"[^\w\u0900-\u097f]", "", q.lower())
                if flat(said) == flat(s["phrases"][x["phrase"]]["text"]):                                # "Stay awhile" heard as "stay a while" is clear too
                    x["all_words"] = True
                if said != x["heard"] and difflib.SequenceMatcher(None, said.replace(" ", ""), re.sub(r"[^\w\u0900-\u097f]", "", s["phrases"][x["phrase"]]["text"])).ratio() >= .80:
                    x["all_words"] = True
            for i in left:
                longest = 1.3 + .14 * len(s["phrases"][i]["text"].replace(" ", "")); q = [x for x in got if x["phrase"] == i and x["seconds"] <= longest]                    # longer than anybody needs for these words: the voice babbles on
                ok = [x for x in q if x["all_words"]]
                if ok:                                                                                  # the clearest take; of equally clear ones the one that acts most; a take that drags on has breathing or noise in it
                    best[i] = (2, max((x for x in ok if x["seconds"] <= min(y["seconds"] for y in ok) * 1.35), key=lambda x: x["feeling"]))
                for x in q if not ok else ():
                    r = difflib.SequenceMatcher(None, x["heard"].replace(" ", ""), s["phrases"][i]["text"].replace(" ", "")).ratio()
                    if r > .45 and r > best.get(i, (0,))[0]:
                        best[i] = (r, x)
            left = [i for i in left if best.get(i, (0,))[0] < 2]
        for i, (r, x) in best.items():
            s["phrases"][i]["wav"] = x["out"]
        for i in left:
            print(f"LISTEN: sentence {i} was never quite clear ({best[i][1]['heard'] if i in best else 'only babble: the simple voice of the same person speaks it'}): shorter or other words help")
        json.dump(s, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    subprocess.run([sys.executable, os.path.join(KIT, "make_sound.py"), p, os.path.join(folder, "snd")], check=True)


def check(folder):
    """The whole film without rendering, about a minute: heads, covered faces, captions, and whether anybody acts. Cheaper than a film nobody wants to see."""
    speed(folder); T = timeline(folder); n = int(round(T["duration_s"] * PPS)); names = [f"{i:04d}" for i in range(n)]
    seen = run(folder, "check", [(k, i / PPS) for i, k in enumerate(names)], os.path.join(folder, "check"), 50, 1)
    acting(folder, T, [seen[k] for k in names]); out = tell(caption_on_face(seen, T, style(folder).get("caption", .21)), "check:")
    sys.path.insert(0, os.path.dirname(HERE)); import acting_check as A
    with open(os.path.join(folder, "film_acting.json"), encoding="utf-8") as f:
        d = json.load(f)
    faults = [] if d.get("no_people") else A.judge(d, A.voice(os.path.join(folder, "snd", "audio_mix.wav"), d["fps"]))
    print("acting: " + ("good, somebody does something in every shot" if not faults else "NOT READY. Repair this in pose() before the film; quality_check.py asks the same afterwards:"))
    for q in faults:
        print(f"  {q['t']:5.2f} s  {q['fault']}: {q['what']}")
    return out


def stills(folder, when=None):
    from PIL import Image
    T, look = timeline(folder), style(folder).get("look"); out = os.path.join(folder, "stills"); shutil.rmtree(out, ignore_errors=True)
    ts = [float(x) for x in when.split(",")] if when else [(q["start"] + q["end"]) / 2 for q in T["lines"]]
    seen = run(folder, "stills", [(f"{i:02d}", t) for i, t in enumerate(ts)], out, 50, 48)
    sys.path.insert(0, HERE)
    for i, t in enumerate(ts):
        a, b = os.path.join(out, f"{i:02d}" + (".exr" if look else ".png")), os.path.join(out, f"{i:02d}.png"); finish(a, b, look, pencil_done(t, T)); seen[f"{i:02d}"]["bad"] += dark_faces(b, seen[f"{i:02d}"]) if not look else []
    up = style(folder).get("caption", .21); ass = os.path.join(out, "words.ass"); captions(T, ass, up=up); caption_on_face(seen, T, up); F = []
    for i, t in enumerate(ts):
        b = os.path.join(out, f"{i:02d}.png"); words_on(b, t, ass); F.append(Image.open(b).convert("RGB"))
    sheet = Image.new("RGB", (sum(f.width + 8 for f in F), F[0].height)); x = 0
    for f in F:
        sheet.paste(f, (x, 0)); x += f.width + 8
    p = os.path.join(folder, "stills.jpg"); sheet.save(p, quality=92); print(p); return tell(seen, "stills:")


def acting(folder, T, pics):
    """film_acting.json for shared/quality_check.py: what the mouths, hands and eyes really did, straight from the pictures' own places. Without it no sculpted film could ever pass (29 Dec 2026)."""
    twice = lambda v: [x for x in v for _ in range(24 // PPS)]; P = {}
    jump = [i == 0 or max(abs(a - b) for a, b in zip(q["cam"], pics[i - 1]["cam"])) > .12 for i, q in enumerate(pics)]
    calm = [i > 0 and not jump[i] and max(abs(a - b) for a, b in zip(q["cam"], pics[i - 1]["cam"])) < .0008 for i, q in enumerate(pics)]
    for who in sorted({w for q in pics for w in q["people"]}):
        r = [q["people"].get(who) for q in pics]; r = [x if x and x["inside"] > .3 else None for x in r]
        if not any(r):
            continue
        face = [x if x and x["front"] > .15 else None for x in r]; blink = [bool(x and x["blink"] > .5) for x in r]
        pts = {k: twice([(x.get("points") or {}).get(k) if x else None for x in r]) for k in ("hand_left", "hand_right", "hip")}
        P[who] = {"height": sorted(x.get("tall", 0) for x in r if x)[sum(1 for x in r if x) // 2], "mouth": twice([x["mouth"] if x else None for x in face]), "mouth_box": twice([x["mouth_box"] if x else None for x in face]),
                  "points": {"head": twice([x["head"] if x else None for x in r]), **pts}, "blinks": [round(i / PPS, 2) for i in range(1, len(r)) if blink[i] and not blink[i - 1]]}
    L = []
    for q in T["lines"]:
        a, b = int(q["start"] * 24), int(q["end"] * 24) + 1; m = (P.get(q["speaker"]) or {}).get("mouth", [])[a:b]
        L.append({"who": q["speaker"], "start": q["start"], "end": q["end"]} | ({} if any(v is not None for v in m) else {"offscreen": True}))      # the camera looks at the listener for the whole sentence
    d = {"fps": 24, "people": P, "lines": L, "camera_still": twice(calm), "shots": twice([f"s{sum(jump[:i + 1]):02d}" for i in range(len(pics))])}
    if not P:
        d["no_people"] = "a film with things only, nobody is in the picture"
    json.dump(d, open(os.path.join(folder, "film_acting.json"), "w", encoding="utf-8"))


def peaks(mp4, most=-1.1):
    """Packing the sound (AAC) makes single peaks louder than they were in the mix: measured in the finished film, and lowered there until no peak is above -1 dB. The loudness stays. (31 Dec 2026: -0.3 dB in a film whose mix was right)"""
    raw = os.path.join(os.path.dirname(os.path.abspath(mp4)), "snd", "audio_mix.wav"); limit = -1.6
    for _ in range(4):
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", mp4, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr; p = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
        if not p or float(p[-1]) <= most:
            return p and float(p[-1])
        limit -= float(p[-1]) - most + .15; tmp = mp4 + ".tmp.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp4, "-i", raw, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", f"aresample=192000,alimiter=limit={10 ** (limit / 20):.4f}:attack=2:release=60:level=0,aresample=48000", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", tmp], check=True); os.replace(tmp, mp4)
    return float(p[-1])


def film(folder, height="1920"):
    if height not in ("720", "1280", "540"):
        sys.path.insert(0, HERE); sys.modules.setdefault("make", sys.modules[__name__]); import proof, worlds; worlds.may_film(folder); proof.may_film(folder)
        if os.path.exists(os.path.join(HERE, "..", "improve.py")):                                      # the look of a stranger before hours of drawing
            sys.path.insert(0, os.path.join(HERE, "..")); import improve; improve.may_film(folder)
    fine = speed(folder); T, look = timeline(folder), style(folder).get("look"); pct = {"720": 67, "1280": 67, "540": 50}.get(height, 100); n = int(round(T["duration_s"] * PPS)); out = os.path.join(folder, f"pics_{pct}" + ("_24" if PPS == 24 else "")); os.makedirs(out, exist_ok=True); t0 = time.time()
    sys.path.insert(0, HERE); names = [f"{i:04d}" for i in range(n)]; raw = out + "/raw" if look else out
    todo = [(k, i / PPS) for i, k in enumerate(names) if not os.path.exists(f"{out}/{k}.png")]
    parts = [todo[i:i + 24] for i in range(0, len(todo), 24)] if look else ([todo] if todo else []); seen = {}
    with ThreadPoolExecutor(2) as ex:
        jobs = []
        for p in parts:                                                                                 # drawn looks: draw one part while the next is rendered, so the disk stays free
            seen.update(run(folder, "film", p, raw, pct, fine)); print(f"{p[-1][0]} of {n} pictures, {time.time() - t0:.0f} s", flush=True)
            if look:
                jobs += [ex.submit(finish, f"{raw}/{k}.exr", f"{out}/{k}.png", look, pencil_done(t, T)) for k, t in p]
        for j in jobs:
            j.result()
    try:                                                                                                # a film that went on after a stop: keep what was written down before
        seen = {k: v for k, v in json.load(open(os.path.join(folder, "acts.json"), encoding="utf-8")).items() if k in names and "cam" in v} | seen
    except (OSError, ValueError):
        pass
    left = [(k, i / PPS) for i, k in enumerate(names) if k not in seen]
    if left:
        seen.update(run(folder, "check", left, os.path.join(folder, "check"), 50, 1))
    json.dump(seen, open(os.path.join(folder, "acts.json"), "w", encoding="utf-8")); tell(seen, "film:"); acting(folder, T, [seen[k] for k in names])
    ass = os.path.join(folder, "captions.ass"); captions(T, ass, up=style(folder).get("caption", .21)); mp4 = os.path.join(folder, "film.mp4"); w, h = 1080 * pct // 100 // 2 * 2, 1920 * pct // 100 // 2 * 2
    vf = f"fps=24,scale={w}:{h}:flags=lanczos,ass='{ass.replace(os.sep, '/').replace(':', chr(92) + ':')}':shaping=complex,noise=alls=5:allf=t,format=yuv420p"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(PPS), "-i", f"{out}/%04d.png", "-i", os.path.join(folder, "snd", "audio_mix.wav"), "-vf", vf, "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4], check=True, cwd=folder)
    print(mp4, f"{time.time() - t0:.0f} s, loudest peak {peaks(mp4)} dB")


def what(n):
    """What makes this style itself: the first words of its example."""
    import ast
    return " ".join((ast.get_docstring(ast.parse(open(os.path.join(HERE, "examples", f"{int(n):02d}.py"), encoding="utf-8").read())) or "").split())


def blocks(folder, which="mood:evening,mood:studio,mood:day,mood:golden,mood:moon,mood:candle,mood:neon,mood:snow,mood:underwater,mood:horror,world:felt,world:porcelain,world:carved,world:plastic,block:felt,block:porcelain,block:carved,block:cardboard,block:stone,block:ice"):
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(folder, exist_ok=True); r = subprocess.run([blender(), "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(HERE, "blocks.py"), "--", folder, which], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(r.stdout[-1500:] + r.stderr[-1500:])
    names = which.split(","); S = Image.new("RGB", (5 * 366, -(-len(names) // 5) * 514), "#111"); f = ImageFont.truetype((__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/arialbd.ttf"), 22)
    for i, n in enumerate(names):
        S.paste(Image.open(os.path.join(folder, n.replace(":", "_") + ".png")).convert("RGB"), (i % 5 * 366, i // 5 * 514 + 30)); ImageDraw.Draw(S).text((i % 5 * 366 + 6, i // 5 * 514 + 3), n.replace("mood:", "mood ").replace("world:", "all in ").replace("block:", "S."), font=f, fill="white")
    S.save(os.path.join(folder, "blocks.jpg"), quality=88); print(os.path.join(folder, "blocks.jpg"))


def learned(job):
    sys.path.insert(0, HERE); sys.modules.setdefault("make", sys.modules[__name__])
    if job == "proof":
        import proof; return lambda folder, what=None, sec=1.0: proof.one(folder, float(sec)) if what == "one" else proof.proof(folder)
    if job == "flow":
        import worlds; return worlds.flow
    import learn; return getattr(learn, job)


if __name__ == "__main__":
    a = sys.argv[1:]; J = {"new": new, "cast": cast, "sound": sound, "check": check, "stills": stills, "film": film, "blocks": blocks}
    if not a or a[0] not in ("styles", "learn", "beside", "keep", "proof", "flow", *J) or (len(a) < 2 and a[0] != "styles"):
        sys.exit(__doc__)
    if a[0] == "styles":
        print(*(f"{k:3d}  {v[0]:18s} {what(k)}" for k, v in STYLES.items()), *(f"  *  {k}  (learned: make.py new {k} FOLDER)" for k in own_styles()), sep="\n")
    else:
        r = (J.get(a[0]) or learned(a[0]))(*([a[1], os.path.abspath(a[2])] if a[0] == "new" else [os.path.abspath(a[1]), *a[2:]])); sys.exit(1 if r is False else 0)
