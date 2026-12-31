"""23 LIFE GAME HOUSE: a flat without a roof, seen from a corner like in a life game. What makes it: straight lines without perspective, the room as a toy box full of small readable things, a street far below,
and glass cards with the bars of everybody's life. The bars TELL the story: they must move at the moment the words are said.
Story: the salary has come. The landlord has come too."""
import math
import random
import bpy
import bodies as B
import place as L
import sets as X
import shop as H
import stuff as S
from crowd import CROWD
from stage import act, mix

FIXED_CAMERA = True
CAST = {"tenant": ("Tenant", *CROWD["tenant"]), "landlord": ("Landlord", *CROWD["landlord"])}
W = {}
P = lambda n, c, r=.6: S.plain("F_" + n, c, r, 0, .2)


def flat():
    pine = S.painted_wood("Pine", "#d6a566", "#b07c42", .15, grain=(.8, 9, 9)); trim = H.wall("#e9dcc0", 44, loss=.15); wall = H.wall("#3f8f8a", 3, "#2f6f74", .50, .22); oak = S.painted_wood("Oak", "#8a5a34", "#6b4526", .3, grain=(.8, 9, 9)); ht = .98
    L.block("slab", (0, 0, -.10), (2.16, 2.16, .16), trim, soft=.02, wonky=.004)
    for i in range(14):
        L.block("floor", (0, -.96 + i * .148, -.006), (2.04, .143, .026), pine, soft=.004, wonky=.001, step=.3, seed=i)
    L.block("wall_back", (0, 1.04, ht / 2), (2.16, .09, ht), wall, soft=.012, wonky=.004); L.block("wall_side", (1.04, 0, ht / 2), (.09, 2.16, ht), wall, soft=.012, wonky=.004); L.block("cap", (0, 1.04, ht + .02), (2.2, .13, .05), trim, soft=.01); L.block("cap", (1.04, 0, ht + .02), (.13, 2.2, .05), trim, soft=.01)
    rug = lambda u, v: "#e9dcc0" if (u - .5) ** 2 + (v - .5) ** 2 < .045 else ("#d8582f" if int(((u - .5) ** 2 + (v - .5) ** 2) ** .5 * 14) % 2 else "#e8a33c")
    L.sheet("rug", lambda u, v: (-.34 + (u - .5) * .92, -.36 + (v - .5) * .92, .016), 60, 60, S.cloth("Rug", 420, .8), rug, .010, lambda u, v: (u - .5) ** 2 + (v - .5) ** 2 < .249)
    L.block("bed", (-.60, .60, .13), (.78, .74, .20), oak, soft=.02); L.block("mattress", (-.60, .60, .26), (.74, .70, .12), S.cloth("Linen_w", 700, .3), soft=.05, wonky=.008).data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.85, .80, .70, 1)
    L.sheet("blanket", lambda u, v: (-.60 + (u - .5) * .82, .52 + (v - .5) * .60, .350 + .014 * math.sin(u * 11 + v * 4) - .16 * max(0, abs(u - .5) * 2 - .86) * 5 - .20 * max(0, .10 - v) * 5), 40, 30, S.cloth("Wool", 700, .8), lambda u, v: "#d8582f" if int(v * 6) % 2 else "#c0432a", .016)
    for x in (-.78, -.44):
        L.block("pillow", (x, .86, .37), (.28, .16, .10), S.cloth("Pillow", 700, .4), (18, 0, 0), .045, .008).data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.80, .70, .42, 1)
    L.block("headboard", (-.60, .975, .36), (.80, .05, .50), oak, soft=.02)
    L.block("desk", (.26, .78, .46), (.66, .36, .035), oak, soft=.008)                                                             # desk with the computer
    for x in (-.03, .55):
        for y in (.64, .92):
            L.block("leg", (x, y, .22), (.035, .035, .45), oak, soft=.004)
    L.block("base", (.24, .74, .484), (.24, .16, .012), P("grey", "#4b5160"), soft=.004); s = L.block("screen", (.24, .845, .575), (.25, .012, .17), P("grey", "#4b5160"), (-12, 0, 0), .006, 0); L.block("glow", (0, -.0075, 0), (.225, .002, .145), S.plain("Screen", "#7fd8ff", .5, glow=2.4), soft=0, wonky=0, step=9, parent=s)
    L.lathe("mug", [(0, 0), (.026, 0), (.028, .055), (.024, .055), (.022, .008), (0, .008)], P("mug", "#e8a33c", .3), (.47, .72, .478), 24, 0); H.stool(.22, .40, .27, "#d8582f", .10, 2)
    L.block("poster", (.24, .985, .80), (.34, .008, .24), S.paper("Poster", "#f2e2b8", .5), soft=.001, wonky=0); X._plate("sun", X.circle(.055, 30)[:-1], .003, S.paper("Poster2", "#d8582f", .5), (.29, .979, .82), soft=0); X._plate("hill", [(-.16, -.10), (.16, -.10), (.16, -.03), (.05, .03), (-.06, -.02), (-.16, .04)], .003, S.paper("Poster3", "#2f6f74", .5), (.24, .976, .80), soft=0)
    L.block("shelf", (-.60, .94, .80), (.62, .13, .022), oak, soft=.004)
    rnd = random.Random(6); x = -.86
    while x < -.52:
        w_, h = rnd.uniform(.022, .040), rnd.uniform(.10, .16); L.block("book", (x, .94, .812 + h / 2), (w_, .10, h), P("book%d" % rnd.randrange(5), ("#c0432a", "#e8a33c", "#2f6f9a", "#6a8f4a", "#7a4a8a")[rnd.randrange(5)]), soft=.003, wonky=0); x += w_ + .004
    L.block("kitchen", (.80, -.42, .24), (.36, .86, .46), H.wall("#e8a33c", 8, loss=.15), soft=.012); L.block("worktop", (.79, -.42, .48), (.40, .90, .03), oak, soft=.006); L.block("hob", (.78, -.22, .498), (.28, .26, .010), P("black", "#23262e", .2), soft=.004)
    L.lathe("pot", [(0, 0), (.062, 0), (.066, .070), (.060, .070), (.056, .008), (0, .008)], S.plain("Copper", "#d0703a", .3, .8), (.78, -.27, .505), 30, .001); L.block("fridge", (.80, -.955 + .16, .38), (.38, .26, .74), P("fridge", "#e4ecea", .25), soft=.03)
    for y in (-.62, -.50, -.40):
        L.lathe("jar", [(0, 0), (.030, 0), (.034, .05), (.022, .07), (0, .072)], P("jar%d" % int(-y * 100), ("#c0432a", "#6a8f4a", "#e9dcc0")[int(-y * 10) % 3], .3), (.86, y, .496), 22, .001)
    L.arch("door", (.985, .56, .0), .44, .84, .03, S.painted_wood("Door_red", "#b0432f", "#8a5a34", .2, grain=(4, 4, .6)), "-X", .0); L.arch("door_frame", (.975, .56, 0), .52, .88, .06, trim, "-X", .0, .04); L.lathe("knob", [(0, 0), (.016, .004), (.012, .02), (0, .026)], S.plain("Gold_soft", "#d6ab55", .35, .55), (.955, .40, .42), 20, 0).rotation_euler.y = -math.pi / 2
    for y in (-.42,):
        L.arch("window", (.985, y, .56), .52, .34, .03, S.plain("Window_eve", "#ffb45a", .5, glow=1.5), "-X", .0); L.arch("window_frame", (.975, y, .54), .58, .38, .06, trim, "-X", .0, .035); L.block("bar", (.955, y, .73), (.02, .022, .32), trim, soft=.003)
    pot = L.lathe("plant_pot", [(0, 0), (.075, 0), (.10, .14), (.09, .14), (.07, .02), (0, .02)], P("terra", "#b5623a", .8), (-.90, -.86, .01), 30, .003); c = X.Clay((-.22, -.22, .08), (.22, .22, .62), .004, .01)
    for i in range(13):
        a = i * 2.4; r = .10 + .06 * (i % 3) / 2; h = .28 + .20 * ((i * 7) % 5) / 4; c.string([(0, 0, .10), (math.cos(a) * r * .5, math.sin(a) * r * .5, h * .8), (math.cos(a) * r, math.sin(a) * r, h), (math.cos(a) * r * 1.35, math.sin(a) * r * 1.35, h * .86)], [.006, .010, .026, .004], "#3f8f4a" if i % 2 else "#5aa85a", .002, 5)
    c.mesh("plant", S.skin("Leaf"), pot)


