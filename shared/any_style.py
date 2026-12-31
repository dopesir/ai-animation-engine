"""One tool for every style. 34 styles, one way: words, voice, scene, pictures, film, check.

    python shared/any_style.py menu                          START HERE: all styles for a person to choose from (picture: styles/MENU.jpg)
    python shared/any_style.py pick WORD WORD ...            which styles suit this story: pick crime map chase
    python shared/any_style.py list                          all styles: what each is good for, one line each
    python shared/any_style.py new NUMBER FOLDER             a fresh copy of the style in FOLDER (C:/engine_work/<name>)
    python shared/any_style.py parts FOLDER                  the toolbox of the style: every ready function with its line
    python shared/any_style.py sound FOLDER                  voices + sounds + the exact time of every word (FOLDER/sound_scene.json -> FOLDER/snd)
    python shared/any_style.py stills FOLDER [1.5,3,4.2]     pictures on one sheet; without times: the middle of every caption
    python shared/any_style.py film FOLDER [OUT.mp4]         the whole video with sound, subtitles and the data for the checks
    python shared/any_style.py paint PICTURE FOLDER          style 36: turns a picture we own into the brush strokes of FOLDER
    python shared/sculpted/make.py styles                    sculpted people with real light (12 looks, Hindi too): shared/sculpted/HOWTO.md
    python shared/any_style.py mix FOLDER [LEAD GUEST]       two styles in one video, or another material over a style: shared/style_mix.py explains it
    python shared/any_style.py better NUMBER [...]           make a style better, one step at a time, with proof: shared/style_better.py explains it
    python shared/any_style.py test [NUMBER ...]             opens every style (or these) and looks whether it draws (about 60 s)

How a scene knows the time: before the page runs, window.VOICE is there. Everything hangs on spoken words, nothing on guessed seconds:
    VOICE.at('cliff')        second when "cliff" is said (VOICE.at('cliff', 1) = the second time it is said)
    VOICE.line(2)            {who, start, end, text} of sentence 2 (from 0)
    VOICE.total              length of the video in seconds
    VOICE.mouth(t, 'mum')    0..1, how far mum's mouth is open at second t (0 when somebody else speaks)
    VOICE.caption(t)         {text, hot, start, end} or null
    VOICE.hit(t, 'music')    0..1, just struck = 1, then fading: music notes, or the name of a sound. Let every note move something
CRAFT.* (styles/common/craft.js) makes any 3D style look professional: real surfaces, smooth sculpted bodies, soft shadows, a shot list. Read styles/CRAFT.md first.
The scene draws the picture for second t and nothing else: same t, same picture. No Math.random(), no clocks.
Figures that speak: actor(ctx, t, 'mum', {...}) in style 11, speak(kid, 'mum', t, camera, 'happy') in style 22, ACT.three(...) in every other 3D style (styles/common/act.js).
Mouth, blinking and the data for acting_check.py come by themselves then.
Nobody speaks in the picture (only a narrator): "no_people": "why" in FOLDER/style.json.
"""
import contextlib
import functools
import http.server
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT, STYLES = os.path.dirname(HERE), os.path.join(HERE, "styles")
KIT = os.path.join(ROOT, "paper_theatre")
WORKERS, FPS = 4, 30
VOICE_JS = """(d => { const W = d.words, C = d.captions, L = d.lines, c = s => s.toLowerCase().replace(/[^a-z0-9']/g, '');
window.VOICE = { total: d.total, words: W, lines: L, captions: C, silent: d.silent,
  at(word, n = 0) { const k = W.filter(w => c(w.w) === c(word)); if (!k.length) { if (d.silent) return Math.min(d.total * .8, 1 + n); throw new Error('VOICE.at: nobody says "' + word + '"'); } return k[Math.min(n, k.length - 1)].s; },
  line: i => L[i] || (d.silent ? { who: null, start: Math.min(d.total * .8, i * 1.8), end: Math.min(d.total, i * 1.8 + 1.6), text: '' } : { who: null, start: 0, end: d.total, text: '' }),
  caption: t => C.find(q => t >= q.start && t < q.end) || null,
  hit(t, name = 'music', fade = .3) { let v = 0; for (const q of name === 'music' ? d.notes : d.cues.filter(q => q.sfx === name || q.name === name)) if (t >= q.t && t - q.t < fade * 6) v = Math.max(v, (q.g ?? 1) * Math.exp((q.t - t) / fade)); return v; },
  mouth(t, who) { const v = d.visemes[Math.max(0, Math.min(d.visemes.length - 1, Math.round(t * 30)))]; return v && v.speaker && (!who || v.speaker === who) ? v.open : 0; } }; })"""


