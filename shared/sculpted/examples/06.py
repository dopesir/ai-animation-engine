"""6 THE TABLE FROM ABOVE: the camera hangs over a table and only hands tell the story. What makes it: no face is ever seen, so every feeling is a move of a hand: a finger pushes, a hand covers, a fist falls.
Something must lie on the table that both want. Two sleeves that nobody can mix up. Something moves in EVERY sentence.
Story: the captain shares the gold: one for you, one for me, two for me ..."""
import math
import bpy
import bodies as B
import place as L
import sets as X
import shop as H
import stuff as S
from crowd import CROWD
from icons import STAR
from shop import curve2d, smooth
from stage import mix

FIXED_CAMERA = True
CAST = {"captain": ("Captain", *CROWD["captain"]), "thief": ("Thief", *CROWD["thief"])}
W = {}
HEAP = [(.012, .000), (.066, -.030), (.108, .046), (.034, .062), (.028, .004), (.074, .030), (.052, -.008), (.052, .030), (.056, .010), (.142, -.012), (-.028, .044)]          # a real heap: wide below, one on top, two rolled away
HIGH = [0, 0, 0, 0, 1, 1, 1, 2, 3, 0, 0]
PILE = [(.045, -.005), (.085, .020), (.060, .045), (.020, .030), (.050, .018)]


def build():
    m = S.painted_wood("Dark_table", "#4a2c1a", "#8a5830", .45, grain=(.8, 9, 9))
    for i in range(9):
        L.block("board", (0, -.60 + i * .15, .545), (1.3, .146, .04), m, (0, 0, (i % 3 - 1) * .2), .006, .003, .08, i)
    z = .5745; hx = lambda u, v: ((u - .5) * .50, (v - .5) * .40, .570 + .010 * max(0, abs(u - .5) * 2 - .82) * 5 + .0016 * math.sin(u * 9 + v * 5))                                      # an old map with rolled ends
    L.sheet("map", hx, 40, 30, S.paper("Map", "#dcbf84", .9), lambda u, v: "#dcbf84" if .04 < u < .96 and .05 < v < .95 else "#b98f54", .0016)
    flat = lambda n, loops, c, dz=0.0, at=(0, 0): curve2d(n, loops, S.paper("M" + c, c, .7), (at[0], at[1], z + .0016 + dz), (0, 0, 0), .0008, soft=.0002)
    flat("sea", [H.smooth([(-.21, -.15), (0, -.165), (.21, -.15), (.215, 0), (.21, .15), (0, .16), (-.21, .15), (-.215, 0)], 5)], "#8fb3a6"); isle = [(-.15, -.05), (-.10, -.105), (-.01, -.10), (.06, -.12), (.14, -.07), (.13, .02), (.16, .08), (.07, .11), (-.02, .085), (-.10, .10), (-.16, .04)]
    flat("shore", [H.smooth([(x * 1.09, y * 1.12) for x, y in isle], 6)], "#c9d2b0", .0004); flat("isle", [H.smooth(isle, 6)], "#d9a95c", .0008); flat("wood", [H.smooth([(-.12, .0), (-.08, -.05), (-.03, -.03), (-.04, .03), (-.09, .045)], 6)], "#6f8f4a", .0012)
    for x, y, k in ((.100, .020, 1), (.074, .028, .8), (.124, .012, .75)):
        flat("peak", [[(x - .026 * k, y), (x + .026 * k, y), (x, y + .042 * k)]], "#8a5a3a", .0014); flat("snow", [[(x - .009 * k, y + .028 * k), (x + .009 * k, y + .028 * k), (x, y + .042 * k)]], "#f1ead8", .0018)
    way = H.smooth([(-.125, -.075), (-.06, -.075), (-.01, -.03), (-.055, .055), (.0, .065)], 9, closed=False)
    for i in range(0, len(way) - 2, 4):
        (x0, y0), (x1, y1) = way[i][:2], way[i + 2][:2]; L.block("dash", ((x0 + x1) / 2, (y0 + y1) / 2, z + .0040), (math.hypot(x1 - x0, y1 - y0), .0045, .0010), S.plain("Map_ink", "#5a2a1a", .8), (0, 0, math.degrees(math.atan2(y1 - y0, x1 - x0))), 0, 0, 9)
    for a in (45, -45):
        L.block("cross", (.010, .066, z + .0042), (.050, .010, .0012), S.plain("Map_red", "#b3261c", .7), (0, 0, a), .001, .001, 9)
    flat("rose", [[(p[0] * (1 if i % 4 < 2 else .8), p[1]) for i, p in enumerate(STAR(.026))]], "#7a3a22", .0014, (.165, -.115))
    W["coin"] = []
    for i, (x, y) in enumerate([*PILE, *HEAP]):
        o = X.coin((x, y, .5785 + (HIGH[i - 5] * .0062 if i > 4 else 0)), i, .024); o.rotation_euler = ((0, 0, i * 1.1) if i < 5 or HIGH[i - 5] < 1 else (.10 * math.sin(i * 3.1), .10 * math.cos(i * 2.3), i * 1.1)); curve2d("skull", [STAR(.013)], S.plain("Coin_dark", "#8f6418", .4, 1.0), (0, 0, .0064), (0, 0, 0), .0006, soft=0, parent=o); W["coin"].append(o)
    L.lathe("dish", [(0, 0), (.040, 0), (.058, .010), (.054, .013), (.036, .006), (0, .006)], S.plain("Pewter", "#8d8f94", .35, 1.0, .3), (-.255, .32, .567), 36, .001); L.lathe("candle", [(0, 0), (.022, 0), (.022, .055), (.017, .060), (0, .056)], S.plain("Wax_white", "#efe2c0", .5), (-.255, .32, .572), 24, .002); fl = L.lathe("flame", [(0, 0), (.008, .008), (.009, .016), (.004, .032), (0, .042)], S.plain("Flame", "#ffb13c", .5, glow=14), (-.255, .32, .640), 16, 0); W["flame"] = fl
    l = bpy.data.lights.new("candle", "POINT"); l.energy, l.color, l.shadow_soft_size = 2.6, (1, .58, .24), .02; o = bpy.data.objects.new("candle", l); bpy.context.scene.collection.objects.link(o); o.location = (-.24, .31, .70); W["light"] = l
    k = L.block("blade", (.262, -.02, .572), (.020, .150, .004), S.plain("Steel", "#b9c2cc", .22, 1.0), (0, 0, 18), .002, 0, 9); L.block("hilt", (.262 + .031, -.02 - .098, .575), (.018, .062, .014), S.plain("Hilt", "#5a1f1a", .5), (0, 0, 18), .004, .001, 9); L.block("guard", (.262 + .021, -.02 - .066, .575), (.056, .010, .012), S.plain("Gold_soft", "#d6ab55", .35, .55), (0, 0, 18), .003, 0, 9)
    w = bpy.data.worlds.new("cabin"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.05, .07, .14, 1)
    L.area("lamp", (-.75, .25, 1.75), (0, 0, .55), 32, .16, (1, .76, .48), True); L.area("sky", (.9, -.7, 1.7), (0, 0, .55), 11, 1.4, (.6, .72, 1), True); L.area("mirror", (.1, .2, 2.6), (0, 0, .55), 7, 1.2, (1, .9, .75), True)
    b, a = B.person(*CAST["captain"]), B.person(*CAST["thief"]); a["root"].location, b["root"].location = (0, -.50, .04), (0, .62, .03); a["root"].rotation_euler.z = math.pi
    for p in (a, b):
        p["_away"] = True
        for o in p["root"].children_recursive:
            o.hide_render = o.type == "MESH" and "_sleeve" not in o.name and "_hand" not in o.name
    L.camera((0, 0, 2.25), (0, .0001, .55), 54); return {"captain": b, "thief": a}


