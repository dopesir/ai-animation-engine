"""One small house that fills an upright picture: gable with tiles, slanted awning, sign, glowing lamp, counter, dark room full of goods, evening sky.
It is the pattern for every small place (shop, kiosk, ticket office, workshop, kitchen window): change the words, the colours and the goods.

    shop("THREE WISHES"); evening()        the opening goes from x -.33 to .47, counter top at z .566, seller behind y .25, customer in front of y -.15
    curve2d(name, loops, mat, ...)         any flat shape with clean rims and holes (also used by the icons)
"""
import math
import random
import bpy
from mathutils import Vector, noise
import place as L
import stuff as S
from clay import rgb


def smooth(pts, n=8, closed=True):
    """A soft line through the points."""
    out = []; m = len(pts); g = (lambda i: Vector(pts[i % m])) if closed else (lambda i: Vector(pts[max(0, min(m - 1, i))]))
    for i in range(m if closed else m - 1):
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for k in range(n):
            t = k / n; out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out if closed else out + [tuple(g(m - 1))]


def curve2d(name, loops, mat, at=(0, 0, 0), rot=(90, 0, 0), thick=.004, grow=0.0, soft=.0008, parent=None, k=1.0):
    """loops: one or more closed lines [(x, y), ...]; a line inside another one is a hole. grow: wider all round (for the light paper rim)."""
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions, c.fill_mode, c.extrude, c.bevel_depth, c.bevel_resolution, c.offset = "2D", "BOTH", thick / 2, soft, 1, grow
    for pts in loops:
        area_ = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, [*pts[1:], pts[0]])); pts = pts if area_ > 0 else pts[::-1]
        s = c.splines.new("POLY"); s.points.add(len(pts) - 1); s.use_cyclic_u = True
        for p, q in zip(s.points, pts):
            p.co = (q[0], q[1], 0, 1)
    c.materials.append(mat); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler, o.scale, o.parent = at, [math.radians(a) for a in rot], (k,) * 3, parent
    return o


