"""Bodies, clothes, arms and hands for the heads in people.py. One person, ready to act:

    him = person("Customer", people.LANKY, JACKET)            root stands on the floor, looks towards -Y, about 1.15 m high
    reach(him, "R", (0.1, -0.4, 0.8), palm="down")            the hand goes there, the elbow bends by itself; returns the cm that are missing
    rest(him, "L", .1, -.4, .74)                              the hand LIES on a table of that height: flat, never through it
    fingers(him, "R", curl=.4)                                0 open, 1 fist; a list of five = thumb, index ... little; spread=
    lean(him, forward=8, side=0, turn=10); nod(him, x=5, side=3, turn=-20)
    people.talk(him["head"], open=.4, ...)                    the face
"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
import people as P
import stuff as S
from clay import Clay

JACKET = dict(kind="jacket", w=.94, belly=.15, h=1.06, top="#2f5560", check=("#1b343d", "#c99a45"), collar="#1f3139", patch="#6a4226", under="#e2d3b0", trousers="#4a3a30", shoes="#2a1a12", button="#d6ab55", scarf=None, wrap=("#b0452a", "#7a2a1c", "#e0a24a"))
SHAWL = dict(kind="shawl", w=1.10, belly=.75, h=.90, top="#5e2338", under="#e2d3b4", trousers="#472036", shoes="#3a2418", button="#d6b25e", scarf="#c08a2c")
HAND = 1.24                                                     # hands of puppets are big: they tell half of the story
UP, FORE = .175, .165                                          # length of upper arm and forearm
# root, direction, lengths, thickness. They are modelled FANNED OUT with air between them (or they grow together into one block); fingers() closes the fan.
FINGERS = (("thumb", (-.027, -.007, -.020), (-.70, -.30, -.66), (.030, .026), .0106), ("index", (-.0250, 0, -.057), (-.31, 0, -1), (.030, .023, .019), .0083),
           ("middle", (-.0084, 0, -.062), (-.10, 0, -1), (.033, .025, .020), .0086), ("ring", (.0084, 0, -.059), (.11, 0, -1), (.030, .023, .019), .0082), ("little", (.0245, 0, -.051), (.34, 0, -1), (.024, .018, .016), .0073))


def _skin_to(ob, arm, W):
    """W: {bone: weight for every point}"""
    for b, w in W.items():
        g = ob.vertex_groups.new(name=b)
        q = np.round(np.clip(w, 0, 1) * 40).astype(int)
        for k in range(1, 41):
            i = np.nonzero(q == k)[0]
            if len(i):
                g.add(i.tolist(), k / 40, "REPLACE")
    m = ob.modifiers.new("arm", "ARMATURE"); m.object = arm; m.use_deform_preserve_volume = True
    ob.parent = arm


def _pts(ob):
    v = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", v)
    return v.reshape(-1, 3)


def _arm(name, side, q, b, parent, at):
    """Hangs straight down from the shoulder (0, 0, 0). The palm looks to the body (-Y after turning)."""
    s = -1 if side == "L" else 1
    b = {**b, "top": b.get("sleeve", b["top"]), "collar": b.get("cuff", b.get("collar", b["top"])), "check": None if b.get("sleeve") else b.get("check")}; tp = checked(b["top"], *b["check"], size=.032) if b.get("check") else (bands(b["top"], *b["bands"]) if b.get("bands") else b["top"]); fat, sk = .75 + .35 * b["belly"] + .15 * (b["w"] - .9), q["skin"]
    el, wr = -UP, -UP - FORE
    # sleeve: cloth with folds in the elbow and a turned cuff
    c = Clay((-.09, -.09, wr - .03), (.09, .09, .09), .0032, .02)
    c.limb((0, 0, .004), (0, 0, el), .044 * fat + .006, .036 * fat + .005, b["top"]).limb((0, 0, el), (0, 0, wr + .045), .036 * fat + .005, .031 * fat + .005, b["top"], .02)
    for z0, k in ((el + .034, 1), (el + .012, -1), (el - .012, 1), (el - .036, -1), (-.050, 1), (wr + .085, -1)):
        c.string([(k * .040 * fat, -.018, z0), (0, -.044 * fat, z0 - .010 * k), (-k * .040 * fat, -.012, z0 + .006)], [.0015, .0040, .0015], b["top"], .018)
        c.string([(k * .040 * fat, .016, z0 + .010), (0, .043 * fat, z0), (-k * .040 * fat, .012, z0 - .008)], [.0015, .0036, .0015], b["top"], .018)
    if callable(tp):
        g = np.meshgrid(*c.ax, indexing="ij", sparse=True); c.C = np.asarray(tp(*g), np.float32)
    if b.get("patch"):
        c.ball((0, .040 * fat, el), (.026, .016, .032), b["patch"], .003)                                    # leather on the elbow
    ring = [(math.cos(a), math.sin(a)) for a in [i * math.pi / 8 for i in range(17)]]
    c.string([(x * (.032 * fat + .005), y * (.032 * fat + .005), wr + .043 + .002 * math.sin(3 * i)) for i, (x, y) in enumerate(ring)], .0085, b["under"] if b["kind"] != "jacket" and not b.get("cuff") else b.get("collar", b["top"]), .006, 2)
    c.limb((0, 0, wr + .048), (0, 0, wr + .015), .026 * fat + .003, None, b["top"], .003, cut=True)
    if b.get("toy"):                                                                     # a wooden toy: turned limbs with balls in the joints
        c = Clay((-.08, -.08, wr - .03), (.08, .08, .08), .0024, .008); wd, jt = b.get("wood", "#d9a566"), b.get("joint", "#a8743c")
        c.ball((0, 0, 0), .044, jt).limb((0, 0, -.042), (0, 0, el + .036), .034, .029, wd).ball((0, 0, el), .031, jt).limb((0, 0, el - .034), (0, 0, wr + .030), .029, .022, wd).ball((0, 0, wr + .004), .0205, jt)
        for z in (-.052, el + .046, el - .044, wr + .040):
            c.string([(math.cos(a) * .0335, math.sin(a) * .0335, z) for a in [i * math.pi / 8 for i in range(17)]], .0016, jt, .001, 1, cut=True)
    sleeve = c.mesh(f"{name}_sleeve{side}", S.skin("Toy_wood") if b.get("toy") else S.cloth())
    # forearm end + hand
    c = Clay((-.095 * HAND, -.075 * HAND, wr - .160 * HAND), (.095 * HAND, .045 * HAND, wr + .09), .0014 * HAND, .02)
    c.limb((0, 0, wr + .080), (0, 0, wr + .004), .027 * fat, .0215 * fat * (.4 + .6 * HAND) + .001, sk)
    s = -s                                                                               # FINGERS has the thumb at -x; arm hanging, palm to the front: thumbs point away from the body
    pal = lambda x, y, z: (s * x * HAND, y * HAND, wr + z * HAND)
    H3 = lambda *r: tuple(x * HAND for x in r)
    c.ball(pal(0, 0, -.034), H3(.0315, .0140, .033), sk, .018).ball(pal(-.017, -.007, -.026), H3(.0135, .0125, .021), sk, .014).ball(pal(.019, -.004, -.032), H3(.0125, .0115, .024), sk, .012)
    bones, segs = {}, []
    for f, root, d, ln, r in FINGERS:
        p, d = np.array(pal(*root)), np.array([s * d[0], d[1], d[2]]); d = d / np.linalg.norm(d); r = r * HAND * 1.20; ln = [l * HAND * .93 for l in ln]
        c.limb(pal(root[0] * .55, 0, root[2] * .55), p, r * .9, r, sk, .008)
        for k, l in enumerate(ln):
            e = p + d * l
            c.limb(p, e, r * (1.03 - .06 * k), r * (.97 - .07 * k), sk, .0022)
            c.ball(p + np.array((0, .0016, 0)), (r * (1.02 - .06 * k), r * .92, r * .8), sk, .003)                                       # knuckle
            bones[f"{f}{k}"] = (p, e); segs.append((f, k, p, e))
            p = e
        n = np.array([0, r * .80, 0]) if f != "thumb" else np.array([-s * r * .45, r * .65, 0])
        c.ball(p + n * .82 - d * r * .10, (r * .62, r * .30, r * .72), "#d9a184", .0015)                                      # nail
    c.string([pal(-.018, -.0165, -.012), pal(-.006, -.0185, -.030), pal(-.010, -.0170, -.050)], [.0008, .0016, .0008], None, .004, cut=True)
    c.string([pal(-.020, -.0150, -.050), pal(0, -.0175, -.044), pal(.020, -.0140, -.046)], [.0008, .0015, .0008], None, .004, cut=True)
    for _, x in enumerate((-.010, .002, .013)):
        c.limb(pal(x * .5, .0130, -.014), pal(x * 1.2, .0125, -.052), .0020, .0030, sk, .008)                                          # sinews on the back
    assert (bones["thumb0"][1][0] < 0) == (side == "L"), "the hands are swapped: with the palm down the thumb belongs on the inner side"
    hand = c.mesh(f"{name}_hand{side}", S.skin()); s = -s
    # skeleton
    A = bpy.data.armatures.new(f"{name}_arm{side}"); ob = bpy.data.objects.new(A.name, A); bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.location = parent, at
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(n, a, e, par):
        x = A.edit_bones.new(n); x.head, x.tail = a, e
        x.parent = A.edit_bones[par] if par else None
    bone("up", (0, 0, 0), (0, 0, el), None); bone("fore", (0, 0, el), (0, 0, wr), "up"); bone("hand", (0, 0, wr), (0, 0, wr - .06), "fore")
    for n, (a, e) in bones.items():
        bone(n, a, e, "hand" if n[-1] == "0" else n[:-1] + str(int(n[-1]) - 1))
    bpy.ops.object.mode_set(mode="OBJECT")
    for x in ob.pose.bones:
        x.rotation_mode = "QUATERNION"
    step = lambda x, a, e: np.clip((x - a) / (e - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (e - a), 0, 1))
    z = _pts(sleeve)[:, 2]; f = step(-z, -el - .040, -el + .040)
    _skin_to(sleeve, ob, {"up": 1 - f, "fore": f})
    V = _pts(hand); W = {n: np.zeros(len(V), np.float32) for n in ("fore", "hand", *bones)}
    h = step(-V[:, 2], -wr - .012, -wr + .014)
    D = []
    for fn, k, a, e in segs:
        d = e - a; t = np.clip(((V - a) @ d) / (d @ d), 0, 1); D.append(np.linalg.norm(V - a - t[:, None] * d, axis=1))
    D = np.array(D); near = D.argmin(0)
    for i, (fn, k, a, e) in enumerate(segs):
        on = near == i
        t = ((V - a) @ (e - a)) / ((e - a) @ (e - a)) * np.linalg.norm(e - a)
        w = (step(t, .002, .016 * HAND) if k == 0 and fn != "thumb" else step(t, -.004, .026 * HAND) if k == 0 else step(t, -.006, .006)) * (1 - step(D[i], .013 * HAND, .019 * HAND)); up = "hand" if k == 0 else f"{fn}{k - 1}"
        W[f"{fn}{k}"][on] += w[on]; W[up][on] += 1 - w[on]
    rest = sum(W.values()) < .5
    W["hand"][rest] += 1
    for n in W:
        W[n] = W[n] * h
    W["fore"] += 1 - h
    _skin_to(hand, ob, W)
    return ob


def _torso(c, b, col, stub=0.0):
    w, bel = b["w"], b["belly"]
    c.ball((0, 0, .245), (.108 * w, .072, .125), col).ball((0, -.004 - .030 * bel, .110), ((.092 + .034 * bel) * w, .066 + .055 * bel, .125), col, .06)
    c.ball((0, .002, .010), ((.096 + .024 * bel) * w, .072 + .030 * bel, .075), col, .06)
    for s in (-1, 1):
        c.ball((s * .098 * w, .004, .306 if stub else .312), (.046, .046, .036), col, .060)
        if stub:
            c.limb((s * .105 * w, .004, .312), (s * (.105 * w + stub), -.004, .312 - stub * 1.25), .048, .044, col, .05)
    c.limb((0, .008, .318), (0, .014, .400), .066, .044, col, .050)
    return c


def _wave(x, y, z, seed=0.0):
    """Soft folds: pulled where cloth is bent, quiet elsewhere."""
    a = np.sin(46 * z + 17 * x + 9 * y + 2.2 * np.sin(23 * x + seed) + seed) * .5 + np.sin(71 * z - 26 * x + 1.7 * np.sin(31 * z + seed)) * .3
    return a


def _front(c, x, z):
    return c.touch(x, z) or -.1


CHECK = dict(size=.034, thread=.045)                                     # drawn looks (1, 4, 27) set size .056, thread .075: thin threads break into dots there


def checked(base, dark, light, size=None):
    """Woven check: dark bands both ways, a thin light thread between them."""
    size = CHECK["size"] if CHECK["size"] > .04 or not size else size; th = CHECK["thread"]
    from clay import rgb

    def col(x, y, z):
        u = np.arctan2(y - .01, x + 1e-9) * .105 + 0 * z; v = z + 0 * u; o = np.broadcast_to(np.array(rgb(base), np.float32), (*u.shape, 3)).copy(); d, l = np.array(rgb(dark), np.float32), np.array(rgb(light), np.float32)
        for g in (u, v):
            f = (g / size) % 1; o = np.where(((f < .26))[..., None], o * .45 + d * .55, o); o = np.where((np.abs(f - .63) < th)[..., None], o * .35 + l * .65, o)
        return o
    return col


def _jacket(name, b, q, root):
    w, bel, t = b["w"], b["belly"], b["top"]; dk = b.get("collar", t); t = checked(t, *b["check"]) if b.get("check") else (bands(t, *b["bands"]) if b.get("bands") else t); low = b.get("low", {"jacket": -.085, "knit": -.045}.get(b["kind"], .0))
    c = Clay((-.25, -.22, min(-.135, low - .05)), (.25, .20, .45), .0033, .06)
    _torso(c, b, b["under"])
    c.limb((0, 0, .02), (0, .002, -.085), .092 * w, .108 * w, b["top"], .05)                                         # the coat goes over the hips
    if low < -.09:
        c.limb((0, .002, -.07), (0, .004, low - .03), .106 * w, .128 * w, b["top"], .04)
    base = c.D.copy()
    opened = lambda x, y, z: np.where(y < 0, np.clip((z - .185) * .30, 0, .052) * w - np.abs(x), -1)            # the V at the chest
    folds = lambda x, y, z: .0095 + .0030 * _wave(x, y, z) * np.exp(-((z - .13) / .10) ** 2) + .0016 * _wave(x, y, z, 2) + .0035 * np.exp(-((z - low - .006) / .006) ** 2)
    neckline = lambda x, y, z: z - (.372 + .010 * (y > 0))
    if b["kind"] == "jacket":
        c.wear(base, folds, lambda x, y, z: np.maximum(np.maximum(opened(x, y, z), low - z), neckline(x, y, z)), t)
        hw = lambda z: np.clip((z - .185) * .30, 0, .052) * w
        lap = lambda x, y, z: np.where(y < 0, np.maximum(np.abs(np.abs(x) - hw(z) - .5 * np.clip((z - .185) * .24, 0, .032)) - .5 * np.clip((z - .185) * .24, 0, .032), np.maximum(.19 - z, z - .352)), 1)
        c.wear(base, .0165, lambda x, y, z: np.maximum(lap(x, y, z), .004 - np.abs(z - .318 - .35 * (np.abs(x) - .05))), dk)
        c.wear(base, .0185, lambda x, y, z: np.maximum(np.maximum(.335 - z - .10 * np.abs(x), z - .384), np.where(y < 0, (hw(z) + .002 - np.abs(x)), -1)), dk, .004)
        c.line([(.004, .180), (.006, .08), (.005, -.08)], [.0022, .0026, .0030], .5, None, .003)
        for s in (-1, 1):
            c.wear(base, .0150, lambda x, y, z, s=s: np.where(y < 0, np.maximum(np.abs(x - s * .058 * w) - .029, np.abs(z - .035 - .004 * s) - .027), 1), t, .004)
            c.wear(base, .0175, lambda x, y, z, s=s: np.where(y < 0, np.maximum(np.abs(x - s * .058 * w) - .031, np.abs(z - .060 - .004 * s) - .0085), 1), dk, .004)
        for z in (.158, .098, .038):
            y = _front(c, .019, z)
            c.ball((.019, y - .0015, z), (.0100, .0050, .0100), b["button"], .0005).ball((.019, y - .0072, z), (.0052, .0030, .0052), "#5b3c1c", .001, cut=True)
    else:
        c.wear(base, folds, lambda x, y, z: np.maximum(low - z, neckline(x, y, z)), t)
    if b.get("apron"):
        c.wear(base, .0195, lambda x, y, z: np.where(y < 0, np.maximum(np.maximum(np.abs(x) - (.088 - .030 * np.clip((z - .14) / .1, 0, 1)) * w, z - .262), low - .02 - z), 1), b["apron"], .004)
        for z in (.150,):
            c.wear(base, .0215, lambda x, y, z: np.abs(z - .118) - .0055, b["apron"], .003)
    c.box((0, 0, low - .100), (.25, .22, .100), None, .004, .003, cut=True)                                   # a straight hem
    coat = c.mesh(name + "_coat", S.cloth(), root)
    if b.get("tie"):
        t_ = Clay((-.05, -.20, .10), (.05, .02, .42), .0018, .006); f = lambda z: (c.touch(0, min(z, .365)) or -.07) - .005
        t_.box((0, f(.350) - .006, .352), (.0135, .008, .012), b["tie"], .003, .005)
        for a, e, wa, we in ((.340, .235, .010, .0205), (.235, .205, .0205, .003)):
            for i in range(10):
                u = i / 9; z = a + (e - a) * u; t_.box((0, f(z), z), (wa + (we - wa) * u, .0036, .0075), b["tie"], .003, .003)
        t_.mesh(name + "_tie", S.cloth("Silk", 1200, .5), root)
    if b.get("wrap"):
        _wrap(name, c, b["wrap"], root, b.get("ends", True))
    c = Clay((-.10, -.10, .33), (.10, .11, .45), .0022, .02)                                                 # collar
    for z, r in ((.384, .0535), (.397, .0530), (.410, .0525)):
        c.string([(math.cos(a) * r, .012 + math.sin(a) * r * .94, z + .003 * math.sin(2 * a)) for a in [i * math.pi / 10 for i in range(21)]], .0088, b["under"], .004, 2)
    c.mesh(name + "_collar", S.cloth(), root)
    return coat


def bands(base, other, wide=.026, share=.5):
    """Stripes round the body, for sailors and pullovers."""
    from clay import rgb
    a, o = np.array(rgb(base), np.float32), np.array(rgb(other), np.float32)
    return lambda x, y, z: np.where((((z + 0 * x + 0 * y) / wide) % 1 < share)[..., None], o, a)


def _wrap(name, coat, col, root, ends=True):
    """A woollen scarf: twice round the neck, two ends on the chest."""
    c = Clay((-.13, -.21, .13), (.13, .13, .47), .0027, .012); ring = [i * math.pi / 10 for i in range(21)]
    for k, (z, R, th) in enumerate(((.392, .070, .0165), (.413, .063, .0150), (.399, .074, .0110))):
        c.string([(math.cos(a) * R, .010 + math.sin(a) * R * .96 - .004, z + .007 * math.sin(a + 2.2 * k) - .010 * math.exp(-((a - 4.71) / .7) ** 2)) for a in ring], th, col[0], .004, 2)
    for x0, dx, end, k in (((-.018, -.024, .185, 0), (.022, .016, .225, 1)) if ends else ()):
        pts = []
        for i in range(12):
            u = i / 11; z = .388 + (end - .388) * u; x = x0 + dx * u + .003 * math.sin(6 * u + k); y = coat.touch(x, min(z, .365)); pts.append((x, (y if y is not None else -.07) - .008 - .006 * k * (1 - u) - .010 * max(0, .25 - u) * 4, z))
        for (a, b) in zip(pts, pts[1:]):
            for q in np.linspace(0, 1, 3)[:2]:
                m = [a[i] + (b[i] - a[i]) * q for i in range(3)]; c.box(m, (.0215, .0052, .0105), col[0], .006, .0045)
        x, y, z = pts[-1]
        for i in range(9):
            c.limb((x - .018 + .0045 * i, y, z - .006), (x - .0185 + .0046 * i, y - .001, z - .031), .0021, .0015, col[0], .001)
    g = np.meshgrid(*c.ax, indexing="ij", sparse=True); c.C = np.asarray(checked(col[0], col[1], col[2], size=.030)(*g), np.float32)
    return c.mesh(name + "_wrap", S.cloth("Wool", 700, .7), root)


def stripes(z0, *bands, base):
    """bands: (from, to, colour) measured downward from z0(x, y)."""
    from clay import rgb

    def col(x, y, z):
        h = z0(x, y) - z
        out = np.broadcast_to(np.array(rgb(base), np.float32), (*np.broadcast_shapes(h.shape, x.shape, y.shape), 3)).copy()
        h = np.broadcast_to(h, out.shape[:3])
        for a, e, k in bands:
            out[(h > a) & (h < e)] = rgb(k)
        return out
    return col


def _shawl(name, b, root):
    """A big wrap round the shoulders: one cloth with folds, woven stripes, fringes and a brooch."""
    c = Clay((-.27, -.24, .02), (.27, .20, .45), .0032, .06)
    _torso(c, b, b["scarf"], .055)
    for s in (-1, 1):
        c.ball((s * .055, -.045 - .03 * b["belly"], .20), (.05, .05, .06), b["scarf"], .05)
    base = c.D.copy(); c.D[:] = 9e2 * c.vox
    edge = lambda x, y: np.where(y < .02, .235 - .125 * np.exp(-(x / .060) ** 2) + .10 * np.abs(x), .215 + 0 * x)
    turn = lambda x, y: np.arctan2(y - .01, x + 1e-9)
    thick = lambda x, y, z: .013 + (.0050 * np.sin(17 * turn(x, y) + 2 * np.sin(5 * turn(x, y)) + 12 * z) + .0022 * np.sin(31 * turn(x, y))) * np.clip((.39 - z) / .10, .15, 1)
    k = b["scarf"]
    col = stripes(lambda x, y: edge(x, y) + .150, (.040, .046, "#7c3a22"), (.052, .058, "#7c3a22"), (.095, .115, "#7c3a22"), (.102, .108, "#e8cf8c"), (.128, .134, "#7c3a22"), base=k)
    c.wear(base, thick, lambda x, y, z: np.maximum(edge(x, y) - z, z - .386), col, .005)
    c.wear(base, lambda x, y, z: thick(x, y, z) + .007, lambda x, y, z: np.where(y < 0, np.maximum(np.abs(x + .9 * (z - .285)) - .036, np.maximum(edge(x, y) - .004 - z, z - .380)), 1), col, .005)   # one side lies on the other
    c.wear(base, .021, lambda x, y, z: np.maximum(np.maximum(.352 - z, z - .398), np.hypot(x, y - .012) - .092), col, .010)               # the rolled edge at the neck
    for i in range(74):
        a = -math.pi + i * 2 * math.pi / 74
        z = float(edge(np.array(math.cos(a) * .17), np.array(math.sin(a) * .12))) + .004
        x0, y0, _ = c.around(a, z + .004)
        z = float(edge(np.array(x0), np.array(y0))) + .003
        x0, y0, _ = c.around(a, z + .003)
        c.limb((x0 * .985, y0 * .985, z), (x0 * 1.015, y0 * 1.015, z - .024), .0030, .0021, k, .002)
    c.mesh(name + "_shawl", S.cloth("Wool", 900, .8), root)
    y = _front(c, 0, .285)
    c = Clay((-.03, y - .03, .25), (.03, y + .02, .32), .0012, .003)
    c.ball((0, y - .002, .285), (.016, .006, .016), b["button"]).ball((0, y - .008, .285), (.0085, .005, .0085), "#8a2f3c")
    c.mesh(name + "_brooch", S.plain("Gold_soft", b["button"], .35, .55), root)


def person(name, face, body):
    b = body
    root = P.empty(name)
    hip = P.empty(name + "_hip", root, (0, 0, .42 * b["h"]))
    legs = Clay((-.17, -.17, -.44), (.17, .13, .06), .0042, .03)
    for s in (-1, 1):
        x = s * .052 * b["w"]
        if b.get("skirt", b["kind"] == "shawl"):
            break
        legs.limb((x, 0, 0), (x * 1.1, -.004, -.19), .056, .044, b["trousers"], .02).limb((x * 1.1, -.004, -.19), (x * 1.12, 0, -.37), .044, .040, b["trousers"], .02)
        for z in (-.18, -.205, -.345, -.362):
            legs.string([(x - .036, -.02, z), (x, -.046, z - .008), (x + .036, -.02, z + .004)], [.002, .006, .002], b["trousers"], .010)
    if b.get("skirt", b["kind"] == "shawl"):                                                                # a long skirt with folds
        legs.limb((0, 0, .02), (0, 0, -.34), .100 * b["w"], .140 * b["w"], b["trousers"])
        for i in range(18):
            a = i * math.pi / 9
            legs.string([(math.cos(a) * .098 * b["w"], math.sin(a) * .098, 0), (math.cos(a) * .124 * b["w"], math.sin(a) * .124, -.18), (math.cos(a) * .146 * b["w"], math.sin(a) * .146, -.355)], [.004, .010, .015], b["trousers"], .012, 3)
    legs.box((0, 0, -.44), (.3, .3, .075 if b.get("skirt", b["kind"] == "shawl") else .055), None, .004, .002, cut=True)
    legs.mesh(name + "_legs", S.cloth(), hip)
    c = Clay((-.14, -.17, -.44), (.14, .09, -.33), .0034, .02)
    for s in (-1, 1):
        x = s * .060 * b["w"]
        c.ball((x, -.045, -.398), (.034, .072, .026), b["shoes"]).ball((x, .012, -.385), (.031, .036, .038), b["shoes"], .02).ball((x, -.042, -.414), (.036, .076, .009), "#17100c", .003)
    c.mesh(name + "_shoes", S.plain("Leather", b["shoes"], .42, 0, .4), hip)
    chest = P.empty(name + "_chest", hip)
    _jacket(name, b, face, chest)
    if b.get("scarf"):
        _shawl(name, b, chest)
    neck = P.empty(name + "_neck", chest, (0, .012, .395))
    h = P.head(name, face, neck)
    h["root"].location = (0, -.022, .165 * (.75 + .25 * face["l"]))
    arms = {t: _arm(name, t, face, b, chest, (s * (.128 * b["w"] + .010), .004, .322)) for s, t in ((-1, "L"), (1, "R"))}
    return {"name": name, "root": root, "hip": hip, "chest": chest, "neck": neck, "head": h, "arms": arms, "face": face, "body": b}


def lean(p, forward=0.0, side=0.0, turn=0.0):
    p["chest"].rotation_euler = [math.radians(a) for a in (forward, side, turn)]


def nod(p, x=0.0, side=0.0, turn=0.0):
    p["neck"].rotation_euler = [math.radians(a) for a in (x, side, turn)]


PALM = {"down": (0, 0, -1), "up": (0, 0, 1), "in": None, "front": (0, -1, 0), "back": (0, 1, 0)}


def reach(p, side, target, palm="down", point=None, out=.55, hand=None):
    """The middle of the palm goes to target (room). side: "L"/"R" as YOU see it when the person looks at the camera. point: where the fingers point (room direction), otherwise on from the forearm."""
    bpy.context.view_layer.update()
    a = p["arms"][side]; s = -1 if side == "L" else 1
    M = a.matrix_world.inverted(); k = M.to_scale().x; R = M.to_3x3().normalized()
    T = M @ Vector(target)
    if s * (T.x + a.location.x) < -.09:
        print(f"MIND: {p['name']}'s arm {side} reaches across the body; is that meant, or is it the other arm?")
    fp = (R @ Vector(point)).normalized() if point else None
    for _ in range(3):
        wr = T - (fp or (T - Vector((s * .05, -.05, -UP))).normalized()) * .034 * HAND
        d = min(wr.length, UP + FORE - .002); n = wr.normalized()
        c = (UP * UP + d * d - FORE * FORE) / (2 * UP * d); c = max(-1, min(1, c))
        pole = Vector((s * out, .55, -.75)); pole = (pole - n * pole.dot(n)).normalized()
        el = n * (UP * c) + pole * (UP * math.sqrt(max(0, 1 - c * c))); wr2 = n * d
        fd = (wr2 - el).normalized()
        if not point:
            fp = fd
    pn = PALM[palm] if isinstance(palm, str) else palm
    pn = (R @ Vector(pn)).normalized() if pn else Vector((-s, 0, 0))
    pn = pn - fp * pn.dot(fp); pn = pn.normalized() if pn.length > 1e-3 else fp.orthogonal().normalized()

    def frame(down, palmdir):                                         # rest: down = -Z, palm = -Y
        z = -down.normalized(); y = -(palmdir - down.normalized() * palmdir.dot(down.normalized())); y = y.normalized()
        return Matrix((y.cross(z), y, z)).transposed()
    side_n = (el.cross(fd)); side_n = side_n if side_n.length > 1e-4 else Vector((1, 0, 0))
    bend_in = (fd - el.normalized() * fd.dot(el.normalized())); bend_in = bend_in if bend_in.length > 1e-4 else Vector((0, -1, 0))
    Mu = frame(el, bend_in)
    Mh = frame(fp, pn)
    half = frame(fd, (Mu @ Vector((0, -1, 0))) * .5 + (Mh @ Vector((0, -1, 0))) * .5)
    for b, m, at in (("up", Mu, Vector()), ("fore", half, el), ("hand", Mh, wr2)):
        pb = a.pose.bones[b]; rest = pb.bone.matrix_local.to_3x3()
        pb.matrix = Matrix.Translation(at) @ (m @ rest).to_4x4()
        bpy.context.view_layer.update()
    return max(0.0, wr.length - (UP + FORE)) * 100 / k


def _low(a):
    """The lowest point of the hand, as it is drawn (room)."""
    o = next(x for x in a.children_recursive if "_hand" in x.name and x.type == "MESH"); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); n = len(me.vertices)
    v = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", v); e.to_mesh_clear(); M = np.array(o.matrix_world); return float((v.reshape(-1, 3) @ M[2, :3] + M[2, 3]).min())


def rest(p, side, x, y, top, point=None, spread=.35, curl=.06, out=.5):
    """The hand LIES on a table, counter, book or knee: x, y is the middle of the palm, top the height of the surface. Never through it, never above it, the thumb flat beside the fingers.
    Use this for every hand that lies on something; reach() is for hands in the air and at things. point: where the fingers point (only sideways counts)."""
    bpy.context.view_layer.update(); a = p["arms"][side]; sh = a.matrix_world.translation; k = a.matrix_world.to_scale().x
    d = Vector((point[0], point[1], 0)) if point else Vector((x - sh.x, y - sh.y, 0)).normalized() + Vector((0, 0, 0)); d = d.normalized() if d.length > 1e-3 else Vector((0, -1, 0)); z = top + .021 * HAND * k; miss = 0.0
    fingers(p, side, [0.0] + [curl] * 4, spread)
    for _ in range(3):
        miss = reach(p, side, (x, y, z), palm="down", point=(d.x, d.y, 0), out=out); bpy.context.view_layer.update(); off = _low(a) - (top + .0008)
        if abs(off) < .0006:
            break
        z -= off
    if miss > .5:
        print(f"MIND: {p['name']}'s hand {side} does not reach that place on the table, {miss:.0f} cm are missing: bring the person closer or the place nearer")
    return miss


# where the two parts of the thumb point (thumb side = -x, palm = -y, fingertips = -z), from open to fist. A thumb never bends like a finger: it swings round IN FRONT OF the palm and lies against what the hand holds.
THUMB = ((0, (-.70, -.30, -.66), (-.70, -.30, -.66)), (.3, (-.52, -.52, -.68), (-.30, -.46, -.84)), (.6, (-.34, -.80, -.50), (.22, -.72, -.66)), (1, (-.16, -.90, -.40), (.80, -.52, -.30)))


def _thumb(a, s, c):
    """31 Dec 2026: a thumb stood out like a stick in every hand that gripped something."""
    c = max(0.0, min(1.0, c)); i = next(k for k in range(len(THUMB) - 1) if c <= THUMB[k + 1][0]); (c0, *A), (c1, *E) = THUMB[i], THUMB[i + 1]; u = (c - c0) / (c1 - c0)
    side = lambda v: Vector((s * v[0], v[1], v[2])); d = side(FINGERS[0][2]).normalized(); before = Matrix.Identity(3)
    for k in (0, 1):
        now = d.rotation_difference(side(A[k]).lerp(side(E[k]), u).normalized()).to_matrix(); pb = a.pose.bones[f"thumb{k}"]; rest = pb.bone.matrix_local.to_3x3()
        pb.rotation_quaternion = (rest.inverted() @ before.inverted() @ now @ rest).to_quaternion(); before = now


def fingers(p, side, curl=.2, spread=0.0, thumb=None):
    a = p["arms"][side]; s = 1 if side == "L" else -1
    c = list(curl) if hasattr(curl, "__len__") else [curl if thumb is None else thumb] + [curl] * 4
    _thumb(a, s, c[0])
    for i, (f, _, d, ln, _) in enumerate(FINGERS[1:], 1):
        for k in range(len(ln)):
            pb = a.pose.bones[f"{f}{k}"]; rest = pb.bone.matrix_local.to_3x3()
            q = Quaternion(rest.inverted() @ Vector((1, 0, 0)), math.radians(-c[i] * (78, 95, 62)[k]))
            if k == 0:                              # spread 0 = side by side, 1 = fan wide open; a bent finger always comes back to its neighbours
                q = q @ Quaternion(rest.inverted() @ Vector((0, 1, 0)), math.atan(s * d[0]) * (1 - min(1, max(.22, spread)) * (1 - .8 * min(1, abs(c[i])))))
            pb.rotation_quaternion = q
