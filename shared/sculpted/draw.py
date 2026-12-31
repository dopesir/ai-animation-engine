"""Turns one picture of a sculpted scene into another craft. No picture AI: it counts with the colours, the depth, the shapes and the light of our own scene.

    comic    ink lines (thick outside, thin inside), three clear tones, printed dots in the shadow
    paper    every part a cut piece of coloured paper: fibres, a light cut edge, a real shadow on the piece behind
    pencil   pencil lines and hatching on drawing paper; done = 0..1 how much is drawn already
    ink      black ink with a brush, one accent colour
    riso     printed with three inks (blue, coral, yellow): dots, inks a little out of place
    water    watercolour: colour runs, dark rims, white paper shines through
    chalk    coloured chalk on a blackboard. NOT READY: the user still finds it too much and not clear (29 December). First task for whoever wants to use it: calmer, clearer faces
    pixel    old video game: big pixels, few colours, dark outline

    python draw.py comic picture.exr out.png            the .exr comes from make.py (passes)
"""
import sys

import os
import cv2
import numpy as np


def load(path):
    import OpenEXR
    with OpenEXR.File(path, separate_channels=True) as f:
        ch = {k: np.array(v.pixels, np.float32) for p in f.parts for k, v in p.channels.items()}
    get = lambda name, axes: np.stack([ch[next(k for k in ch if k.endswith(f"{name}.{a}"))] for a in axes], -1)
    P = {"col": get("Combined", "RGB"), "diff": get("Diffuse Color", "RGB"), "gloss": get("Glossy Color", "RGB"), "emit": get("Emission", "RGB"), "n": get("Normal", "XYZ")}
    P["z"] = next(ch[k] for k in ch if ".Depth." in k or k.endswith("Depth.Z") or k.endswith("Depth.V")); P["id"] = np.rint(next(ch[k] for k in ch if "Object Index" in k))
    return P


srgb = lambda x: np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055)
step = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
_G = {}


def grain(h, w, size=1.0, seed=0, stretch=(1, 1)):
    k = (h, w, size, seed, stretch)
    if k not in _G:
        r = np.random.default_rng(seed); g = np.zeros((h, w), np.float32)
        for o in range(3):
            s = size * 2 ** o; q = r.standard_normal((max(2, int(h / s / stretch[1])), max(2, int(w / s / stretch[0])))).astype(np.float32)
            g += cv2.resize(q, (w, h), interpolation=cv2.INTER_CUBIC) * (.6 ** (2 - o))
        _G[k] = g / g.std()
    return _G[k]


def flat(P, k):
    """Colour without light, in calm areas; and the light alone, 0..1."""
    col, d = P["col"], P["diff"].copy()
    m = d.sum(-1) < .05
    d[m] = P["gloss"][m]
    sky = P["z"] > 1e4
    tone = lambda x: x / (1 + x)
    em = P["emit"].sum(-1) > .3
    d[em] = P["emit"][em] / np.maximum(1, P["emit"][em].max(-1, keepdims=True)); d[sky] = tone(col[sky] * 1.3)
    a = np.clip(srgb(np.clip(d, 0, 1)), 0, 1).astype(np.float32)
    a8 = (a * 255).astype(np.uint8)
    a8 = cv2.pyrMeanShiftFiltering(a8, int(9 * k), 26, maxLevel=2)
    a = cv2.medianBlur(a8, max(3, int(4 * k) | 1)).astype(np.float32) / 255
    lum = lambda x: x @ np.array([.2126, .7152, .0722], np.float32)
    L = lum(col) / (lum(np.maximum(d, 0)) + .06)
    L = cv2.GaussianBlur(L.astype(np.float32), (0, 0), 1.6 * k); ref = np.percentile(L[~sky & ~em], 78) if (~sky & ~em).any() else 1
    L = np.clip(L / (ref + 1e-6), 0, 1.6); L[em | sky] = 1.3
    return a, L, sky, em