def pose(t, V, who):
    q = [V.line(i) for i in range(4)]; b, a = who["captain"], who["thief"]; W["light"].energy = 2.6 + .5 * math.sin(t * 13) * math.sin(t * 7.3); W["flame"].scale = (1, 1, 1 + .15 * math.sin(t * 17))
    go = [(0, q[0].start - .05, (-.03, -.225)), (1, q[1].start - .05, (-.03, .205)), (2, q[2].start - .05, (.035, .200)), (3, q[2].start + .35, (.005, .235))]; tip = (-.10, .13); push = 0.0
    for i, s, to in go:                                                     # his finger lies on the coin and pushes it
        x0, y0 = PILE[i]; W["coin"][i].location.x, W["coin"][i].location.y = mix(t, (s, (x0, y0)), (s + .45, to))
        if s - .30 <= t:
            here = mix(t, (s, (x0, y0)), (s + .45, to)); u = mix(t, (s - .30, 0.0), (s - .02, 1.0), (s + .48, 1.0), (s + .75, 0.0)); tip = (tip[0] * (1 - u) + here[0] * u, tip[1] * (1 - u) + here[1] * u); push = max(push, u) if t < s + .75 else 0.0
    B.reach(b, "L", (tip[0] - .02, tip[1] + .098, .604), palm="down", point=(.18, -1, -.04)); B.fingers(b, "L", [.35, .06, .75, .85, .9] if push > .3 else .15, .3); B.reach(b, "R", (.215, .235, .590), palm="down", point=(-.12, -1, 0)); B.fingers(b, "R", .12, .5)
    slam = q[3].start - .04; h = mix(t, (slam - .28, (.200, -.215, .590)), (slam - .10, (.12, -.09, .70)), (slam, (.055, -.015, .612)), (V.total, (.055, -.015, .612))); grab = mix(t, (q[0].start + .40, 0.0), (q[0].start + .70, 1.0), (q[0].start + 1.05, .0))
    B.reach(a, "L", h, palm="down", point=(-.25, 1, -.02)); B.fingers(a, "L", .12, .8 if t > slam else .5); B.reach(a, "R", (-.205 + .13 * grab, -.225 - .02 * grab, .590), palm="down", point=(.15, 1, 0)); B.fingers(a, "R", .12 + .3 * grab, .5)
    if t > slam:                                                            # the coins jump
        j = max(0, 1 - (t - slam) / .22)
        for i, c in enumerate(W["coin"][4:]):
            c.rotation_euler.x = .5 * j * math.sin(i * 2.1)


def shots(V):
    return [(0, {})]