def street():
    """The house goes on below the flat, down to a small street with a shop and trees."""
    brick, dark = H.wall("#c46a4a", 12, "#8a4636", -1.15, .35), S.plain("Win_dark", "#2c3a5a", .2); lit = S.plain("Window_eve", "#ffb45a", .5, glow=1.5); cream = P("cream", "#ead9b6")
    L.block("house", (0, 0, -1.35), (2.04, 2.04, 2.40), brick, soft=.012, wonky=.004, step=.2)
    for i, x in enumerate((-.66, 0, .66)):
        for j, z in enumerate((-.62,)):
            for face, at in (("-Y", (x, -1.025, z - .20)), ("-X", (-1.025, x, z - .20))):
                L.arch("window", at, .30, .44, .03, lit if (i + j + (face == "-X")) % 2 else dark, face, .3); L.arch("window_frame", at, .36, .48, .06, cream, face, .3, .035)
    H.awning(-.80, .80, -1.03, .34, -1.13, .16, ("#d8582f", "#f2e6c8"), 9, .05); L.arch("shopwindow", (.22, -1.03, -1.86), .84, .46, .03, lit, "-Y", 0); L.arch("window_frame", (.22, -1.04, -1.88), .92, .52, .06, cream, "-Y", 0, .04); L.arch("shopdoor", (-.52, -1.03, -1.98), .34, .62, .03, S.painted_wood("Door_teal", "#2f6f74", "#8a5a34", .2), "-Y", 0)
    L.sign("CAFE", (.0, -1.06, -1.00), .20, cream, S.plain("Letters_dark", "#16283c", .6), font=(__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/impact.ttf"), deep=.002, w=.72, h=.24)
    L.block("pavement", (-.3, -.4, -2.02), (4.2, 4.2, .08), P("pave", "#a89a90", .9), soft=.02, wonky=.004, step=.3); L.block("road", (0, 0, -2.10), (30, 30, .06), P("road", "#4a4664", .9), soft=0, wonky=0, step=99)
    for i in range(9):
        L.block("mark", (-3.1 + i * .62, -3.02, -2.066), (.34, .05, .004), P("mark", "#efe6cc"), soft=0, wonky=0, step=9)
    for x, y in ((-1.55, -1.75), (.95, -2.15), (-1.85, .1)):
        L.tube("trunk", [(x, y, -2.0), (x + .02, y, -1.7), (x, y, -1.45)], [.035, .028, .022], S.painted_wood("Oak", "#8a5a34", "#6b4526", .3)); c = X.Clay((-.34, -.34, -.32), (.34, .34, .36), .008, .03); r = random.Random(int(x * 10))
        for i in range(16):
            c.ball((r.uniform(-.17, .17), r.uniform(-.17, .17), r.uniform(-.12, .16)), r.uniform(.09, .14), ("#4f9a56", "#6ab063", "#3f8550")[i % 3], .02)
        c.mesh("crown", S.skin("Leaf")).location = (x, y, -1.28)
    x, y = -.62, -2.45; L.tube("lamp_post", [(x, y, -2.0), (x, y, -1.4), (x, y, -.95)], [.024, .016, .014], P("iron", "#23262e")); H.tin_lamp((x, y, -1.0), .02, .085, 4)
    c = X.Clay((-.30, -.17, -.02), (.30, .17, .26), .005, .03); c.box((0, 0, .085), (.26, .13, .055), "#3f8fc0", .0, .035).ball((.0, 0, .135), (.155, .115, .085), "#3f8fc0", .03).ball((0, 0, .150), (.135, .122, .055), "#22304a", .002, paint=True)      # a small car
    for sx in (-.15, .15):
        c.ball((sx, -.125, .045), (.046, .022, .046), "#1d1f26", .002).ball((sx, -.142, .045), (.022, .010, .022), "#cfd4dc", .001)
    car = c.mesh("car", S.plain("Car", "#ffffff", .25)); car.data.materials[0] = S.skin("Leaf"); car.location, car.scale = (.35, -2.72, -2.06), (1.5,) * 3; W["car"] = car


def build():
    flat(); street(); a, b = B.person(*CAST["tenant"]), B.person(*CAST["landlord"]); X.camera_iso()
    for p, at, z in ((a, (-.36, -.36, .02), -8), (b, (.62, .34, .015), -52)):
        p["root"].scale, p["root"].location, p["root"].rotation_euler.z = (.88,) * 3, at, math.radians(z)
    W["cards"] = {}
    for who, p, at, v in (("tenant", a, X.iso_at(-.70, 2.02), (.75, .06, .55)), ("landlord", b, X.iso_at(.70, 1.80), (.45, .55, .35))):
        _, W["cards"][who] = X.card(at, 1.34, .62, face=p, bars=[("Luck", v[0], "#ff6b7d"), ("Money", v[1], "#ffc845"), ("Fun", v[2], "#58b8ff")])
    W["way"] = True; w = bpy.data.worlds.new("iso"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.30, .28, .55, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.3
    L.area("sun", (-2.4, -2.8, 3.2), (0, 0, .3), 330, .5, (1, .80, .56)); L.area("sky", (2.4, -3.2, 3.0), (0, -.8, .2), 120, 2.2, (.62, .60, 1)); return {"tenant": a, "landlord": b}


def pose(t, V, who):
    q = [V.line(i) for i in range(4)]; a, b = who["tenant"], who["landlord"]; pay = q[3].start; hop = max(0, math.sin((t - q[0].start) * 9)) * .05 if q[0].start < t < q[0].end + .2 else 0; a["root"].location.z = .02 + hop; W["car"].location.x = -1.5 + t * .22
    act(a, "tenant", t, V, feel="happy" if t < q[1].start else ("surprised" if t < pay else "sad"), was="calm" if t < q[1].start else ("happy" if t < pay else "surprised"), since=q[0].start - .1 if t < q[1].start else (q[1].start if t < pay else pay), at=(-1.5, -2, 1.2) if t < q[1].start else b, show=.5, much=1.3)
    act(b, "landlord", t, V, feel="smug" if t < pay else "happy", was="smug", since=pay if t > pay else None, at=a, show=.5, much=1.2)
    T_, L_ = (next(o for k, o in W["cards"][n].items() if k.endswith("Money")) for n in ("tenant", "landlord")); T_.scale.x = mix(t, (q[0].start, .06), (q[0].start + .5, .95), (pay, .95), (pay + .45, .04)); L_.scale.x = mix(t, (pay + .1, .55), (pay + .55, 1.0)); F = next(o for k, o in W["cards"]["tenant"].items() if k.endswith("Fun")); F.scale.x = mix(t, (q[0].start, .55), (q[0].start + .5, .95), (pay, .9), (pay + .5, .15))
    j = 1.0 if t < q[1].start - .1 and t > q[0].start - .1 else 0.0; s = mix(t, (q[0].start - .15, 0.0), (q[0].start, 1.0), (q[0].end + .2, 1.0), (q[1].start + .2, 0.0)); B.reach(a, "L", (-.42 - .10 * s, -.40, .46 + .34 * s + hop), palm="in", out=.6); B.reach(a, "R", (-.05 + .06 * s, -.42, .46 + .34 * s + hop), palm="in", out=.6); B.fingers(a, "L", .9 if j else .3); B.fingers(a, "R", .9 if j else .3)
    g = mix(t, (q[1].start - .2, 0.0), (q[1].start, 1.0), (V.total, 1.0)); B.reach(b, "L", (.42 - .06 * g, .14 - .04 * g, .42 + .10 * g), palm="up", out=.3); B.fingers(b, "L", .1 if t < pay else .8, .4); B.reach(b, "R", (.74, .12, .40), palm="in", out=.5); B.fingers(b, "R", .4)
    if W.pop("way", None):
        for p, u in ((a, (-.70, 1.70)), (b, (.62, 1.48))):
            X.pointer(u, X.iso_uv(p["head"]["root"].matrix_world.translation, .20))


def shots(V):
    return [(0, {})]
