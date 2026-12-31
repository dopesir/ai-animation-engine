"""One command for a 3D scene (it finds Blender by itself).

    python run.py new FOLDER          copy the small starter scene (two people, three sentences) into FOLDER
    python run.py sound FOLDER        voices, sounds, music, word times (about 40 s)
    python run.py look FOLDER [STEP]  small pictures on one sheet, FOLDER/look.jpg (about 10 s). Look at every one before the film
    python run.py film FOLDER [SIZE]  the whole film (SIZE 0.5 = half, quick; 1 = full), then the check says what to repair

FOLDER needs: sound_scene.json (the words), plan.json (what is seen; shot_plan.py must say DRAW IT) and one .py with the scene.
Pictures go to the scratch folder, not beside your files.
"""
import glob, json, os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
UP = next(p for p in (os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..")) if os.path.isdir(os.path.join(p, "shared")))
SHARED = os.path.abspath(os.path.join(UP, "shared"))
sys.path.insert(0, SHARED)
import any_style as A
SCRATCH = (__import__("os").environ.get("ENGINE_WORK", "C:/engine_work") + "/room_3d")
sys.stdout.reconfigure(line_buffering=True)


def blender():
    found = [os.environ.get("BLENDER"), shutil.which("blender"), *sorted(glob.glob("C:/Program Files/Blender Foundation/Blender */blender.exe"), reverse=True)]
    b = next((x for x in found if x and os.path.exists(x)), None)
    return b or sys.exit("Blender is missing. Free: https://www.blender.org/download/ (4.2 or newer). Installed somewhere else? Set BLENDER to its blender.exe")


def draw(scene, snd, pics, step, size, samples, parts):
    os.makedirs(pics, exist_ok=True)
    for f in glob.glob(os.path.join(pics, "*.jpg")) + glob.glob(os.path.join(pics, "acts_*.json")):
        os.remove(f)
    logs = [open(os.path.join(pics, f"log_{k}.txt"), "w") for k in range(parts)]
    run = [subprocess.Popen([blender(), "-b", "--factory-startup", "--python-exit-code", "1", "-P", scene, "--", snd, pics, str(step), str(size), str(samples), str(k), str(parts)],
                            env={**os.environ, "ROOM_3D": HERE}, stdin=subprocess.DEVNULL, stdout=logs[k], stderr=subprocess.STDOUT) for k in range(parts)]
    bad = [k for k, p in enumerate(run) if p.wait()]
    for f in logs:
        f.close()
    for k in range(parts):
        text = open(os.path.join(pics, f"log_{k}.txt"), errors="replace").read().splitlines()
        if k in bad:
            sys.exit("THE SCENE HAS A FAULT:\n" + "\n".join(x for x in text if x.strip())[-1500:])
        print("\n".join(x for x in text if x.startswith("DONE") or x.rstrip().endswith("']")))


def main(what, folder, more=None):
    folder = os.path.abspath(folder)
    if what == "new":
        shutil.copytree(os.path.join(HERE, "examples", "first_room"), folder)
        return print("copied. Change sound_scene.json, plan.json and the part SCENE in first_room.py, then: sound, look, film")
    snd, name = os.path.join(folder, "snd"), os.path.basename(folder)
    if what == "sound":
        return subprocess.run([sys.executable, os.path.join(A.KIT, "sound", "make_sound.py"), os.path.join(folder, "sound_scene.json"), snd]).returncode
    scene = next(iter(glob.glob(os.path.join(folder, "*.py"))), None) or sys.exit("no scene (.py) in " + folder)
    if not os.path.exists(os.path.join(snd, "timeline.json")):
        sys.exit("first: run.py sound " + folder)
    pics = os.path.join(SCRATCH, f"{name}_{what}")
    if what == "look":
        from PIL import Image
        draw(scene, snd, pics, int(more or 10), .35, 6, 1)
        F = [Image.open(f) for f in sorted(glob.glob(os.path.join(pics, "*.jpg")))]
        w, h = F[0].size
        s = Image.new("RGB", ((w + 6) * min(len(F), 8), (h + 6) * -(-len(F) // 8)))
        for i, f in enumerate(F):
            s.paste(f, (i % 8 * (w + 6), i // 8 * (h + 6)))
        s.save(os.path.join(folder, "look.jpg"), quality=88)
        return print("look at", os.path.join(folder, "look.jpg"))
    plan = os.path.join(folder, "plan.json")
    if os.path.exists(plan) and subprocess.run([sys.executable, os.path.join(SHARED, "shot_plan.py"), plan]).returncode:
        sys.exit("The plan is not good enough yet. Repair it first, that costs seconds and not minutes.")
    t0, size = time.time(), float(more or 1)
    draw(scene, snd, pics, 1, size, 16 if size > .6 else 8, 2)
    out = os.path.join(folder, name + ".mp4")
    if subprocess.run([sys.executable, os.path.join(HERE, "finish.py"), pics, snd, out]).returncode:
        sys.exit(1)
    print(round(time.time() - t0), "seconds")
    stem = os.path.splitext(out)[0]
    return subprocess.run([sys.executable, os.path.join(SHARED, "quality_check.py"), out, "--captions", stem + ".srt", "--script", stem + "_script.txt"]).returncode


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]) if len(sys.argv) in (3, 4) and sys.argv[1] in ("new", "sound", "look", "film") else __doc__)