def wall(paint, seed, low=None, line=1.2, loss=.5):
    """Painted plaster that comes off in patches; low: another colour up to the height line, with a brushed edge. loss 0..1: how much is gone."""
    m, t, b = S._new(f"Plaster_{paint}_{low}_{seed}")
    if t:
        n = S.N(t); geo = n.add("NewGeometry").outputs["Position"]; mp = n.add("Mapping"); mp.inputs["Location"].default_value = (seed * 3.7, seed * 1.3, seed * 2.1); n.link(geo, mp.inputs["Vector"]); v = mp.outputs[0]
        big, fine, dust = n.noise(4.2, 9, .66, vec=v, dist=.5), n.noise(16, 8, .7, vec=v), n.noise(90, 5, .7, vec=v)
        tone = lambda c: n.mix(n.ramp(fine, .28, .72), tuple(x * .60 for x in rgb(c)), tuple(min(1, x * 1.18) for x in rgb(c))); coat = tone(paint)
        if low:
            z = n.add("SeparateXYZ"); n.link(geo, z.inputs[0]); w = n.add("Math", operation="MULTIPLY_ADD"); n.link(fine, w.inputs[0]); w.inputs[1].default_value = .05; n.link(z.outputs["Z"], w.inputs[2]); coat = n.mix(n.ramp(w.outputs[0], line + .020, line + .028), tone(low), coat)
        under = n.mix(n.ramp(dust, .3, .7), (.36, .24, .14), (.70, .54, .35)); deep = n.mix(n.ramp(dust, .3, .7), (.12, .055, .035), (.26, .13, .08))
        a, a2 = n.ramp(big, .68 - .16 * loss, .688 - .16 * loss), n.ramp(big, .74 - .16 * loss, .752 - .16 * loss)
        chips = n.ramp(n.mix(.5, dust, fine), .60, .615); c = n.mix(chips, n.mix(a2, n.mix(a, coat, under), deep), under); n.link(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .86
        i1, i2, i3 = n.add("Invert"), n.add("Invert"), n.add("Invert"); n.link(a, i1.inputs["Color"]); n.link(a2, i2.inputs["Color"]); n.link(chips, i3.inputs["Color"])
        n.bump([(i2.outputs[0], .8, .008), (i1.outputs[0], .9, .007), (i3.outputs[0], .5, .003), (fine, .5, .006), (dust, .45, .0022)], b)
    return m


def tin_lamp(at, drop=.2, r=.105, energy=6.5):
    """Enamel shade, warm inside, the bulb glows orange and is not a white hole."""
    x, y, z = at; m = S.plain("Enamel", "#54474a", .42, 0, .5); inn = S.plain("Enamel_in", "#ff8a18", .5, glow=1.5); bulb = S.plain("Bulb_warm", "#ffc355", .3, glow=5)
    for q in (inn, bulb):                                                                               # they only glow; the lamp next to them would bleach them to white
        b = q.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0, 0, 0, 1); b.inputs["Specular IOR Level"].default_value = 0
    L.lathe("shade", [(r, 0), (r * 1.02, .004), (r * .93, .022), (r * .62, .050), (r * .30, .066), (r * .22, .072), (r * .21, .100), (r * .10, .108), (0, .109)], m, at, 44, .0015)
    L.lathe("shade_in", [(r * .97, .001), (r * .88, .019), (r * .58, .045), (r * .2, .060), (0, .061)], inn, at, 44, 0)
    L.lathe("bulb", [(0, -.030), (.014, -.027), (.023, -.012), (.021, .006), (.012, .022), (.010, .040)], bulb, at, 24, 0)
    L.tube("cable", [(x, y, z + .105), (x + .004, y, z + .105 + drop / 2), (x, y, z + .105 + drop)], [.0035] * 3, S.plain("Cable", "#17130f", .7))
    halo((x, y - .03, z - .012), r * 3.1, strong=.22); far = halo((x, y - .03, z - .012), r * 3.1, strong=.75); far["lamp_at"], far["lamp_r"] = (x, y - .03, z - .012), r * 3.1       # the strong one moves behind the people: stage.halos()
    l = bpy.data.lights.new("lamp", "POINT"); l.energy, l.color, l.shadow_soft_size = energy, (1, .60, .26), .045; o = bpy.data.objects.new("lamp", l); bpy.context.scene.collection.objects.link(o); o.location = (x, y, z - .045)
    return o


def halo(at, r, colour="#ff9a38", strong=.85):
    """The glow in the evening air round a lamp; always turned to the camera."""
    m, t, b = S._new(f"Halo_{colour}_{strong}")
    if t:
        n = S.N(t); t.nodes.remove(b); co = n.add("SeparateXYZ"); n.link(n.add("TexCoord").outputs["Object"], co.inputs[0]); q = lambda op, a, c: _m(n, op, a, c)
        d = q("POWER", q("ADD", q("MULTIPLY", co.outputs[0], co.outputs[0]), q("MULTIPLY", co.outputs[1], co.outputs[1])), .5); f = q("MULTIPLY", q("POWER", q("MAXIMUM", q("SUBTRACT", 1.0, d), 0.0), 2.6), strong)
        e = n.add("Emission"); e.inputs["Color"].default_value = (*rgb(colour), 1); n.link(f, e.inputs["Strength"]); a = n.add("AddShader"); n.link(n.add("BsdfTransparent").outputs[0], a.inputs[0]); n.link(e.outputs[0], a.inputs[1]); n.link(a.outputs[0], t.nodes["Material Output"].inputs["Surface"])
    o = L._ob("haze_halo", [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], m, smooth=False); o.location, o.scale = at, (r,) * 3; o.rotation_euler = (math.pi / 2, 0, 0)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; o.hide_viewport = True; return o          # (hide_viewport: only the check does not see it, the picture does)


def _m(n, op, a, b):
    k = n.add("Math", operation=op)
    for i, v in enumerate((a, b)):
        n.link(v, k.inputs[i]) if hasattr(v, "links") else setattr(k.inputs[i], "default_value", v)
    return k.outputs[0]


