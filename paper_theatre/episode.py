"""The four small steps between the script and render_scene.py, each one command. Run from anywhere.

    python episode.py pick   SOUND_SCENE.json TAKES_FOLDER       after act.py: puts the middle one of the good takes of every line into the scene ("wav")
    python episode.py sound  SOUND_SCENE.json SOUND_FOLDER       mixes the sound (make_sound.py) and makes <who>_face.json for everybody who speaks
                                                                 more names at the end = people who only listen
    python episode.py stills SCENE.html SOUND_FOLDER OUT.jpg [t1,t2,...] [WIDTH]     small pictures on one sheet; without times: the middle of every shot
    python episode.py finish VIDEO.mp4 SOUND_FOLDER              captions and script next to the video, one sheet with 2 pictures per second, quality_check.py

Then draw with render_scene.py (whole video about 90 s for 36 s of film). All of this is what the director used for one story episode 1.
"""
import io
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

KIT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
SHARED = os.path.join(os.path.dirname(KIT), "shared")


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def pick(scene, takes):
    d, by, n = load(scene), {}, {}
    for t in load(os.path.join(takes, "takes.json")):
        k = n[t["phrase"]] = n.get(t["phrase"], -1) + 1
        by.setdefault(t["phrase"], []).append((t["seconds"], k, bool(t["all_words"]), t["heard"]))
    for i, p in enumerate(d["phrases"]):
        if i not in by:
            continue                                                     # only some lines were spoken again
        good = sorted(q for q in by[i] if q[2])
        if not good:
            print(f"line {i}: NO take has all words, speak it again. Heard: {by[i][0][3]}")
            good = sorted(by[i])
        sec, k, _, heard = good[len(good) // 2]
        p["wav"] = os.path.abspath(os.path.join(takes, f"p{i}_{p['who']}_t{k}.wav")).replace("\\", "/")
        assert os.path.exists(p["wav"]), p["wav"]
        print(f"line {i} {p['who']}: take {k}, {sec} s, heard: {heard}")
    with open(scene, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1, ensure_ascii=False)


def sound(scene, folder, *listeners):
    import numpy as np
    from scipy.io import wavfile
    subprocess.run([sys.executable, os.path.join(KIT, "sound", "make_sound.py"), os.path.abspath(scene), os.path.abspath(folder)], check=True)
    tl = load(os.path.join(folder, "timeline.json"))
    sr, x = wavfile.read(os.path.join(folder, "audio_mix.wav"))
    x = x.astype(float).mean(1) if x.ndim > 1 else x.astype(float)
    who = sorted({q["speaker"] for q in tl["lines"]})

    def face(w):
        m = np.zeros(len(x))
        for q in tl["lines"]:
            if q["speaker"] == w or w in listeners:
                m[int(q["start"] * sr):int(q["end"] * sr)] = 1
        f = os.path.join(folder, w + "_v.wav")
        wavfile.write(f, sr, (x * m).astype(np.int16))
        subprocess.run([sys.executable, os.path.join(SHARED, "face_motion.py"), "--wav", f, "--fps", str(tl["fps"]), "-o", os.path.join(folder, w + "_face.json"),
                        "--seed", str(sum(map(ord, w)))] + (["--listener"] if w in listeners else []), check=True, capture_output=True)
        return w
    print("faces:", *ThreadPoolExecutor(4).map(face, who + [w for w in listeners if w not in who]))


def shoot(job):
    from playwright.sync_api import sync_playwright
    page, tl, frames, pictures = job
    out, bad = [], []
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel=__import__("os").environ.get("ENGINE_BROWSER", "msedge"))
        g = b.new_page(viewport={"width": 1080, "height": 1920})
        g.on("pageerror", lambda e: bad.append(str(e)))
        g.goto("file:///" + page.replace("\\", "/"))
        g.evaluate("t => initTimeline(t)", tl)
        if bad:
            raise RuntimeError(bad[0])
        for f in frames:
            out.append((f, g.evaluate("f => renderFrame(f).shot", f), g.screenshot(type="jpeg", quality=90) if pictures else None))
        b.close()
    return out


def stills(scene, folder, out, times="", width="300"):
    from PIL import Image, ImageDraw
    import render_scene as R
    work = os.path.join((__import__("os").environ.get("ENGINE_WORK", "C:/engine_work") + "/stills"), "_".join(os.path.splitext(os.path.abspath(scene))[0].replace("\\", "/").split("/")[-2:]))      # two scenes at the same time never share a folder
    os.makedirs(work, exist_ok=True)
    tl, page = R.timeline(folder), R.page(os.path.abspath(scene), work)
    n, fps, w = tl["total_frames"], tl["fps"], int(width)
    if times:
        fr = [min(n - 1, round(float(t) * fps)) for t in times.split(",")]
    else:
        names, fr, a = [s for _, s, _ in shoot((page, tl, list(range(0, n, 5)), False))], [], 0
        for i in range(1, len(names) + 1):
            if i == len(names) or names[i] != names[a]:
                fr.append(min(n - 1, (a + i - 1) * 5 // 2))
                a = i
    k = min(3, len(fr))
    with ProcessPoolExecutor(k) as ex:
        got = sorted(sum(ex.map(shoot, [(page, tl, fr[i::k], True) for i in range(k)]), []))
    cols, h = min(6, len(got)), w * 16 // 9
    sheet = Image.new("RGB", (w * cols, h * -(-len(got) // cols)))
    for i, (f, name, jpg) in enumerate(got):
        im = Image.open(io.BytesIO(jpg)).resize((w, h))
        ImageDraw.Draw(im).text((4, 3), f"{f / fps:.1f} {name}", fill="yellow")
        sheet.paste(im, (i % cols * w, i // cols * h))
    sheet.save(out, quality=90)
    print(len(got), "pictures:", out)


def finish(video, folder):
    base = os.path.splitext(video)[0]
    shutil.copy(os.path.join(folder, "captions.srt"), base + ".srt")
    shutil.copy(os.path.join(folder, "script.txt"), base + "_script.txt")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-vf", "fps=2,scale=150:-1,tile=13x8", "-frames:v", "1", base + "_sheet.jpg"], stdin=subprocess.DEVNULL, check=True)
    print("sheet:", base + "_sheet.jpg")
    return subprocess.run([sys.executable, os.path.join(SHARED, "quality_check.py"), video, "--captions", base + ".srt", "--script", base + "_script.txt"]).returncode


if __name__ == "__main__":
    steps = {"pick": pick, "sound": sound, "stills": stills, "finish": finish}
    if len(sys.argv) < 4 or sys.argv[1] not in steps:
        sys.exit(__doc__)
    sys.exit(steps[sys.argv[1]](*sys.argv[2:]) or 0)