def edges(P, k):
    """Outside lines (depth, other thing) and inside lines (folds), 0..1."""
    z = np.minimum(P["z"], 60.0); n = P["n"]; i = P["id"]
    r = max(1, int(round(k)))
    sh = lambda x, dx, dy: np.roll(x, (dy, dx), (0, 1))
    dz = np.maximum(np.abs(sh(z, r, 0) - z), np.abs(sh(z, 0, r) - z)) / np.maximum(np.minimum(z, np.minimum(sh(z, r, 0), sh(z, 0, r))), .05)
    slant = np.maximum(.10, np.abs(n[..., 2]) * 0 + .35)
    other = (sh(i, r, 0) != i) | (sh(i, 0, r) != i)
    out = np.maximum(step(dz, .035, .09), other * step(dz, .004, .012))
    dn = np.maximum(1 - (sh(n, r, 0) * n).sum(-1), 1 - (sh(n, 0, r) * n).sum(-1)); dn[z > 59] = 0
    return out.astype(np.float32), (step(dn, .10, .36) * slant / .35).astype(np.float32)


def wobble(x, k, seed, amount):
    h, w = x.shape[:2]; g1, g2 = grain(h, w, 26 * k, seed), grain(h, w, 26 * k, seed + 1)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return cv2.remap(x, xx + g1 * amount, yy + g2 * amount, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def comic(P, seed=0):
    h, w = P["z"].shape; k = w / 540
    a, L, sky, em = flat(P, k)
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV); hsv[..., 1] = np.clip(hsv[..., 1] * 1.18, 0, 1); hsv[..., 2] = np.clip(hsv[..., 2] * 1.10 + .04, 0, 1); a = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
    s1, s2 = step(L, .30, .34), step(L, .92, .97)
    shade = np.stack([.42 + .58 * s1, .40 + .60 * s1, .56 + .44 * s1], -1)
    out = a * shade + (s2 * .16)[..., None] * np.array([1, .92, .72])
    yy, xx = np.mgrid[0:h, 0:w]; q = 6.5 * k; dots = np.hypot((xx + yy) / 1.414 % q - q / 2, (xx - yy) / 1.414 % q - q / 2) < q * .27
    out = np.where((dots & (L > .30) & (L < .50) & ~sky)[..., None], out * .80, out)
    o, i = edges(P, k); far = np.clip(1.9 / np.maximum(P["z"], .5), .35, 1.25)
    thick = cv2.dilate(o, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(4.2 * k) | 1,) * 2)); thin = cv2.dilate(o, np.ones((max(1, int(1.6 * k)),) * 2, np.uint8))
    size = np.bincount(P["id"].astype(int).ravel()); big = size[P["id"].astype(int)] > .012 * h * w; near = (P["z"] < np.percentile(P["z"], 45)) & (cv2.erode(big.astype(np.uint8), np.ones((int(6 * k) | 1,) * 2)) > 0)      # small things (glasses, fringes) get thin lines
    ink = np.maximum(np.where(near, thick, thin), i * .95 * (far > .5))
    ink = cv2.GaussianBlur(wobble(ink.astype(np.float32), k, 5 + seed, .55 * k), (0, 0), .55 * k)
    out = out * (1 - np.clip(ink * 1.35, 0, 1))[..., None] + np.array([.055, .045, .075]) * np.clip(ink * 1.35, 0, 1)[..., None]
    return out * (1 + .022 * grain(h, w, 1.6 * k, 2))[..., None]


