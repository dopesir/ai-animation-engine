"""22 TOY FIGURES: jointed wooden toys in the world of a child's room. What makes it: you always see the WHOLE toy (balls in the joints, wheels, pegs), giant everyday things round it tell how small it is,
daylight from a window. The toys take their world completely seriously; that is the joke.
Story: the captain sees a storm. The sailor knows that the sea is a carpet."""
import math
import bpy
from mathutils import Vector
import bodies as B
import place as L
import sets as X
import shop as H
import stuff as S
from clay import Clay
from crowd import CROWD
from stage import act, mix

toy = lambda k: (CROWD[k][0], {**CROWD[k][1], "toy": True})
CAST = {"captain": ("Captain", *toy("captain")), "sailor": ("Sailor", *toy("sailor"))}
W = {}


def ship():
    root = bpy.data.objects.new("ship", None); bpy.context.scene.collection.objects.link(root); wood, brass = S.skin("Toy_wood"), S.plain("Gold_soft", "#d6ab55", .35, .55)
    c = Clay((-.66, -.30, .04), (.70, .30, .52), .0062, .03); c.ball((0, 0, .42), (.62, .235, .34), "#d23f30").limb((.30, 0, .36), (.60, 0, .47), .085, .030, "#d23f30", .05); c.ball((0, 0, .47), (.70, .30, .155), "#f2ead6", .03, paint=True)
    c.box((-.02, 0, .52), (.70, .4, .12), None, .004, .003, cut=True); c.ball((0, 0, .44), (.565, .190, .075), "#caa06a", .001, cut=True)
    for i in range(3):
        c.ball((-.26 + i * .24, -.232, .315), (.036, .030, .036), "#2f5f9a", .002, cut=True)
    c.mesh("hull", wood, root); deck = S.painted_wood("Deck", "#d9b07a", "#b98a50", .2, grain=(.8, 9, 9))
    for i in range(5):
        L.block("deck", (-.01, -.12 + i * .06, .378), (1.02 - .10 * abs(i - 2), .057, .018), deck, soft=.003, wonky=.001, parent=root)
    for i in range(3):
        o = L.lathe("porthole", [(.026, 0), (.036, 0), (.036, .010), (.026, .010), (.026, 0)], brass, (-.26 + i * .24, -.215, .315), 28, 0, parent=root); o.rotation_euler.x = math.pi / 2
    L.tube("mast", [(-.02, .10, .37), (-.02, .10, .95), (-.02, .10, 1.60)], [.020, .017, .013], deck, 14, 4, root); L.tube("yard", [(-.36, .09, 1.46), (0, .08, 1.47), (.32, .09, 1.46)], [.010, .012, .010], deck, 12, 4, root)
    L.sheet("sail", lambda u, v: (-.02 + (u - .5) * .62 * (1 - .10 * v), .075 - .085 * math.sin(math.pi * v) * math.sin(math.pi * min(1, max(0, u))) ** .5, 1.45 - v * .50), 40, 24, S.cloth("Sail", 700, .2), lambda u, v: "#d23f30" if .38 < v < .60 else "#f4ecd8", .006, parent=root)
    L.sheet("flag", lambda u, v: (-.02 + u * .17, .10 + .012 * math.sin(u * 7), 1.585 - v * .09 - .02 * u), 16, 8, S.cloth("Sail", 700, .2), lambda u, v: "#2f5f9a", .004, parent=root)
    for x in (-.34, .34):                                                   # it is a toy: it has wheels
        for y in (-.225, .225):
            o = L.lathe("wheel", [(0, -.016), (.075, -.016), (.082, -.008), (.082, .008), (.075, .016), (.03, .016), (.026, .022), (0, .023)], wood, (x, y, .092), 40, .0006, parent=root, col="#e8b23c" if x < 0 else "#3a9a92"); o.rotation_euler.x = math.pi / 2 * (1 if y < 0 else -1)
    L.tube("post", [(.02, -.10, .38), (.02, -.10, .50), (.02, -.10, .58)], [.012] * 3, deck, 10, 3, root); w = bpy.data.objects.new("helm", None); bpy.context.scene.collection.objects.link(w); w.parent, w.location = root, (.02, -.125, .60); W["helm"] = w
    L.tube("helm_ring", [(math.cos(a) * .060, 0, math.sin(a) * .060) for a in [i * math.pi / 10 for i in range(21)]], [.0075] * 21, deck, 8, 2, w)
    for i in range(6):
        a = i * math.pi / 3; L.tube("spoke", [(0, 0, 0), (math.cos(a) * .05, 0, math.sin(a) * .05), (math.cos(a) * .088, 0, math.sin(a) * .088)], [.005, .005, .007], deck, 8, 2, w)
    return root