def goods(x0, x1, y, zs, seed=5, shelf=None, size=1.0):
    """Shelves full of tins, jars and bowls."""
    rnd = random.Random(seed)
    for k, z in enumerate(zs):
        L.block("shelf", ((x0 + x1) / 2, y, z), (x1 - x0, .15, .020), shelf, (0, rnd.uniform(-.4, .4), 0), .005, .003, .1, k); x = x0 + .045
        while x < x1 - .04:
            r, h, t = rnd.uniform(.024, .038) * size, rnd.uniform(.070, .125) * size, rnd.random(); yy = y + rnd.uniform(-.02, .02); q = z + .010
            if t < .5:
                m = S.plain("Tin_grey" if t < .36 else "Tin_brass", "#a8a29a" if t < .36 else "#c08a3a", .34, 1.0, .35)
                L.lathe("tin", [(0, 0), (r, 0), (r, h * .78), (r * 1.06, h * .78), (r * 1.06, h * .95), (r * .3, h), (r * .16, h * 1.08), (0, h * 1.09)], m, (x, yy, q), 30, .0015, x * 7)
            elif t < .82:
                c = rnd.choice(("#8a4526", "#2f6a63", "#b7812f", "#5a4478", "#cdb98c")); L.lathe("jar", [(0, 0), (r * .8, 0), (r, h * .15), (r, h * .62), (r * .62, h * .82), (r * .70, h), (0, h)], S.plain(f"Glaze_{c}", c, .28, 0, .25), (x, yy, q), 30, .002, x * 9)
                L.lathe("cork", [(0, .014), (r * .5, .013), (r * .60, 0), (0, 0)], S.plain("Cork", "#a37a4c", .9, 0, .6), (x, yy, q + h), 18, .001)
            else:
                for i in range(rnd.randint(2, 4)):
                    L.lathe("bowl", [(0, 0), (r * .5, 0), (r * 1.05, .022), (r * .97, .024), (r * .4, .006)], S.plain("Terra", "#a0572e", .75, 0, .4), (x, yy, q + i * .016), 26, .002, i)
            x += r * 2 + rnd.uniform(.012, .034)


def stool(x, y, h=.30, colour="#3f6f86", r=.082, seed=0):
    m = S.painted_wood("Stool_" + colour, colour, "#8a5c36", .55, grain=(5, 5, 1)); L.lathe("stool_top", [(0, 0), (r * .94, 0), (r, .008), (r, .024), (r * .95, .030), (0, .031)], m, (x, y, h - .03), 40, .003, seed)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2 + seed; L.tube("leg", [(x + math.cos(a) * r * .62, y + math.sin(a) * r * .62, h - .03), (x + math.cos(a) * r * .8, y + math.sin(a) * r * .8, h * .5), (x + math.cos(a) * r * .96, y + math.sin(a) * r * .96, 0)], [.012, .011, .012], m)
    for z in (.10, .17):
        L.tube("ring", [(x + math.cos(i * math.pi / 8) * r * .84, y + math.sin(i * math.pi / 8) * r * .84, z) for i in range(17)], [.005] * 17, m, 8, 2)