def paper(P, seed=0):
    h, w = P["z"].shape; k = w / 540
    a, L, sky, em = flat(P, k)
    z = np.minimum(P["z"], 40).astype(np.float32); z = cv2.medianBlur(z, 5)
    tone = np.where(L > .24, 1.08, .90) + np.where(L > 1.02, .08, 0); tone = cv2.medianBlur(tone.astype(np.float32), 5)
    fib = grain(h, w, 1.5 * k, 3) * .032 + grain(h, w, 1.2 * k, 4, (9, 1)) * .016 + grain(h, w, 1.2 * k, 6, (1, 9)) * .014 + grain(h, w, 9 * k, 12) * .012
    hsv = cv2.cvtColor(a.astype(np.float32), cv2.COLOR_RGB2HSV); hsv[..., 1] = np.clip(hsv[..., 1] * 1.16, 0, 1); hsv[..., 2] = np.clip(hsv[..., 2] * 1.07, 0, 1); a = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
    out = a * tone[..., None] * (1 + fib)[..., None]
    shadow = np.ones((h, w), np.float32)                                                       # a piece in front throws its shadow down to the right
    for dist, dark in ((2.5, .26), (5, .24), (9, .22), (16, .20), (26, .14)):
        dx, dy = int(dist * k * .75), int(dist * k); front = np.roll(z, (dy, dx), (0, 1)); front[:dy] = 99; front[:, :dx] = 99
        s = step(np.log(z) - np.log(np.maximum(front, .05)), .008 + dist * .0016, .03 + dist * .004).astype(np.float32)
        shadow *= 1 - dark * cv2.GaussianBlur(s, (0, 0), dist * .30 * k)
    o, i = edges(P, k)
    def u(dx, dy):                                                                              # another piece lies behind here: small steps count too, so the cut edge is one whole line
        far = np.log(np.maximum(np.roll(z, (dy, dx), (0, 1)), .05)) - np.log(z); e = (np.roll(P["id"], (dy, dx), (0, 1)) != P["id"]).astype(np.float32); box = lambda q: cv2.blur(q, (int(15 * k), int(15 * k)))
        most = box(e * (far > .0008)) / np.maximum(box(e), 1e-4); return np.maximum(step(far, .012, .02), e * (far > .0008) * step(most, .45, .75))       # mostly behind along this stretch: a whole line; now and then: no line, not dashes
    lit = cv2.GaussianBlur(np.maximum(u(int(2.6 * k), 0), u(0, int(2.6 * k))).astype(np.float32), (0, 0), .85 * k)       # the cut edge that faces the lamp is light
    low = cv2.GaussianBlur(np.maximum(u(-int(1.4 * k) or -1, 0), u(0, -int(1.4 * k) or -1)).astype(np.float32), (0, 0), .5 * k)
    out = out * shadow[..., None]; out = out * (1 - .34 * low)[..., None]
    out = out + (np.array([1, .95, .84]) - out) * np.clip(.66 * lit, 0, .50)[..., None]
    fold = cv2.GaussianBlur(i, (0, 0), .6 * k); out = out * (1 - .30 * fold)[..., None]
    g = cv2.GaussianBlur(L.astype(np.float32), (0, 0), 60 * k); out = out * (.86 + .28 * np.clip(g, 0, 1.2))[..., None]
    glow = cv2.GaussianBlur((em & (P["emit"][..., 0] > .5) & (P["emit"][..., 2] < P["emit"][..., 0] * .7)).astype(np.float32), (0, 0), 34 * k)[..., None]; out = out * (1 + np.clip(glow * 5, 0, .55) * np.array([1, .62, .22]))      # the lamp warms the paper round it
    return np.where(em[..., None], np.clip(a * 1.05, 0, 1), out)


def hatch(h, w, angle, gap, k, seed):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); c, s = np.cos(angle), np.sin(angle)
    v = (xx * c + yy * s + grain(h, w, 34 * k, seed) * 1.6 * k) / (gap * k); row = np.floor(v); u = (-xx * s + yy * c) / (90 * k) + np.modf(np.sin(row * 91.7) * 437.5)[0] * 3
    press = .55 + .45 * np.cos(np.pi * 2 * (u - np.floor(u) - .5)) ; return np.exp(-((v - row - .5) / .24) ** 2) * press


