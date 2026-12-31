"""A NEW STYLE FROM REFERENCE PICTURES. No picture AI: this file only MEASURES pictures; the scene is built by you with our own people, places and light.

    make.py learn FOLDER FILM.mp4                a whole reference film: finds every world in it, measures how much it moves, writes WORLDS.md to fill in (worlds.py). Better than single pictures
    make.py learn FOLDER PICTURE [PICTURE ...]   measures the pictures, starts FOLDER from our nearest style and writes FOLDER/STYLE_CARD.md: fill it in before you build
    make.py beside FOLDER                        after `stills`: the reference and ours side by side (beside.jpg) and what is still different, the biggest thing first, with the place where you change it
    make.py keep FOLDER NAME                     the user likes it: it becomes a style of the engine, `make.py new NAME ...` works from then on
The whole method: NEW_STYLE.md"""
import glob
import json
import math
import os
import re
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); EX = os.path.join(HERE, "examples"); OWN = os.path.join(EX, "own_styles.json"); NUMBERS = os.path.join(EX, "measured.json")

# what is measured: name -> (how big a difference really shows, what more of it means, what to do when WE have too little, what to do when WE have too much)
WHAT = {
    "light": (9, "brightness", "more light: `place.area` energy up, a brighter world background, lighter walls", "less light: turn down the soft fill lights first, darker background, keep the one main lamp"),
    "dark": (12, "deep dark parts", "let corners fall into the dark: fewer fill lights, darker world, `sets.studio()` or a night sky", "the shadows are too black: a weak wide light from the front, a lighter world colour"),
    "bright": (6, "shining parts", "something must really glow: `S.plain(name, colour, glow=3)`, `shop.halo`, a window, a sign", "too much is burnt out: lower `glow` and the main light"),
    "contrast": (12, "span from dark to bright", "one strong light from the side instead of light from everywhere; light clothes before a dark wall", "softer: bigger lights (`area` size up), lighter shadows"),
    "colour": (8, "strength of the colours", "stronger colours in walls, clothes and lights; fewer greys and browns", "calmer colours: mix grey into walls and clothes, whiter light"),
    "warm_lights": (12, "warmth where it is bright", "main lamp warmer: (1, .76, .48)", "main lamp cooler: (1, .95, .9) or blue"),
    "warm_shadows": (10, "warmth where it is dark", "warmer walls and world colour", "cold fill light and world: (.10, .13, .30)"),
    "lines": (4, "dark outlines", "a drawn look: \"look\": \"comic\", \"paper\" or \"pencil\" in style.json", "no drawn look, or thinner lines in draw.py; no thin dark patterns"),
    "grain": (1.2, "fine texture", "materials you can feel: `S.cloth`, `S.paper`, `S.painted_wood`, `shop.wall(loss=.3)`", "smoother: `S.plain`, wear and loss down"),
    "empty": (10, "calm empty area", "leave out things; one calm area for eye and words", "fill the picture: shelves, goods, a second layer behind, something in front (grass, table, curtain)"),
    "small": (8, "small things", "more small things that belong to the place", "fewer and bigger things"),
    "top": (10, "light comes from above", "brighter top: sky, lamp, window", "darker top, light on the ground or on the table"),
    "middle": (8, "light in the middle", "pull the eye inside: lamp or bright face in the middle, dark frame round it", "spread the light more evenly"),
    "side": (10, "light more from the right", "main light further to the right", "main light further to the left"),
}


def open_(p):
    im = Image.open(p).convert("RGB"); w = 270; return im.resize((w, max(1, round(im.height * w / im.width))), Image.LANCZOS)


