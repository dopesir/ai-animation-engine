"""3 LOOK INSIDE A THING: one thing, very big, comes apart into its layers in front of a dark room; the people behind it only look. What makes it: the thing is the star (a third of the picture),
every layer is a different material, thin dashed lines show where it belongs, both faces are lit by it, and INSIDE lies the surprise of the story.
Story: a daughter brings her father's watch that stands still. Between the wheels sticks a letter for her."""
import math
import bpy
import bodies as B
import place as L
import sets as X
import shop as H
import stuff as S
from clay import Clay
from crowd import CROWD
from stage import act, mix

CAST = {"lady": ("Lady", *CROWD["lady"]), "watchmaker": ("Watchmaker", *CROWD["watchmaker"])}
W = {}
LAYERS = {}                                                                 # name -> (object, height when closed, height when open)


def gear(name, r, teeth, mat, at, parent, hole=.18, arms=5):
    a = [2 * math.pi * i / (teeth * 4) for i in range(teeth * 4)]; loops = [[(math.cos(x) * r * (1.0 if i % 4 in (1, 2) else .86), math.sin(x) * r * (1.0 if i % 4 in (1, 2) else .86)) for i, x in enumerate(a)], X.circle(r * hole, 20)[:-1]]
    if arms:                                                                # windows between the spokes
        for k in range(arms):
            b0, b1 = 2 * math.pi * k / arms + .22, 2 * math.pi * (k + 1) / arms - .22; c = [b0 + (b1 - b0) * i / 8 for i in range(9)]; loops.append([(math.cos(x) * r * .72, math.sin(x) * r * .72) for x in c] + [(math.cos(x) * r * .34, math.sin(x) * r * .34) for x in c[::-1]])
    return H.curve2d(name, loops, mat, at, (0, 0, 0), .0035, soft=.0006, parent=parent)


