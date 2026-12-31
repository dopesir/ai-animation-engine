"""THE WHOLE VIDEO, AND WHETHER OURS MOVES. (30 December 2026)

    make.py learn FOLDER FILM.mp4     looks at the whole reference film, finds every "world" in it (place, light, star), takes one sharp picture of each and measures how much it moves
    make.py flow FOLDER               OUR film as a tiny quick preview, before `proof` and `film`: does every sentence HAPPEN in the picture, and does it move enough?

Why: a style card was made from six pictures of the first 12 of 60 seconds. The engine then perfected red blood cells for two days, although the reel has ten worlds and red cells are the star in none of them.
And a film passed four beautiful stills and was then called "plain still cuts": its pictures changed by 4 from one to the next, those of the reel by 23. A still cannot show that; two hours of rendering were lost."""
import difflib
import json
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

FPS, SMALL, ENOUGH, SEEN = 5, (27, 48), .5, 6                                   # pictures a second; size for measuring; share of the reference's movement; points a sentence needs
FILMS = (".mp4", ".mov", ".webm", ".mkv", ".m4v")


def frames(film):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", film, "-vf", f"fps={FPS},scale={SMALL[0]}:{SMALL[1]}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, SMALL[1], SMALL[0], 3).astype(np.float32)


def movement(a):
    """How much changes from one picture to the next, a number for every second. A hard cut counts like strong movement, not more: many cuts do not make a still picture move."""
    d = np.abs(np.diff(a, axis=0)).mean((1, 2, 3)); mid = float(np.median(d)); d = np.minimum(d, max(3 * mid, 2.0))
    return round(float(d.mean()), 1), [round(float(d[i:i + FPS].mean()), 1) for i in range(0, len(d), FPS)]


def worlds(a, most=12, least=8.0):
    """The moments that differ most from each other, in time order. Colour and rough layout, no words."""
    n = len(a); f = a.reshape(n, 6, 8, 3, 9, 3).mean((2, 4)).reshape(n, -1); t = np.arange(n) / FPS; take = [min(2, n - 1)]; gap = max(1.2, n / FPS / 30)
    while len(take) < most:
        d = np.min([np.abs(f - f[i]).mean(1) for i in take], 0); d[np.min([np.abs(t - t[i]) for i in take], 0) < gap] = 0; i = int(d.argmax())
        if d[i] < least:
            break
        take.append(i)
    sharp = np.abs(np.diff(a.mean(3), axis=2)).mean((1, 2)); return sorted({max((j for j in range(max(0, i - 2), min(n, i + 3)) if np.abs(f[j] - f[i]).mean() < least / 2), key=lambda j: sharp[j]) for i in take})     # the sharpest neighbour, but of the same world