def awning(x0=-.44, x1=.54, y0=-.015, out=.27, top=1.625, drop=.165, colours=("#2f7f78", "#ecd6a4"), n=8, valance=.042, parent=None, mat=None):
    """Slanted cloth on two wooden arms; steep enough that the camera in front sees the stripes."""
    m = mat or S.cloth("Canvas", 520, .2); beam = S.painted_wood("Beam", "#4a2a18", "#7a5230", .7, grain=(9, 9, .8))
    fray = [.012 * (.5 + noise.noise(Vector((i * .21, 1, 4)))) for i in range(141)]

    def fn(u, v):
        x = x0 + (x1 - x0) * u; sag = .010 * math.sin(math.pi * ((u * n) % 1)) ** 2; w = .004 * noise.noise(Vector((u * 21, v * 7, 1))) + .0016 * noise.noise(Vector((u * 70, v * 24, 3)))
        if v < .78:
            t = v / .78; return x, y0 - out * t + w * .4, top - drop * t - sag * math.sin(math.pi * t) + w
        t = (v - .78) / .22; return x, y0 - out - .006 * math.sin(t * 2) - .006 * math.sin(u * 60) * t, top - drop - valance * t + w
    o = L.sheet("awning", fn, 140, 40, m, lambda u, v: colours[int(u * n) % 2], .006, lambda u, v: v < 1 - fray[int(u * 140)] * 3, parent=parent)
    for x in (x0 + .015, x1 - .015):
        L.tube("arm", [(x, y0, top - .25), (x, y0 - out * .5, top - .235), (x, y0 - out * .97, top - drop - .012)], [.011, .010, .010], beam, parent=parent); L.tube("arm", [(x, y0, top - .01), (x, y0 - out * .5, top - drop * .5 - .010), (x, y0 - out, top - drop - .010)], [.009] * 3, beam, parent=parent)
    L.tube("pole", [(x0, y0 - out, top - drop - .008), ((x0 + x1) / 2, y0 - out, top - drop - .012), (x1, y0 - out, top - drop - .008)], [.009] * 3, beam, parent=parent)
    return o


