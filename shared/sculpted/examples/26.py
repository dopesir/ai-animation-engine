"""26 PAPER AND CLAY: people of clay in a country of torn paper. What makes it: two materials that are never mixed up (what lives is clay and round, what stands is paper and torn), white fibres at every tear,
layers of hills that get paler towards the back, bright daylight with soft shadows between the layers. No night, no lamps: that belongs to the doll's house.
Story: does this road go to the city?"""
import math
import random
import bpy
from mathutils import Vector, noise
import bodies as B
import place as L
import sets as X
import shop as H
import stuff as S
from clay import Clay
from crowd import CROWD
from stage import act, mix

CAST = {"cityman": ("Cityman", *CROWD["cityman"]), "farmer": ("Farmer", *CROWD["farmer"])}
W = {}


def torn_hill(y, top, colour, seed, w=2.6, low=0.0, rim=.014):
    """One hill: a torn edge on top, below it the white heart of the paper looks out."""
    for q, (up, c, dy) in enumerate(((rim, "#f6f0e2", .006), (0, colour, 0))):
        pts = []
        for i in range(181):
            x = -w + 2 * w * i / 180; j = .010 * noise.noise(Vector((x * 7, seed, q))) + .008 * noise.noise(Vector((x * 26, seed, q))) + .005 * noise.noise(Vector((x * 70, seed, q))); pts.append((x, top(x) + j + up * (1 + .9 * noise.noise(Vector((x * 11, seed + 5, 0))))))
        o = X._plate("hill", pts + [(w, low), (-w, low)], .006, S.paper("H" + c, c, .95), (0, y + dy, 0), soft=.0006); o.modifiers.remove(o.modifiers[0])


def tree(x, y, z, k, colours, seed):
    c = Clay((-.05, -.05, -.02), (.05, .05, .40), .0035, .01); c.string([(0, 0, 0), (.010, 0, .12), (-.008, 0, .24), (.0, 0, .36)], [.024, .018, .014, .008], "#7a4a2a"); c.mesh("trunk", S.skin("Bark")).location = (x, y, z); bpy.data.objects[-1].scale = (k,) * 3; r = random.Random(seed)
    for i in range(6):
        X.torn((x + r.uniform(-.07, .07) * k, y - .012 - .006 * i, z + (.34 + .055 * (i % 3) + r.uniform(-.02, .02)) * k), (.20 - .015 * i) * k, (.15 - .010 * i) * k, colours[i % len(colours)], r.uniform(-30, 30), seed * 10 + i, .003)