def cube(at, letter, colour, size=.21, turn=0):
    b = L.block("cube", at, (size,) * 3, S.painted_wood("Cube_wood", "#e3c08c", "#b98a50", .15), (0, 0, turn), .012, .001); m = S.plain("Cube_" + colour, colour, .45)
    for rot, p in (((0, 0, 0), (0, -size / 2, 0)), ((0, 0, math.pi / 2), (size / 2, 0, 0)), ((0, 0, -math.pi / 2), (-size / 2, 0, 0))):
        e = bpy.data.objects.new("side", None); bpy.context.scene.collection.objects.link(e); e.parent, e.rotation_euler, e.location = b, rot, p
        for s in (-1, 1):
            L.block("edge", (0, -.002, s * size * .42), (size * .92, .008, size * .07), m, soft=.002, wonky=0, step=9, parent=e); L.block("edge", (s * size * .42, -.002, 0), (size * .07, .008, size * .92), m, soft=.002, wonky=0, step=9, parent=e)
        c = bpy.data.curves.new("letter", "FONT"); c.body, c.size, c.align_x, c.align_y, c.extrude = letter, size * .72, "CENTER", "CENTER", .003; c.font = bpy.data.fonts.load((__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/ariblk.ttf"), check_existing=True); c.materials.append(m); o = bpy.data.objects.new("letter", c); bpy.context.scene.collection.objects.link(o); o.parent, o.location, o.rotation_euler = e, (0, -.004, 0), (math.pi / 2, 0, 0)
    return b


def build():
    wv = lambda u, v: "#f2ead6" if ((v * 15 + .32 * abs(math.sin(u * 30 + math.pi / 2 * (int(v * 15) % 2)))) % 1) < .20 else ("#2f7fa8" if int(v * 15) % 2 else "#2a6f98")
    L.sheet("carpet", lambda u, v: ((u - .5) * 2.5, -1.35 + v * 2.05, .012 + .010 * math.sin(u * 13) * math.sin(v * 9)), 150, 130, S.cloth("Carpet", 420, .9), wv, .016)
    fl = S.painted_wood("Floor", "#b57c45", "#8a5a30", .2, grain=(.8, 9, 9))
    for i in range(14):
        L.block("floor", (0, -2.0 + i * .22, -.02), (4, .215, .03), fl, soft=.004, wonky=.001, step=.4, seed=i)
    wall = S.paper("Wallpaper", "#a9d0c9", .4); L.block("wall", (0, 1.02, 1.3), (4.4, .05, 2.6), wall, soft=0, wonky=0, step=99); st = S.paper("Wall_stripe", "#8dbcb6", .4)
    for i in range(16):
        L.block("stripe", (-1.75 + i * .23, .990, 1.3), (.085, .008, 2.6), st, soft=0, wonky=0, step=99)
    L.block("skirting", (0, .975, .12), (4.4, .05, .24), S.painted_wood("Skirting", "#f4efe2", "#b98a50", .10), soft=.012, wonky=.001); L.block("socket", (.60, .945, .42), (.17, .02, .17), S.plain("Socket", "#f6f2e8", .3), soft=.02, wonky=0)
    for x in (.57, .63):
        X._plate("hole", X.circle(.011, 16)[:-1], .004, S.plain("Hole", "#1c1a18", .8), (x, .930, .42), soft=0)
    [cube((-.58 + dx, .62, z), n, c, .25, a) for dx, z, n, c, a in ((0, .145, "C", "#3f8f5a", 14), (.02, .395, "B", "#2f5f9a", -9), (-.01, .645, "A", "#d23f30", 11), (.02, .895, "S", "#e8a33c", -6))]; cube((.70, .30, .135), "D", "#3f8f5a", turn=-20)
    p = Clay((-.06, -.06, -.02), (.06, .06, 1.62), .0045, .006); p.limb((0, 0, .16), (0, 0, 1.45), .044, .044, "#e8b23c").limb((0, 0, .16), (0, 0, .02), .044, .010, "#e3c08c", .003).ball((0, 0, .025), (.014, .014, .03), "#2b2b30").limb((0, 0, 1.44), (0, 0, 1.50), .047, .047, "#b9bcc4", .002).limb((0, 0, 1.50), (0, 0, 1.56), .044, .040, "#e07a86", .002)
    q = p.mesh("pencil", S.skin("Toy_wood")); q.location, q.rotation_euler = (.50, .78, .03), (math.radians(-9), math.radians(15), 0)
    L.lathe("ball", [(0, 0), (.055, .010), (.098, .055), (.112, .112), (.098, .168), (.055, .214), (0, .224)], S.plain("Ball", "#d23f30", .25), (-.60, -.42, .02), 40, 0)
    w = bpy.data.worlds.new("day"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .74, .95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .42
    L.area("sun", (-1.9, -1.7, 2.6), (0, .1, .6), 120, .28, (1, .86, .62)); L.area("soft", (1.2, -2.6, 1.6), (0, 0, .8), 26, 1.6, (.86, .90, 1)); L.area("edge", (1.3, .7, 2.0), (0, 0, 1.0), 22, .4, (1, .90, .74))
    W["ship"] = ship(); a, b = B.person(*CAST["captain"]), B.person(*CAST["sailor"])
    for p, x, y, turn in ((a, .235, .015, -20), (b, -.265, .015, 20)):
        p["root"].parent = W["ship"]; p["root"].location, p["root"].scale, p["root"].rotation_euler.z = (x, y, .372), (.84,) * 3, math.radians(turn)
    return {"captain": a, "sailor": b}


def pose(t, V, who):
    q = [V.line(i) for i in range(4)]; a, b, s = who["captain"], who["sailor"], W["ship"]; wild = mix(t, (0, .25), (q[0].start, 1.0), (q[1].start, .15), (q[2].start - .2, .15), (q[2].start + .1, 1.0), (V.total, .8)); s.rotation_euler = (.018 * wild * math.sin(t * 4.1), .055 * wild * math.sin(t * 3.0), 0); s.location = (.012 * math.sin(t * 1.5), 0, abs(.055 * wild * math.sin(t * 3.0)) * .30); W["helm"].rotation_euler.y = .9 * math.sin(t * 3.0) * wild
    bpy.context.view_layer.update(); at = lambda *p: tuple(s.matrix_world @ Vector(p)); far = (-1.4, -1.6, 1.1)
    act(a, "captain", t, V, feel="scared" if t < q[1].start else "angry", was="scared", since=q[1].end if t > q[1].end else None, at=far if t < q[1].start else b, show=.55, much=1.2)
    act(b, "sailor", t, V, feel="doubt" if t < q[3].start - .2 else "sad", was="calm" if t < q[3].start - .2 else "doubt", since=q[0].end if t < q[3].start - .2 else q[3].start - .2, at=(-.2, -1.2, .0) if q[1].start - .5 < t < q[1].start + .5 else a, show=.6)
    p = mix(t, (0, 1.0), (q[1].start, 1.0), (q[1].start + .3, .0), (q[2].start - .2, .0), (q[2].start, 1.0), (q[3].start, 1.0), (q[3].start + .4, .2)); B.reach(a, "L", at(.08 - .02 * p, -.17 - .10 * p, .62 + .36 * p), palm="in", out=.3); B.fingers(a, "L", [.7, .04, .9, .95, .95] if p > .4 else .4); B.reach(a, "R", at(.40, -.12, .66), palm="in", out=.4); B.fingers(a, "R", .75)
    d = mix(t, (q[1].start - .3, 0.0), (q[1].start, 1.0), (q[1].end, 1.0), (q[1].end + .3, .0)); sal = mix(t, (q[3].start - .3, 0.0), (q[3].start, 1.0)); B.reach(b, "L", at(-.41 - .02 * d, -.17 - .04 * d, .60 - .04 * d), palm="down" if d > .4 else "in", out=.35); B.fingers(b, "L", [.6, .04, .9, .95, .95] if d > .4 else .3); B.reach(b, "R", at(-.13 - .055 * sal, -.13 + .005 * sal, .62 + .345 * sal), palm="front" if sal > .5 else "in", out=.6); B.fingers(b, "R", .08 if sal > .5 else .35)


def shots(V):
    q = [V.line(i) for i in range(4)]; all_ = dict(at=(-.30, -3.35, 1.02), look=(.0, 0, .82), lens=52, focus=(0, -.1, .9), blur=4, to=((-.22, -3.2, 1.02), (.0, 0, .83)))
    return [(0, all_), (q[1].start - .15, dict(at=(-.60, -1.75, 1.06), look=(-.30, 0, .93), lens=76, focus=(-.26, -.1, 1.0), blur=2.8)), (q[2].start - .15, dict(at=(.22, -2.0, .98), look=(.275, 0, .97), lens=80, focus=(.2, -.1, 1.0), blur=2.8)), (q[3].start - .25, {**all_, "to": None})]
