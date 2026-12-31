"""Is this still worth a film? Seconds, no AI, before anything is drawn.

    python shared/still_check.py STILL.jpg [STILL2.jpg ...] [--page scene.html] [--sparse]
    python shared/still_check.py FILM.mp4 [--page scene.html] [--sparse]        reads FILM_acting.json too: who is cut off while he speaks

Three faults an agent did not see in its own stills on 28 Dec 2026 (twelve style tests):
  EMPTY   a third of the picture is bare table, floor or wall, so the people are small. Films the user likes: 0 to 19 % of the height, the faulty stills 31 to 38 %.
  CUT     whoever speaks stands at the edge, half his head outside.
  DISC    lamp light drawn as one see-through circle with a hard edge.
--sparse: a style that is empty on purpose (graph, minimal line, icons, words, a hand that draws). any_style.py knows them: SPARSE.
"""
import argparse
import json
import os
import re
import sys

C, QUIET, BAND, EDGE = 8, 4.0, .28, .10
SPARSE = {11, 13, 14, 15, 17, 19, 23, 25, 27, 28, 29, 31}
LIGHT = '<radialGradient id="light"><stop offset="0" stop-color="#FFE2A0" stop-opacity=".55"/><stop offset=".45" stop-color="#FFC45C" stop-opacity=".2"/><stop offset="1" stop-color="#FFB13C" stop-opacity="0"/></radialGradient>'


def quiet(im):
    """Grid of 9 x 16 (or 16 x 9) fields: how much there is to see in each. A smooth slope of light and the grain of wood or cloth count as nothing."""
    import cv2
    import numpy as np
    h, w = im.shape[:2]
    tw, xx = (72 if h > w else 128), np.arange(C) - (C - 1) / 2
    im = cv2.resize(im, (tw, round(h * tw / w)), interpolation=cv2.INTER_AREA)
    g = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32), (0, 0), 1.0)
    H, W, n = g.shape[0] // C, g.shape[1] // C, C * (xx ** 2).sum()
    t = g[:H * C, :W * C].reshape(H, C, W, C, 3).transpose(0, 2, 1, 3, 4)
    t = t - t.mean((2, 3), keepdims=True)
    sx, sy = ((t * xx[tuple(None if i != ax else slice(None) for i in range(5))]).sum((2, 3)) / n for ax in (3, 2))
    t = t - sx[:, :, None, None] * xx[None, None, None, :, None] - sy[:, :, None, None] * xx[None, None, :, None, None]
    return t.std((2, 3)).max(-1)


def empty_band(im):
    """(height of the longest empty band, from, to), all as a share of the picture. A caption inside it does not fill it."""
    rows = (quiet(im) < QUIET).mean(1)
    best = run = gap = end = 0
    for y, v in enumerate(rows):
        if v >= .75:
            run, gap = run + 1 + gap, 0
        elif run and gap < 2:
            gap += 1
        else:
            run = gap = 0
        if run > best and not gap:
            best, end = run, y + 1
    return best / len(rows), (end - best) / len(rows), end / len(rows)


def still(im, sparse=False):
    size, a, b = empty_band(im)
    if sparse or size < BAND:
        return []
    where = "lower" if b > .9 else "upper" if a < .1 else "middle"
    return [f"EMPTY: {size:.0%} of the height ({where} part) shows nothing: come closer so that the people fill the picture, or put something of the story there"]


def flat_light(page):
    """Big see-through circles of one bright colour: they look like a disc, not like light."""
    out = []
    for m in re.finditer(r"<(circle|ellipse)\b((?:[^>`]|`[^`]*`)*?)/?>", page):
        q = m[2]
        r, o = re.search(r'\br[x]?="([^"]*)"', q), re.search(r'(?:fill-)?opacity="([^"]*)"', q)
        c = re.search(r'fill="#([0-9a-fA-F]{6})"', q)
        if not (r and o and c) or "filter=" in q:
            continue
        big = max([float(x) for x in re.findall(r"(?<![\w.#])\d+(?:\.\d+)?", r[1])] or [0])
        thin = min([float(x) for x in re.findall(r"(?<![\w.])\d*\.\d+", o[1])] or [1.0])
        red, green, blue = (int(c[1][i:i + 2], 16) for i in (0, 2, 4))
        if big >= 90 and thin <= .5 and red > 200 and green > 150 and blue < 200:
            out.append(f"DISC: light drawn as a flat circle ({m[0][:70]}...): use a gradient that ends at nothing: {LIGHT} and fill=\"url(#light)\"")
    return out


def cut_off(acting, width):
    """Whoever speaks and has his head at or outside the edge for more than a third of his line."""
    out, fps = [], acting.get("fps", 30)
    for l in acting.get("lines", []):
        p = (acting["people"].get(l["who"]) or {}).get("points", {}).get("head") or []
        xs = [q[0] / width for q in p[int(l["start"] * fps):int(l["end"] * fps)] if q]
        xs = [x for x in xs if -EDGE < x < 1 + EDGE]                     # wholly outside: the picture shows the listener, that is a choice
        bad = [x for x in xs if x < EDGE or x > 1 - EDGE]
        if xs and len(bad) > len(xs) / 3:
            out.append(f"CUT: {l['who']} speaks at {l['start']:.1f} s with the head at the {'left' if bad[0] < .5 else 'right'} edge: move the camera back or turn it")
    return out


def film(path, sparse=False):
    """One fault only counts when it is there in more than a third of the pictures (one bare close-up is no fault)."""
    import cv2
    cap = cv2.VideoCapture(path)
    n, width, bad, seen = int(cap.get(7)), cap.get(3), [], 0
    for i in range(12):
        cap.set(1, int((i + .5) * n / 12))
        ok, im = cap.read()
        if ok:
            seen += 1
            bad += still(im, sparse)
    out = [f"{bad[0]} ({len(bad)} of {seen} pictures)"] if len(bad) > seen / 3 else []
    a = os.path.splitext(path)[0] + "_acting.json"
    if os.path.exists(a):
        with open(a, encoding="utf-8") as f:
            out += cut_off(json.load(f), width)
    return out


def main():
    import cv2
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--page")
    ap.add_argument("--sparse", action="store_true")
    a, bad = ap.parse_args(), 0
    for f in a.files:
        r = film(f, a.sparse) if f.lower().endswith(".mp4") else still(cv2.imread(f), a.sparse)
        bad += len(r)
        print(os.path.basename(f), *(r or ["good"]), sep="\n    ")
    if a.page:
        with open(a.page, encoding="utf-8") as fh:
            r = flat_light(fh.read())
        bad += len(r)
        print(os.path.basename(a.page), *(r or ["good"]), sep="\n    ")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