def pencil(P, seed=0, done=1.0, colour=0.0):
    h, w = P["z"].shape; k = w / 540
    a, L, sky, em = flat(P, k); lum = (a @ np.array([.3, .59, .11])) * np.clip(L, .15, 1.15); lum = np.where(sky, .60, lum); lum = np.where(em, 1.0, lum)
    lum = cv2.GaussianBlur(lum.astype(np.float32), (0, 0), 1.2 * k); lum = np.clip(lum / (np.percentile(lum[~sky], 90) if (~sky).any() else 1), 0, 1) ** .8
    o, i = edges(P, k); g8 = cv2.cvtColor((a * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY); c = cv2.Canny(cv2.GaussianBlur(g8, (0, 0), 1.0 * k), 40, 95).astype(np.float32) / 255; c[sky] = 0
    c = c * step(lum, .16, .34)                                                                # in the dark the hatching speaks, not every scratch of the wood
    line = np.maximum(np.maximum(o, i * .8), c * .55); line = cv2.GaussianBlur(line, (0, 0), .55 * k)
    dark = np.zeros((h, w), np.float32)
    for j, (am, st) in enumerate(((.7, 1.0), (1.7, .55), (2.6, .35))):
        dark = np.maximum(dark, wobble(line, k, 11 + 3 * j, am * k) * st * 1.7)
    H = [hatch(h, w, .85, 4.4, k, 1), hatch(h, w, .62, 3.6, k, 2), hatch(h, w, 2.2, 4.0, k, 3), hatch(h, w, 1.25, 3.0, k, 4)]
    for q, (lim, st) in zip(H, ((.70, .40), (.48, .46), (.32, .50), (.17, .62))):
        dark = 1 - (1 - dark) * (1 - q * st * step(lim - lum, 0, .16))
    dark = 1 - (1 - dark) * (1 - .10 * (1 - lum)); dark = 1 - (1 - dark) * (1 - .72 * step(.20 - lum, 0, .08))                      # the darkest places (letters, hair, brows) are filled
    yy, xx = np.mgrid[0:h, 0:w]; rand = np.minimum(np.minimum(xx, w - xx) / w, np.minimum(yy, h - yy) / w) + .012 * grain(h, w, 14 * k, 21); dark = dark * step(rand, .018, .060)            # a drawing ends before the page does
    tooth = grain(h, w, .8 * k, 8); dark = dark * np.clip(1 + (.24 - .14 * np.clip(dark, 0, 1)) * tooth, .3, 1.5)
    fade = 1.0
    if done < 1:                                                                             # lines come first, hatching follows; from the top left to the bottom right
        yy, xx = np.mgrid[0:h, 0:w]; way = (yy / h) * .82 + (xx / w) * .18 + .02 * grain(h, w, 18 * k, 9); fade = step(done * 1.12 - way, 0, .05)
    page = np.array([.955, .940, .905]) * (1 + .010 * grain(h, w, 2 * k, 5) + .012 * grain(h, w, 60 * k, 7))[..., None]
    graph = np.array([.17, .17, .19]); m = np.clip(dark * fade, 0, .95)[..., None]
    if colour:
        page = page * (1 - colour * np.asarray(fade)[..., None] if np.ndim(fade) else page * 0 + 1 - colour) + page * a * colour * (np.asarray(fade)[..., None] if np.ndim(fade) else 1)
    out = page * (1 - m) + graph * m
    return _hand(out, done) if done < 1.18 else out


def _hand(page, done):
    """The hand with the pencil (parts/pencil_hand.png, made by parts/pencil_hand.py) follows the place where the drawing grows."""
    import json
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts", "pencil_hand.png"); I = cv2.imread(f, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; tip = json.load(open(f[:-3] + "json"))["tip"]
    h, w = page.shape[:2]; k = w * .80 / I.shape[1]; I = cv2.resize(I, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); u = min(done, 1.0) * 26; x = .20 + .62 * abs((u % 2) - 1); y = (min(done, .99) * 1.12 - .18 * x) / .82
    away = max(0.0, done - 1) / .18; X, Y = (x + away * .9) * w - tip[0] * k, (min(.97, y) + away * .5) * h - tip[1] * k
    M = np.float32([[1, 0, X], [0, 1, Y]]); J = cv2.warpAffine(I, M, (w, h)); a = J[..., 3:]; c = J[..., 2::-1]                       # colours are already multiplied by alpha
    sh = cv2.GaussianBlur(cv2.warpAffine(I[..., 3], M + np.float32([[0, 0, .022 * w], [0, 0, .030 * w]]), (w, h)), (0, 0), .018 * w)[..., None] * .38
    return page * (1 - sh * (1 - a)) * (1 - a) + c



def ink(P, seed=0, accent=(.78, .16, .12)):
    h, w = P["z"].shape; k = w / 540; a, L, sky, em = flat(P, k)
    lum = cv2.GaussianBlur(((a @ np.array([.3, .59, .11])) * np.clip(L, .1, 1.1)).astype(np.float32), (0, 0), 2 * k); lum[sky] = 1
    o, i = edges(P, k); line = cv2.dilate(np.maximum(o, i), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(3.4 * k) | 1,) * 2)); black = np.maximum(step(np.percentile(lum, 32) - lum, -.01, .02), wobble(line, k, 3, 1.4 * k))
    page = np.array([.95, .93, .88]) * (1 + .012 * grain(h, w, 2 * k, 5))[..., None]; hsv = cv2.cvtColor(a.astype(np.float32), cv2.COLOR_RGB2HSV); red = (hsv[..., 1] > .45) & ((hsv[..., 0] < 45) | (hsv[..., 0] > 345))
    page = np.where(cv2.GaussianBlur(red.astype(np.float32), (0, 0), 1.5 * k)[..., None] > .5, np.array(accent), page)
    return page * (1 - np.clip(black, 0, 1))[..., None] + .05 * np.clip(black, 0, 1)[..., None]