def shop(name="THREE WISHES", yellow="#e0983a", paper=False, teal="#1c4f62", stripes=("#2f7f78", "#ecd6a4"), motif=True, lamp=(.05, .02, 1.155)):
    rnd = random.Random(8); w1 = wall(yellow, 3, loss=.85); w2 = wall(yellow, 3, teal, 1.37, .62); beam = S.painted_wood("Beam", "#4a2a18", "#7a5230", .7, grain=(9, 9, .8)); dark = S.painted_wood("Inside", "#3a2216", "#5b3820", .7, grain=(9, 9, .8))
    front = S.painted_wood("Counter_paint", teal, "#7d5230", .60, grain=(9, 9, .9)); top = S.painted_wood("Counter_top", "#c98a3e", "#7a4b28", .62, grain=(.8, 9, 9)); plank = S.painted_wood("Plank", "#6d4527", "#8a5c36", .85, grain=(.8, 9, 9))
    a, b, zt, ze, ap = -.33, .47, 1.46, 1.60, (.07, 1.90)                                               # opening left and right, its top, the eaves, the gable's tip
    L.block("wall_l", ((a - .80) / 2, .06, zt / 2), (.80 + a, .12, zt), w2, soft=.012, wonky=.006, seed=2); L.block("wall_r", ((b + .92) / 2, .06, zt / 2), (.92 - b, .12, zt), w2, soft=.012, wonky=.006, seed=3)
    L._ob("gable", *_prism([(-.80, zt - .02), (.92, zt - .02), (.92, ze - .14), ap, (-.80, ze - .14)], 0.0, .12), w1, smooth=False)
    for x, s in ((-.74, 0), (.86, 1)):
        L.block("side", (x, .55, .78), (.12, .95, 1.56), w1, soft=.012, wonky=.006, seed=5 + s)
    for x in (a, b):                                                                                    # painted frame of the opening
        L.block("jamb", (x, -.004, 1.0), (.040, .10, .92), S.painted_wood("Jamb", teal, "#7d5230", .5, grain=(9, 9, .9)), soft=.006, wonky=.004, seed=9)
    L.block("lintel", ((a + b) / 2, -.004, zt), (b - a + .06, .10, .05), beam, soft=.006, wonky=.004)
    # inside: dark boards, shelves
    for i in range(10):
        L.block("inside", (a - .05 + i * .10, .82, .78), (.097, .03, 1.54), dark, (0, rnd.uniform(-.3, .3), 0), .004, .003, .1, i)
    L.block("inside", (.07, .86, .8), (1.3, .04, 1.6), S.plain("Black_wood", "#120a06", .9), soft=0, wonky=0, step=9)
    for x in (a - .06, b + .06):
        L.block("inside", (x, .47, .78), (.03, .70, 1.54), dark, soft=.004, wonky=.003)
    L.block("ceiling", ((a + b) / 2, .47, 1.50), (.95, .74, .03), dark); L.block("floor", ((a + b) / 2, .47, .01), (.95, .74, .05), plank)
    goods(a - .02, b + .02, .73, (.74, .93, 1.12, 1.30), 5, plank)
    # counter
    n = 9
    for i in range(n):
        L.block("board", (-.76 + (i + .5) * 1.64 / n, -.055, .265), (1.64 / n - .006, .030, .53), front, (rnd.uniform(-.5, .5), rnd.uniform(-.6, .6), 0), .006, .003, .07, i)
    for i in range(3):
        L.block("top", (.06, -.105 + i * .092, .550), (1.72, .088, .032), top, (0, rnd.uniform(-.12, .12), rnd.uniform(-.15, .15)), .008, .003, .07, 20 + i)
    L.block("strip", (.06, -.078, .505), (1.66, .022, .045), beam, soft=.005); L.block("strip", (.06, -.078, .05), (1.66, .022, .09), beam, soft=.005)
    # roof: tiles along both slopes, rafters below
    tile = [S.plain(f"Tile_red{i}", c, .7, 0, .7) for i, c in enumerate(("#8a4a38", "#74402f", "#9c5a42", "#6a3a34"))]
    for s, x1, z1 in ((-1, -.90, None), (1, 1.02, None)):
        z1 = ap[1] - abs(x1 - ap[0]) * (ap[1] - (ze - .14)) / (.92 - ap[0]); D = Vector((x1 - ap[0], 0, z1 - ap[1])); ln = D.length; ang = math.degrees(math.atan2(-(z1 - ap[1]), (x1 - ap[0]))) if s > 0 else math.degrees(math.atan2((z1 - ap[1]), -(x1 - ap[0])))
        for r in range(3):
            for i in range(int(ln / .078)):
                p = Vector((ap[0], 0, ap[1])) + D * ((i + .5) * .078 / ln); L.block("tile", (p.x, -.075 + r * .115, p.z + .030 + rnd.uniform(-.003, .003) + r * .001), (.088, .125, .026), tile[rnd.randrange(4)], (rnd.uniform(-3, 3), ang + (7 if s > 0 else -7) + rnd.uniform(-2, 2), rnd.uniform(-2, 2)), .010, .005, .04, i + r * 31)
        L.block("verge", ((ap[0] + x1) / 2, .02, (ap[1] + z1) / 2 + .004), (ln, .20, .026), beam, (0, ang, 0), .006, .004)
        for q in (.16, .42, .68):
            p = Vector((ap[0], 0, ap[1])) + D * q; L.block("rafter", (p.x, -.035, p.z - .030), (.036, .14, .040), beam, (0, ang, 0), .006, .003)
    awning(colours=stripes, mat=S.paper("Awning_paper", "#ffffff", .8, col=True) if paper else None)
    s = L.sign(name, (.07, -.100, 1.345), .112, S.paper("Sign_paper", "#ecd9ab", .9) if paper else S.painted_wood("Sign_board", "#ecd9ab", "#7a4b28", -.10, grain=(.8, 9, 9)), S.plain("Letters_dark", "#16283c", .6), font=(__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/impact.ttf"), deep=.0012, tilt=1.0, w=.64, h=.112)
    fr = S.painted_wood("Sign_frame", "#7c3a24", "#6b4526", .5)
    for z in (-.055, .055):
        L.block("frame", (0, -.004, z), (.66, .036, .010), fr, soft=.003, wonky=.001, parent=s)
    for x in (-.325, .325):
        L.block("frame", (x, -.004, 0), (.010, .036, .115), fr, soft=.003, wonky=.001, parent=s)
    for x in (-.22, .22):
        L.tube("string", [(.07 + x, -.100, 1.395), (.07 + x * 1.01, -.110, 1.42), (.07 + x * 1.02, -.12, 1.47)], [.0028] * 3, beam)
    if motif:                                                                                           # the sign of the shop, painted on the wall by hand
        from icons import LAMP, STAR
        m = wall("#ecd6a4", 9, loss=.35); x, z, k = -.432, 1.215, .36
        for loops in (LAMP["hand"], [LAMP["foot"]], [LAMP["lid"]], [LAMP["knob"]], [LAMP["body"]]):
            curve2d("motif", loops, m, (x, -.003, z), thick=.003, k=k)
        for dx, dz, r in ((.098, .078, .017), (.070, .118, .012), (.104, .140, .009)):
            curve2d("motif", [STAR(r)], m, (x + dx - .02, -.003, z + dz), thick=.003)
    lamp = tin_lamp(lamp, 1.42 - lamp[2])
    L.area("inside_glow", (.07, .12, 1.44), (.07, .74, .98), 7, .35, (1, .62, .30));  L.brass_lamp((-.20, .73, .940), 200, .55, "lamp_for_sale")
    return {"lamp": lamp, "counter": .566}


def _prism(pts, y0, y1):
    n = len(pts); return [(x, y, z) for y in (y0, y1) for x, z in pts], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)]