def build():
    sky = S.paper("Sky_paper", "#8fc4d8", .5); L.block("sky", (0, 2.6, 1.5), (7, .02, 5), sky, soft=0, wonky=0, step=99)
    for i, (x, z, w, h, c) in enumerate(((-.7, 2.55, 1.5, .5, "#7ab4cc"), (.7, 2.35, 1.5, .4, "#a7d3df"), (-.5, 2.02, 1.6, .34, "#b9dde2"), (.9, 1.86, 1.5, .28, "#d6e8e0"))):
        X.torn((x, 2.5 - .02 * i, z), w, h, c, (i % 3 - 1) * 4, 300 + i, .004)
    for i in range(12):                                                                                                                          # the sun: torn rays round a torn disc
        a = i * math.pi / 6; X.torn((.42 + math.cos(a) * .27, 2.30, 2.02 + math.sin(a) * .27), .17, .045, "#f0b03c", -math.degrees(a), 320 + i, .003)
    for r, c, dy in ((.185, "#f6f0e2", 0), (.170, "#f7c64a", -.01)):
        X._plate("sun", [(r * (1 + .04 * noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, r * 9)))) * math.cos(a), r * (1 + .04 * noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, r * 9)))) * math.sin(a)) for a in [i * math.pi / 40 for i in range(80)]], .004, S.paper("H" + c, c, .9), (.42, 2.27 + dy, 2.02), soft=0)
    W["cloud"] = [X.torn((-.52, 2.1, 1.93), .52, .13, "#fbf8f0", 3, 340, .004, layers=0), X.torn((-.40, 2.08, 2.0), .30, .12, "#fbf8f0", -5, 341, .004, layers=0)]
    f = math.sin
    torn_hill(1.9, lambda x: 1.43 + .15 * f(x * 2.3 + 1) + .05 * f(x * 5), "#9fb8c8", 1); torn_hill(1.55, lambda x: 1.26 + .12 * f(x * 2.0 + 3.4), "#8fb59a", 2); torn_hill(1.2, lambda x: 1.08 + .09 * f(x * 1.9 + 5.2), "#d9b04e", 3); torn_hill(.85, lambda x: .92 + .07 * f(x * 2.2 + .3), "#a9b84e", 4); torn_hill(.55, lambda x: .76 + .05 * f(x * 2.4 + 2.0), "#7fa04a", 5)
    way = [(.06, 1.20, .016), (-.03, .985, .032), (.02, .82, .055), (-.02, .67, .090), (-.02, .42, .160)]                                            # the road: every piece begins as wide as the one behind it ends
    for i, y in enumerate((1.185, .835, .535, .30)):
        (x0, z0, w0), (x1, z1, w1) = way[i], way[i + 1]; X._plate("road", [(x1 - w1, z1), (x1 + w1, z1), (x0 + w0, z0), (x0 - w0, z0)], .004, S.paper("Hroad", "#efdcb4", .9), (0, y, 0), soft=0)
    g = S.paper("Ground", "#c9a45c", .9); L.sheet("ground", lambda u, v: ((u - .5) * 5, -2.2 + v * 2.8, .02 + .012 * noise.noise(Vector((u * 30, v * 18, 0)))), 60, 40, g, "#c9a45c", .01)
    for i in range(20):                                                                                                                         # tufts and stones of paper at the wayside
        r = random.Random(i); x = r.uniform(-.75, .75); x += .16 * (1 if x > 0 else -1); X.torn((x, .40 - .03 * (i % 4), .47 + .03 * (i % 3)), r.uniform(.05, .10), r.uniform(.12, .20), r.choice(("#5f8a3f", "#7fa04a", "#3f7048", "#a9b84e")), r.uniform(-25, 25), 400 + i, .003)
    tree(-.60, .62, .72, .95, ("#3f7048", "#5f8a3f", "#7fa04a"), 7); tree(.62, 1.05, .98, .62, ("#c8502f", "#e08a3a", "#f0b03c"), 8)
    p = S.painted_wood("Post", "#8a5a34", "#b98a50", .3, grain=(9, 9, .8)); L.tube("post", [(.09, .24, 0), (.095, .24, .7), (.09, .24, 1.36)], [.020, .018, .017], p); s = L.sign("CITY ?", (.075, .20, 1.24), .070, S.paper("Sign_paper", "#f2e2b8", .9), S.plain("Letters_dark", "#16283c", .6), font=(__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/impact.ttf"), deep=.0012, tilt=-5, w=.27, h=.105)
    blades = lambda k: (lambda x: .515 + .02 * f(x * 5 + k) + .045 * abs(f(x * 19 + k * 2)) ** 1.5 * (.5 + .5 * f(x * 7 + k)))                          # grass right in front: torn too
    torn_hill(-.56, blades(1), "#4f7f3f", 21, 1.4); torn_hill(-.62, lambda x: blades(4)(x) - .055, "#6a9444", 22, 1.4)
    a, b = B.person(*CAST["cityman"]), B.person(*CAST["farmer"]); a["root"].location, a["root"].rotation_euler.z = (-.275, -.10, .02), math.radians(18); b["root"].location, b["root"].rotation_euler.z = (.275, -.06, .04), math.radians(-18)
    c = Clay((-.13, -.06, -.02), (.13, .06, .24), .003, .01); c.box((0, 0, .085), (.115, .045, .080), "#8a4a28", .0, .018).box((-.07, 0, .085), (.010, .048, .083), "#5a2c18", .002, .006).box((.07, 0, .085), (.010, .048, .083), "#5a2c18", .002, .006).string([(-.035, 0, .165), (-.028, 0, .195), (.028, 0, .195), (.035, 0, .165)], .0075, "#5a2c18", .004); W["bag"] = c.mesh("bag", S.skin("Leather_clay"))
    w = bpy.data.worlds.new("day"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.66, .80, .95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
    L.area("sun_key", (-1.7, -2.6, 3.0), (0, .3, 1.0), 170, .35, (1, .88, .66)); L.area("soft", (1.4, -2.6, 1.3), (0, 0, .95), 22, 1.4, (.86, .92, 1)); L.area("edge", (1.1, 1.0, 2.0), (0, 0, 1.0), 20, .4, (1, .88, .66)); L.area("far", (-1.2, -.2, 3.2), (.2, 2, 1.5), 60, .8, (1, .92, .76)); return {"cityman": a, "farmer": b}


def pose(t, V, who):
    q = [V.line(i) for i in range(4)]; a, b = who["cityman"], who["farmer"]; end = q[3].start
    for i, o in enumerate(W["cloud"]):
        o.location.x = (-.52, -.40)[i] + .012 * t * 3
    act(a, "cityman", t, V, feel="calm" if t < q[1].end else ("doubt" if t < end + .8 else "tired"), was="calm" if t < end + .8 else "doubt", since=q[1].end if q[1].end <= t < end + .8 else (end + .8 if t >= end + .8 else None), at=b if t < end + 1.2 else (0, -2.8, 1.0), show=.55, much=1.15)
    act(b, "farmer", t, V, feel="calm" if t < end else "smug", was="calm", since=end if t >= end else None, at=a if V.says(t) == "farmer" or t > q[2].end else (-.1, -1.5, .9), show=.6)
    p = mix(t, (q[0].start - .2, 0.0), (q[0].start + .1, 1.0), (q[0].end + .1, 1.0), (q[0].end + .5, .0), (q[2].start - .2, .0), (q[2].start + .1, .8), (q[2].end + .3, .0)); B.reach(a, "R", (-.10 + .06 * p, -.30 + .06 * p, .60 + .24 * p), palm="up", out=.25); B.fingers(a, "R", .2, .5); B.reach(a, "L", (-.47, -.20, .475), palm="in", out=.3); B.fingers(a, "L", .85); W["bag"].location, W["bag"].rotation_euler.z = (-.475, -.20, .262), .35
    d = mix(t, (end - .1, 0.0), (end + .2, 1.0), (V.total, 1.0)); B.reach(b, "L", (.13 - .02 * d, -.26 - .06 * d, .66 - .06 * d), palm="down", out=.25); B.fingers(b, "L", [.6, .05, .9, .95, .95] if d > .3 else .3); B.reach(b, "R", (.47, -.18, .62), palm="in", out=.45); B.fingers(b, "R", .8)


def shots(V):
    q = [V.line(i) for i in range(4)]; two = dict(at=(-.03, -3.1, 1.10), look=(0, 0, 1.09), lens=60, focus=(0, -.05, .95), blur=4, to=((-.02, -2.95, 1.10), (0, 0, 1.08)))
    return [(0, two), (q[1].start - .12, dict(at=(-.02, -1.75, 1.06), look=(.225, 0, 1.0), lens=62, focus=(.27, -.12, 1.0), blur=2.8)), (q[2].start - .12, {**two, "to": None}), (q[3].start + .75, dict(at=(-.12, -1.80, 1.02), look=(-.20, 0, .98), lens=62, focus=(-.27, -.15, 1.0), blur=2.8))]
