"""People with real faces. Every trait is a number, so each story gets its own people and nobody looks like the other.

    him = head("Customer", LANKY)          LANKY and GRANNY below are two finished examples; copy one and change the numbers
Head: middle at 0, about 0.3 m high, looks towards -Y.
"""
import math
import random
import bpy
from mathutils import Vector
import stuff as S
from clay import Clay, bend

BASE = dict(skin="#cf9f7c", blush="#c07a5e", lip="#a8705c", w=1.0, l=1.0, jaw=1.0, chin=1.0, fat=.6, bone=1.0, nose=.040, nose_w=1.0, hook=.2, nose_drop=0.0,
            brow=1.0, brow_tilt=0.0, eye=.0300, gap=.0415, lid=.30, iris="#5a3a1e", ear=1.0, neck=1.0, age=.3, mouth=1.0, mouth_tilt=0.0,
            hair="swept", hair_a="#2c2320", hair_b="#4a3d36", brow_c="#241b17", moustache=0.0, beard=0.0, glasses=None, hollow=0.0, earring=None, hat=None)
LANKY = {**BASE, "skin": "#c98a58", "blush": "#ad5f3a", "lip": "#9a5a44", "w": .86, "l": 1.18, "jaw": .66, "chin": 1.10, "fat": .06, "bone": 1.15, "hollow": .45, "nose": .056, "nose_w": .90, "hook": .75, "nose_drop": .006, "brow": 1.75,
         "brow_tilt": .15, "ear": 1.10, "neck": .72, "age": .5, "hair": "curls", "hair_a": "#24150f", "hair_b": "#53301e", "beard": .60, "moustache": .80, "iris": "#5a3a1e", "gap": .0385, "lid": .38}
GRANNY = {**BASE, "skin": "#c98c5e", "blush": "#b9603f", "lip": "#a65a4a", "w": 1.08, "l": .92, "jaw": 1.0, "chin": .95, "fat": .95, "bone": .8, "nose": .040, "nose_w": 1.45, "hook": .45, "nose_drop": .010, "brow": 1.05,
          "brow_tilt": -.15, "ear": .95, "neck": .95, "age": 1.0, "hair": "bun", "hair_a": "#a8a19c", "hair_b": "#dcd5ca", "brow_c": "#77706b", "iris": "#6b4522", "lid": .40, "glasses": "#5b3216", "mouth": .92, "earring": "#d9a63e"}


