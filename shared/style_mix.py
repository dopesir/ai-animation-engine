"""Two styles in one video, or one style in another material. The voice of the LEAD carries everything.

    python shared/any_style.py mix FOLDER LEAD GUEST     writes FOLDER/mix.json to fill in (LEAD and GUEST are folders made with "new")
    python shared/any_style.py mix FOLDER                the film: FOLDER/<name>.mp4 with subtitles and the data for the checks
    python shared/any_style.py mix FOLDER 0.5,1.8,3      only these seconds, on one sheet
    python shared/any_style.py mix look FOLDER           one picture of the style FOLDER in every material, to choose

The guest gets the same voice, so VOICE.at('nose') is the same second in both styles.
mix.json:
  lead       folder of the style that tells the story
  material   a surface over the whole film (see MATERIALS), or null. "strength" 0..1
  reveal     [{on, plus, seconds, way, from}]  the drawing becomes real: until the word "on" the film lies in its material, then a ring of light opens it. way "close" = back into the print, for the last sentence
  guests     [{folder, from, to, plus, to_plus, as, box, frame, tilt, material}]
             from / to   "1.start", "2.end" (sentence, counted from 0), a spoken word "nose" ("nose#2" = the second time), "end", or seconds
             as          "full"    a hard cut to the guest and back
                         "window"  the guest plays inside box [x, y, w, h] of the lead's picture: a television, a phone, a picture on the wall. Good for wide styles in a tall video
                         "zoom"    it begins in the box and grows until it fills the picture (0.35 s): we dive into the picture
Rules: at most two styles, one clearly leads (at least two thirds of the time). A change needs a reason in the story: he imagines, he looks at a screen, something is explained. Change on a word, never in the middle of one.
Two styles that look strange next to each other: put the same material over both.
"""
import json
import os
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np

import any_style as A

ZOOM = .35