def learn_film(folder, film):
    """-> how many pictures. reference/, whole.jpg (one picture a second), worlds.json, WORLDS.md with a line for every world."""
    a = frames(film); ref = os.path.join(folder, "reference"); shutil.rmtree(ref, ignore_errors=True); os.makedirs(ref); L = [i / FPS for i in worlds(a)]; m, each = movement(a)
    for k, s in enumerate(L):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s:.2f}", "-i", film, "-frames:v", "1", "-q:v", "2", os.path.join(ref, f"{k:02d}.jpg")], check=True)
    step = max(1, len(a) // FPS // 60); S = [Image.fromarray(np.uint8(a[i])).resize((108, 192), Image.BICUBIC) for i in range(0, len(a), FPS * step)]; W = Image.new("RGB", (12 * 110, -(-len(S) // 12) * 206), "#111"); D = ImageDraw.Draw(W)
    for i, p in enumerate(S):
        W.paste(p, (i % 12 * 110, i // 12 * 206 + 13)); D.text((i % 12 * 110 + 2, i // 12 * 206), f"{i * step} s", fill="white")
    W.save(os.path.join(folder, "whole.jpg"), quality=90); json.dump({"seconds": L, "movement": m, "each_second": each}, open(os.path.join(folder, "worlds.json"), "w"), indent=1); p = os.path.join(folder, "WORLDS.md")
    if not os.path.exists(p):
        open(p, "w", encoding="utf-8").write(f"# The whole film, {len(a) / FPS:.0f} seconds, {len(L)} different moments\nLook at `whole.jpg` first, then at every picture big. Fill in every `->`.\n\n**Movement:** {m} on average (each second: {' '.join(f'{x:.0f}' for x in each)}). Where does it rush, where does it hold its breath, and why there ->\n\n"
                                             "| Picture | Second | Place and light | THE STAR (what the eye goes to) | How does it come here from the picture before (cut, flight, something covers the lens) |\n|---|---|---|---|---|\n" + "\n".join(f"| {k:02d}.jpg | {s:.1f} | -> | -> | -> |" for k, s in enumerate(L)) +
                                             "\n\n**The stars that we cannot build yet** (each one gets its own folder and its own reference pictures, and passes `proof FOLDER one` alone, before a film is made) ->\n**What leads from the first picture to the last one** ->\n")
    print(f"{len(L)} different moments in {len(a) / FPS:.0f} s, movement {m}. LOOK at", os.path.join(folder, "whole.jpg"), "\nFILL IN", p); return len(L)


def like(folder, r):
    """A small repair after the preview does not need a new preview; a new scene does."""
    try:
        return difflib.SequenceMatcher(None, r["scene"].splitlines(), open(os.path.join(folder, "scene.py"), encoding="utf-8").read().splitlines(), autojunk=False).ratio() > .9
    except (OSError, KeyError):
        return False


def book(folder):
    p = os.path.join(folder, "flow.json"); return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []


def judge(a, n):
    """Points of the stranger -> faults. A missing answer is never a yes."""
    bad = []
    for k in [str(i + 1) for i in range(n)] + ["film"]:
        try:
            v = float(a[k]["points"])
        except (KeyError, TypeError, ValueError):
            return [f"the answer has no points for {k}: ask again"]
        if v < SEEN:
            bad.append(("sentence " + k if k != "film" else "the film as a whole") + f": {v:g} of 10 (needs {SEEN}): {a[k].get('missing', '')}")
    return bad


def slow(m, ref):
    return [f"it moves {m}, the reference {ref}: at least {ref * ENOUGH:.0f} is needed. Let the camera fly through the place, let things pass close to the lens, let the star itself act; no more hard cuts for it"] if ref and m < ref * ENOUGH else []


def flow(folder):
    import make
    import proof
    T = make.timeline(folder); look = make.style(folder).get("look"); out = os.path.join(folder, "flow"); shutil.rmtree(out, ignore_errors=True); os.makedirs(out); n = int(T["duration_s"] * FPS); make.run(folder, "film", [(f"{i:04d}", i / FPS) for i in range(n)], out, 25, 8)
    if look:
        for i in range(n):
            make.finish(os.path.join(out, f"{i:04d}.exr"), os.path.join(out, f"{i:04d}.png"), look, make.pencil_done(i / FPS, T))
    P = [Image.open(os.path.join(out, f"{i:04d}.png")).convert("RGB") for i in range(n)]; m, each = movement(np.stack([np.asarray(p.resize(SMALL, Image.BOX), np.float32) for p in P])); w = os.path.join(folder, "worlds.json"); ref = json.load(open(w))["movement"] if os.path.exists(w) else None; bad = slow(m, ref)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(out, "%04d.png"), "-pix_fmt", "yuv420p", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", os.path.join(folder, "flow.mp4")], check=True); rows = []
    for k, q in enumerate(T["lines"]):
        a, b = q["start"], q["end"]; S = Image.new("RGB", (6 * 274, 480), "#111")
        for j in range(6):
            S.paste(P[min(n - 1, int((a + (b - a) * j / 5) * FPS))].resize((270, 480), Image.LANCZOS), (j * 274, 0))
        S.save(os.path.join(out, f"sentence_{k + 1}.jpg"), quality=92); rows.append(f"{k + 1}: \"{q['text']}\"")
    ans = os.path.join(out, "answer.json"); text = (f"In the folder {out} are {len(rows)} strips, sentence_1.jpg and so on. Each strip shows six moments of a short film, left to right, while one sentence is spoken. It is a rough small preview: ignore grain and low sharpness. Read nothing else in that folder or beside it. The sentences:\n" + "\n".join(rows) +
        "\nYou are a strict film editor. For every strip: does the thing that the sentence says really HAPPEN in the strip, so that somebody without sound would understand it? 10 = the action is seen from beginning to end, 5 = the thing is there but does nothing, 0 = the picture shows something else. And \"film\": do the strips belong to one moving story with a beginning, a turn and an end, or are they separate still pictures? "
        f'(Preview {proof.key(folder)}.) Write only this JSON to {ans}: {{"1": {{"points": 0, "missing": "what one does not see"}}, ... , "film": {{"points": 0, "missing": "..."}}}}')
    a = proof.ask()(os.path.basename(folder), "Strict eyes for the story", text, ans)
    if a is None:
        print("flow: nobody has judged the preview yet, so it is NOT passed."); return False
    bad += judge(a, len(rows)); L = book(folder); L.append({"scene": open(os.path.join(folder, "scene.py"), encoding="utf-8").read(), "movement": m, "each_second": each, "reference": ref, "passed": not bad, "faults": bad}); json.dump(L, open(os.path.join(folder, "flow.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("flow: " + ("PASSED" if not bad else "NOT YET") + f"   movement {m}, reference {ref}, each second: {each}"); [print("  -", x) for x in bad]
    if bad:
        print("Repair the ACTION first, the beauty later. LOOK at", os.path.join(folder, "flow.mp4"))
    return not bad


def may_film(folder, tries=5):
    """`film` asks this too. After five honest tries the way is open, but the film carries the mark."""
    L = book(folder); r = L[-1] if L else {}
    if r.get("passed") and like(folder, r):
        return True
    if len(L) >= tries and like(folder, r):
        print(f"The preview has not passed in {len(L)} tries. The film is made, but SAY SO when you show it:", *r["faults"], sep="\n  - "); return True
    sys.exit("First the moving preview: make.py flow " + folder + "\nA beautiful still does not show whether anything happens. Some minutes instead of two hours." + ("\n(the last one had not passed: " + " | ".join(r["faults"])[:600] + ")" if r and not r["passed"] else ""))