def text(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def styles():
    return load(os.path.join(STYLES, "styles.json"))["styles"]


def of(folder):
    job = load(os.path.join(folder, "style.json"))
    s = styles()[str(job["style"])]
    return job, {**s, "size": job.get("size") or s["size"]}                 # "size": [1920, 1080] in FOLDER/style.json: some styles also work wide


def voice(folder, length=None):
    """What the page gets as window.VOICE. Without sound yet: a silent one, so the style's own example runs."""
    p = os.path.join(folder, "snd", "timeline.json")
    if not os.path.exists(p):
        return {"total": length or 6.0, "words": [], "lines": [], "captions": [], "visemes": [], "notes": [], "cues": [], "silent": True}
    d = load(p)
    n = {q["id"]: i for i, q in enumerate(d["lines"])}
    return {"total": d["duration_s"], "words": [{"w": w["t"], "s": w["s"], "e": w["e"], "line": n.get(w["line"], 0), "who": w["speaker"]} for w in d["words"]],
            "lines": [{"who": q["speaker"], "start": q["start"], "end": q["end"], "text": q["text"]} for q in d["lines"]],
            "captions": d["captions"], "visemes": [{"open": v["open"], "speaker": v["speaker"]} for v in d["visemes"]],
            "notes": d.get("notes", []), "cues": d.get("cues", []), "silent": False}


class Server(http.server.SimpleHTTPRequestHandler):
    """FOLDER first, then the shared parts (vendor, fonts). So a scene folder stays small."""
    folder, data = "", {}

    def log_message(self, *a):
        pass

    def translate_path(self, path):
        rel = re.sub(r"^/+", "", path.split("?")[0]).replace("node_modules/three/build/", "vendor/three/").replace("node_modules/three/examples/jsm/", "vendor/three/addons/")
        rel = re.sub(r"node_modules/.*/files/", "fonts/", rel)
        for base in (self.folder, os.path.join(STYLES, "common")):
            p = os.path.normpath(os.path.join(base, rel))
            if p.startswith(os.path.normpath(base)) and os.path.isfile(p):
                return p
        return os.path.join(self.folder, rel)

    def do_GET(self):
        name = self.path.split("?")[0].lstrip("/")
        text = None
        if name in ("", "index.html"):
            with open(os.path.join(self.folder, "index.html"), encoding="utf-8") as f:
                text = f.read()
            if not self.data["silent"]:
                text = re.sub(r'data-duration="[\d.]+"', f'data-duration="{self.data["total"]:.3f}"', text, count=1)
        elif name == "words.js" and self.data["words"]:                     # the stick figures read their captions from here
            text = "const WORDS=" + json.dumps(self.data["words"]) + ";"
        if text is None:
            return super().do_GET()
        b = text.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8" if name != "words.js" else "text/javascript")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)


def shoot(job):
    """[(t, jpg or None, acting)] for the given seconds. One browser, one page."""
    folder, data, size, times, out = job
    from playwright.sync_api import sync_playwright
    H = type("H", (Server,), {"folder": folder, "data": data})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=folder))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    rows, bad = [], []
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel=__import__("os").environ.get("ENGINE_BROWSER", "msedge"), args=["--use-angle=" + __import__("os").environ.get("ENGINE_ANGLE", "d3d11"), "--ignore-gpu-blocklist"])
        g = b.new_page(viewport={"width": size[0], "height": size[1]})
        g.on("pageerror", lambda e: bad.append(str(e)[:300]))
        g.on("response", lambda r: bad.append(f"file missing: {r.url.split('/', 3)[-1]}") if r.status >= 400 and "favicon" not in r.url else None)
        g.add_init_script(VOICE_JS + "(" + json.dumps(data) + ");\n" + "\n".join(text(os.path.join(STYLES, "common", n)) for n in ("act.js", "craft.js")))
        try:
            g.goto(f"http://127.0.0.1:{srv.server_port}/index.html", timeout=30000)
            g.wait_for_function("typeof window.__renderAtTime === 'function' || typeof window.renderAt === 'function'", timeout=30000)
            g.wait_for_timeout(300)
            g.evaluate("document.fonts.ready.then(() => 0)")
        except Exception as e:  # noqa: BLE001  the page's own error says more
            raise RuntimeError("the page does not start: " + "; ".join(bad or [str(e)[:300]])) from None
        for i, t in enumerate(times):
            try:
                act = g.evaluate("async t => { ACT.begin(); await (window.__renderAtTime || window.renderAt)(t); return window.ACTING(t) }", t)
            except Exception as e:  # noqa: BLE001  the first error of the page is the real one
                raise RuntimeError(f"at {t:.2f} s: " + "; ".join(dict.fromkeys(bad + [str(e).split(chr(10))[0][:300]]))) from None
            jpg = g.screenshot(type="jpeg", quality=94, path=os.path.join(out, f"{round(t * FPS):05d}.jpg") if out else None)
            rows.append((t, None if out else jpg, act))
            if bad:
                break
        b.close()
    srv.shutdown()
    if bad:
        raise RuntimeError("; ".join(dict.fromkeys(bad)))
    return rows


