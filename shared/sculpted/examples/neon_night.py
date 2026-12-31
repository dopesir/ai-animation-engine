"""NEON NIGHT: a wet street in a big city at night, straight into the depth. What makes it: violet darkness that eats the houses, many small warm windows, two or three neon words, a wet road that mirrors all of it,
one thing right in front with its lamps on. The street runs to one point in the middle; the star stands before that point.
Story: a girl jumps to a car with a glowing sign. It is not a taxi."""
import math
import random
import bpy
import bodies as B
import place as L
import sets as X
import shop as H
import stuff as S
from clay import Clay
from crowd import CROWD
from stage import act, mix

CAST = {"driver": ("Driver", *CROWD["driver"]), "girl": ("Girl", *CROWD["girl"])}
W = {}


def neon(text, at, size, colour, r=.30, turn=0.0, font=(__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/ariblk.ttf")):
    """A word of light on a dark board, with its glow in the wet air."""
    c = bpy.data.curves.new("neon", "FONT"); c.body, c.size, c.align_x, c.align_y, c.extrude = text, size, "CENTER", "CENTER", .008; c.font = bpy.data.fonts.load(font, check_existing=True); c.space_line = .85; c.materials.append(S.plain("Neon_" + colour, colour, .5, glow=2.4)); o = bpy.data.objects.new("neon", c); bpy.context.scene.collection.objects.link(o); o.location, o.rotation_euler = at, (math.pi / 2, 0, math.radians(turn)); bpy.context.view_layer.update(); d = o.dimensions
    b = L.block("board", (at[0], at[1] + .035, at[2]), (d.x + .10, .05, d.y + .10), S.plain("Board_dark", "#1a1030", .5), (0, 0, turn), .012, 0, 9); f = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]; q = L.tube("frame", [(x * (d.x + .06) / 2, -.034, z * (d.y + .06) / 2) for x, z in f], [.006] * 5, S.plain("Neon_" + colour, colour, .5, glow=2.4), 8, 1, b); H.halo((at[0], at[1] + .10, at[2]), r, colour, .30); return o


def houses():
    r = random.Random(4); warm, cold = S.plain("Win_warm", "#ffb866", .5, glow=1.7), S.plain("Win_blue", "#7a86ff", .5, glow=.7); dark = S.plain("Win_dark", "#1d1740", .15)
    for side in (-1, 1):
        for i in range(8):
            y, h, x = .9 + i * 1.25, 2.6 + 1.9 * r.random() + .10 * i, side * (1.32 + .10 * r.random()); paint = H.wall(("#8d5590", "#6a4f9e", "#9a5a74", "#5f4f94")[(i + (side > 0)) % 4], 60 + i % 4, None, -5, .22)
            L.block("house", (x + side * .5, y, h / 2), (1.0, 1.20, h), paint, soft=.02, wonky=.004, step=.4, seed=i); L.block("ledge", (x + side * .46, y, h + .02), (1.05, 1.24, .07), S.plain("Ledge", "#3a2a60", .8), soft=.015)
            for z in [q for q in (1.02, 1.52, 2.02, 2.52, 3.02, 3.52, 4.02) if q < h - .25]:
                for k in (-.36, 0, .36):
                    m = r.choice((warm, dark, dark, dark, dark, cold)); L.block("window", (x - side * .004, y + k, z), (.02, .20, .30), m, soft=.004, wonky=0, step=9); L.block("sill", (x - side * .015, y + k, z - .17), (.05, .24, .025), S.plain("Ledge", "#3a2a60", .8), soft=.004, wonky=0, step=9)
            L.block("shopwindow", (x - side * .010, y, .42), (.03, .96, .52), S.plain("Shop_light", ("#ffc06a", "#ff9ac0", "#9adfff")[(i * 2 + (side > 0)) % 3], .5, glow=1.5), soft=.006, wonky=0, step=9); had = set(bpy.data.objects); H.awning(-.50, .50, 0, .16, .74, .10, (("#c9352a", "#f2e6c8"), ("#2f6f8a", "#f2e6c8"), ("#7a3a8a", "#ffd27a"))[i % 3], 5, .05)
            e = bpy.data.objects.new("turn", None); bpy.context.scene.collection.objects.link(e); e.location, e.rotation_euler.z = (x - side * .02, y, 0), side * -math.pi / 2
            for o in set(bpy.data.objects) - had - {e}:
                o.parent = o.parent or e


def car():
    root = bpy.data.objects.new("car", None); bpy.context.scene.collection.objects.link(root); red, cream = "#c9352a", "#f2e4c4"; c = Clay((-.52, -.92, -.02), (.52, .80, .72), .0075, .03)
    c.box((0, -.05, .30), (.42, .72, .115), red, .02, .07).box((0, -.46, .40), (.375, .33, .085), red, .05, .07).box((0, -.10, .285), (.60, .90, .030), cream, .006, .004, paint=True)
    for x in (-.375, .375):                                                 # wings with the lamps in front
        c.ball((x, -.52, .335), (.125, .27, .135), red, .04)
        c.ball((x, -.50, .13), (.135, .185, .155), None, .02, cut=True)
    c.box((0, .30, .48), (.33, .34, .20), None, .012, .05, cut=True); body = c.mesh("body", S.skin("Lacquer"), root); m = body.data.materials[0].node_tree.nodes["Principled BSDF"]; m.inputs["Roughness"].default_value = .16; m.inputs["Coat Weight"].default_value = .6
    chrome, tyre, lamp = S.plain("Chrome", "#c9cde0", .12, 1.0), S.plain("Tyre", "#17151d", .7), S.plain("Headlamp", "#ffe6a8", .4, glow=7)
    for x in (-.385, .385):
        for y in (-.50, .46):
            o = L.lathe("wheel", [(0, -.05), (.10, -.05), (.135, -.04), (.142, 0), (.135, .04), (.10, .05), (0, .05)], tyre, (x, y, .142), 36, .001, parent=root); o.rotation_euler.y = math.pi / 2
        for n, r, y, m_ in (("ring", .088, -.755, chrome), ("lamp", .072, -.775, lamp)):
            o = L.lathe(n, [(0, .022), (r * .75, .018), (r, .004), (r, -.03), (0, -.03)], m_, (x, y, .375), 40, 0, parent=root); o.rotation_euler.x = math.pi / 2
        H.halo((x - .02, -.84, .375), .30, "#ffd88a", .55); l = bpy.data.lights.new("beam", "SPOT"); l.energy, l.color, l.spot_size, l.shadow_soft_size = 26, (1, .82, .52), 1.1, .05; o = bpy.data.objects.new("beam", l); bpy.context.scene.collection.objects.link(o); o.location, o.rotation_euler = (x, -.84, .37), (math.radians(68), 0, math.pi)
    L.tube("bumper", [(-.46, -.72, .20), (-.40, -.845, .20), (0, -.875, .20), (.40, -.845, .20), (.46, -.72, .20)], [.026, .032, .032, .032, .026], chrome, 14, 6, root)
    for i in range(7):
        L.block("grille", (-.15 + i * .05, -.800, .375), (.014, .02, .13), chrome, soft=.004, wonky=0, parent=root)
    L.tube("grille_frame", [(math.cos(a) * .205, -.800, .375 + math.sin(a) * .088) for a in [k * math.pi / 14 for k in range(29)]], [.010] * 29, chrome, 10, 1, root); s = L.sign("HOT 1", (0, -.915, .20), .062, S.plain("Plate", "#f6edd2", .4), S.plain("Letters_dark", "#16283c", .6), font=(__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/ariblk.ttf"), deep=.0012, w=.27, h=.095); s.parent = root
    L.tube("screen", [(-.34, -.14, .47), (-.31, -.06, .74), (0, -.045, .76), (.31, -.06, .74), (.34, -.14, .47)], [.013] * 5, chrome, 12, 6, root)
    w = L.tube("wheel_ring", [(math.cos(a) * .105, 0, math.sin(a) * .105) for a in [k * math.pi / 14 for k in range(29)]], [.011] * 29, tyre, 10, 1, root); w.location, w.rotation_euler.x = (0, -.045, .60), math.radians(-24)
    for x in (-.24, .24):                                                   # the sign stands on two posts behind the driver
        L.tube("post", [(x, .50, .40), (x, .50, .9), (x, .50, 1.34)], [.014] * 3, chrome, 10, 2, root)
    W["word"] = neon("PIZZA", (0, .44, 1.40), .165, "#ff5a3c", .52); c = Clay((-.26, -.06, -.36), (.26, .06, .12), .0045, .01); c.limb((-.19, 0, .035), (.19, 0, .035), .045, .045, "#c98a45")
    for k in range(24):                                                     # one giant slice on top
        u = k / 23; z = .02 - .33 * u; w_ = .185 * (1 - u) + .006; c.limb((-w_, 0, z), (w_, 0, z), .022, .022, "#ffc845", .012)
    for x, z in ((-.09, -.05), (.08, -.06), (.0, -.15), (.01, -.24)):
        c.ball((x, -.022, z), (.036, .016, .036), "#c9352a", .003)
    c.limb((-.05, -.012, -.02), (-.055, -.012, -.12), .018, .010, "#ffc845", .01); p = c.mesh("slice", S.skin("Cheese"), root); p.location, p.rotation_euler.y = (0, .46, 1.88), math.radians(8); W["slice"] = p; return root


def build():
    road = S.plain("Wet_road", "#5a4872", .24, 0, .10); L.sheet("road", lambda u, v: ((u - .5) * 2.3, -4.2 + v * 16, .004 * math.sin(u * 23 + v * 31) * math.sin(v * 57)), 50, 160, road, "#5a4872", .002)
    for side in (-1, 1):
        L.block("pavement", (side * 1.45, 4, .03), (.70, 16.5, .09), S.plain("Pave", "#4a3c70", .35), soft=.02, wonky=.003, step=.4)
    for i in range(12):
        L.block("line", (.0, -2.6 + i * 1.1, .008), (.055, .62, .006), S.plain("Road_yellow", "#ffbf2e", .4), soft=.002, wonky=.001)
    houses(); X._plate("sky", [(-9, 0), (9, 0), (9, 11), (-9, 11)], .01, S.plain("Night", "#4a2a78", 1, glow=.62), (0, 11.6, 0), soft=0); r = random.Random(9)
    for i in range(9):                                                     # the town at the end of the street
        x, h, w = -2.2 + i * .55, r.uniform(3.4, 6.0), r.uniform(.45, .7); L.block("tower", (x, 11.2, h / 2), (w, .3, h), S.plain("Far", "#5a3584", 1, glow=.35), soft=0, wonky=0, step=99)
        for k in range(6):
            L.block("far_window", (x + r.uniform(-.4, .4) * w, 11.03, r.uniform(1.0, h - .2)), (.05, .01, .08), S.plain("Win_warm", "#ffb866", .5, glow=1.7), soft=0, wonky=0, step=99)
    neon("H\nO\nT\nE\nL", (-.86, 1.35, 1.72), .16, "#ff4fa0", .42); neon("CHAI", (.80, 1.75, 1.50), .17, "#38d6ff", .38); neon("RADIO", (-.72, 3.4, 2.35), .17, "#ffc24a", .36); neon("24", (.80, 4.2, 2.3), .26, "#ff5a3c", .40)
    for i in range(30):                                                    # lamps far away, out of focus
        o = L.lathe("far_lamp", [(0, -.03), (.026, -.015), (.03, 0), (.026, .015), (0, .03)], S.plain("Spot%d" % (i % 3), ("#ffb14a", "#ff5a9a", "#6fd0ff")[i % 3], .5, glow=6), (r.uniform(-1.0, 1.0), r.uniform(6, 10), r.uniform(.25, 1.2)), 12, 0)
    w = bpy.data.worlds.new("night"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.24, .11, .36, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.25
    L.area("key", (-1.3, -2.0, 1.9), (0, 0, .95), 40, .5, (1, .74, .52)); L.area("pink", (-1.1, .9, 1.9), (0, .1, .9), 26, .4, (1, .30, .62)); L.area("blue", (1.3, .8, 1.8), (.2, 0, .9), 26, .4, (.30, .62, 1)); L.area("front", (.6, -3.2, 1.6), (.1, 0, .9), 14, 1.2, (.80, .70, 1))
    W["car"] = car(); a, b = B.person(*CAST["driver"]), B.person(*CAST["girl"]); a["root"].location, a["root"].scale = (0, .17, .17), (.84,) * 3; b["root"].location, b["root"].scale, b["root"].rotation_euler.z = (.60, -.30, .0), (.96,) * 3, math.radians(-30)
    for o in (W["car"], a["root"]):
        o.location.x -= .17
    for o in bpy.context.scene.collection.objects:                         # the sign, the glow and the beams travel with the car
        if o.parent is None and (o.name.startswith("beam") or o.name.startswith("halo") and o.location.y < .7 or o.name.startswith(("neon", "board")) and o.location.y < .6 or o.name.startswith("Halo") and o.location.y < .7):
            o.location.x -= .17
    c = Clay((-.13, -.07, -.01), (.13, .07, .32), .004, .01); c.box((0, 0, .12), (.115, .05, .115), "#2f7f8a", 0, .022).box((-.07, 0, .12), (.010, .054, .119), "#e8b84e", .002, .006).box((.07, 0, .12), (.010, .054, .119), "#e8b84e", .002, .006).string([(-.035, 0, .23), (-.028, 0, .275), (.028, 0, .275), (.035, 0, .23)], .008, "#5a2c18", .004); W["case"] = c.mesh("case", S.skin("Leather_clay")); return {"driver": a, "girl": b}


def pose(t, V, who):
    q = [V.line(i) for i in range(4)]; a, b = who["driver"], who["girl"]; end = q[3].start; shake = .0022 * math.sin(t * 38); W["car"].location.z = shake; W["slice"].rotation_euler.y = math.radians(8) + .05 * math.sin(t * 2.4); W["word"].scale = (1 + (.10 if end < t < end + .25 else 0),) * 3
    act(a, "driver", t, V, feel="doubt" if t < q[1].start else ("tired" if t < end else "smug"), was="calm" if t < q[1].start else ("doubt" if t < end else "tired"), since=q[0].start if t < q[1].start else (q[1].start if t < end else end), at=b, show=.5, much=1.15)
    act(b, "girl", t, V, feel="scared" if t < q[1].end else ("angry" if t < end + .3 else "surprised"), was="calm" if t < q[1].end else ("scared" if t < end + .3 else "angry"), since=0 if t < q[1].end else (q[1].end if t < end + .3 else end + .3), at=a if t < q[2].start or t > q[2].end + .3 and t < end + .3 else (-.17, .4, 1.55), show=.55, much=1.2)
    p = mix(t, (0, 1.0), (q[1].start, 1.0), (q[1].start + .3, 0.0), (q[2].start - .1, 0.0), (q[2].start + .1, 1.0), (end + .3, 1.0), (end + .6, 0.0)); up = t > q[2].start - .1; B.reach(b, "L", (.38 - .03 * p, -.46, .60 + (.36 if up else .16) * p), palm="in" if up else "front", out=.3); B.fingers(b, "L", ([.7, .05, .9, .95, .95] if up else .08) if p > .4 else .3, .5); B.reach(b, "R", (.78, -.44, .42), palm="in", out=.3); B.fingers(b, "R", .85); W["case"].location, W["case"].rotation_euler.z = (.785, -.45, .13), -.5
    th = mix(t, (end - .25, 0.0), (end, 1.0)); B.reach(a, "R", (-.17 + .10, -.02, .67), palm="down", out=.4) if False else None; B.reach(a, "L", (-.27, -.03, .665), palm="down", out=.5); B.fingers(a, "L", .75); B.reach(a, "R", (-.07 + .10 * th, -.03 + .02 * th, .665 + .27 * th), palm="down" if th < .5 else "in", out=.5); B.fingers(a, "R", .75 if th < .5 else [.0, .9, .95, .95, .95])


def shots(V):
    q = [V.line(i) for i in range(4)]; wide = dict(at=(.10, -3.9, .82), look=(.09, 0, .93), lens=50, focus=(.1, -.2, .9), blur=2.6, to=((.10, -3.75, .82), (.09, 0, .93)))
    return [(0, wide), (q[1].start - .12, dict(at=(.06, -1.95, .98), look=(-.17, 0, .93), lens=62, focus=(-.17, .1, 1.0), blur=2.2)), (q[2].start - .12, {**wide, "to": None}), (end := q[3].start - .15, dict(at=(-.10, -2.9, .70), look=(.13, 0, 1.10), lens=41, focus=(-.17, .2, 1.1), blur=2.6))]