def riso(P, seed=0, inks=((.10, .28, .62), (.94, .32, .30), (.99, .80, .20))):
    """Three inks on cream paper, each with its own dot screen at its own angle, each printed a little beside the other."""
    h, w = P["z"].shape; k = w / 540; a, L, sky, em = flat(P, k); x = np.clip(a * np.clip(L * .85 + .15, .1, 1.12)[..., None], 0, 1); x = cv2.GaussianBlur(x.astype(np.float32), (0, 0), .8 * k); D = -np.log(np.clip(x, .03, 1)); I = -np.log(np.clip(np.array(inks), .03, 1)); A = np.linalg.pinv(I.T); page = np.array([.965, .945, .895]) * (1 + .014 * grain(h, w, 1.6 * k, 5))[..., None]; out = page
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); o, i = edges(P, k); line = cv2.GaussianBlur(cv2.dilate(np.maximum(o, i * .8), np.ones((max(1, int(2 * k)),) * 2, np.uint8)).astype(np.float32), (0, 0), .5 * k)
    for j, ang in enumerate((.26, 1.31, .0)):
        amount = np.clip((D @ A[j]) * 1.05, 0, 1); amount = np.maximum(amount, line * .95) if j == 0 else amount; q = 4.6 * k; c, s = np.cos(ang), np.sin(ang); u, v = (xx * c + yy * s) / q * np.pi, (-xx * s + yy * c) / q * np.pi; screen = .5 + .25 * (np.cos(2 * u) + np.cos(2 * v)); cover = step(amount * 1.12 - screen, -.13, .13)
        cover = np.clip(cover * (.90 + .07 * grain(h, w, .9 * k, 30 + j)), 0, 1); dx, dy = ((0, 0), (1.5, -1.1), (-1.3, 1.2))[j]; cover = cv2.warpAffine(cover.astype(np.float32), np.float32([[1, 0, dx * k], [0, 1, dy * k]]), (w, h), borderMode=cv2.BORDER_REFLECT); out = out * (1 - cover[..., None] * (1 - np.array(inks[j])))
    return out


def water(P, seed=0):
    """Watercolour: big calm washes, a darker rim where a wash dried, colour runs over the pencil line, white paper in the lights."""
    h, w = P["z"].shape; k = w / 540; a, L, sky, em = flat(P, k); x = a * (np.where(L > .95, 1.05, np.where(L > .42, .92, .76)))[..., None]; x = cv2.medianBlur((np.clip(x, 0, 1) * 255).astype(np.uint8), int(7 * k) | 1).astype(np.float32) / 255; x = wobble(x, k, 40, 3.4 * k); g = cv2.cvtColor(x, cv2.COLOR_RGB2GRAY)
    rim = np.clip(cv2.GaussianBlur(g, (0, 0), 3.4 * k) - cv2.GaussianBlur(g, (0, 0), .9 * k), 0, 1); wash = np.clip(1 - .16 * grain(h, w, 40 * k, 41) - .07 * grain(h, w, 9 * k, 42), .45, 1.5); tooth = .05 * grain(h, w, 1.3 * k, 43); dens = np.clip(1 - x, 0, 1) * (wash + 2.6 * rim + tooth)[..., None] * 1.02
    o, i = edges(P, k); line = np.maximum(wobble(o, k, 44, 1.3 * k), wobble(i, k, 46, 1.0 * k) * .55) * np.clip(.62 + .25 * grain(h, w, 1.0 * k, 47), 0, 1); yy, xx = np.mgrid[0:h, 0:w]; page = np.array([.975, .965, .94]) * (1 + .010 * grain(h, w, 2 * k, 48))[..., None]
    rand = np.minimum(np.minimum(xx, w - xx) / w, np.minimum(yy, h - yy) / h * h / w) + .010 * grain(h, w, 20 * k, 49); dens = dens * step(rand, .020, .034)[..., None]; return page * (1 - np.clip(dens, 0, .96)) * (1 - np.clip(line, 0, 1) * step(rand, .02, .034) * .72)[..., None]


