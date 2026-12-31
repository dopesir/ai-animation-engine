"""Ready stages for the twelve styles. Each one is a few lines; change them or build your own from place.py.

    curtains()            1   red paper curtain and stage front round the picture
    exploded(k, at)       3   the lamp comes apart into layers; k = 0 closed ... 1 open; call it again for every picture
    table()               6   worn table top with an old contract, for the camera from above
    room()                23  the shop as a doll's room without a roof, for camera_iso()
    studio()              24  dark room with one warm and one cold light
    cut_lamp(t, at)       24  the lamp cut open: smoke turns inside
    card(...)             23, 24  dark glass card with bars, a curve or words, always turned to the camera
    icons                 25  icons.py: icon("lamp" | "contract" | "photo" | "phone" | "note", at), burst(), corners(); arrow(a, b, k) = dashed way
    mist(name, ...)           real smoke in a box; drift(name, t) moves it
    torn(...)             26  torn paper on walls and signs
    page_hand(k)          27  the hand with the pencil
"""
import math
import random
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
import place as L
import stuff as S
from clay import Clay, rgb
import shop as H
from icons import burst, corners, icon  # noqa: F401  (style 25)
from shop import curve2d, smooth  # noqa: F401


def _plate(name, pts, thick, mat, at=(0, 0, 0), rot=(90, 0, 0), k=1.0, soft=.004):
    """A flat shape from its outline."""
    n = len(pts); V = [(x, y, z) for z in (0, thick) for x, y in pts]
    F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = L._ob(name, V, F, mat, smooth=False); o.location, o.rotation_euler, o.scale = at, [math.radians(a) for a in rot], (k,) * 3
    b = o.modifiers.new("soft", "BEVEL"); b.width, b.segments, b.limit_method = soft, 2, "ANGLE"
    return o


def circle(r, n=40, cx=0, cy=0, a0=0, a1=2 * math.pi, ry=None):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + (ry or r) * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + (abs(a1 - a0) < 6.28))]


def curtains(y=-.95, w=.80, top=1.86, bottom=.42):
    """A frame of red paper: swags above, gathered curtains at the sides, a striped stage front below. The middle stays free for the scene."""
    red = [S.paper(f"Red{i}", c, .7) for i, c in enumerate(("#7f2925", "#6b201d", "#571a18", "#431312"))]
    for row in range(3):                                                                                # swags: rounder and lower at the sides
        for i in range(-3, 4):
            r = .150 + .012 * row; x = i * .205 + .10 * (row % 2); _plate("scallop", circle(r, 30, 0, 0, math.pi, 2 * math.pi, r * .62) + [(r, .5), (-r, .5)], .010, red[2 - row], (x, y + .06 - row * .035, top - .165 + row * .060 - .16 * (abs(x) / .62) ** 2))
    for s in (-1, 1):
        for i in range(4):                                                                              # folds, tied back
            wd = .165 - .036 * i; pts = [(-s * (wd * (1 - .52 * math.exp(-((t - .60) / .20) ** 2)) + .010 * math.sin(t * 9 + i)), (bottom - top) * t) for t in np.linspace(0, 1, 36)]; _plate("side", pts + [(s * .5, bottom - top), (s * .5, 0)], .010, red[i], (s * .475, y + .02 - .022 * i, top))
        L.block("tie", (s * .435, y - .085, top + (bottom - top) * .60), (.17, .012, .030), S.paper("Gold_paper", "#d9a548", .7), (0, s * 14, 0), soft=.003, wonky=.002, step=9)
    for i in range(16):
        L.block("front", (-w * .75 + i * w * .1, y - .06, bottom - .12), (w * .098, .015, .30), red[0 if i % 2 else 2], soft=.003, wonky=.001)
    L.block("front_top", (0, y - .075, bottom + .035), (w * 1.7, .05, .045), S.paper("Gold_paper", "#d9a548", .7), soft=.004, wonky=.002)


def torn(at, w, h, colour, turn=0.0, seed=0, thick=.004, name="torn", layers=1, words=None):
    """A piece of torn paper lying on something, edges with white fibres, a corner that lifts."""
    out = []
    for q in range(layers + 1):                                                       # below: the white torn layer, a bit bigger
        rnd = random.Random(seed); pts = []
        for i in range(120):
            a = i / 120 * 4; e, t = int(a), a % 1
            x, z = ((t - .5, -.5), (.5, t - .5), (.5 - t, .5), (-.5, .5 - t))[e]
            j = 1 + .055 * noise.noise(Vector((x * 9 + seed, z * 9, 0))) + .030 * noise.noise(Vector((x * 34, z * 34 + seed, 3))) + (.030 + .022 * noise.noise(Vector((x * 14, z * 14, seed + 9))) if q < layers else 0)
            pts.append((x * w * j, z * h * j))
        o = _plate(name, pts, thick * .5, S.paper(f"Paper_{colour if q == layers else 'core'}", colour if q == layers else "#efe6d2", .9), (at[0], at[1] - q * thick * .55, at[2]), (90, turn, 0), soft=.0008)
        o.modifiers.remove(o.modifiers[0]); out.append(o)
    return out[-1]