def measure(im):
    a = np.asarray(im, np.float32); y = a @ np.array([.299, .587, .114], np.float32) / 2.55; mx, mn = a.max(2), a.min(2); sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0) * (mx / 255) ** .5 * 100; warm = (a[..., 0] - a[..., 2]) / 2.55
    g = Image.fromarray(np.uint8(np.clip(y * 2.55, 0, 255))); close = np.asarray(g.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5)), np.float32) / 2.55; lines = (close - y > 16).mean() * 100
    fine = np.abs(y - np.asarray(g.filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 2.55); h, w = y.shape; b = 15; B = y[:h // b * b, :w // b * b].reshape(h // b, b, w // b, b).swapaxes(1, 2).reshape(-1, b * b); sd = B.std(1); F = fine[:h // b * b, :w // b * b].reshape(h // b, b, w // b, b).swapaxes(1, 2).reshape(-1, b * b).mean(1)
    lo, hi = y <= np.percentile(y, 30), y >= np.percentile(y, 70); q = im.quantize(8, method=Image.Quantize.MEDIANCUT); pal = q.getpalette()[:24]; n = sorted(((c, i) for c, i in q.getcolors()), reverse=True); cy, cx = slice(h // 4, h * 3 // 4), slice(w // 4, w * 3 // 4)
    return dict(light=float(y.mean()), dark=float((y < 18).mean() * 100), bright=float((y > 85).mean() * 100), contrast=float(np.percentile(y, 95) - np.percentile(y, 5)), colour=float(sat.mean()), warm_lights=float(warm[hi].mean()), warm_shadows=float(warm[lo].mean()), lines=float(lines),
                grain=float(np.median(F)), empty=float((sd < 2.2).mean() * 100), small=float((sd > 11).mean() * 100), top=float(y[:h // 3].mean() - y[-h // 3:].mean()), middle=float(y[cy, cx].mean() - y.mean()), side=float(y[:, w // 2:].mean() - y[:, :w // 2].mean()),
                palette=[["#%02x%02x%02x" % tuple(pal[i * 3:i * 3 + 3]), round(c / (h * w) * 100)] for c, i in n])


def mean(L):
    out = {k: round(sum(m[k] for m in L) / len(L), 1) for k in WHAT}; pal = {}
    for m in L:
        for c, s in m["palette"]:
            pal[c] = pal.get(c, 0) + s / len(L)
    out["palette"] = [[c, round(s)] for c, s in sorted(pal.items(), key=lambda x: -x[1])[:8]]; return out


def gap(a, b):
    """How far two pictures are apart; 1 = a difference that everybody sees in every point."""
    d = [min(3, abs(a[k] - b[k]) / WHAT[k][0]) for k in WHAT]; rgb = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float); P = lambda x, z: sum(s * min(np.linalg.norm(rgb(c) - rgb(e)) for e, _ in z["palette"]) for c, s in x["palette"]) / max(1, sum(s for _, s in x["palette"]))
    return float(sum(d) / len(d) * .7 + (P(a, b) + P(b, a)) / 2 / 60 * .3)


def pictures(folder):
    f = sorted(glob.glob(os.path.join(folder, "reference", "*.*")))
    if not f:
        sys.exit("no reference pictures: make.py learn FOLDER PICTURE ...")
    return f


def ours(folder):
    f = sorted(x for x in glob.glob(os.path.join(folder, "stills", "*.png")) if re.fullmatch(r"\d\d\.png", os.path.basename(x)))
    if not f:
        sys.exit("first: make.py stills " + folder)
    return f


def nearest(m):
    N = json.load(open(NUMBERS, encoding="utf-8")) if os.path.exists(NUMBERS) else {}
    return sorted((round(gap(m, v), 2), k) for k, v in N.items())


CARD = """# Style card: {name}
Measured from {n} picture(s). **Look at the pictures yourself, big, and fill in every "->" before you build.** One line each, only what you SEE. How each line becomes a scene: `NEW_STYLE.md`.

## Measured
{numbers}
Colours (share of the picture): {palette}
Our nearest styles: {near}. The folder starts from the first one. Is another one nearer in KIND (people? things only? drawn?), then take that: `make.py new STYLE FOLDER`, the card stays.

## Seen by you
1. **Kind:** people / hands only / things only / drawn / map or graph ->
2. **What is the star** and how much of the picture does it take ->
3. **Material:** what would it feel like in the hand (clay, wool, paper, wood, metal, ink)? One material or two that never mix ->
4. **Shape:** round or sharp, how big are heads, hands, eyes against real people; straight or crooked lines ->
5. **Light:** how many lamps do you find, where, which colour; what glows by itself; how dark is the darkest corner ->
6. **Colours:** two big ones, one that shines out and is used only once or twice ->
7. **Camera:** eye height, near or far, straight lines or perspective, blur behind ->
8. **Layers:** what is in front, middle, back ->
9. **Craft marks:** the three small things that make it look made by hand (torn edge, brush, dents, stitches, halftone) ->
10. **Movement:** what moves in such a film, how fast, how does a scene change ->
11. **The three things without which it would not be this style** (you repair these first) -> 1.   2.   3.

## Not ours to take
Their people, names, logos, places, words, story. Only light, material, shape and craft. Our own people: `crowd.py` or new ones, our own place, our own four sentences.
"""


def learn(folder, *pics):
    if not pics:
        sys.exit(__doc__)
    ref = os.path.join(folder, "reference"); os.makedirs(ref, exist_ok=True)
    import worlds
    if len(pics) == 1 and pics[0].lower().endswith(worlds.FILMS):               # a whole film: every world in it, not three good frames from the start
        worlds.learn_film(folder, pics[0]); pics = pictures(folder)
    else:
      for i, p in enumerate(pics):
        if os.path.splitext(p)[1].lower() not in (".jpg", ".jpeg", ".png", ".webp"):
            sys.exit(f"{p}: only pictures, or ONE whole film alone: make.py learn FOLDER FILM.mp4")
        Image.open(p).convert("RGB").save(os.path.join(ref, f"{i:02d}.jpg"), quality=95)
    m = mean([measure(open_(p)) for p in pictures(folder)]); near = nearest(m); json.dump(m, open(os.path.join(folder, "reference.json"), "w"), indent=1)
    import make
    if near and not os.path.exists(os.path.join(folder, "scene.py")):
        make.new(near[0][1], folder)
    s = json.load(open(os.path.join(folder, "style.json"))); s["name"] = "new: " + os.path.basename(folder); json.dump(s, open(os.path.join(folder, "style.json"), "w"), indent=1)
    card = os.path.join(folder, "STYLE_CARD.md")
    if not os.path.exists(card):
        open(card, "w", encoding="utf-8").write(CARD.format(name=os.path.basename(folder), n=len(pics), numbers="\n".join(f"- {WHAT[k][1]}: {m[k]:.0f}" for k in WHAT), palette=", ".join(f"{c} {s}%" for c, s in m["palette"]), near=", ".join(f"{k} ({make.name_of(k)}, distance {d})" for d, k in near[:3]) or "none measured yet"))
    print("LOOK at the pictures in", ref, "\nFILL IN", card, "\nthen change scene.py (NEW_STYLE.md says how), stills, beside")


def beside(folder):
    R, O = pictures(folder), ours(folder); a, b = mean([measure(open_(p)) for p in R]), mean([measure(open_(p)) for p in O]); h = 960; row = []
    for p in [*R[:2], *O[:4]]:
        im = Image.open(p).convert("RGB"); row.append(im.resize((round(im.width * h / im.height), h), Image.LANCZOS))
    S = Image.new("RGB", (sum(i.width + 10 for i in row) + 30, h + 90 + 260), "#101010"); D = ImageDraw.Draw(S); x = 0; cut = min(2, len(R)); groups = []
    for i, im in enumerate(row):
        if i == cut:
            x += 30
        S.paste(im, (x, 0)); tiny = im.convert("L").resize((max(1, round(40 * im.width / h)), 40), Image.LANCZOS); S.paste(tiny.resize((round(240 * im.width / h), 240), Image.BICUBIC).quantize(4).convert("RGB"), (x, h + 95)); groups.append((x, im.width)); x += im.width + 10
    for m, (x0, x1), t in ((a, (groups[0][0], sum(groups[cut - 1])), "REFERENCE"), (b, (groups[cut][0], sum(groups[-1])), "OURS")):
        tot = sum(s for _, s in m["palette"]) or 1; x = x0; D.text((x0, h + 64), t, fill="white")
        for c, s in m["palette"]:
            w = (x1 - x0) * s / tot; D.rectangle((x, h + 12, x + w, h + 56), fill=c); x += w
    p = os.path.join(folder, "beside.jpg"); S.save(p, quality=92); f = os.path.join(folder, "rounds.json"); old = json.load(open(f)) if os.path.exists(f) else []; g = round(gap(a, b), 2); old.append(g); json.dump(old, open(f, "w"))
    print("LOOK at", p, f"\ndistance {g}" + (f" (rounds so far: {old})" if len(old) > 1 else "") + "  under .5 = the same family; the rest only your eye can judge"); k = sorted(WHAT, key=lambda k: -abs(a[k] - b[k]) / WHAT[k][0])
    for q in [q for q in k if abs(a[q] - b[q]) > WHAT[q][0]][:4]:
        print(f"  {WHAT[q][1]}: reference {a[q]:.0f}, ours {b[q]:.0f} -> {WHAT[q][2] if a[q] > b[q] else WHAT[q][3]}")
    miss = [c for c, s in a["palette"] if s >= 6 and min(np.linalg.norm(np.array([int(c[i:i + 2], 16) - int(e[i:i + 2], 16) for i in (1, 3, 5)], float)) for e, _ in b["palette"]) > 60]
    if miss:
        print("  colours of the reference that we do not have:", ", ".join(miss))
    print("Below: the squint test (tiny, grey, four tones). Do you still see at once who or what it is about? If not: light and dark first, everything else later.")
    print("The numbers do not see shapes. Now with your own eyes: name the THREE things that are weakest against the reference (line 11 of your card first), repair them, stills, beside again.")


def keep(folder, name):
    name = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_"); own = json.load(open(OWN, encoding="utf-8")) if os.path.exists(OWN) else {}
    if not name or name.isdigit() or name in own:
        sys.exit("take another name (letters, not used yet): " + ", ".join(own))
    s = json.load(open(os.path.join(folder, "style.json"))); card = os.path.join(folder, "STYLE_CARD.md"); O = ours(folder); loop = os.path.join(folder, "loop.json")
    if os.path.exists(loop) and json.load(open(loop, encoding="utf-8"))["state"] != "done":
        sys.exit("NOT KEPT: this style rests or is still being worked on. Only what is good becomes part of the engine: python shared/loop.py next " + folder)
    if os.path.exists(card) and re.search(r"->\s*$", open(card, encoding="utf-8").read(), re.M):
        sys.exit("the style card still has empty lines: whoever uses this style later needs them")
    shutil.copy(os.path.join(folder, "scene.py"), os.path.join(EX, name + ".py")); q = json.load(open(os.path.join(folder, "sound_scene.json"), encoding="utf-8")); [p.pop("wav", None) for p in q["phrases"]]; json.dump(q, open(os.path.join(EX, name + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if os.path.exists(card):
        shutil.copy(card, os.path.join(EX, name + ".md"))
    own[name] = {"name": name.replace("_", " "), "look": s.get("look", ""), "caption": s.get("caption", .21)}; json.dump(own, open(OWN, "w", encoding="utf-8"), indent=1); remember(name, folder); print(f"kept: python shared/sculpted/make.py new {name} FOLDER")


def remember(key, folder):
    """Write down how one of our own styles measures, so that `learn` can find the nearest one."""
    N = json.load(open(NUMBERS, encoding="utf-8")) if os.path.exists(NUMBERS) else {}; N[str(key)] = mean([measure(open_(p)) for p in ours(folder)]); json.dump(N, open(NUMBERS, "w", encoding="utf-8"), indent=1)