def chalk(P, seed=0):
    """Coloured chalk on a blackboard: light parts are rubbed on, dark parts stay board."""
    h, w = P["z"].shape; k = w / 540; a, L, sky, em = flat(P, k); hsv = cv2.cvtColor(a.astype(np.float32), cv2.COLOR_RGB2HSV); hsv[..., 1] = np.clip(hsv[..., 1] * .78, 0, .72); hsv[..., 2] = .96; c = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB); lum = cv2.GaussianBlur(((a @ np.array([.3, .59, .11])) * np.clip(L, .1, 1.15)).astype(np.float32), (0, 0), 1.5 * k)
    tooth = np.clip(.62 + .17 * grain(h, w, .8 * k, 50), 0, 1); H = cv2.GaussianBlur(np.maximum(hatch(h, w, .80, 3.4, k, 51), .75 * hatch(h, w, 1.02, 4.2, k, 52)).astype(np.float32), (0, 0), .7 * k); fill = np.clip(lum * 1.5, 0, 1) ** .55 * np.where(sky, .10, .92) * (.80 + .24 * H) * (.62 + .50 * tooth); o, i = edges(P, k); g8 = cv2.cvtColor((a * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY); e = cv2.Canny(cv2.GaussianBlur(g8, (0, 0), 1.1 * k), 40, 95).astype(np.float32) / 255
    line = cv2.GaussianBlur(cv2.dilate(np.maximum(np.maximum(o, i * .7), e * .6), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(1.5 * k) | 1,) * 2)), (0, 0), .55 * k); line = wobble(line, k, 53, .7 * k) * (.40 + .55 * tooth) * .85; dust = np.clip(.045 + .020 * grain(h, w, 70 * k, 54) + .010 * grain(h, w, 3 * k, 55), 0, 1); board = np.array([.115, .165, .150]) + dust[..., None] * .8
    yy, xx = np.mgrid[0:h, 0:w]; rand = step(np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) / w + .012 * grain(h, w, 16 * k, 57), .022, .060); fill, line = fill * rand, line * rand          # the drawing ends before the board does
    m = np.clip(fill, 0, 1)[..., None]; out = board * (1 - m) + c * m; m = np.clip(line, 0, 1)[..., None]; return out * (1 - m) + (c * .35 + np.array([.96, .95, .90]) * .65) * m


def pixel(P, seed=0, wide=135, colours=28):
    """Drawn really small (135 pixels wide), few colours, dark outline, then blown up without smoothing."""
    h, w = P["z"].shape; k = w / 540; a, L, sky, em = flat(P, k); s2 = step(L, .92, .97); x = np.clip(a * np.where(L > .34, 1.0, .62)[..., None] + (s2 * .10)[..., None], 0, 1).astype(np.float32); hh = round(h * wide / w); small = cv2.resize(x, (wide, hh), interpolation=cv2.INTER_AREA); o, _ = edges(P, k); e = cv2.resize(cv2.dilate(o, np.ones((int(2 * k) | 1,) * 2)), (wide, hh), interpolation=cv2.INTER_AREA)
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - .47; small = np.clip(small + np.tile(bayer, (hh // 4 + 1, wide // 4 + 1))[:hh, :wide, None] * .045, 0, 1); q = small.reshape(-1, 3).astype(np.float32); cv2.setRNGSeed(3); pick = q[np.random.default_rng(1).choice(len(q), min(6000, len(q)), False)]; _, _, cen = cv2.kmeans(pick, colours, None, (3, 14, .002), 1, cv2.KMEANS_PP_CENTERS)
    idx = np.argmin(((q[:, None] - cen[None]) ** 2).sum(-1), 1); small = cen[idx].reshape(hh, wide, 3); small = np.where((e > .42)[..., None], small * .30, small); return cv2.resize(small.astype(np.float32), (w, h), interpolation=cv2.INTER_NEAREST)


LOOKS = {"comic": comic, "paper": paper, "pencil": pencil, "ink": ink, "riso": riso, "water": water, "chalk": chalk, "pixel": pixel}


def draw(look, exr, out, **k):
    x = np.clip(LOOKS[look](load(exr), **k), 0, 1)
    cv2.imwrite(out, (x[..., ::-1] * 255 + .5).astype(np.uint8))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    draw(*sys.argv[1:4])