def grain(h, w, seed=7, scale=2):
    """The same quiet noise in every picture, about -1..1."""
    r = np.random.default_rng(seed).normal(size=(h // scale + 1, w // scale + 1)).astype(np.float32)
    return cv2.resize(cv2.GaussianBlur(r, (0, 0), .8), (w, h)) * 1.6


def steps(im, n):
    """Fewer light steps, with soft borders. Only the light: single colour channels would give green and pink rings."""
    v = im.max(2, keepdims=True)
    x = v * n
    f = np.floor(x)
    return np.clip(im * ((f + 1 / (1 + np.exp(-(x - f - .5) * 14))) / n / np.maximum(v, .02)), 0, 1)


def lines(im, k=1.0):
    """0..1: dark drawn lines where colours meet."""
    g = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (0, 0), 1.6 * k)
    d = g - cv2.GaussianBlur(g, (0, 0), 3.2 * k)
    return np.clip(-d * 16 - .12, 0, 1)


def flat(im):
    small = cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    for _ in range(2):
        small = cv2.bilateralFilter(small, 7, .12, 7)
    return cv2.resize(small, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_CUBIC).clip(0, 1)


def paper(im):
    h, w = im.shape[:2]
    out = steps(flat(im), 9) * np.float32([.86, .95, 1.0])
    out = out * (1 + .055 * grain(h, w)[..., None] + .014 * grain(h, w, 3, 24)[..., None])
    return out * .93 + np.float32([.045, .055, .06])


def newsprint(im):
    h, w = im.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    c, p = .7071, 9.0
    dots = (np.cos((x * c + y * c) * 2 * np.pi / p) + np.cos((x * c - y * c) * 2 * np.pi / p)) / 4 + .5
    grey = cv2.cvtColor(flat(im), cv2.COLOR_BGR2GRAY)
    ink = np.clip((dots - np.clip(grey * 1.12 - .02, 0, 1)) * 5 + .5, 0, 1)[..., None]
    sheet = np.float32([.80, .89, .93]) * (1 + .04 * grain(h, w)[..., None])
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    red = (np.clip(hsv[..., 1] * 2.2 - 1.15, 0, 1) * ((hsv[..., 0] < 16) | (hsv[..., 0] > 340)))[..., None]       # only real red stays a colour
    sheet = sheet * (1 - red) + np.float32([.16, .14, .80]) * red
    return sheet * (1 - ink * .88) + np.float32([.13, .11, .10]) * ink * .88


def ink(im):
    h, w = im.shape[:2]
    wash = steps(flat(im), 4)
    grey = cv2.cvtColor(wash, cv2.COLOR_BGR2GRAY)[..., None]
    wash = (grey * .3 + wash * .7) ** .75 * .86 + .14
    k = lines(im, 1.1)[..., None]
    return (wash * np.float32([.90, .97, 1.0]) * (1 + .03 * grain(h, w)[..., None])) * (1 - k) + np.float32([.16, .11, .09]) * k


def pixels(im):
    h, w = im.shape[:2]
    small = cv2.resize(im, (w // 5, h // 5), interpolation=cv2.INTER_AREA)
    bayer = np.float32([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - .47
    tile = np.tile(bayer, (small.shape[0] // 4 + 1, small.shape[1] // 4 + 1))[:small.shape[0], :small.shape[1], None]
    return cv2.resize(np.round((small + tile / 9) * 7).clip(0, 7) / 7, (w, h), interpolation=cv2.INTER_NEAREST)


def cloth(im):
    h, w = im.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    weave = np.where((np.floor(x / 6) + np.floor(y / 6)) % 2 > 0, np.sin((x % 6) / 6 * np.pi), np.sin((y % 6) / 6 * np.pi))
    return steps(flat(im), 10) * (.80 + .26 * weave[..., None]) * (1 + .05 * grain(h, w)[..., None])


def lantern(im):
    """Night: everything cold blue, only what is bright stays warm."""
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)[..., None]
    a, b, c = np.float32([.20, .08, .05]), np.float32([.52, .30, .20]), np.float32([.55, .80, 1.0])
    out = np.where(g < .5, a + (b - a) * g * 2, b + (c - b) * (g * 2 - 1))
    return out * .72 + im * out * .42


def woodblock(im):
    """An old coloured print: few flat colours, dark blue lines, paper that shows through, a pale margin."""
    h, w = im.shape[:2]
    f = flat(im)
    hsv = cv2.cvtColor(f.astype(np.float32), cv2.COLOR_BGR2HSV)
    hsv[..., 1] = np.clip(hsv[..., 1] * .92, 0, .82)
    hsv[..., 2] = np.clip(np.round((hsv[..., 2] * .9 + .1) * 5) / 5, .30, 1)
    out = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    dark = np.clip(1 - out.max(2) * 1.9, 0, 1)[..., None]
    out = out * (1 - dark) + np.float32([.46, .27, .13]) * dark                                 # black does not exist here: it is blue
    out = out * .84 + np.float32([.72, .86, .93]) * .16
    out = out * (1 - np.clip(grain(h, w, 5, 1) * .24 - .10, 0, .4)[..., None]) * (1 + .03 * grain(h, w)[..., None])       # worn wood
    k = lines(im, 1.0)[..., None]
    out = out * (1 - k * .9) + np.float32([.42, .22, .10]) * k * .9
    m, y, x = round(min(w, h) * .022), np.arange(h)[:, None], np.arange(w)[None]
    edge = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))[..., None]
    out = np.where(edge < m, np.float32([.80, .90, .95]) * (1 + .03 * grain(h, w)[..., None]), out)
    return np.where(abs(edge - m * .72) < 1.6, np.float32([.35, .38, .72]), out)


def oil(im):
    """Thick paint: every spot takes the calmest colour beside it (that makes strokes with sharp borders), hairs of the brush, light on the ridges."""
    h, w = im.shape[:2]
    s = cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    out, best, R = np.zeros_like(s), np.full(s.shape[:2], 9., np.float32), 6
    for ax in (0, R - 1):
        for ay in (0, R - 1):                                                                     # the four corners around the spot
            m = cv2.blur(s, (R, R), anchor=(ax, ay))
            v = np.maximum(cv2.blur(s * s, (R, R), anchor=(ax, ay)) - m * m, 0).sum(2)
            k = v < best
            out[k], best[k] = m[k], v[k]
    out = cv2.resize(out, (w, h), interpolation=cv2.INTER_CUBIC)
    g = cv2.cvtColor(out, cv2.COLOR_BGR2GRAY)
    a = np.arctan2(cv2.Sobel(cv2.GaussianBlur(g, (0, 0), 6), cv2.CV_32F, 0, 1), cv2.Sobel(cv2.GaussianBlur(g, (0, 0), 6), cv2.CV_32F, 1, 0))
    flatways, up = cv2.blur(grain(h, w, 11, 1), (25, 2)), cv2.blur(grain(h, w, 12, 1), (2, 25))       # hairs of the brush run along the edges of things
    k = np.cos(a)[..., None] ** 2
    hair = (flatways[..., None] * (1 - k) + up[..., None] * k) * 2.0
    light = cv2.GaussianBlur(g, (0, 0), 1.2)
    ridge = (light - np.roll(light, (3, 3), (0, 1)))[..., None]
    return np.clip(out * 1.06 * (1 + .10 * hair) + ridge * .35, 0, 1)


def watercolour(im):
    """Thin colour on rough paper: pale, darker where a wash ends, the paper shines through."""
    h, w = im.shape[:2]
    f = flat(im)
    wash = cv2.GaussianBlur(f, (0, 0), 2.2)
    g = cv2.cvtColor(wash, cv2.COLOR_BGR2GRAY)
    pool = np.clip(abs(g - cv2.GaussianBlur(g, (0, 0), 7)) * 5 - .06, 0, .5)[..., None]            # colour gathers at the border of a wash
    cloud, tooth = grain(h, w, 5, 60)[..., None], grain(h, w, 9, 2)[..., None]
    k = np.clip(.80 + .16 * cloud + .10 * tooth, .35, 1)                                          # how much colour lies here
    sheet = np.float32([.90, .96, .985])
    return np.clip(sheet * (1 - k * (1 - np.clip(wash, 0, 1) ** .9)) * (1 - pool * .8), 0, 1)


MATERIALS = {"oil": oil, "watercolour": watercolour, "woodblock": woodblock, "paper": paper, "newsprint": newsprint, "ink": ink, "pixels": pixels, "cloth": cloth, "lantern": lantern}


def surface(im, name, strength=1.0):
    if not name:
        return im
    if name not in MATERIALS:
        raise RuntimeError(f"no material '{name}'. There are: {', '.join(MATERIALS)}")
    f = im.astype(np.float32) / 255
    return ((f + (np.clip(MATERIALS[name](f), 0, 1) - f) * strength) * 255 + .5).astype(np.uint8)


def reveal(im, m, t, size):
    """The material opens like a curtain: a ring of light runs outwards, behind it is the real picture. "close" the other way round, for the end."""
    done = None
    for v in m.get("reveal", []):
        k = min(1.0, max(0.0, (t - v["t"]) / v.get("seconds", .7)))
        k = k * k * (3 - 2 * k)
        if k > 0 or done is None:
            done = (k if v.get("way", "open") == "open" else 1 - k, v)
    k, v = done
    if k <= 0:
        return surface(im, m["material"], m.get("strength", 1.0))
    if k >= 1:
        return im
    W, H = size
    cx, cy = v.get("from", [W / 2, H * .55])
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot(x - cx, y - cy) - k * (np.hypot(max(cx, W - cx), max(cy, H - cy)) + 40)
    a = np.clip(d / 14 + .5, 0, 1)[..., None]
    ring = np.exp(-(d / 22) ** 2)[..., None] * np.float32([.75, .92, 1.0]) * 150
    return np.clip(im * (1 - a) + surface(im, m["material"], m.get("strength", 1.0)) * a + ring, 0, 255).astype(np.uint8)


def second(spec, data, plus=0.0):
    """'1.start', 'nose', 'nose#2', 'end' or a number -> second."""
    if isinstance(spec, (int, float)):
        t = float(spec)
    elif spec == "end":
        t = data["total"]
    elif spec.split(".")[0].isdigit() and spec.split(".")[-1] in ("start", "end"):
        i, k = spec.split(".")
        if int(i) >= len(data["lines"]):
            raise RuntimeError(f"'{spec}': there are only {len(data['lines'])} sentences, counted from 0")
        t = data["lines"][int(i)][k]
    else:
        word, _, nth = spec.partition("#")
        clean = lambda s: "".join(c for c in s.lower() if c.isalnum() or c == "'")  # noqa: E731
        hits = [w["s"] for w in data["words"] if clean(w["w"]) == clean(word)]
        if len(hits) < int(nth or 1):
            raise RuntimeError(f"'{spec}': nobody says that word" + (" so often" if hits else ""))
        t = hits[int(nth or 1) - 1]
    return min(max(t + plus, 0.0), data["total"])


def cover(im, w, h):
    k = max(w / im.shape[1], h / im.shape[0])
    im = cv2.resize(im, (max(w, round(im.shape[1] * k)), max(h, round(im.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    x, y = (im.shape[1] - w) // 2, (im.shape[0] - h) // 2
    return im[y:y + h, x:x + w]


def place(g, t, size):
    """Where the guest is at second t: (box, share of the way to full 0..1)."""
    W, H = size
    if g["as"] == "full":
        return [0, 0, W, H], 1.0
    k = 0.0
    if g["as"] == "zoom":
        k = min(1.0, max(0.0, (t - g["t0"]) / ZOOM))
        k = k * k * (3 - 2 * k)
    return [a + (b - a) * k for a, b in zip(g["box"], [0, 0, W, H])], k


def compose(job):
    """One finished picture."""
    t, base, over, g, size, m, out = job
    W, H = size
    im = surface(cv2.imread(base), m.get("lead_material")) if base else np.zeros((H, W, 3), np.uint8)
    if over:
        (x, y, w, h), k = place(g, t, size)
        x, y, w, h = (round(v) for v in (x, y, w, h))
        guest = surface(cover(cv2.imread(over), w, h), g.get("material"))
        if k >= 1:
            im = guest
        else:
            b, col = round(g.get("frame", 14) * (1 - k)), g.get("frame_colour", "#ffffff").lstrip("#")
            card = cv2.copyMakeBorder(guest, b, b, b, b, cv2.BORDER_CONSTANT, value=[int(col[i:i + 2], 16) for i in (4, 2, 0)]) if b else guest
            M = cv2.getRotationMatrix2D((card.shape[1] / 2, card.shape[0] / 2), g.get("tilt", 0) * (1 - k), 1)
            M[:, 2] += x - b, y - b
            mask = cv2.warpAffine(np.full(card.shape[:2], 255, np.uint8), M, (W, H), flags=cv2.INTER_LINEAR)
            shade = cv2.GaussianBlur(np.roll(mask, (14, 6), (0, 1)), (0, 0), 14).astype(np.float32)[..., None] / 255 * .45 * (1 - k)
            a = mask.astype(np.float32)[..., None] / 255
            im = (im * (1 - shade) * (1 - a) + cv2.warpAffine(card, M, (W, H), flags=cv2.INTER_LINEAR) * a + .5).astype(np.uint8)
    im = reveal(im, m, t, size) if m.get("reveal") and m.get("material") else surface(im, m.get("material"), m.get("strength", 1.0))
    if out:
        cv2.imwrite(out, im, [cv2.IMWRITE_JPEG_QUALITY, 94])
        return None
    return im


def plan(folder):
    m = A.load(os.path.join(folder, "mix.json"))
    lead = os.path.normpath(os.path.join(folder, m["lead"]))
    job, s = A.of(lead)
    data, guests = A.voice(lead), []
    if data["silent"]:
        raise RuntimeError(f"no voice yet: any_style.py sound {lead}")
    for g in m.get("guests", []):
        g = dict(g, folder=os.path.normpath(os.path.join(folder, g["folder"])))
        g["job"], g["style"] = A.of(g["folder"])
        g["t0"], g["t1"] = second(g["from"], data, g.get("plus", 0)), second(g["to"], data, g.get("to_plus", 0))
        g["as"] = g.get("as", "full")
        if g["as"] not in ("full", "window", "zoom") or (g["as"] != "full" and len(g.get("box") or []) != 4):
            raise RuntimeError('a guest is "full", "window" or "zoom"; the last two need "box": [x, y, w, h]')
        if g["t1"] - g["t0"] < .5:
            raise RuntimeError(f"guest from {g['t0']:.2f} to {g['t1']:.2f} s: shorter than half a second, nobody sees that")
        gs = g["style"]["size"]
        if g["as"] != "window" and (gs[0] > gs[1]) != (s["size"][0] > s["size"][1]):
            print(f"  NOTE: {g['style']['name']} is {gs[0]}x{gs[1]}, the lead {s['size'][0]}x{s['size'][1]}: most of its picture is cut off. Take \"window\".")
        snd = os.path.join(g["folder"], "snd")                      # the guest hears exactly the lead's voice
        shutil.rmtree(snd, ignore_errors=True)
        shutil.copytree(os.path.join(lead, "snd"), snd)
        guests.append(g)
    for v in m.get("reveal", []):
        v["t"] = second(v["on"], data, v.get("plus", 0))
    guests.sort(key=lambda g: g["t0"])
    if any(a["t1"] > b["t0"] + 1e-6 for a, b in zip(guests, guests[1:])):
        raise RuntimeError("two guests at the same time")
    away = sum(g["t1"] - g["t0"] for g in guests if g["as"] != "window")
    if away > data["total"] / 3 + .01:
        print(f"  NOTE: the guest fills {away / data['total']:.0%} of the film. One style should lead for at least two thirds.")
    return m, lead, job, s, data, guests


def draw(folder, times, out):
    m, lead, job, s, data, guests = plan(folder)
    size, who = s["size"], [next((g for g in guests if g["t0"] <= t < g["t1"]), None) for t in times]
    full = [bool(g) and place(g, t, size)[1] >= 1 for g, t in zip(who, times)]
    name = lambda d, t: os.path.join(d, f"{round(t * A.FPS):05d}.jpg")  # noqa: E731
    base = os.path.join(out, "lead")
    os.makedirs(base)
    acts = {}
    need = [t for t, f in zip(times, full) if not f]
    if need:
        acts.update({t: a or {} for t, _, a in A.spread(lead, data, size, need, base)})
    for i, g in enumerate(guests):
        T = [t for t, w in zip(times, who) if w is g]
        g["dir"] = os.path.join(out, f"guest{i}")
        os.makedirs(g["dir"])
        if T:
            for t, _, a in A.spread(g["folder"], data, g["style"]["size"], T, g["dir"]):
                if place(g, t, size)[1] >= 1:
                    acts[t] = a or {} if g["style"]["size"] == size else {}
    jobs = [(t, None if f else name(base, t), name(g["dir"], t) if g else None, g and {k: v for k, v in g.items() if k not in ("job", "style")}, size, m) for t, g, f in zip(times, who, full)]
    return jobs, [acts.get(t, {}) for t in times], data, lead, job


def film(folder):
    a = time.time()
    data = plan(folder)[4]
    n = round(data["total"] * A.FPS)
    with A.scratch(folder) as d:
        jobs, acts, data, lead, job = draw(folder, [f / A.FPS for f in range(n)], d)
        done = os.path.join(d, "done")
        os.makedirs(done)
        with ProcessPoolExecutor(A.WORKERS) as ex:
            list(ex.map(compose, [(*j, os.path.join(done, f"{i:05d}.jpg")) for i, j in enumerate(jobs)], chunksize=8))
        shutil.rmtree(os.path.join(folder, "snd"), ignore_errors=True)
        shutil.copytree(os.path.join(lead, "snd"), os.path.join(folder, "snd"))
        out = A.finish(folder, None, data, done, acts, job.get("no_people"))
    print(f"DONE {out}: {n} pictures in {time.time() - a:.0f} s")
    A.follow(out)


def sheet(pics, out, w=300):
    from PIL import Image, ImageDraw
    h, cols = w * pics[0][1].shape[0] // pics[0][1].shape[1], min(6, len(pics))
    im = Image.new("RGB", (w * cols, (h + 18) * -(-len(pics) // cols)), "#111")
    for i, (text, p) in enumerate(pics):
        x, y = i % cols * w, i // cols * (h + 18)
        im.paste(Image.fromarray(cv2.cvtColor(cv2.resize(p, (w - 4, h), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)), (x, y + 18))
        ImageDraw.Draw(im).text((x + 3, y + 3), text, fill="yellow")
    im.save(out, quality=90)
    print(len(pics), "pictures:", out)


def stills(folder, times):
    with A.scratch(folder) as d:
        T = sorted(round(float(t) * A.FPS) / A.FPS for t in times.split(","))
        jobs = draw(folder, T, d)[0]
        with ProcessPoolExecutor(A.WORKERS) as ex:
            got = list(ex.map(compose, [(*j, None) for j in jobs]))
    sheet([(f"{t:.2f} s", p) for t, p in zip(T, got)], os.path.join(folder, "stills.jpg"))


def look(folder, t=None):
    _, s = A.of(folder)
    data = A.voice(folder)
    jpg = A.shoot((folder, data, s["size"], [float(t) if t else data["total"] / 2], None))[0][1]
    im = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
    sheet([("as it is", im)] + [(m, surface(im, m)) for m in MATERIALS], os.path.join(folder, "materials.jpg"), 300 if s["size"][0] < s["size"][1] else 480)


def template(folder, lead, guest):
    os.makedirs(folder, exist_ok=True)
    rel = lambda p: os.path.relpath(os.path.abspath(p), folder).replace("\\", "/")  # noqa: E731
    with open(os.path.join(folder, "mix.json"), "w", encoding="utf-8") as f:
        json.dump({"lead": rel(lead), "material": None, "strength": 1.0, "reveal": [],
                   "guests": [{"folder": rel(guest), "from": "1.start", "plus": -.15, "to": "1.end", "to_plus": .1, "as": "full", "box": [540, 300, 420, 420], "frame": 14, "tilt": -3, "material": None}]}, f, indent=1)
    print(f"written: {os.path.join(folder, 'mix.json')}\n  change from / to / as, then: any_style.py mix {folder} 0.5,1.5,2.5")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    try:
        if a[0] == "look":
            look(os.path.abspath(a[1]), *a[2:3])
        elif len(a) == 3:
            template(os.path.abspath(a[0]), a[1], a[2])
        elif len(a) == 2:
            stills(os.path.abspath(a[0]), a[1])
        else:
            film(os.path.abspath(a[0]))
    except RuntimeError as e:
        sys.exit(f"THE MIX HAS A FAULT: {e}")