def watch():
    root = bpy.data.objects.new("watch", None); bpy.context.scene.collection.objects.link(root); gold, brass, steel = S.plain("Gold_case", "#d8a03c", .24, 1.0, .15), S.plain("Brass_w", "#b98a44", .32, 1.0, .1), S.plain("Steel", "#aab4c2", .25, 1.0, .1); R = .100

    def layer(n, shut, open_):
        e = bpy.data.objects.new("layer_" + n, None); bpy.context.scene.collection.objects.link(e); e.parent = root; LAYERS[n] = (e, shut, open_); return e
    e = layer("case", 0, 0); L.lathe("case", [(0, 0), (R * .7, .001), (R, .010), (R * 1.03, .024), (R * .985, .034), (R * .94, .034), (R * .95, .022), (R * .90, .012), (0, .010)], gold, n=72, dents=.0004, parent=e)
    L.lathe("crown", [(0, 0), (.011, 0), (.013, .006), (.013, .016), (.008, .020), (0, .021)], gold, (0, R * 1.02, .020), 24, 0, parent=e).rotation_euler.x = -math.pi / 2
    L.tube("bow", [(math.cos(a) * .022, R * 1.02 + .034 + math.sin(a) * .020, .020) for a in [i * math.pi / 8 for i in range(17)]], [.0036] * 17, gold, 10, 3, e); L.tube("chain", [(.0, R * 1.02 + .054, .020), (.05, R + .10, .015), (.12, R + .10, -.01), (.19, R + .05, -.03)], [.0045] * 4, gold, 8, 8, e)
    e = layer("plate", .012, .052); L.lathe("plate", [(0, 0), (R * .88, 0), (R * .90, .003), (R * .88, .005), (0, .005)], brass, n=64, dents=.0003, parent=e); W["g"] = [gear("wheel", .044, 26, brass, (-.030, .022, .010), e), gear("wheel", .031, 20, steel, (.040, .030, .013), e, arms=4), gear("wheel", .022, 14, brass, (.022, -.026, .010), e, arms=3), gear("balance", .036, 40, steel, (-.026, -.044, .014), e, arms=3)]
    for x, y in ((-.030, .022), (.040, .030), (.022, -.026), (-.026, -.044)):
        L.lathe("ruby", [(0, 0), (.0065, 0), (.0060, .004), (0, .005)], S.plain("Ruby", "#c22a4a", .12, 0, 0, .15), (x, y, .016), 18, 0, parent=e)
    e = layer("spring", .020, .098); n = 90; L.tube("spring", [(math.cos(i * .36) * (.008 + .00040 * i), math.sin(i * .36) * (.008 + .00040 * i), .004) for i in range(n)], [.0011] * n, S.plain("Blue_steel", "#3f6fc0", .2, 1.0), 6, 1, e)
    e = layer("letter", .024, .148); p = S.paper("Letter", "#efe0b8", .8); o = L.sheet("letter", lambda u, v: ((u - .5) * .118, (v - .5) * .082, .006 * abs(math.sin((u - .5) * 6.0)) + .002 * math.sin(v * 8)), 24, 12, p, "#efe0b8", .0010, parent=e)
    X.write_on(o, ("For my daughter", "I stopped the watch", "so that you open it."), .0104, lambda x, y: .0012 + .006 * abs(math.sin(x / .118 * 6.0)) + .002 * math.sin((y / .082 + .5) * 8), .018)
    e = layer("dial", .034, .205); L.lathe("dial", [(0, 0), (R * .88, 0), (R * .89, .0015), (R * .87, .003), (0, .003)], S.plain("Dial", "#f4ecd8", .35), n=64, dents=0, parent=e); ink = S.plain("Dial_ink", "#1d2230", .5)
    for i in range(60):
        a = i * math.pi / 30; l = .009 if i % 5 == 0 else .0035; r = R * .80; L.block("tick", (math.sin(a) * r, math.cos(a) * r, .0036), (.0022 if i % 5 == 0 else .0008, l, .0006), ink, (0, 0, -math.degrees(a)), 0, 0, 9, parent=e)
    for i, t in enumerate(("XII", "III", "VI", "IX")):
        c = bpy.data.curves.new("num", "FONT"); c.body, c.size, c.align_x, c.align_y = t, .021, "CENTER", "CENTER"; c.font = bpy.data.fonts.load((__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/georgiab.ttf"), check_existing=True); c.materials.append(ink); q = bpy.data.objects.new("num", c); bpy.context.scene.collection.objects.link(q); q.parent = e; a = i * math.pi / 2; q.location = (math.sin(a) * .062, math.cos(a) * .062, .0036)
    for a, l, w in ((128, .040, .0034), (-62, .060, .0024)):
        L.block("hand", (math.sin(math.radians(a)) * l * .42, math.cos(math.radians(a)) * l * .42, .0065), (w, l, .0012), S.plain("Blue_steel", "#3f6fc0", .2, 1.0), (0, 0, -a), .0005, 0, 9, parent=e)
    L.lathe("pin", [(0, 0), (.004, 0), (.004, .004), (0, .005)], gold, (0, 0, .005), 14, 0, parent=e)
    e = layer("glass", .040, .250); g = S.lens(); L.lathe("glass", [(R * .92, 0), (R * .80, .007), (R * .45, .013), (0, .015)], g, n=64, dents=0, parent=e).visible_shadow = False; L.lathe("ring", [(R * .92, -.002), (R * 1.0, -.002), (R * 1.01, .004), (R * .95, .006), (R * .92, .003)], gold, n=72, dents=.0003, parent=e)
    dash = S.plain("Dash", "#f3e6c4", .5, glow=1.2); W["dash"] = [(L.block("dash", (s * R * 1.0, 0, .040 + i * .0095), (.0010, .0010, .0052), dash, soft=0, wonky=0, step=9, parent=root), .040 + i * .0095) for s in (-1, 1) for i in range(35)]
    return root


def open_watch(k, t, at, size, turn=0.0, out=0.0):
    r = W["watch"]; r.location, r.scale, r.rotation_euler = at, (size,) * 3, (math.radians(34), math.radians(-4), math.radians(turn)); e = k * k * (3 - 2 * k)
    for n, (o, a, b) in LAYERS.items():
        o.location.z = a + (b * 1.55 - a) * e
    l = LAYERS["letter"][0]; l.location.x, l.location.y = .012 * out, -.105 * out; l.location.z += .03 * out; l.rotation_euler = (.10 * e + .62 * out, 0, -.22 * e + .14 * out); l.scale = (1 + .45 * out,) * 3; LAYERS["glass"][0].rotation_euler.x = -.10 * e
    for i, g in enumerate(W["g"]):
        g.rotation_euler.z = 0 if k < .9 else .0
    for d, z in W["dash"]:
        d.hide_render = z > .034 + e * .35 or e < .08


def build():
    X.studio(); a, b = B.person(*CAST["lady"]), B.person(*CAST["watchmaker"])
    for p, x, z, turn in ((a, -.225, .02, 20), (b, .255, .06, -20)):
        p["root"].location, p["root"].scale, p["root"].rotation_euler.z = (x, .40, z), (1.20,) * 3, math.radians(turn)
    W["watch"] = watch(); L.area("on_faces", (0, -.55, .55), (0, .3, 1.15), 5, .35, (1, .80, .52)); return {"lady": a, "watchmaker": b}


def pose(t, V, who):
    q = [V.line(i) for i in range(4)]; a, b = who["lady"], who["watchmaker"]; k = mix(t, (q[0].end - .1, 0.0), (q[2].start, .86), (q[2].end, .86), (q[3].start, 1.0)); C = (0, -.42, .235 + .008 * math.sin(t * 1.6)); open_watch(k, t, C, 1.62, 7 * math.sin(t * .6), mix(t, (q[3].start - .1, 0.0), (q[3].start + .5, 1.0))); thing = (0, -.42, .62)
    act(a, "lady", t, V, feel="sad" if t < q[2].start - .1 else ("doubt" if t < q[3].start + .3 else "surprised"), was="calm" if t < q[2].start - .1 else ("sad" if t < q[3].start + .3 else "doubt"), since=0 if t < q[2].start - .1 else (q[2].start - .1 if t < q[3].start + .3 else q[3].start + .3), at=thing if V.says(t) != "lady" else b, lean=10, show=.5)
    act(b, "watchmaker", t, V, feel="doubt" if t < q[3].start - .1 else "happy", was="doubt", since=q[3].start - .1 if t > q[3].start - .1 else None, at=thing if V.says(t) != "watchmaker" else (a if t > q[3].start else thing), lean=12, show=.5)
    hand = mix(t, (q[3].start - .3, 0.0), (q[3].start + .3, 1.0)); B.reach(a, "L", (-.40, .02, .60), palm="in", out=.3); B.reach(a, "R", (-.13 - .04 * hand, .02, .62 + .20 * hand), palm="in", out=.2); B.reach(b, "R", (.44, .02, .62), palm="in", out=.3); B.reach(b, "L", (.24, -.16, .70 + .04 * hand), palm="up", out=.2)
    B.fingers(a, "R", .35); B.fingers(a, "L", .3); B.fingers(b, "L", .25, .5); B.fingers(b, "R", .4)


def shots(V):
    return [(0, dict(at=(0, -2.45, 1.0), look=(0, 0, .775), lens=52, focus=(0, -.25, .9), blur=4.5, to=((0, -2.32, 1.0), (0, 0, .775))))]