def skyline(y=5.0, colour="#2a2358", seed=2, z=0.0, k=1.0):
    """The town far away, only as a shape against the sky."""
    m = S.plain("Skyline_" + colour, colour, 1.0, glow=.55); rnd = random.Random(seed); x = -3.2
    while x < 3.2:
        w, h = rnd.uniform(.35, .7), rnd.uniform(1.5, 2.2)
        L._ob("town", *_prism([(x, -1), (x + w, -1), (x + w, h * k + z), (x + w * .5, (h + rnd.uniform(.15, .45)) * k + z), (x, h * k + z)], y, y + .1), m, smooth=False); x += w * .9
    for tx, h, r in ((-1.02, 2.75, .20), (1.05, 2.55, .16), (2.2, 2.9, .2)):
        L.lathe("tower", [(r, -1), (r, h - .3), (r * 1.25, h - .28), (r * 1.25, h - .22), (r * .9, h - .2), (r * .9, h), (r * 1.15, h + .02), (r * 1.0, h + .14), (r * .45, h + .32), (r * .05, h + .55), (0, h + .6)], m, (tx, y - .3, z), 20, 0)
    return m


def evening(sky=("#8a5aa8", "#4a3f9e", "#241f5e"), town=True, key=1.0):
    """Violet evening, warm lamp. The people get a big soft warm light from the front left and a cold edge from the right."""
    w = bpy.data.worlds.new("evening"); bpy.context.scene.world = w; w.use_nodes = True; n = S.N(w.node_tree); bg = w.node_tree.nodes["Background"]; z = n.add("SeparateXYZ"); g = n.add("TexCoord").outputs["Generated"]; n.link(g, z.inputs[0])
    r = n.add("ValToRGB"); e = r.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = .0, (*rgb(sky[0]), 1), .55, (*rgb(sky[2]), 1); q = e.new(.24); q.color = (*rgb(sky[1]), 1); n.link(z.outputs["Z"], r.inputs["Fac"])
    c = n.mix(n.ramp(n.noise(2.4, 7, .6, vec=g, stretch=(1, 1, 4)), .45, .8), r.outputs[0], tuple(min(1, x * 1.7) for x in rgb(sky[0]))); n.link(n.mix(.30, r.outputs[0], c), bg.inputs[0]); bg.inputs[1].default_value = 1.05
    if town:
        skyline()
    L.area("key", (-1.15, -2.1, 1.75), (0, 0, .95), 40 * key, .55, (1, .76, .50)); L.area("front", (.25, -2.8, 1.1), (0, 0, .95), 13 * key, 1.1, (1, .80, .62)); L.area("cold", (1.7, -1.5, 1.9), (.1, 0, .9), 26 * key, .6, (.50, .52, 1)); L.area("up", (-.2, -1.8, .25), (0, 0, .9), 6 * key, 1.0, (.8, .62, .9))
    L.area("roof_light", (-1.6, -1.8, 2.7), (0, 0, 1.8), 24 * key, .7, (1, .74, .55))


def backlight(who_x, y=.05, z=1.15, energy=5, colour=(.62, .60, 1)):
    """A cold edge on hair and shoulder, from behind the person."""
    return L.area("edge", (who_x + .35, y + .75, z + .15), (who_x, y, z - .1), energy, .3, colour)