def spread(folder, data, size, times, out=None):
    k = min(WORKERS, max(1, len(times) // 3))
    with ProcessPoolExecutor(k) as ex:
        return sorted(sum(ex.map(shoot, [(folder, data, size, times[i::k], out) for i in range(k)]), []), key=lambda r: r[0])


def new(number, folder):
    import style_there; s = style_there.there(number, styles()); number = int(number)      # missing parts are said in plain words, before any work
    folder = os.path.abspath(folder)
    if os.path.exists(folder) and os.listdir(folder):
        sys.exit(f"{folder} is not empty")
    if s.get("own"):
        print(f"Style {number}, {s['name']}: read {s['with']}")
        if s.get("start_from"):
            shutil.copytree(os.path.join(ROOT, s["start_from"]), folder, dirs_exist_ok=True)
            print("copied a finished example to change:", folder)
        return
    shutil.copytree(os.path.join(STYLES, s["folder"]), folder, dirs_exist_ok=True)
    with open(os.path.join(folder, "style.json"), "w", encoding="utf-8") as f:
        json.dump({"style": int(number), "no_people": ""}, f, indent=1)
    if not os.path.exists(os.path.join(folder, "sound_scene.json")):
        shutil.copy(os.path.join(STYLES, "sound_scene_example.json"), os.path.join(folder, "sound_scene.json"))
    print(f"Style {number}, {s['name']}, {s['size'][0]}x{s['size'][1]}: {folder}\n  good for: {s['good_for']}")
    if s.get("care"):
        print("  TAKE CARE:", s["care"])
    print(f"  1. write your lines into sound_scene.json, then: any_style.py sound {folder}\n  2. toolbox: any_style.py parts {folder}\n  3. write the story: {where(folder, s)}")


def where(folder, s):
    if s.get("write"):
        return f"{s['write']}: replace the example's shots, keep the other files"
    with open(os.path.join(folder, "index.html"), encoding="utf-8") as f:
        L = f.read().split("\n")
    i = next((i for i, q in enumerate(L) if re.search(r"\bSCENE\b\s*[:\"“]", q) and i > 40), None)
    return (f"index.html from line {i + 1} (SCENE) on; everything above it is the toolbox and stays" if i else
            "index.html: this example is one small scene without a separate toolbox. Keep its look (colours, line widths, fonts, light, easing), draw your own things") + "; the last <script> block (__renderAtTime) stays"


def parts(folder):
    _, s = of(folder)
    print(f"toolbox of style {s['name']}: {s.get('toolbox', '')}\nwrite: {where(folder, s)}")
    for r, _, fs in os.walk(folder):
        for n in sorted(fs):
            if not n.endswith((".js", ".html")) or n in ("words.js", "warp.js") or "snd" in r:
                continue
            with open(os.path.join(r, n), encoding="utf-8") as f:
                L = f.read().split("\n")
            for i, q in enumerate(L):
                m = re.match(r"\s{0,2}(?:export )?(?:async )?(?:function (\w+)(\([^)]*\))|(?:const|let) (\w+) = (\([^)]*\)|\w+) =>)", q)
                if m:
                    c = re.search(r"//\s*(.{4,90})", q) or (re.search(r"^\s*(?://|\*)\s*(.{4,90})", L[i - 1]) if i else None)
                    print(f"  {os.path.relpath(os.path.join(r, n), folder)}:{i + 1}  {m[1] or m[3]}{(m[2] or '(' + m[4].strip('()') + ')')[:90]}" + (f"   {c[1].strip()}" if c else ""))


def sound(folder):
    d = load(os.path.join(folder, "sound_scene.json"))
    return subprocess.run([sys.executable, os.path.join(KIT, "sound", "make_sound.py"), os.path.join(folder, "sound_scene.json"), os.path.join(folder, "snd")]).returncode or print(
        f"sound ready: {load(os.path.join(folder, 'snd', 'timeline.json'))['duration_s']} s, {len(d['phrases'])} lines")


def stills(folder, times="", out=None):
    from PIL import Image, ImageDraw
    job, s = of(folder)
    data = voice(folder)
    T = [float(t) for t in times.split(",")] if times else [(c["start"] + c["end"]) / 2 for c in data["captions"]] or [data["total"] * i / 6 for i in range(6)]
    got = spread(folder, data, s["size"], T)
    w = 300 if s["size"][0] < s["size"][1] else 520
    h, cols = w * s["size"][1] // s["size"][0], min(6 if w == 300 else 3, len(got))
    sheet = Image.new("RGB", (w * cols, (h + 18) * -(-len(got) // cols)), "#111")
    box = os.path.join(folder, "stills"); shutil.rmtree(box, ignore_errors=True); os.makedirs(box)
    for t, jpg, _ in got:                                                 # large, for the judge: improve.py before FOLDER
        with open(os.path.join(box, f"at_{t:05.2f}.jpg"), "wb") as q:
            q.write(jpg)
    for i, (t, jpg, _) in enumerate(got):
        x, y = i % cols * w, i // cols * (h + 18)
        sheet.paste(Image.open(io.BytesIO(jpg)).resize((w - 4, h)), (x, y + 18))
        ImageDraw.Draw(sheet).text((x + 3, y + 3), f"{t:.2f} s  {(next((c['text'] for c in data['captions'] if c['start'] <= t < c['end']), ''))}", fill="yellow")
    out = out or os.path.join(folder, "stills.jpg")
    sheet.save(out, quality=90)
    print(len(got), "pictures:", out)
    import cv2                                                            # seconds, no AI: is this still worth a film?
    import numpy as np
    import still_check
    sparse = int(job["style"]) in still_check.SPARSE
    for t, jpg, _ in got:
        for x in still_check.still(cv2.imdecode(np.frombuffer(jpg, np.uint8), 1), sparse):
            print(f"  LOOK at {t:.2f} s: {x}")


def film(folder, out=None):
    job, s = of(folder)
    data, a = voice(folder), time.time()
    if data["silent"]:
        sys.exit("no sound yet: any_style.py sound FOLDER comes first, the picture follows the voice")
    import improve
    improve.may_film(folder)                                              # the look of a stranger before the film
    n = round(data["total"] * FPS)
    with scratch(folder) as frames:
        rows = spread(folder, data, s["size"], [f / FPS for f in range(n)], frames)
        out = finish(folder, out, data, frames, [r[2] or {} for r in rows], job.get("no_people"))
    print(f"DONE {out}: {n} pictures in {time.time() - a:.0f} s")
    if s.get("figures") and not any(r[2] for r in rows):
        print("  NOTE: this style has figures, but nobody was drawn with actor(), speak() or ACT.three(): nobody can check their mouths. Narrator only? Then write \"no_people\" into style.json.")
    follow(out)


def follow(out):
    stem = os.path.splitext(out)[0]
    print(f"  next: python shared/quality_check.py {out} --captions {stem}.srt --script {stem}_script.txt   (needs {os.path.basename(stem)}_plan.json, see shot_plan.py)")


@contextlib.contextmanager
def scratch(folder):
    """An empty folder for the pictures, gone afterwards, also after an error."""
    frames = os.path.join((__import__("os").environ.get("ENGINE_WORK", "C:/engine_work") + "/any_style_frames"), os.path.basename(folder))
    shutil.rmtree(frames, ignore_errors=True)
    os.makedirs(frames)
    try:
        yield frames
    finally:
        shutil.rmtree(frames, ignore_errors=True)


def finish(folder, out, data, frames, acts, no_people=None):
    """Pictures + FOLDER/snd -> mp4, srt, script and the data for the checks. acts: one {who: record} per picture."""
    out, n = os.path.abspath(out or os.path.join(folder, os.path.basename(folder) + ".mp4")), len(acts)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(frames, "%05d.jpg"), "-i", os.path.join(folder, "snd", "audio_mix.wav"), "-frames:v", str(n), "-c:v", "libx264",
                    "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True, stdin=subprocess.DEVNULL)
    stem = os.path.splitext(out)[0]
    shutil.copy(os.path.join(folder, "snd", "captions.srt"), stem + ".srt")
    shutil.copy(os.path.join(folder, "snd", "script.txt"), stem + "_script.txt")
    who = sorted({w for r in acts for w in r})
    d = {"fps": FPS, "people": {}, "lines": [{"who": q["who"], "start": q["start"], "end": q["end"], **({} if q["who"] in who else {"offscreen": True})} for q in data["lines"]]}
    for w in who:
        c = [r.get(w) or {} for r in acts]
        d["people"][w] = {"height": next((q["height"] for q in c if q.get("height")), 880), "mouth": [q.get("mouth") for q in c], "mouth_box": [q.get("mouth_box") for q in c],
                          "feet": {"left": [q.get("footL") for q in c], "right": [q.get("footR") for q in c]}, "points": {k: [q.get(k) for q in c] for k in ("head", "hand_left", "hand_right", "hip")},
                          "blinks": [round(i / FPS, 2) for i in range(1, n) if (c[i].get("blink") or 0) > .5 >= (c[i - 1].get("blink") or 0)]}
    cams = [sorted(q["cam"] for q in r.values() if q.get("cam")) for r in acts]
    d["camera_still"] = [i > 0 and cams[i] == cams[i - 1] for i in range(n)]
    if not who and no_people:
        d["no_people"] = no_people
    with open(stem + "_acting.json", "w", encoding="utf-8") as f:
        json.dump(d, f)
    return out


def paint(picture, folder):
    """Any picture we own -> brush strokes for style 36 (about a minute, needs Node)."""
    from PIL import Image, ImageOps
    with open(os.path.join(folder, "target.rgb"), "wb") as f:
        f.write(ImageOps.fit(Image.open(picture).convert("RGB"), (540, 960), Image.LANCZOS).tobytes())
    r = subprocess.run(["node", os.path.join(folder, "painter.js"), folder], stdin=subprocess.DEVNULL).returncode
    os.remove(os.path.join(folder, "target.rgb"))
    return r


def test_one(q):
    n, s = q
    from PIL import Image, ImageStat
    try:
        folder = os.path.join(STYLES, s["folder"])
        r = shoot((folder, voice(folder), s["size"], [2.0, 4.0], None))
        dev = [ImageStat.Stat(Image.open(io.BytesIO(j)).convert("L")).stddev[0] for _, j, _ in r]
        return n, s["name"], "ok" if max(dev) > 8 and r[0][1] != r[1][1] else f"EMPTY OR STILL PICTURE {dev}"
    except Exception as e:  # noqa: BLE001  every style is tried
        return n, s["name"], "BROKEN: " + str(e)[:200]


def test(*numbers):
    with ProcessPoolExecutor(WORKERS) as ex:
        r = list(ex.map(test_one, [(n, s) for n, s in styles().items() if s.get("folder") and (not numbers or n in numbers)]))
    for q in r:
        print(*q)
    bad = [q for q in r if q[2] != "ok"]
    print("ALL WORK" if not bad else f"{len(bad)} BROKEN")
    return len(bad)


def show():
    for n, s in styles().items():
        print(f"{n:>3} {s['name']:<24}{s['kind']} {'wide' if s.get('size', [0, 1])[0] > s.get('size', [0, 1])[1] else 'tall'}  {s['good_for']}" + (f"  [{s['with']}]" if s.get("own") else ""))


READY = {"film": "whole stories, people speak", "narrator": "whole film with a narrator", "shot": "short shots and titles inside another film", "look": "only a look test, not built"}


def menu():
    print(f"All styles as pictures: {os.path.join(STYLES, 'MENU.jpg')}   (show it to the person who chooses)\n")
    for k, what in READY.items():
        rows = [(n, s) for n, s in styles().items() if s["ready"] == k]
        if rows:
            print(f"== {what} ==")
        for n, s in rows:
            print(f"{n:>3} {s['name']} ({s['kind']}): {s['when']}. Not for: {s['not_when']}.")
    print("\nNot sure? any_style.py pick WORD WORD ... with words of the story. How to decide: styles/WHICH_STYLE.md")


def pick(*words):
    """The styles whose words fit the story best. A help for thinking, not the decision: WHICH_STYLE.md has the five questions."""
    want, best = [w.lower().strip(",.!?")[:5] for w in " ".join(words).split() if len(w) > 2], []
    for n, s in styles().items():
        if s["ready"] == "look":
            continue
        have = (s["feel"] + " " + s["good_for"] + " " + s["when"]).lower().replace(",", " ").split()
        tags = s["feel"].split()
        no = s["not_when"].lower().replace(",", " ").split()
        hit = sorted({w for w in want if any(h.startswith(w) for h in have)})
        score = sum(2 if any(h.startswith(w) for h in tags) else 1 for w in hit) - 2 * sum(any(h.startswith(w) for h in no) for w in want) + {"film": .5, "narrator": .3}.get(s["ready"], 0)
        if hit:
            best.append((score, n, s))
    for score, n, s in sorted(best, key=lambda q: -q[0])[:4]:
        print(f"{n:>3} {s['name']} ({s['kind']}, {READY[s['ready']]})\n      take it when: {s['when']}\n      not for: {s['not_when']}" + (f"\n      for example: {s['example']}" if s.get("example") else "") + (f"\n      TAKE CARE: {s['care']}" if s.get("care") else ""))
    print("Now the five questions in styles/WHICH_STYLE.md, then one still picture of the best two." if best else "Nothing fits these words. Try simpler ones (joke, crime, map, science, love, money), or: any_style.py menu")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] in ("mix", "better"):
        sys.exit(subprocess.run([sys.executable, os.path.join(HERE, {"mix": "style_mix.py", "better": "style_better.py"}[a[0]]), *a[1:]]).returncode)
    do = {"menu": menu, "pick": pick, "list": show, "new": new, "parts": parts, "sound": sound, "stills": stills, "film": film, "paint": paint, "test": test}
    if not a or a[0] not in do or (a[0] not in ("menu", "list", "test") and len(a) < 2):
        sys.exit(__doc__)
    if a[0] in ("parts", "sound", "stills", "film"):
        a[1] = os.path.abspath(a[1])
    if a[0] == "paint":
        a[2] = os.path.abspath(a[2])
    try:
        sys.exit(do[a[0]](*a[1:]) or 0)
    except RuntimeError as e:
        sys.exit(f"THE SCENE HAS A FAULT: {e}")