def empty(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = .03
    bpy.context.scene.collection.objects.link(e)
    e.parent, e.location, e.rotation_euler = parent, loc, [math.radians(a) for a in rot]
    return e


def _sphere(name, r, mat, parent, loc, cut=None, thick=0.0):
    """uv ball; cut="up"/"down": only the half that is an eyelid."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=r)
    if cut:
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.z < -1e-5 if cut == "up" else v.co.z > 1e-5)], context="VERTS")
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.location = parent, loc
    me.materials.append(mat)
    if thick:
        m = ob.modifiers.new("t", "SOLIDIFY"); m.thickness, m.offset = thick, 1
        b = ob.modifiers.new("r", "BEVEL"); b.width, b.segments = thick * .45, 3
    return ob


def head(name, q, parent=None):
    rnd = random.Random(name)
    root = empty(name + "_head", parent)
    W, L, sk = q["w"], q["l"], q["skin"]
    z = lambda v: v * L if v < 0 else v * (1 + (L - 1) * .4)                                       # long faces are long below the eyes
    c = Clay((-.19, -.24, -.30), (.19, .19, .21), .0021)
    both = (-1, 1)
    c.ball((0, .018, .050), (.104 * W, .120, .103), sk).ball((0, -.020, z(-.030)), (.087 * W * (.62 + .38 * q["jaw"]), .090, .092 * L), sk, .035)
    c.ball((0, -.026, z(-.098)), (.066 * W * q["jaw"], .066, .046), sk, .035).ball((0, -.076, z(-.132)), (.034 * q["chin"] * W, .026 * q["chin"], .022), sk, .045)
    for s in both:
        c.ball((s * .062 * W, -.070, z(-.014)), (.026 * q["bone"], .022, .017 * q["bone"]), sk, .040)
        if q["fat"] > .05:
            c.ball((s * .054 * W, -.062, z(-.046)), (.032 * q["fat"] + .010, .032 * q["fat"] + .010, .029 * q["fat"] + .010), sk, .030)            # cheeks sit high; low ones become jowls
            c.ball((0, -.040, z(-.128)), (.045 * q["fat"] * W, .040, .022 * q["fat"]), sk, .030)                              # a soft second chin
        c.ball((s * .070 * W * q["jaw"], -.004, z(-.090)), (.018, .030, .026), sk, .035)                                  # corner of the jaw
        if q["hollow"]:                                                                                                     # thin people: the cheek falls in under the bone
            c.ball((s * (.080 + .016 * (1 - min(1, q["hollow"]))) * W, -.066, z(-.060)), (.020, .026, .030), None, .030, cut=True)   # a little hollow = a flatter one, never a smaller soft edge: .22 looked like a slot cut into the cheek (31 Dec 2026)
        tilt = q["brow_tilt"] * .012
        c.limb((s * .012, -.103, .044 - tilt), (s * .074 * W, -.080, .050 + tilt), .0125 * q["brow"], .010 * q["brow"], sk, .024)
        c.ball((s * q["gap"], -.112, .013), (.034, .019, .028), None, .026, cut=True)                                        # eye socket
    # nose: ONE straight line from the brow to the tip, a small hump if wanted, an underside that runs back to the lip (seen from the side nothing hangs)
    n, nw, dz = q["nose"], q["nose_w"], q["nose_drop"]; tip = (0, -.106 - n * .66, z(-.031) - dz * .5)
    c.limb((0, -.097, .036), (0, tip[1] + .010, tip[2] + .010), .0100 * (1 + (nw - 1) * .5), .0120 * nw ** .7, sk, .020)
    if q["hook"] > .15:
        c.ball((0, -.101 - n * .36, .008 + .004 * L), (.0085, .0075 + .0055 * q["hook"], .017), sk, .018)
    c.ball(tip, (.0145 * nw, .0135, .0125), sk, .012)
    c.limb((0, tip[1] + .008, tip[2] - .0045), (0, -.103, tip[2] - .0105), .0085 * nw ** .5, .0105 * nw ** .5, sk, .010)                        # the underside
    for s in both:
        c.ball((s * .0150 * nw, -.106 - n * .30, tip[2] - .0015), (.0098 * nw, .0145, .0092), sk, .009)
        c.ball((s * .0078 * nw, -.106 - n * .40, tip[2] - .0140), (.0040 * nw, .0065, .0038), "#6a2f20", .003, cut=True)
    # mouth: the muscle round it, two lips, a slit that can open
    m, mt, mz = q["mouth"], q["mouth_tilt"] * .008, z(-.083)
    c.ball((0, -.084, mz), (.040 * m, .030, .027), sk, .022)
    arc = [(-1, 0, 0), (-.55, -.0105, .0035), (0, -.0150, .0012), (.55, -.0105, .0035), (1, 0, 0)]
    up = [(a * .032 * m, -.1015 + b, mz + .0050 + d + abs(a) * mt - .0035 * abs(a)) for a, b, d in arc]
    lo = [(a * .029 * m, -.1000 + b * 1.05, mz - .0070 - d * .8 + abs(a) * mt + .0055 * abs(a)) for a, b, d in arc]
    c.string(up, [.0026, .0046, .0050, .0046, .0026], q["lip"], .008).string(lo, [.0026, .0054, .0064, .0054, .0026], q["lip"], .009)
    c.string([(a * .036 * m, -.1160 + .0135 * a * a, mz - .0008 + abs(a) * mt) for a in (-1, -.5, 0, .5, 1)], [.0018, .0028, .0030, .0028, .0018], "#6b2a1e", .0010, cut=True)            # wider than two grid steps, or the lips grow together
    c.ball((0, -.082, mz - .001), (.030 * m, .026, .0085), "#2a0d0a", .002, cut=True)
    # age: folds, bags, forehead, crow's feet
    a, gp = q["age"], q["gap"]
    for s in both:
        if a > .08:
            c.line([(s * .024 * nw, z(-.034)), (s * .037, z(-.052)), (s * .046 * m, z(-.080)), (s * .044 * m, z(-.100))], [.0008 + .0004 * a, .0016 + .0036 * a, .0012 + .0018 * a, .0010], .5, None, .012)
        for k in range((a > .15) + int(a * 2)):
            c.line([(s * (gp - .026 + .003 * k), -.016 - .0066 * k), (s * gp, -.026 - .0075 * k), (s * (gp + .027), -.013 - .0066 * k)], [.0010, .0016 + .0012 * a, .0009], .5, None, .007)
        for k in (-1, 0, 1) if a > .4 else ():
            c.line([(s * (gp + .034), .010 + k * .006), (s * (gp + .044), .012 + k * .012)], [.0016, .0008], .5, None, .005)
        if a > .25:
            c.line([(s * .0065, .034), (s * .0095, .058)], [.0018, .0010], .5, None, .007)
        if a > .7:
            c.line([(s * .030 * m, z(-.100)), (s * .033 * m, z(-.122))], [.0022, .0010], .5, None, .009)
    for k in range(int(round(a * 4))):
        y = .076 + .0125 * k
        c.line([(u * (.052 - .006 * k) * W, y + .0035 * math.cos(u * 3 + k) + rnd.uniform(-.001, .001)) for u in (-1, -.6, -.2, .2, .6, 1)], [.0008, .0020, .0024, .0023, .0020, .0008], .5, None, .009)
    # ears
    e = q["ear"]
    for s in both:
        x = s * .101 * W
        c.ball((x, .010, .000), (.013, .021 * e, .032 * e), sk, .012, rot=(-14, 0, s * 22))
        c.ball((x + s * .010, .015, .002), (.0085, .0255 * e, .0360 * e), sk, .006, rot=(-14, 0, s * 22))
        c.ball((x + s * .0215, .010, .003), (.0095, .0170 * e, .0265 * e), q["blush"], .005, cut=True, rot=(-14, 0, s * 22))
        c.string([(x + s * .0125, .020, .018 * e), (x + s * .0140, .008, .010 * e), (x + s * .0130, .012, -.012 * e)], [.0018, .0036, .0020], sk, .004)
        c.ball((x + s * .009, -.003, -.031 * e), (.0085, .0100, .0110), sk, .008)
    # neck
    c.limb((0, .022, z(-.09)), (0, .030, z(-.09) - .15), .047 * q["neck"], .053 * q["neck"], sk, .030)
    if a > .5 or q["neck"] < .8:
        for s in both:
            c.limb((s * .020, -.018 * q["neck"], z(-.135)), (s * .010, -.012 * q["neck"], z(-.09) - .13), .008, .009, sk, .014)
        if q["neck"] < .8:
            c.ball((0, -.024 * q["neck"], z(-.175)), (.009, .009, .012), sk, .012)
    # warm places: nose, cheeks, ears; dark round the eyes; stubble
    for s in both:
        c.ball((s * .058 * W, -.085, z(-.028)), (.018, .02, .014), q["blush"], .060, paint=True)
        if a > .15:
            c.ball((s * q["gap"], -.100, .010), (.020, .02, .016), _darker(sk, .72), .040, paint=True)
        c.ball((s * .112 * W, .01, 0), (.010, .02, .03), q["blush"], .040, paint=True)
    c.ball((0, -.110 - n * .8, z(-.036) - dz), .010, q["blush"], .030, paint=True)
    face = c.mesh(name + "_face", S.skin(), root)
    out = {"clay": c, "root": root, "face": face, "q": q, "eyes": {}, "lids": {}, "brows": {}, "mouth_z": mz}
    _open_mouth(out, m)
    # teeth and tongue: behind the lips, seen only when the mouth opens
    t = Clay((-.05, -.13, mz - .03), (.05, -.04, mz + .03), .0011, .004)
    for i in range(8):
        a0 = (i - 3.5) * .27; t.box((math.sin(a0) * .0245 * m, -.0735 - math.cos(a0) * .0270, mz - .0005), (.0032, .0024, .0068), "#f3ead8", .0012, .0015, rot=(0, 0, math.degrees(a0)))
    t.mesh(name + "_teeth", S.plain("Teeth", "#efe4cf", .25), root)
    t = Clay((-.04, -.12, -.03), (.04, -.03, .02), .0014, .006); t.ball((0, -.080, -.004), (.019 * m, .021, .0065), "#a8524c").string([(0, -.099, .003), (0, -.070, .0035)], .0012, None, .003, cut=True)
    t2 = Clay((-.06, -.09, mz - .06), (.06, .0, mz + .04), .002, .006); t2.ball((0, -.046, mz - .012), (.036 * m, .024, .027), "#1d0706"); t2.mesh(name + "_throat", S.plain("Throat", "#1d0706", .8), root)
    out["tongue"] = t.mesh(name + "_tongue", S.skin(), root); out["tongue"].location.z = mz - .012; out["tongue"].scale = (1, 1, .3)
    # eyes and lids
    r = q["eye"]
    for s, t in ((-1, "L"), (1, "R")):
        g = empty(f"{name}_gaze{t}", root, (s * q["gap"], -.0800, .0125))
        b = _sphere(f"{name}_eye{t}", 1, S.eye(f"Eye_{q['iris']}", q["iris"]), g, (0, 0, 0)); b.scale = (r,) * 3
        out["eyes"][t] = g
        out["lids"][t] = []
        for cut, rest in (("up", -42 + 60 * q["lid"]), ("down", 28 - 12 * q["lid"])):
            l = _sphere(f"{name}_lid{cut}{t}", r * 1.05, _lid(sk), root, g.location, cut, .0034)
            l.rotation_euler = (math.radians(rest), math.radians(s * q["brow_tilt"] * 9), 0)
            l["rest"] = l.rotation_euler.x
            if cut == "up":                                                                                       # the dark line of the lashes: without it an eye looks like a marble
                R = r * 1.05 + .0024; c = Clay((-.040, -.042, -.006), (.040, .006, .006), .0009, .003)
                c.string([(R * math.cos(u), R * math.sin(u), 0) for u in [math.pi * (1.06 + .88 * i / 12) for i in range(13)]], [.0007, .0017, .0021, .0020, .0008], q["brow_c"], .0005, 2)
                c.mesh(f"{name}_lash{t}", S.hair(), l)
            out["lids"][t].append(l)
        out["brows"][t] = _brow(f"{name}_brow{t}", q, s, root, rnd)
    _hair(name, q, root, rnd, out); out.pop("clay")
    if q["earring"]:
        c = Clay((-.16, -.03, -.09), (.16, .03, -.01), .0016, .003)
        for s in (-1, 1):
            c.ball((s * .1135 * W, -.004, -.044 * q["ear"]), .0066, q["earring"])
        c.mesh(name + "_earring", S.plain("Gold_soft", q["earring"], .35, .55), root)
    if q["glasses"]:
        _glasses(name, q, root)
    if q["hat"]:
        _hat(name, q, root)
    return out


def _darker(h, k):
    return "#" + "".join(f"{int(int(h[i:i + 2], 16) * k ** (1 if i == 1 else 1.25 if i == 3 else 1.4)):02x}" for i in (1, 3, 5))


def _lid(sk):
    m = bpy.data.materials.get("Lid_" + sk)
    if not m:
        m = S.skin().copy(); m.name = "Lid_" + sk
        from clay import rgb
        v = next(n for n in m.node_tree.nodes if n.type == "VERTEX_COLOR")
        o = m.node_tree.nodes.new("ShaderNodeRGB"); o.outputs[0].default_value = (*[x * .82 for x in rgb(sk)], 1)
        for l in list(v.outputs["Color"].links):
            m.node_tree.links.new(o.outputs[0], l.to_socket)
    return m


def _brow(name, q, s, root, rnd):
    """One combed wedge: thick at the nose, thin outside. It sits low on the eye; that makes a look."""
    piv = empty(name, root, (s * q["gap"], -.100, .0435))
    k = q["brow"]; t = q["brow_tilt"] * .010
    y = lambda x: -.0125 + 12 * max(0, abs(x + s * q["gap"]) - .030) ** 2
    way = [(-.029, -.005 - t, .0062), (-.018, -.0005 - t * .5, .0088), (-.002, .0045, .0084), (.014, .0050 + t * .5, .0062), (.027, -.0005 + t, .0032), (.034, -.0062 + t, .0010)]
    c = Clay((-.05, -.04, -.03), (.05, .06, .04), .0011, .004)
    for f, dy in ((1, 0), (.8, -.0020)):                                         # flat on the skin, a little thicker in the middle
        c.string([(s * x, y(s * x) + dy + .0035, z) for x, z, _ in way], [w * k * f for _, _, w in way], q["brow_c"], .002, 5)
    for i in range(11):                                                          # combed: fine grooves that run up and out
        x = -.030 + .0056 * i; z0 = -.0125 * k + .006 * math.sin(i / 10 * math.pi)
        c.string([(s * x, y(s * x) - .0078 * k, z0), (s * (x + .006), y(s * (x + .006)) - .0088 * k, z0 + .010 * k), (s * (x + .013), y(s * (x + .013)) - .0064 * k, z0 + .019 * k)], [.0006, .0012, .0006], None, .0012, cut=True)
    c.mesh(name + "_m", S.hair(), piv)
    return piv


def _open_mouth(out, m):
    """Shape keys: open (the jaw drops), wide (smile, "ee"), round ("oo"), down (sulks)."""
    import numpy as np
    me, mz = out["face"].data, out["mouth_z"]
    n = len(me.vertices); V = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
    x, y, z = V.T
    out["mouth_m"] = m
    front = np.clip((-.030 - y) / .045, 0, 1)
    below = np.clip((mz - .0008 - z) / .0022, 0, 1) * np.clip((z - (mz - .125)) / .05, 0, 1)
    side = np.clip(1 - (np.abs(x) / (.062 * m)) ** 2, 0, 1) ** .6
    lip = np.exp(-((z - mz) / .024) ** 2) * front

    def key(name, dx, dy, dz):
        k = out["face"].shape_key_add(name=name)
        k.data.foreach_set("co", np.c_[x + dx, y + dy, z + dz].astype(np.float32).ravel())
    gap = np.clip(1 - (np.abs(x) / (.039 * m)) ** 2, 0, 1) ** .62; far = np.clip((mz - .010 - z) / .03, 0, 1)
    w = below * front * (gap * (1 - far) + side * far)                                          # round corners at the lips, the whole chin below
    import bmesh                                                                 # the skin between the lips would hang in the open mouth like a curtain: away with it
    bm = bmesh.new(); bm.from_mesh(me); near = (y < -.055) & (np.abs(x) < .040 * m) & (np.abs(z - mz) < .014)
    torn = [f for f in bm.faces if all(near[v.index] for v in f.verts) and max(w[v.index] for v in f.verts) - min(w[v.index] for v in f.verts) > .22]
    bmesh.ops.delete(bm, geom=torn, context="FACES_ONLY")
    inner = set(v for v in bm.verts if near[v.index])
    for _ in range(4):                                                           # single teeth and bridges of skin on the edge: away, or the line cannot become smooth
        odd = {f for v in inner if v.is_valid and sum(e.is_boundary for e in v.link_edges) > 2 for f in v.link_faces} | {f for v in inner if v.is_valid for f in v.link_faces if sum(e.is_boundary for e in f.edges) >= 2}
        if not odd:
            break
        bmesh.ops.delete(bm, geom=list(odd), context="FACES_ONLY")
    rim = {v: [e.other_vert(v) for e in v.link_edges if e.is_boundary] for v in inner if v.is_valid and any(e.is_boundary for e in v.link_edges)}
    for _ in range(30):                                                          # the edge of the lips is a soft line, not the stairs of the grid
        new = {v: v.co * .4 + (n[0].co + n[1].co) * .3 for v, n in rim.items() if len(n) == 2}
        for v, c in new.items():
            v.co = c
    bm.to_mesh(me); bm.free(); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); x, y, z = co.reshape(-1, 3).T
    out["face"].shape_key_add(name="Basis")
    key("open", -x * w * .10, w * .010, -w * .030 + np.clip((z - mz) / .003, 0, 1) * lip * side * .0035)
    here = np.exp(-(np.abs(x) / (.056 * m)) ** 6)                                 # only the mouth gets wider, never the whole face
    lift = np.exp(-(((np.abs(x) - .056) / .024) ** 2 + ((z - mz - .034) / .024) ** 2)) * front
    key("wide", x * lip * here * .34, lip * here * np.abs(x) * .24 - lift * .0065, lip * here * np.clip(np.abs(x) / (.030 * m), 0, 1.3) ** 2 * .0095 + lift * .0065)
    key("shut", 0 * x, 0 * y, below * front * gap * (1 - far) * .0032)
    key("round", -x * lip * .38, -lip * .010, 0 * z)
    key("down", 0 * x, 0 * y, -lip * np.clip(np.abs(x) / (.030 * m), 0, 1.3) ** 2 * .0085)


def _with_jaw(ob, out):
    """A beard goes along when the jaw drops."""
    import numpy as np
    me, mz, m = ob.data, out["mouth_z"], out["mouth_m"]; V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); x, y, z = V.reshape(-1, 3).T
    w = np.clip((mz - .006 - z) / .012, 0, 1) * np.clip((-.030 - y) / .045, 0, 1) * np.clip(1 - (np.abs(x) / (.062 * m)) ** 2, 0, 1) ** .6
    ob.shape_key_add(name="Basis"); k = ob.shape_key_add(name="open"); k.data.foreach_set("co", np.c_[x, y + w * .010, z - w * .030].astype(np.float32).ravel()); out["beard"] = k


def _hair(name, q, root, rnd, out):
    W, kind = q["w"], q["hair"]
    pick = lambda: q["hair_b"] if rnd.random() < .38 else q["hair_a"]
    if kind != "bald":
        c = Clay((-.21, -.20, -.13), (.21, .27, .29), .0026, .006)
        on = lambda th, ph, lift=0.0: (((.106 * W + lift) * math.cos(ph) * math.sin(th)), .018 - (.122 + lift) * math.cos(ph) * math.cos(th), .050 + (.105 + lift) * math.sin(ph))
        if kind == "swept":                                                     # big wavy locks from a side parting over the head; short at the ears
            c.ball((0, .036, .060), (.108 * W, .114, .104), q["hair_a"]); c.ball((0, .046, .014), (.096 * W, .084, .068), q["hair_a"], .02)
            for s in (-1, 1):
                c.string([(s * .096 * W, -.036, .096), (s * .1000 * W, -.022, .058), (s * .0990 * W, -.018, .006)], [.010, .012, .005], q["hair_a"], .006)
                for i in range(7):                                              # the sides, combed back ABOVE the ear and down behind it
                    a0 = .094 - .0075 * i; c.string([(s * (.097 * W), -.036 + .002 * i, a0), (s * (.110 * W), .000, a0 + .005 + rnd.uniform(-.002, .002)), (s * (.110 * W), .052, a0 - .012), (s * (.086 * W), .104, a0 - .046)], [.004, .0084, .0088, .0030], pick(), .0010, 4)
            for i in range(19):                                                 # the top: from the forehead up in a wave, then to the back
                x = (-.092 + .0102 * i) * W; k = math.cos((i - 9) / 9 * 1.35); w = rnd.uniform(-.004, .004); up = .030 + .012 * math.sin(i * 1.1)
                c.string([(x * .92, -.088 - .012 * k, .104 + .020 * k), (x + .010, -.116 * (.80 + .20 * k), .128 + .030 * k), (x + .020 + w, -.086, .150 + up * .75 * k), (x + .010 - w, -.020, .150 + up * k), (x + .016 + w, .050, .142 + .8 * up * k), (x * .85 + .006, .118, .075 + .02 * k)],
                         [.0055, .0135, .0155, .0150, .0130, .0040], pick(), .0012, 5)
            c.string([(.030, -.098, .124), (.004, -.122, .116), (-.022, -.120, .094), (-.034, -.110, .078)], [.007, .0082, .0058, .0012], pick(), .0012, 5)   # one lock falls on the forehead
        elif kind == "curls":
            c.ball((0, .036, .060), (.108 * W, .114, .104), q["hair_a"]); c.ball((0, .044, .020), (.095 * W, .085, .068), q["hair_a"], .02)
            for s in (-1, 1):
                c.string([(s * .093 * W, -.040, .098), (s * .0985 * W, -.020, .060), (s * .0985 * W, -.016, .022), (s * .0975 * W, -.020, -.018)], [.010, .013, .009, .005], q["hair_a"], .006)
            for i in range(170):                                                # big springy curls, each wound up on its own, larger towards the top
                ph, th = math.asin(-.55 + 1.55 * (i + .5) / 170), (i * 2.39996) % (2 * math.pi) - math.pi; aw = abs(th)
                if ph < (.60 - .06 * math.cos(3 * aw) if aw < .80 else .64 - 1.05 * (aw - .80) if aw < 1.45 else .10 if aw < 1.8 else -.50):
                    continue
                top = max(0, math.sin(ph)); x, y, zz = on(th, ph, .004 + .016 * top); a0, rr, co = rnd.uniform(0, 6.3), .0150 + .0085 * top + rnd.uniform(-.002, .002), pick()
                nrm = Vector((x, y - .018, zz - .05)).normalized(); u = nrm.orthogonal().normalized(); v = nrm.cross(u); w = rnd.choice((-1, 1))
                c.string([Vector((x, y, zz)) + (u * math.cos(a0 + w * .95 * j) + v * math.sin(a0 + w * .95 * j)) * rr * (1.12 - .125 * j) + nrm * (.0030 * j) for j in range(9)], [.0035, .0068, .0080, .0082, .0080, .0074, .0066, .0056, .0030], co, .0012, 3)
        elif kind == "short":                                                   # cropped, combed back
            c.ball((0, .036, .060), (.108 * W, .114, .104), q["hair_a"]); c.ball((0, .046, .016), (.096 * W, .084, .066), q["hair_a"], .02)
            for s in (-1, 1):
                c.string([(s * .096 * W, -.034, .092), (s * .0995 * W, -.020, .056), (s * .0985 * W, -.018, .010)], [.008, .010, .005], q["hair_a"], .006)
                for k in range(1, 5):                                           # from the sideburn back over the ear: one piece of hair, no skin between
                    c.string([(s * .094 * W, -.034 + .014 * k, .100), (s * .1015 * W, -.022 + .013 * k, .070), (s * .1010 * W, -.018 + .011 * k, .050 - .002 * k)], [.009, .0095, .005], q["hair_a"], .006)
            for i in range(61):                                                 # the ground of the hairline: without it every tuft stands alone on the forehead like a thorn
                th = (i - 30) / 30 * 1.42; aw = abs(th); e = .70 if aw < .9 else .70 - 1.1 * (aw - .9) if aw < 1.4 else .15; e += .035 * math.sin(i * 2.1)
                c.string([on(th, e - .02, -.0035), on(th, e + .10, .0008), on(th, e + .26, .0022), on(th, e + .50, .0010)], [.0016, .0052, .0070, .0070], q["hair_a"], .004, 3)
            for i in range(330):
                ph, th = math.asin(-.40 + 1.40 * (i + .5) / 330), (i * 2.39996) % (2 * math.pi) - math.pi; aw = abs(th)
                if ph < (.70 if aw < .9 else .70 - 1.1 * (aw - .9) if aw < 1.4 else .12 if aw < 1.8 else -.40):
                    continue
                back = 1 if math.cos(th) > -.2 else -1
                c.string([on(th, ph, .001), on(th * .98, ph + .10 * back, .0052), on(th * .96, ph + .21 * back, .0008)], [.0014, .0044, .0010], pick(), .0012, 3)
        elif kind == "bob":                                                     # parted on one side, falls to the jaw and turns in
            c.ball((0, .034, .058), (.109 * W, .116, .104), q["hair_a"])
            for i in range(46):
                s = -1 if i % 2 else 1; u = (i // 2) / 22; th = s * (.62 + 2.45 * u) + rnd.uniform(-.03, .03); wv = rnd.uniform(-.003, .003); f = max(0, 1 - u * 3)
                e = Vector((math.sin(th) * (.112 * W + .012), .018 - math.cos(th) * .120, -.070 - .020 * u + rnd.uniform(-.006, .006)))
                c.string([on(.25 + s * (.10 + .3 * u), 1.40 - .1 * u, .002), on(th * .82 + .06, .86, .012), on(th, .30, .016 + wv), (e.x * 1.03, e.y, -.020), tuple(e), (e.x * .86, e.y + .010, e.z - .024)], [.006, .0125, .0130, .0122, .0105, .0030], pick(), .0010, 4)
            for i in range(7):                                                  # the fringe sweeps over the forehead
                c.string([on(.30, 1.30, .004), on(.10 - .09 * i, .92 - .02 * i, .014), on(-.15 - .15 * i, .66 - .035 * i, .012), on(-.45 - .17 * i, .47 - .05 * i, .006)], [.005, .0120, .0105, .0020], pick(), .0010, 4)
        elif kind == "wild":                                                    # bald on top, tufts that stand off at the sides
            for i in range(64):
                s = -1 if i % 2 else 1; u = (i // 2) / 31; th = s * (1.42 + 1.70 * u); ph = rnd.uniform(-.25, .42); p = Vector(on(th, ph, -.002)); d = Vector((math.sin(th), -math.cos(th) * .6 + .25, .28 + rnd.uniform(-.35, .45))).normalized(); ln = rnd.uniform(.030, .052); w = Vector((rnd.uniform(-.012, .012), rnd.uniform(-.012, .012), .012))
                c.string([p, p + d * ln * .5 + w * .3, p + d * ln + w, p + d * ln * 1.25 + w * 2.0], [.0090, .0100, .0070, .0014], pick(), .0016, 4)
        elif kind == "spikes":                                                  # young and restless: thick pointed tufts, all forward and up
            c.ball((0, .034, .058), (.107 * W, .114, .103), q["hair_a"]); c.ball((0, .044, .018), (.095 * W, .084, .066), q["hair_a"], .02)
            for i in range(120):
                ph, th = math.asin(-.35 + 1.35 * (i + .5) / 120), (i * 2.39996) % (2 * math.pi) - math.pi; aw = abs(th)
                if ph < (.62 if aw < .9 else .62 - .9 * (aw - .9) if aw < 1.4 else .10 if aw < 1.8 else -.42):
                    continue
                p = Vector(on(th, ph, -.002)); n = (p - Vector((0, .018, .05))).normalized(); ln = .018 + .026 * max(0, math.sin(ph)) + rnd.uniform(0, .008); d = (n + Vector((.25, -.45, .35))).normalized()
                c.string([p, p + n * ln * .45, p + n * ln * .6 + d * ln * .7], [.0125, .0100, .0012], pick(), .0014, 4)
        elif kind == "bun":
            c.ball((0, .034, .056), (.110 * W, .117, .104), q["hair_a"])
            c.ball((0, .036, .054), (.105 * W, .113, .100), "#6b6664")
            for i in range(30):                                                 # thick strands from the hairline up and back into the bun: every one is seen
                th = -1.62 + 3.24 * i / 29 + rnd.uniform(-.02, .02); f = min(1, abs(th) / 1.6); w0 = rnd.uniform(-.05, .05)
                p0 = on(th, .60 - .48 * f ** 2, -.012); p1 = on(th * .98 + w0, .92 - .42 * f ** 2, .011 + rnd.uniform(0, .004)); p2 = on(th * .93 + w0, 1.16 - .30 * f, .012 + rnd.uniform(0, .003))
                c.string([p0, p1, p2, (rnd.uniform(-.018, .018), .055, .152)], [v * rnd.uniform(.80, 1.15) for v in (.0100, .0118, .0112, .0060)], pick(), .0009, 5)
            for i in range(22):                                                 # the back of the head
                th = 1.62 + (2 * math.pi - 3.24) * i / 21
                c.string([on(th, -.12, .002), on(th, .25, .011), on(th, .70, .011), (rnd.uniform(-.016, .016), .078, .150)], [.0055, .0130, .0125, .0060], pick(), .0009, 5)
            for i in range(15):                                                 # the bun itself, wound up
                a0, zz = i * 2.399, .150 + .046 * (i / 14)
                rr = .040 * math.sin(math.pi * (.22 + .66 * i / 14))
                c.string([(rr * math.cos(a0 + .8 * j), .070 + rr * math.sin(a0 + .8 * j), zz + .006 * math.sin(j)) for j in range(5)], [.007, .0135, .0145, .0125, .006], pick(), .003, 3)
            for s in (-1, 1):                                                   # loose strands before the ear
                c.string([on(s * 1.28, .50, .006), (s * .108 * W, -.036, .030), (s * .112 * W, -.030, -.012), (s * .104 * W, -.040, -.050)], [.004, .0052, .0040, .0012], pick(), .002)
        if q["hat"]:                                                            # what does not fit under the hat
            c.box((0, .02, HATS[q["hat"]["kind"]][0] + .20), (.3, .3, .20), None, .004, .003, cut=True)
        c.mesh(name + "_hair", S.hair(), root)
    if q["moustache"]:                                                          # two wings that swing out and up; the upper lip stays free
        k = q["moustache"]; mz = out["mouth_z"]
        c = Clay((-.10, -.19, mz - .06), (.10, -.04, mz + .05), .0013, .004)
        for s in (-1, 1):
            for i in range(9):
                u = i / 8; e = rnd.uniform(-.001, .001)
                c.string([(s * .002, -.121 - .003 * u, mz + .0235 - .008 * u), (s * .017 * k ** .5, -.126 + .003 * u, mz + .0190 - .0085 * u + e), (s * .036 * k ** .5, -.112, mz + .0090 - .0095 * u), (s * (.050 + .006 * (1 - u)) * k ** .5, -.092, mz + .004 - .006 * u + .013 * (1 - u) * k)],
                         [.0028, .0050 * (.55 + .5 * k), .0040 * (.55 + .5 * k), .0009], pick(), .0012, 4)
        c.mesh(name + "_moustache", S.hair(), root)
    if q["beard"]:                                                              # it grows ON this face: every lock starts on the skin of the chin
        k, mz, L, face = q["beard"], out["mouth_z"], q["l"], out["clay"]
        c = Clay((-.13, -.19, mz - .15), (.13, .06, mz + .09), .0014, .005)
        low = mz - .058 * L; top = lambda u: mz - .0205 + .052 * abs(u) ** 1.7 + .010 * max(0, abs(u) - .8) * 5                             # u: -1 ear ... 0 chin ... 1 ear

        def at(u, zz, lift):
            a = -math.pi / 2 + u * 1.22; x, y, _ = face.around(a, max(zz, low + .008)); q0 = math.hypot(x, y) or 1
            return (x * (1 + lift / q0), y * (1 + lift / q0), zz)
        ch = at(0, mz - .046 * L, 0); c.ball((0, ch[1] + .019, ch[2]), (.024 * q["chin"], .021, .020), q["hair_a"], .006)
        n = 25
        for i in range(n):                                                      # a dense ground, so no skin shines through
            u = -1 + 2 * i / (n - 1); t0 = top(u); lo = max(low, t0 - .075)
            c.string([at(u, t0 + (lo - t0) * v, -.001 + .003 * v) for v in (0, .33, .66, 1)], [.0034, .0060, .0072, .0060], q["hair_a"], .006, 3)
        for row in range(4):
            for i in range(31):
                u = max(-1, min(1, -1 + 2 * (i + .5 * (row % 2)) / 30 + rnd.uniform(-.012, .012))); t0 = top(u) - row * .0135 - rnd.uniform(0, .003)
                ln = (.020 + .030 * (1 - abs(u)) ** .8) * (.55 + k) * rnd.uniform(.85, 1.1); wv = rnd.uniform(-.003, .003); out_ = .0045 + .0012 * row
                p = [at(u, t0, .001), at(u, t0 - ln * .35, out_), at(u * .96, t0 - ln * .72, out_ + .0005), at(u * .88, t0 - ln, out_ - .002)]
                p[1] = (p[1][0] + wv, *p[1][1:]); p[2] = (p[2][0] * .97 - wv, *p[2][1:]); p[3] = (p[3][0] * .90 + wv, *p[3][1:])
                c.string(p, [.0022, .0043, .0037, .0008], pick(), .0008, 4)
        _with_jaw(c.mesh(name + "_beard", S.hair(), root), out)


HATS = {"crown": (.30,), "cap": (.100,), "wool": (.092,), "officer": (.112,), "captain": (.112,), "chef": (.112,), "straw": (.104,), "beret": (.110,)}                   # from this height on the hair is gone


def _hat(name, q, root):
    """q["hat"] = dict(kind="crown" | "cap" | "wool" | "officer" | "captain" | "chef" | "straw" | "beret", colour="#..", band="#..", badge="#..")"""
    h, W = q["hat"], q["w"]; k, col = h["kind"], h.get("colour", "#33404f"); band, gold = h.get("band", "#1d2430"), h.get("badge", "#d9a63e"); X, Y, y0 = .1135 * W, .1235, .020
    c = Clay((-.24, -.27, .02), (.24, .27, .36), .0021, .02); el = lambda gx, gy, z, n=36, tilt=0.0: [(gx * math.cos(2 * math.pi * i / n), y0 + gy * math.sin(2 * math.pi * i / n), z + tilt * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    mat = S.cloth()
    def tub(rx, ry, z0, z1, colour):                                            # a wall round the head
        for j in range(max(2, int((z1 - z0) / .006))):
            c.string(el(rx, ry, z0 + (z1 - z0) * j / max(1, int((z1 - z0) / .006) - 1)), .0058, colour, .006, 1)
    if k == "crown":
        mat = S.plain("Crown", gold, .34, .55, .2); tub(X * .98, Y * .98, .118, .142, gold)
        for i in range(9):
            a = 2 * math.pi * i / 9 - math.pi / 2; p = Vector((X * math.cos(a), y0 + Y * math.sin(a), .140)); c.limb(p, p * 1.03 + Vector((0, 0, .050)), .0175, .0035, gold, .010).ball(p * 1.03 + Vector((0, 0, .056)), .0085, "#c8372f" if i % 2 else "#2f7f9a").ball(Vector((p.x * 1.05, y0 + (p.y - y0) * 1.05, .128)), .0070, "#2f7f9a" if i % 2 else "#c8372f")
    elif k in ("officer", "captain"):
        tub(X, Y, .098, .134, band); c.ball((0, y0, .150), (X * 1.32, Y * 1.26, .024), col, .016).ball((0, y0 - Y * .80, .160), (X * .78, .045, .020), col, .020); c.string(el(X * 1.29, Y * 1.23, .149), .0042, band if k == "officer" else gold, .002, 1)
        for i in range(61):                                                     # the shiny peak
            a = math.radians(-155 + 130 * i / 60); r0 = (X * 1.0, Y * 1.0); w = .052 * math.sin(math.pi * i / 60) ** .6; p0 = Vector((r0[0] * math.cos(a), y0 + r0[1] * math.sin(a), .102)); c.limb(p0, p0 + Vector((math.cos(a) * w * .5, math.sin(a) * w, -.018 * w / .052)), .0056, .0046, "#0f1218", .003)
        for j in range(3):
            c.string([(u * X * .92, y0 - Y * (1.05 - .40 * u * u) - .003, .108 + .004 * j) for u in (-1, -.5, 0, .5, 1)], .0026, gold, .001, 3)
        c.ball((0, y0 - Y - .004, .134), (.014, .006, .016), gold, .002)
        for s in (-1, 1):
            c.limb((s * .010, y0 - Y - .003, .130), (s * .026, y0 - Y + .001, .140), .0050, .0020, gold, .002)
    elif k == "chef":
        mat = S.cloth("Linen", 900, .2); tub(X, Y, .098, .150, col)
        for i in range(13):
            a = 2 * math.pi * i / 13; c.ball((math.cos(a) * X * .86, y0 + math.sin(a) * Y * .86, .196 + .010 * math.sin(i * 2.4)), (.046, .046, .052), col, .012)
        c.ball((0, y0, .215), (.085, .092, .050), col, .02)
        for i in range(26):
            a = 2 * math.pi * i / 26; c.string([(math.cos(a) * (X + .006), y0 + math.sin(a) * (Y + .006), .100), (math.cos(a) * (X + .006), y0 + math.sin(a) * (Y + .006), .150)], .0014, None, .002, 1, cut=True)
    elif k == "straw":
        mat = S.cloth("Straw", 420, .15); c.ball((0, y0, .112), (.215, .225, .0075), col); c.ball((0, y0 - .004, .150), (X * 1.0, Y * 1.0, .064), col, .012); tub(X * 1.015, Y * 1.015, .122, .136, band)
        for j in range(8):
            c.string(el(.120 + .012 * j, .130 + .012 * j, .1205 - .0009 * j), .0016, None, .002, 1, cut=True)
        for i in range(60):                                                     # frayed edge
            a = 2 * math.pi * i / 60; c.limb((math.cos(a) * .208, y0 + math.sin(a) * .218, .112), (math.cos(a + .05) * .226, y0 + math.sin(a + .05) * .237, .110 + .004 * math.sin(i * 2.1)), .0032, .0012, col, .002)
    else:                                                                       # cap, wool, beret: soft and close to the head
        fat = {"cap": 1.0, "wool": 1.06, "beret": 1.0}[k]; c.ball((0, y0 + .004, .078), (X * 1.05 * fat, Y * 1.05 * fat, .106 if k != "beret" else .074), col); c.box((0, 0, -.004 + (.012 if k == "wool" else .0)), (.3, .3, .09), None, .004, .003, cut=True)
        if k == "wool":
            tub(X * 1.06, Y * 1.06, .078, .108, band)
            for i in range(44):
                a = 2 * math.pi * i / 44; c.string([(math.cos(a) * (X * 1.06 + .007), y0 + math.sin(a) * (Y * 1.06 + .007), .074), (math.cos(a) * (X * 1.06 + .007), y0 + math.sin(a) * (Y * 1.06 + .007), .112)], .0018, None, .002, 1, cut=True)
        elif k == "cap":
            tub(X * 1.02, Y * 1.02, .088, .096, band); c.ball((0, y0 - Y - .016, .092), (X * .72, .050, .0075), band, .006, rot=(14, 0, 0)).ball((0, y0, .186), .009, col, .004)
        else:
            c.ball((.030, y0 + .010, .136), (X * 1.38, Y * 1.26, .032), col, .022).limb((.030, y0 + .01, .165), (.034, y0 + .01, .186), .005, .003, col, .004)
    c.mesh(name + "_hat", mat, root)


def _glasses(name, q, root):
    c = Clay((-.13, -.17, -.05), (.13, .05, .07), .0014, .003)
    ring = lambda s: [(s * q["gap"] + .030 * math.cos(t), (-.1290 - .008 * max(0, q["nose_w"] - 1) / .45) + .018 * abs(s * q["gap"] + .031 * math.cos(t)) / .07, .008 + .028 * math.sin(t)) for t in [i * math.pi / 8 for i in range(17)]]
    for s in (-1, 1):
        c.string(ring(s), .0040, q["glasses"], .001, 3)
        c.string([(s * (q["gap"] + .030), -.119, .014), (s * .104 * q["w"], -.085, .016), (s * .112 * q["w"], .010, .014)], .0026, q["glasses"], .001)
    c.string([(-q["gap"] + .031, -.128, .013), (0, -.134, .019), (q["gap"] - .031, -.128, .013)], .0026, q["glasses"], .001)
    fr = c.mesh(name + "_glasses", S.plain("Horn_" + q["glasses"], q["glasses"], .25, 0), root)
    for s in (-1, 1):
        l = _sphere(name + f"_lens{s}", 1, S.lens(), root, (s * q["gap"], -.1235, .008)); l.scale = (.029, .0016, .026)
        l.visible_shadow = False
    return fr


def talk(h, open=0.0, wide=0.0, round=0.0, down=0.0, blink=0.0, look=(0, 0), brows=(0, 0), brow_turn=0.0, frame=None):
    """One face for one picture. look: x, y in degrees; brows: up/down in mm (left, right); brow_turn: + angry, - worried."""
    k = h["face"].data.shape_keys.key_blocks
    for n, v in (("open", open), ("wide", wide), ("round", round), ("down", down), ("shut", 1 - open * 6)):
        k[n].value = max(0.0, min(1.3, v))
    if "beard" in h:
        h["beard"].value = max(0.0, min(1.3, open))
    h["tongue"].location.z, h["tongue"].scale.z = h["mouth_z"] - .006 - .022 * open, .25 + open * .75
    for t, s, b in (("L", -1, brows[0]), ("R", 1, brows[1])):
        h["eyes"][t].rotation_euler = (math.radians(-look[1]), 0, math.radians(look[0]))
        up, lo = h["lids"][t]
        up.rotation_euler.x = up["rest"] + (math.radians(20) - up["rest"]) * blink - math.radians(look[1] * .4 + b * .6) * (1 - blink)
        lo.rotation_euler.x = lo["rest"] + (math.radians(14) - lo["rest"]) * max(blink, min(.7, .55 * wide))                   # a real smile lifts the lower lid
        h["brows"][t].location.z = .0435 + b * .001
        h["brows"][t].rotation_euler.y = math.radians(s * brow_turn * -19)