def paper_and_clay(yellow=("#d9973b", "#c98430", "#e4ab55", "#b8742c", "#e9c58c"), dark=("#1f5563", "#2a6a74", "#184552", "#357f86")):
    """Style 26: the little house of shop(paper=True) is covered with torn coloured paper; people and things stay clay."""
    rnd = random.Random(4); tip = lambda x: 1.86 - abs(x - .07) * .47
    for i in range(26):                                                                                 # gable
        x = -.62 + (i % 9) * .165 + rnd.uniform(-.03, .03); w, h = rnd.uniform(.20, .30), rnd.uniform(.12, .20); z = min(tip(x + w / 2), tip(x - w / 2)) - h * .55 - (i // 9) * .085
        if z > 1.52:
            torn((x, -.006 - .0022 * i / 3, z), w, h, rnd.choice(yellow), rnd.uniform(-24, 24), i)
    for i in range(22):                                                                                 # walls left and right
        x = (-.60 if i % 2 else .74) + rnd.uniform(-.07, .07) + (.10 if i % 2 else 0); z = 1.40 - (i // 2) * .082; torn((x, -.006 - .0022 * (i // 2), z), rnd.uniform(.22, .28), rnd.uniform(.14, .20), rnd.choice(dark if z < 1.22 else yellow), rnd.uniform(-10, 10), 40 + i)
    for i in range(20):                                                                                 # counter
        torn((-.72 + (i % 10) * .172, -.078 - .0024 * (i // 10) - .001 * (i % 3), .36 if i < 10 else .15), rnd.uniform(.19, .24), rnd.uniform(.24, .30), rnd.choice(dark if rnd.random() < .82 else yellow), rnd.uniform(-7, 7), 80 + i)
    for i in range(8):                                                                                  # the awning: eight torn strips on the slope, eight little flaps below
        x = -.44 + (i + .5) * .1225; c = ("#2f7f78", "#ecd6a4")[i % 2]; lift = .006 + .004 * (i % 2); base = len(bpy.data.objects); torn((x, -.150 - lift, 1.546 + lift), .142, .335, c, rnd.uniform(-2.5, 2.5), 160 + i, name="strip")
        torn((x + .004, -.300 - lift * .5, 1.432 + rnd.uniform(-.006, .004)), .138, .072, c, rnd.uniform(-4, 4), 180 + i, name="flap")
    for o in bpy.data.objects:
        if o.name.startswith("strip"):
            o.rotation_euler.x = math.radians(31.5)
    for i in range(16):                                                                                 # torn roof
        s = -1 if i % 2 else 1; x = .07 + s * (.05 + (i // 2) * .115); torn((x, -.150 - .003 * (i % 4 // 2), tip(x) + .052 + rnd.uniform(-.008, .008)), .17, .085, rnd.choice(("#8a4a38", "#a55f45", "#6f3a30", "#5a3a5e")), s * 24 + rnd.uniform(-9, 9), 200 + i)
    for i in range(12):                                                                                 # frayed layers under the roof
        x = -.56 + i * .115; torn((x, -.030 - .002 * (i % 3), tip(x) - .055), .24, .062, rnd.choice(("#1f5563", "#e9c58c", "#a55f45", "#2a6a74")), (-24 if x < .07 else 24) + rnd.uniform(-7, 7), 120 + i)


def write_on(paper_, lines, size, height=lambda x, y: .002, top=.0, font=(__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/georgiai.ttf"), ink="#33231a", gap=1.45):
    """Words that lie on a bent sheet: every letter follows height(x, y) of the paper."""
    m = S.plain("Ink_" + ink, ink, .8); out = []
    for i, t in enumerate(lines):
        c = bpy.data.curves.new("words", "FONT"); c.body, c.size, c.align_x = t, size * (1.35 if i == 0 else 1), "CENTER"; c.font = bpy.data.fonts.load(font, check_existing=True); o = bpy.data.objects.new("words", c); bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); y0 = top - i * size * gap - (size * .4 if i else 0)
        for v in me.vertices:
            v.co.y += y0; v.co.z = height(v.co.x, v.co.y)
        me.materials.clear(); me.materials.append(m); q = bpy.data.objects.new("words", me); bpy.context.scene.collection.objects.link(q); q.parent = paper_; q.visible_shadow = False; out.append(q)
    return out


def _lamp_parts():
    """The lamp in pieces: name -> (object, how far it rises when the lamp opens)."""
    g, br = "#b98a3c", S.plain("Brass", "#c9963f", .26, 1.0, .25); out = {}
    c = Clay((-.16, -.09, -.01), (.17, .09, .09), .0016, .02)
    c.ball((0, 0, .050), (.066, .052, .036), g).limb((0, 0, .004), (0, 0, .022), .036, .020, g, .012).ball((0, 0, .004), (.038, .034, .006), g, .004)
    c.string([(.045, 0, .046), (.090, 0, .052), (.122, 0, .066), (.142, 0, .080)], [.026, .017, .0125, .0145], g, .018, 5).string([(-.050, 0, .060), (-.090, 0, .074), (-.128, 0, .066), (-.128, 0, .042), (-.095, 0, .034), (-.056, 0, .040)], [.008, .0075, .007, .007, .0075, .009], g, .008, 5)
    c.box((0, 0, .098), (.2, .2, .040), None, .001, .001, cut=True).ball((0, 0, .056), (.058, .045, .032), "#3c2a12", .001, cut=True); out["body"] = (c.mesh("lamp_body", br), 0)
    velvet = S.cloth("Velvet", 900, .9)
    c = Clay((-.06, -.05, -.02), (.06, .05, .03), .0012, .01)                                   # the genie's sitting room: a carpet with a tiny sofa
    c.ball((0, 0, -.006), (.052, .040, .004), "#7c1f2c").string([(math.cos(a) * .046, math.sin(a) * .034, -.003) for a in [i * math.pi / 12 for i in range(25)]], .0016, "#e0b65c", .001, 1)
    c.box((0, .008, .006), (.026, .011, .006), "#2f6f6a", .002, .004).box((0, .018, .015), (.027, .005, .013), "#2f6f6a", .002, .004)
    for s in (-1, 1):
        c.box((s * .026, .008, .010), (.005, .012, .009), "#2f6f6a", .002, .004).ball((s * .012, .004, .015), (.009, .005, .007), "#e0b65c", .001)
    out["room"] = (c.mesh("lamp_room", velvet), 1)
    p = S.paper("Scroll", "#e3cf9f", .8); o = L.sheet("lamp_scroll", lambda u, v: ((u - .5) * .10, (v - .5) * .062, .006 * math.cos(u * 6.28) + .003 * math.sin(v * 9)), 24, 12, p, "#e3cf9f", .0012); out["contract"] = (o, 2)
    write_on(o, ("Three Wishes", "One lamp, three wishes,", "no more and no refund.", "Think first. Speak clearly."), .0088, lambda x, y: .0022 + .006 * math.cos((x / .10 + .5) * 6.28) + .003 * math.sin((y / .062 + .5) * 9), .020)
    c = Clay((-.05, -.05, -.02), (.05, .05, .05), .0012, .01)
    c.ball((0, 0, -.002), (.040, .033, .012), g).ball((0, 0, .015), .009, g, .006).ball((0, 0, .028), .006, g, .002).ball((0, 0, -.010), (.034, .027, .010), "#3c2a12", .001, cut=True); out["lid"] = (c.mesh("lamp_lid", br), 3)
    return out


_X = {}


def exploded(k, at=(0, 0, .75), size=2.6, turn=0.0):
    if not _X:
        root = bpy.data.objects.new("lamp_open", None); bpy.context.scene.collection.objects.link(root); _X["root"] = root; _X["parts"] = _lamp_parts()
        for o, _ in _X["parts"].values():
            o.parent = root
        dash = S.plain("Dash", "#f3e6c4", .5, glow=1.2); _X["dash"] = []
        for s in (-1, 1):
            for i in range(26):
                d = L.block("dash", (s * .062, -.01, .06 + i * .0092), (.0009, .0009, .0050), dash, soft=0, wonky=0, step=9, parent=root); _X["dash"].append((d, .06 + i * .0092))
    r = _X["root"]; r.location, r.scale, r.rotation_euler = at, (size,) * 3, (math.radians(24), 0, math.radians(turn)); e = k * k * (3 - 2 * k)
    rest = {"body": 0, "room": .040, "contract": .052, "lid": .086}
    for n, (o, lv) in _X["parts"].items():
        o.location.z = rest[n] + e * (0, .070, .130, .165)[lv]
        o.rotation_euler = (e * (.0, .10, .62, -.15)[lv], 0, e * (0, .25, -.35, .15)[lv])
        o.hide_render = lv in (1, 2) and e < .05
    for d, z in _X["dash"]:
        d.hide_render = z > .06 + e * .150 or e < .08


def table(paint="#1f4a63"):
    """A worn table; the camera looks straight down from (0, 0, z)."""
    m = S.painted_wood("Table_paint", paint, "#9a6434", .24, grain=(.8, 9, 9))
    for i in range(9):
        L.block("board", (0, -.52 + i * .13, .545), (1.3, .127, .04), m, (0, 0, (i % 3 - 1) * .15), .005, .002, .08, i)
    p = S.paper("Contract", "#dcc692", .9)
    c = L.sheet("contract", lambda u, v: ((u - .5) * .30, (v - .5) * .40, .570 + .006 * math.sin(u * 5 + v * 3) * (abs(u - .5) + abs(v - .5)) + .012 * max(0, u + v - 1.6)), 40, 40, p, "#dcc692", .0015)
    inkm = S.plain("Ink", "#33231a", .8)
    def words(t, x, y, size, f=(__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/georgiai.ttf")):
        q = bpy.data.curves.new("words", "FONT"); q.body, q.size, q.align_x = t, size, "CENTER"; q.font = bpy.data.fonts.load(f, check_existing=True); q.materials.append(inkm)
        o = bpy.data.objects.new("words", q); bpy.context.scene.collection.objects.link(o); o.location = (x, y, .5765); o.visible_shadow = False; return o
    words("Three Wishes", 0, .135, .034); [words(w, 0, .085 - i * .030, .0145) for i, w in enumerate(("The holder of the lamp may wish", "three times. No more, no refund,", "no wishing for more wishes.", "Each word counts. Think first.", "The shop is not responsible for"  , "gold, love, or sudden rain."))]
    words("X ____________", .025, -.150, .02)
    for i, (x, y) in enumerate(((.235, .02), (.262, .062), (.230, .098))):
        coin((x, y, .567), i)
    k = Clay((-.03, -.03, -.004), (.03, .03, .012), .0009, .004); k.ball((0, 0, 0), (.021, .021, .0055), "#a3271f").ball((.004, .002, .004), (.013, .013, .003), "#c23a2c", .002)                      # the wax seal
    for i in range(9):
        k.ball((math.cos(i * .7) * .019, math.sin(i * .7) * .019, 0), (.0052 + .002 * (i % 3), .005, .0045), "#a3271f", .004)
    k.mesh("seal", S.plain("Wax", "#a3271f", .3, 0, .3)).location = (-.108, -.158, .575)
    return c


def coin(at, seed=0, r=.022):
    o = L.lathe("coin", [(0, .0045), (r * .8, .0045), (r * .84, .0060), (r, .0058), (r, 0), (0, 0)], S.plain("Coin", "#c79a35", .3, 1.0, .3), at, 36, .0004, seed); return o


def studio():
    """Dark blue room: only the people and the thing count."""
    w = bpy.data.worlds.new("studio"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.010, .016, .034, 1)
    m = S.plain("Studio", "#1a2338", .85); L.sheet("backdrop", lambda u, v: ((u - .5) * 9, 1.6 + (.0 if v > .45 else -4.6 * (1 - v / .45) ** 1.0), 0 if v < .45 else (v - .45) * 8), 6, 30, m, "#1a2338", .01)
    L.area("warm", (-1.0, -1.5, 1.9), (0, 0, .8), 38, .5, (1, .78, .52), True); L.area("cold", (1.5, -.9, 1.5), (0, 0, .8), 20, .8, (.50, .66, 1), True); L.area("rim", (.7, 1.2, 1.9), (0, 0, .9), 46, .4, (.6, .74, 1), True); L.area("rim_warm", (-1.1, 1.1, 1.3), (0, 0, .9), 22, .4, (1, .66, .36), True); L.area("mirror", (-.3, -2.2, .1), (0, -.3, .7), 7, 1.6, (1, .86, .66), True)


def smoke(name, line, radii, colour="#8fc4ff", glow=1.6, n=70, thin=1.0):
    """A band of smoke along a line: many soft balls (cheap, looks like cotton in stop motion)."""
    P, R = L.bend(line, radii, max(2, n // max(1, len(line) - 1))); c = [Vector(p) for p in P]; lo = [min(p[i] for p in c) - .05 - max(R) for i in range(3)]; hi = [max(p[i] for p in c) + .05 + max(R) for i in range(3)]
    q = Clay(lo, hi, max(.0022, max(R) / 9), max(R) * .5); rnd = random.Random(7)
    for i, p in enumerate(c):
        for _ in range(2):
            q.ball(p + Vector([rnd.uniform(-.55, .55) * R[i] for _ in range(3)]), max(.004, R[i] * rnd.uniform(.45, .85)), colour, R[i] * .35)
    m = S.cloth("Smoke_" + colour, 300, 1.0); b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*rgb(colour), 1), glow; b.inputs["Subsurface Weight"].default_value = .5; b.inputs["Subsurface Scale"].default_value = .02
    b.inputs["Alpha"].default_value = thin; return q.mesh(name, m)


def mist(name, at, size, foot=.10, wide=.42, density=26.0, colour="#cfe0ff", glow=.0, freq=5.0, sway=.16):
    """Real smoke in a box `size` = (x, y, z) that stands on `at`: thin at the foot, wide above, it curls and rises. Move it with drift(name, t)."""
    o = bpy.data.objects.get(name)
    if o:
        return o
    o = L._ob(name, *_box8(), smooth=False); o.location, o.scale = at, size; m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; n = S.N(t); t.nodes.remove(t.nodes["Principled BSDF"]); o.data.materials.append(m)
    M_ = lambda op, a, b=None, c=None: _math(n, op, a, b, c); co = n.add("TexCoord").outputs["Object"]; p = n.add("SeparateXYZ"); n.link(co, p.inputs[0]); x, y, z = p.outputs                      # box: x, y -.5 .. .5; z 0 .. 1
    lift = n.add("Mapping"); lift.name = "lift"; asp = min(size); lift.inputs["Scale"].default_value = tuple(v / asp for v in size); n.link(co, lift.inputs["Vector"])
    def noise4(scale, detail, w):
        q = n.add("TexNoise", noise_dimensions="4D", i_Scale=scale, i_Detail=detail, i_Roughness=.58, i_Distortion=.9); q.name = w; n.link(lift.outputs[0], q.inputs["Vector"]); return q.outputs["Fac"]
    a1, a2 = noise4(freq * .32, 1, "w1"), noise4(freq, 5, "w2"); bend_ = M_("MULTIPLY", M_("SUBTRACT", a1, .5), M_("MULTIPLY", z, sway * 6)); cx = M_("SUBTRACT", x, bend_); r = M_("POWER", M_("ADD", M_("MULTIPLY", cx, cx), M_("MULTIPLY", y, y)), .5)
    R = M_("MULTIPLY_ADD", M_("POWER", z, .8), wide - foot, foot); body = M_("SUBTRACT", 1.0, M_("DIVIDE", r, R)); curl = n.add("MapRange", i_From_Min=.40, i_From_Max=.66, i_To_Min=0, i_To_Max=1); n.link(a2, curl.inputs["Value"])
    ends = M_("MULTIPLY", n_range(n, z, 0, .06), n_range(n, z, 1.0, .55)); d = M_("MULTIPLY", M_("MULTIPLY", M_("MAXIMUM", body, 0.0), curl.outputs[0]), M_("MULTIPLY", ends, density))
    v = n.add("VolumePrincipled"); v.inputs["Color"].default_value = (*rgb(colour), 1); v.inputs["Anisotropy"].default_value = .2; n.link(d, v.inputs["Density"])
    if glow:
        v.inputs["Emission Color"].default_value = (*rgb(colour), 1); n.link(M_("MULTIPLY", d, glow / density), v.inputs["Emission Strength"])
    n.link(v.outputs[0], t.nodes["Material Output"].inputs["Volume"]); c = bpy.context.scene.cycles; c.volume_bounces = 1
    if hasattr(c, "volume_biased"):
        c.volume_biased = True
    c.volume_step_rate = 1.5; o.hide_viewport = True; return o


def drift(name, t, speed=.35):
    """The smoke at second t."""
    q = bpy.data.objects[name].data.materials[0].node_tree.nodes; q["lift"].inputs["Location"].default_value.z = -t * speed; q["w1"].inputs["W"].default_value, q["w2"].inputs["W"].default_value = t * .22, t * .30


def _box8():
    return [(x, y, z) for z in (0, 1) for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def _math(n, op, a, b=None, c=None):
    q = n.add("Math", operation=op)
    for i, v in enumerate((a, b, c)):
        if v is not None:
            n.link(v, q.inputs[i]) if hasattr(v, "links") else setattr(q.inputs[i], "default_value", v)
    return q.outputs[0]


def n_range(n, v, a, b):
    q = n.add("MapRange", i_From_Min=a, i_From_Max=b, i_To_Min=0, i_To_Max=1); n.link(v, q.inputs["Value"]); return q.outputs[0]


_C = {}


def cut_lamp(t, at=(.1, -.15, .60), size=3.4):
    """The lamp cut open from the front; inside the smoke turns, rises and leaves through the spout."""
    if "lamp" not in _C:
        g = "#b98a3c"; c = Clay((-.17, -.08, -.01), (.18, .08, .13), .0016, .02)
        c.ball((0, 0, .052), (.070, .056, .042), g).limb((0, 0, .004), (0, 0, .022), .036, .020, g, .012).ball((0, 0, .004), (.038, .034, .006), g, .004)
        c.string([(.045, 0, .046), (.090, 0, .052), (.122, 0, .074), (.142, 0, .092)], [.026, .018, .0135, .0155], g, .018, 5).string([(-.050, 0, .064), (-.090, 0, .092), (-.128, 0, .080), (-.128, 0, .046), (-.095, 0, .034), (-.056, 0, .040)], [.008, .0075, .007, .007, .0075, .009], g, .008, 5)
        c.ball((0, 0, .094), (.030, .026, .014), g, .006).ball((0, 0, .112), .008, g, .006)
        dark = "#4a2f10"; c.ball((0, 0, .053), (.062, .049, .035), dark, .001, cut=True).string([(.045, 0, .046), (.090, 0, .052), (.122, 0, .074), (.146, 0, .097)], [.018, .0115, .0075, .0085], dark, .001, 5, cut=True)
        c.box((.02, -.062, .056), (.135, .050, .040), "#e0b25a", .0006, .001, cut=True)
        _C["lamp"] = c.mesh("lamp_cut", S.plain("Brass", "#c9963f", .26, 1.0, .25)); _C["lamp"].scale = (size,) * 3; _C["lamp"].location = at
        l = bpy.data.lights.new("inside", "POINT"); l.energy, l.color, l.shadow_soft_size = 1.2, (.45, .72, 1), .04; o = bpy.data.objects.new("inside", l); bpy.context.scene.collection.objects.link(o); o.location = Vector(at) + Vector((0, -.05, .06)) * size
    A = Vector(at); f = lambda x, y, z: tuple(A + Vector((x, y, z)) * size)
    if "stars" not in _C:
        mist("smoke_out", f(.146, 0, .094), (.55, .30, .62), .045, .40, 60, "#cfdcff", 1.6); mist("smoke_in", f(0, .004, .022), (.112 * size, .070 * size, .066 * size), .46, .46, 34, "#7fb4ff", 5.0, 4.0, .02); star = lambda r: [((r if i % 2 == 0 else r * .40) * math.sin(i * math.pi / 5), (r if i % 2 == 0 else r * .40) * math.cos(i * math.pi / 5)) for i in range(10)]
        _C["stars"] = [curve2d("wish", [star(.0052 * size * (.7 + .3 * (i % 3)))], S.plain("Wish_gold", "#ffcf5a", .4, glow=5), thick=.002) for i in range(9)]
    drift("smoke_out", t); drift("smoke_in", t, .2)
    for i, o in enumerate(_C["stars"]):                                                                 # the wishes rise like bubbles
        u = (t * .22 + i * .37) % 1; o.location = f(.044 * math.sin(i * 2.4 + t * .8) * (1 - .35 * u), -.030, .028 + .050 * u); o.rotation_euler.y = t * .8 + i; o.scale = (min(1, u * 6, (1 - u) * 6),) * 3


ICONS = {"heart": lambda r: [[(r * 1.0 * math.sin(a) ** 3, r * (.82 * math.cos(a) - .32 * math.cos(2 * a) - .13 * math.cos(3 * a) - .06 * math.cos(4 * a))) for a in [i * math.pi / 18 for i in range(36)]]],
         "coin": lambda r: [circle(r * .95, 28)[:-1], circle(r * .62, 24)[:-1]], "star": lambda r: [[((r * 1.1 if i % 2 == 0 else r * .48) * math.sin(i * math.pi / 5), (r * 1.1 if i % 2 == 0 else r * .48) * math.cos(i * math.pi / 5)) for i in range(10)]],
         "bolt": lambda r: [[(-.1 * r, r), (.5 * r, r), (.15 * r, .2 * r), (.6 * r, .2 * r), (-.35 * r, -r), (-.02 * r, -.12 * r), (-.55 * r, -.12 * r)]]}


def card(at, w, h, parent=None, title=None, bars=(), curve=None, axes=("", ""), face=None, dots=None):
    """A dark glass card that looks at the camera. bars: [(label, 0..1, colour)]; curve: function 0..1 -> 0..1 and how much of it is drawn."""
    root = bpy.data.objects.new("card", None); bpy.context.scene.collection.objects.link(root); root.location = at
    if parent:
        root.parent = parent
    cam = bpy.context.scene.camera; q = root.constraints.new("COPY_ROTATION"); q.target = cam
    r = .10 * min(w, h); pts = [p for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)) for p in circle(r, 6, cx, cy, math.radians(a), math.radians(a + 90))]
    rim = _plate("card_rim", [(x * (1 + .012 * h / w), y * 1.02) for x, y in pts], .001, S.plain("Card_rim", "#d8dfef", .5, glow=.9), (0, 0, -.002), (0, 0, 0), soft=0); rim.parent = root
    b = _plate("card_back", pts, .002, S.plain("Card", "#141b2c", .5, glow=.35), (0, 0, 0), (0, 0, 0), soft=0); b.parent = root
    def text(s, x, y, size, colour="#eef2fb", ax="LEFT"):
        c = bpy.data.curves.new("t", "FONT"); c.body, c.size, c.align_x, c.align_y = s, size, ax, "CENTER"; c.font = bpy.data.fonts.load((__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/seguisb.ttf"), check_existing=True); c.materials.append(S.plain("Txt_" + colour, colour, .5, glow=1.4)); o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); o.parent, o.location = root, (x, y, .004)
        return o
    y = h / 2 - (.16 if title else .02) * h; left = -w / 2 + .07 * w
    if face:                                                                                            # his living portrait: the same head, a flat relief
        hold = bpy.data.objects.new("portrait", None); bpy.context.scene.collection.objects.link(hold); hold.parent, hold.location, hold.rotation_euler = root, (-w / 2 + .245 * w, .035 * h, .012), (-math.pi / 2 + .24, 0, 0); k = .72 * h / .40; hold.scale = (k, k * .45, k); bpy.context.view_layer.update(); inv = face["head"]["root"].matrix_world.inverted()
        d = _plate("disc", circle(.40 * h, 48)[:-1], .001, S.plain("Disc", "#e9d3a0", .6, glow=.35), (-w / 2 + .245 * w, 0, .003), (0, 0, 0), soft=0); d.parent = root
        for o in face["head"]["root"].children_recursive:
            if o.type == "MESH" and "neck" not in o.name:
                c = o.copy(); bpy.context.scene.collection.objects.link(c); c.parent = hold; c.matrix_parent_inverse.identity(); c.matrix_local = inv @ o.matrix_world; c.visible_shadow = False
        left = -w / 2 + .50 * w
    if title:
        text(title, -w / 2 + .07 * w, y, .17 * h if bars else .10 * h); y -= .22 * h
    root["bars"] = []; made = {}
    for i, (lab, v, col) in enumerate(bars):
        yy = y - i * (.62 * h / max(1, len(bars))) - (.02 * h); x0, ww = -w / 2 + .42 * w, .50 * w
        if face:
            yy = h * (.27 - .27 * i); x0, ww = left + .10 * w, .34 * w; curve2d("icon_" + lab, ICONS[{"Luck": "heart", "Money": "coin"}.get(lab, "star")](.075 * h), S.plain("Bar_" + col, col, .5, glow=1.5), (left + .02 * w, yy, .006), (0, 0, 0), .001, soft=0, parent=root)
        else:
            text(lab, -w / 2 + .07 * w, yy, .145 * h, col)
        _plate("bar_back", [(0, -.045 * h), (ww, -.045 * h), (ww, .045 * h), (0, .045 * h)], .001, S.plain("Bar_back", "#2c3650", .5, glow=.5), (x0, yy, .003), (0, 0, 0), soft=0).parent = root
        o = _plate("bar_" + lab, [(0, -.045 * h), (ww, -.045 * h), (ww, .045 * h), (0, .045 * h)], .001, S.plain("Bar_" + col, col, .5, glow=1.5), (x0, yy, .005), (0, 0, 0), soft=0); o.parent = root; o.scale.x = max(.01, v); made[lab] = o
    if dots:                                                                                            # three wishes -> two wishes: groups of stars with an arrow between them
        for g, cnt in enumerate(dots):
            for i in range(3):
                on = i < cnt; o = curve2d("dot", ICONS["star"](.085 * h), S.plain("Star_on" if on else "Star_off", "#ffcf5a" if on else "#46506a", .5, glow=2.2 if on else .5), (w * (-.27 + .54 * g) + (i - 1) * .115 * w, 0, .006), (0, 0, 0), .001, soft=0, parent=root); made[f"dot{g}{i}"] = o
        curve2d("to", [[(-.05 * w, -.012 * h), (.02 * w, -.012 * h), (.02 * w, -.05 * h), (.055 * w, 0), (.02 * w, .05 * h), (.02 * w, .012 * h), (-.05 * w, .012 * h)]], S.plain("Txt_#eef2fb", "#eef2fb", .5, glow=1.4), (0, 0, .006), (0, 0, 0), .001, soft=0, parent=root)
    if curve:
        x0, y0, ww, hh = -w * .36, -h * .32, w * .74, h * .50; wh = S.plain("Txt_#eef2fb", "#eef2fb", .5, glow=1.4)
        for a, e in (((x0, y0), (x0 + ww, y0)), ((x0, y0), (x0, y0 + hh))):
            L.tube("axis", [(a[0], a[1], .004), ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2, .004), (e[0], e[1], .004)], .0045 * h, wh, 6, 2, root)
        text(axes[0], x0 + ww, y0 - .09 * h, .075 * h, ax="RIGHT"); text(axes[1], x0 + .02 * w, y0 + hh + .05 * h, .075 * h)
        c = bpy.data.curves.new("line", "CURVE"); c.dimensions = "3D"; sp = c.splines.new("POLY"); N = 60; sp.points.add(N); c.bevel_depth = .009 * h; c.materials.append(S.plain("Line", "#ff7d6b", .5, glow=2.2))
        for i in range(N + 1):
            sp.points[i].co = (x0 + ww * .95 * i / N, y0 + hh * .92 * curve(i / N), .006, 1)
        o = bpy.data.objects.new("line", c); bpy.context.scene.collection.objects.link(o); o.parent = root; made["line"] = c
    return root, made


def room(name="THREE WISHES"):
    """Style 23: the shop as a doll's room without a roof, on its street corner. Counter at (-.18, .18), seller behind it, customer in front. Take camera_iso()."""
    rnd = random.Random(3); trim = H.wall("#9a6a78", 44, loss=.35); wl = H.wall("#dd9438", 3, "#3a4668", .52, .5); plank = S.painted_wood("Plank", "#6d4527", "#8a5c36", .85, grain=(.8, 9, 9)); teal = S.painted_wood("Counter_paint", "#1c4f62", "#7d5230", .6, grain=(9, 9, .9)); top = S.painted_wood("Counter_top", "#c98a3e", "#7a4b28", .62, grain=(.8, 9, 9)); beam = S.painted_wood("Beam", "#4a2a18", "#7a5230", .7, grain=(9, 9, .8)); x0, x1, y0, y1, ht = -1.12, .96, -.98, 1.02, 1.26
    L.block("base", ((x0 + x1) / 2, (y0 + y1) / 2, -.13), (x1 - x0 + .20, y1 - y0 + .20, .23), trim, soft=.03, wonky=.006); L.block("step", (.42, y0 - .20, -.19), (.60, .24, .13), trim, soft=.02, wonky=.005)
    for i in range(12):
        for j in range(12):
            x, y = x0 + .10 + i * .172, y0 + .09 + j * .172; L.block("tile", (x, y, .0), (.166, .166, .03), S.plain(f"Tile{(i * 7 + j * 3) % 4}", ("#a8683f", "#94573a", "#b87a4c", "#9f6248")[(i * 7 + j * 3) % 4], .55, 0, .3), soft=.007, wonky=.002, step=9, seed=i + j * 12)
    L.block("wall_back", ((x0 + x1) / 2, y1, ht / 2), (x1 - x0 + .12, .11, ht), wl, soft=.015, wonky=.006); L.block("cap", ((x0 + x1) / 2, y1, ht + .02), (x1 - x0 + .18, .16, .06), trim, soft=.012, wonky=.004)
    L.block("wall_side", (x1, (y0 + y1) / 2, ht / 2), (.11, y1 - y0, ht), wl, soft=.015, wonky=.006); L.block("cap", (x1, (y0 + y1) / 2, ht + .02), (.16, y1 - y0 + .06, .06), trim, soft=.012, wonky=.004)
    n = 7
    for i in range(n):
        L.block("board", (-.18 - .55 + (i + .5) * 1.10 / n, .02, .265), (1.10 / n - .006, .03, .53), teal, soft=.006, wonky=.003, seed=i)
    L.block("counter", (-.18, .19, .26), (1.08, .30, .50), teal, soft=.01, wonky=.004); L.block("counter_top", (-.18, .18, .545), (1.18, .42, .036), top, soft=.010, wonky=.004)
    H.goods(-.98, .32, y1 - .15, (.62, .84, 1.04), 6, plank, 1.35)
    L.arch("door", (.64, y1 - .07, 0), .40, .92, .05, S.painted_wood("Door", "#3a2a3a", "#6b4526", .5, grain=(4, 4, .6)), "-Y", .35); L.arch("frame", (.64, y1 - .08, 0), .50, .98, .07, beam, "-Y", .35, .05); L.lathe("knob", [(0, 0), (.016, .004), (.012, .02), (0, .026)], S.plain("Coin", "#c79a35", .3, 1.0, .3), (.52, y1 - .11, .45), 16, 0)
    L.arch("glass", (x1 - .065, .32, .46), .40, .48, .03, S.plain("Window_warm", "#ff9a3a", .5, glow=1.1), "-X", .45); L.arch("frame", (x1 - .07, .32, .44), .50, .56, .06, beam, "-X", .45, .05)
    for g in (-.07, .07):
        L.block("bar", (x1 - .085, .32 + g, .68), (.012, .014, .44), beam, soft=.002, wonky=0, step=9)
    c = L.lathe("clock", [(0, .02), (.085, .02), (.092, .03), (.10, 0), (0, 0)], S.plain("Clock_face", "#efe2c2", .5), (x1 - .06, -.22, .92), 34, 0); c.rotation_euler = (0, -math.pi / 2, 0)
    for a, l in ((60, .055), (-20, .038)):
        L.block("hand", (x1 - .095, -.22 + math.sin(math.radians(a)) * l / 2, .92 + math.cos(math.radians(a)) * l / 2), (.004, .008, l), S.plain("Iron", "#22201f", .5), (math.degrees(-math.radians(a)), 0, 0), soft=0, wonky=0, step=9)
    for y, z, w, h in ((-.62, .86, .22, .26), (-.62, .54, .17, .14)):                                      # framed pictures on the side wall
        L.block("picture", (x1 - .062, y, z), (.022, w, h), beam, soft=.004, wonky=.002, step=9); L.block("picture_in", (x1 - .074, y, z), (.006, w - .05, h - .05), S.paper("Sepia", "#cdb283", .5), soft=0, wonky=0, step=9); L.lathe("moon", [(0, .003), (.035, .003), (.035, 0), (0, 0)], S.paper("Moon", "#7a5a38", .5), (x1 - .077, y, z), 20, 0).rotation_euler = (0, -math.pi / 2, 0)
    for x, y, c, q in ((.44, -.16, "#3f6f86", 0), (.70, -.02, "#a5482f", 1), (.70, -.72, "#3f6f86", 2)):
        H.stool(x, y, .31, c, .095, q)
    L.sheet("rug", lambda u, v: (.02 + (u - .5) * .80, -.60 + (v - .5) * .48, .021 + .003 * noise.noise(Vector((u * 6, v * 6, 2)))), 60, 40, S.cloth("Wool", 420, .3), lambda u, v: "#e0b65c" if min(u, 1 - u) < .05 or min(v, 1 - v) < .08 or abs(abs(u - .5) + abs(v - .5) * .8 - .28) < .02 else ("#8a2430" if abs(u - .5) + abs(v - .5) * .8 < .28 else "#a8323a"), .006)
    for x, a in ((.22, 200), (-.06, 20), (-.62, 160)):
        L.brass_lamp((x, .20, .566), a, .9, "lamp_for_sale")
    L.lathe("pot", [(0, 0), (.08, 0), (.115, .08), (.11, .19), (.075, .25), (.082, .28), (.066, .28)], S.plain("Glaze_big", "#3f6a80", .35, 0, .35), (-.92, .72, .015), 36, .006); L.lathe("pot", [(0, 0), (.07, 0), (.10, .07), (.095, .15), (.065, .20), (.072, .22), (.058, .22)], S.plain("Terra", "#a0572e", .75, 0, .4), (-.90, .42, .015), 36, .006)
    # the street corner: cobbles, a table with goods under the striped cloth, a board with the name, a lantern
    before = set(bpy.data.objects); g = L.stones(-3.4, 3.2, -4.6, 3.4, .150, .036, .017); g.location.z = -.225; tx, ty, tz = -.62, -1.62, -.225
    for i in range(6):
        L.block("board", (tx - .44 + (i + .5) * .147, ty - .17, tz + .20), (.141, .025, .40), teal, soft=.006, wonky=.003, seed=60 + i)
    L.block("stand", (tx, ty, tz + .20), (.86, .34, .38), beam, soft=.008); L.block("stand_top", (tx, ty, tz + .41), (.98, .44, .034), top, soft=.01, wonky=.004)
    for i, (dx, dy, c, h) in enumerate(((-.36, .05, "#8a4526", .19), (-.24, -.06, "#b7812f", .15), (-.11, .06, "#2f6a63", .21), (.03, -.05, "#5a4478", .15), (.17, .06, "#cdb98c", .18))):
        r = h * .34; L.lathe("jar", [(0, 0), (r * .8, 0), (r, h * .15), (r, h * .62), (r * .62, h * .82), (r * .70, h), (0, h)], S.plain(f"Glaze_{c}", c, .28, 0, .25), (tx + dx, ty + dy, tz + .425), 30, .002, i); L.lathe("cork", [(0, .02), (r * .5, .018), (r * .6, 0), (0, 0)], S.plain("Cork", "#a37a4c", .9, 0, .6), (tx + dx, ty + dy, tz + .425 + h), 18, .001)
    L.brass_lamp((tx + .34, ty - .02, tz + .427), 200, .95, "lamp_for_sale")
    s = L.sign(name, (-1.42, -1.70, tz + .27), .118, S.painted_wood("Sign_board", "#ecd9ab", "#7a4b28", -.10, grain=(.8, 9, 9)), S.plain("Letters_dark", "#1c2a3c", .6), font=(__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/impact.ttf"), deep=.002, w=.78, h=.20); s.rotation_euler.x = math.radians(-14)
    for x in (-.30, .30):
        L.block("foot", (x, .05, -.09), (.03, .03, .34), beam, (16, 0, 0), soft=.004, parent=s)
    hold = bpy.data.objects.new("market", None); bpy.context.scene.collection.objects.link(hold); hold.location = (tx - .05, ty + .24, tz - .64); H.awning(-.52, .62, 0, .52, 1.66, .20, parent=hold)
    for x in (-.48, .48):
        for y, h in ((.20, 1.0), (-.24, .82)):
            L.tube("pole", [(tx + x, ty + y, tz), (tx + x, ty + y, tz + h * .5), (tx + x, ty + y, tz + h)], [.014, .013, .013], beam)
    lx, ly = -1.62, -.92; L.tube("lantern_post", [(lx, ly, tz), (lx + .01, ly, tz + .45), (lx, ly, tz + .86)], [.026, .018, .016], S.plain("Iron", "#22201f", .5)); H.tin_lamp((lx, ly, tz + .84), .02, .075, 2.2)
    L.lathe("barrel", [(0, 0), (.11, 0), (.135, .12), (.135, .20), (.11, .32), (.10, .32), (.10, .29), (0, .29)], plank, (-.98, -2.32, tz), 36, .004); L.lathe("pot", [(0, 0), (.07, 0), (.10, .07), (.095, .15), (.065, .20), (.072, .22), (.058, .22)], S.plain("Terra", "#a0572e", .75, 0, .4), (-1.20, -2.42, tz), 36, .006)
    L.block("far", (0, 0, -.45), (40, 40, .3), S.plain("Far", "#2c2550", .9), soft=0, wonky=0, step=99); H.stool(-.42, -2.18, .28, "#a5482f", .10, 3)
    for o in [o for o in bpy.data.objects if o.name.startswith(("stool_top", "leg", "ring")) and _low(o)]:
        o.location.z += tz
    bpy.context.view_layer.update(); stall = bpy.data.objects.new("stall", None); bpy.context.scene.collection.objects.link(stall); at = Vector((tx, ty, tz))       # the stall in front is nearer: bigger, it fills the corner
    for o in set(bpy.data.objects) - before - {g, stall}:
        if o.parent is None and not o.name.startswith(("far", "lantern")) and (o.name.startswith("market") or o.type != "MESH" or min((o.matrix_world @ Vector(c)).y for c in o.bound_box) < -1.25):
            o.parent = stall; o.matrix_parent_inverse = Matrix.Translation(-at)
    stall.location, stall.scale = at + Vector((-.10, -.16, 0)), (1.34,) * 3
    for i, (x, w, h, col) in enumerate(((-2.55, 1.5, 2.2, "#7a5a8e"), (-.85, 1.7, 2.7, "#6d5f9e"), (1.0, 1.7, 2.3, "#8a5f86"), (2.8, 1.6, 2.8, "#5f5a94"))):
        L.house(x, 1, w, h, col, 21 + i, front=2.35, lit=(2,) if i % 2 else (3,), storeys=2)
    w = bpy.data.worlds.new("iso"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.20, .16, .42, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.7
    L.area("sun", (-2.4, -2.8, 3.2), (0, 0, .3), 300, .5, (1, .74, .46)); L.area("sky", (2.4, -3.2, 3.0), (0, -.8, .2), 130, 2.2, (.56, .52, 1)); l = H.tin_lamp((-.18, .20, 1.24), .0, .10, 7)


def _low(o):
    p = o.matrix_basis @ Vector(o.data.vertices[0].co); return p.y < -1.7


def iso_at(u, v, near=3.0, look=(-.02, -.22, .50)):
    """A place in the picture of camera_iso(): u right, v up from the middle, in metres."""
    return tuple(Vector(look) + Vector((.778, -.628, 0)) * u + Vector((.375, .465, .803)) * v - Vector((.505, .626, -.596)) * near)


def iso_uv(p, up=0.0, look=(-.02, -.22, .50)):
    """Where a place of the room stands in the picture of camera_iso(): (u, v)."""
    d = Vector(p) - Vector(look); return d.dot(Vector((.778, -.628, 0))), d.dot(Vector((.375, .465, .803))) + up


def pointer(a, b):
    """A thin light line from a card to a person; a, b = (u, v)."""
    p, q = Vector(iso_at(*a)), Vector(iso_at(*b)); return L.tube("pointer", [p, (p + q) / 2, q], .006, S.plain("Txt_#eef2fb", "#eef2fb", .5, glow=1.4), 6, 2)


def camera_iso(quick=True, out=None, width=2.86, look=(-.02, -.22, .50), size=(1080, 1920)):
    c = L.camera((-5, -6.2, 6.3), look, 50, quick=quick, out=out, size=size); c.data.type, c.data.ortho_scale = "ORTHO", width * size[1] / size[0]
    return c


def board():
    """Style 25: the dark paper the icons lie on, seen from the front."""
    L.block("board", (0, .06, 0), (4, .05, 6), S.paper("Navy", "#1a1c33", .6), soft=0, wonky=0, step=99); w = bpy.data.worlds.new("board"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.30, .32, .38, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
    L.area("lamp", (-.9, -2.2, 1.5), (0, 0, 0), 92, .16, (1, .90, .76)); L.area("fill", (.8, -2.6, -.6), (0, 0, 0), 26, 1.2, (.85, .88, 1))


_A = {}


def arrow(name, a, b, k=1.0, bow=.12):
    """A dashed way from a to b (x, z) that grows with k = 0..1."""
    if name not in _A:
        m = S.paper("Arrow_paper", "#f1e7cf", .6); A, B = Vector(a), Vector(b); n = Vector((-(B - A).y, (B - A).x)).normalized() * bow; pts = [A * (1 - t) ** 2 + (A * .5 + B * .5 + n * 2) * 2 * t * (1 - t) + B * t * t for t in np.linspace(0, 1, 23)]; out = []
        for i in range(0, 21, 2):
            d = (pts[i + 1] - pts[i]); o = _plate("dash", [(-.004, -.006), (d.length + .002, -.006), (d.length + .002, .006), (-.004, .006)], .003, m, (pts[i].x, .02, pts[i].y), (90, -math.degrees(math.atan2(d.y, d.x)), 0), soft=.001); out.append((o, i / 22))
        d = pts[-1] - pts[-2]; out.append((_plate("head", [(.030, 0), (-.012, .024), (-.004, 0), (-.012, -.024)], .004, m, (pts[-1].x, .016, pts[-1].y), (90, -math.degrees(math.atan2(d.y, d.x)), 0), soft=.001), .97)); _A[name] = out
    for o, t in _A[name]:
        o.hide_render = k < t + .02
