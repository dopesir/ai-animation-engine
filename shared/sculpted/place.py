"""A place that looks lived in: cobbles with puddles, old houses, a stall with awning, counter, shelves, lamp and goods, light at dusk.
People are 1.15 m high here. The street runs along X, the stall opens towards -Y.

    ground(); street(); s = stall(); dusk(s)          everything at once; take single parts for another place
    block, sheet, lathe, tube, arch, sign, stones     the parts: any other place is made from these
"""
import math
import random
import bpy
import bmesh
import numpy as np
from mathutils import Vector, noise
import stuff as S
from assets import surface, thing
from clay import Clay, bend, rgb


def _ob(name, V, F, mat=None, col=None, smooth=True, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    if col is not None:
        a = me.attributes.new("Col", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.c_[np.asarray(col, np.float32), np.ones(len(V))].astype(np.float32).ravel())
    if smooth:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if mat:
        me.materials.append(mat)
    ob.parent = parent
    return ob


def block(name, at, size, mat, turn=(0, 0, 0), soft=.008, wonky=.004, step=.09, seed=0, parent=None):
    """A box as if made by hand: rounded edges, never quite straight."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for a in range(3):
        n = min(40, int(size[a] / step))
        if n:
            es = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co)[a]) > .01 and abs((e.verts[0].co - e.verts[1].co)[(a + 1) % 3]) < 1e-4]
            bmesh.ops.subdivide_edges(bm, edges=es, cuts=n, use_grid_fill=True)
    for v in bm.verts:
        v.co = Vector([v.co[i] * size[i] for i in range(3)])
        q = v.co * 2.3 + Vector((seed * 7.1, seed * 3.3, at[0] * 5 + at[2] * 3))
        v.co += noise.noise_vector(q) * wonky * 2 + noise.noise_vector(q * 4) * wonky * .6
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    ob.location, ob.rotation_euler, ob.parent = at, [math.radians(a) for a in turn], parent
    if soft:
        m = ob.modifiers.new("soft", "BEVEL"); m.width, m.segments, m.limit_method, m.angle_limit = soft, 3, "ANGLE", math.radians(50)
        ob.modifiers.new("n", "WEIGHTED_NORMAL")
    return ob


def sheet(name, fn, nu, nv, mat, colour, thick=.006, keep=None, parent=None):
    """Cloth or paper: fn(u, v) -> place, both 0..1; colour(u, v) -> '#..'; keep(u, v) False = hole or torn edge."""
    V, F, C = [], [], []
    for i in range(nu + 1):
        for j in range(nv + 1):
            V.append(fn(i / nu, j / nv)); C.append(rgb(colour(i / nu, j / nv)) if callable(colour) else rgb(colour))
    for i in range(nu):
        for j in range(nv):
            if keep is None or keep((i + .5) / nu, (j + .5) / nv):
                a = i * (nv + 1) + j; F.append((a, a + nv + 1, a + nv + 2, a + 1))
    ob = _ob(name, V, F, mat, C, parent=parent)
    m = ob.modifiers.new("t", "SOLIDIFY"); m.thickness, m.offset = thick, 0
    s = ob.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 1
    return ob


def lathe(name, pts, mat, at=(0, 0, 0), n=40, dents=.002, seed=0, parent=None, col=None):
    """Turned things: pts = (radius, height) from the bottom to the top. Jars, bowls, lamps, towers."""
    V, F = [], []
    for k, (r, z) in enumerate(pts):
        for i in range(n):
            a = 2 * math.pi * i / n
            q = 1 + dents / max(r, .01) * noise.noise(Vector((math.cos(a) * 2 + seed * 5, math.sin(a) * 2, z * 14 + seed)))
            V.append((r * q * math.cos(a), r * q * math.sin(a), z))
    for k in range(len(pts) - 1):
        for i in range(n):
            j = (i + 1) % n; F.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    ob = _ob(name, V, F, mat, [rgb(col)] * len(V) if col else None, parent=parent); ob.location = at
    s = ob.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 1
    return ob


def tube(name, pts, radii, mat, n=10, fine=6, parent=None):
    """Ropes, cables, bent posts, rails."""
    P, R = bend(pts, radii, fine)
    V, F = [], []
    for k, p in enumerate(P):
        d = Vector(P[min(k + 1, len(P) - 1)]) - Vector(P[max(k - 1, 0)]); d.normalize()
        u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((0, 1, 0))).normalized(); v = d.cross(u)
        for i in range(n):
            a = 2 * math.pi * i / n; r = R[k] * (1 + .12 * noise.noise(Vector((i * .9, k * .35, R[0] * 90))))
            V.append(Vector(p) + u * (math.cos(a) * r) + v * (math.sin(a) * r))
        if k:
            F += [((k - 1) * n + i, (k - 1) * n + (i + 1) % n, k * n + (i + 1) % n, k * n + i) for i in range(n)]
    F += [tuple(range(n))[::-1], tuple(range(len(V) - n, len(V)))]
    return _ob(name, V, F, mat, parent=parent)


def arch(name, at, w, h, depth, mat, face="-Y", rise=.5, frame=0.0, n=14, parent=None, soft=.006):
    """A plate with a round or pointed top (window, door, gate); frame > 0: only the frame, that wide. face: -Y, +Y, -X, +X."""
    def line(w, h):
        r = w / 2
        return [(-r, 0)] + [(-r * math.cos(math.pi * i / n), h - r * rise * 2 + r * rise * 2 * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(r, 0)]
    out = line(w, h); inn = [(x, z) for x, z in line(w - 2 * frame, h - frame)] if frame else None
    V, F = [], []
    for y in (-depth / 2, depth / 2):
        V += [(x, y, z) for x, z in out]
    m = len(out)
    if inn:
        for y in (-depth / 2, depth / 2):
            V += [(x, y, z) for x, z in inn]
        for i in range(m - 1):
            F += [(i, i + 1, 2 * m + i + 1, 2 * m + i), (m + i + 1, m + i, 3 * m + i, 3 * m + i + 1), (i + 1, i, m + i, m + i + 1), (2 * m + i, 2 * m + i + 1, 3 * m + i + 1, 3 * m + i)]
    else:
        F += [tuple(range(m)), tuple(range(2 * m - 1, m - 1, -1))] + [(i + 1, i, m + i, m + i + 1) for i in range(m - 1)]
    ob = _ob(name, V, F, mat, smooth=False, parent=parent); ob.location = at
    ob.rotation_euler.z = {"-Y": 0, "+Y": math.pi, "-X": -math.pi / 2, "+X": math.pi / 2}[face]
    b = ob.modifiers.new("soft", "BEVEL"); b.width, b.segments, b.limit_method = soft, 2, "ANGLE"
    return ob


def sign(text, at, size, board, letters, face_turn=0.0, tilt=0.0, font=None, w=None, h=None, parent=None, deep=.004):
    c = bpy.data.curves.new("sign", "FONT"); c.body, c.size, c.extrude, c.bevel_depth, c.align_x, c.align_y = text, size, deep, deep * .7, "CENTER", "CENTER"
    if font:
        c.font = bpy.data.fonts.load(font, check_existing=True)
    t = bpy.data.objects.new("sign_text", c); bpy.context.scene.collection.objects.link(t); c.materials.append(letters)
    bpy.context.view_layer.update()
    b = block("sign_board", at, (w or t.dimensions.x + size * .9, .030, h or size * 1.7), board, (0, tilt, face_turn), .008, .0008, parent=parent)
    t.parent = b; t.location, t.rotation_euler = (0, -.0165 - deep * 1.7, 0), (math.pi / 2, 0, 0)
    return b


def stones(x0, x1, y0, y1, size=.150, high=.040, vox=.0085, seed=3, sink=None):
    """Cobbles: every stone its own round top, colour and height; joints of earth; puddles lie as real water on top."""
    rnd = np.random.default_rng(seed)
    X, Y = np.meshgrid(np.arange(x0, x1, vox), np.arange(y0, y1, vox), indexing="ij")
    wx = X + .030 * np.sin(5.1 * Y + 1.3) + .02 * np.sin(9 * X); wy = Y + .030 * np.sin(4.3 * X)
    gi, gj = np.floor(wx / size).astype(int), np.floor(wy / size).astype(int)
    f1, f2, idx = np.full(X.shape, 9.), np.full(X.shape, 9.), np.zeros(X.shape, int)
    M = 512; jit = rnd.uniform(.12, .88, (M, M, 2)); val = rnd.random((M, M, 3))
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            i, j = gi + a, gj + b; p = jit[i % M, j % M]
            d = np.hypot(wx - (i + p[..., 0]) * size, (wy - (j + p[..., 1]) * size) * 1.12)
            near = d < f1
            f2 = np.where(near, f1, np.minimum(f2, d)); idx = np.where(near, (i % M) * M + j % M, idx); f1 = np.where(near, d, f1)
    e = np.clip((f2 - f1) / (size * .62), 0, 1); v = val.reshape(-1, 3)[idx]
    top = np.sqrt(1 - (1 - e) ** 2.2)
    big = .012 * np.sin(1.7 * X + .6) * np.sin(2.1 * Y) + .007 * np.sin(4.7 * X + 2 * Y)
    tilt = (v[..., 1] - .5) * (wx - (gi + .5) * size) * .10 + (v[..., 2] - .5) * (wy - (gj + .5) * size) * .10
    rough = .0016 * np.sin(61 * X + 9 * v[..., 0]) * np.sin(57 * Y + 5 * v[..., 1])
    Z = high * (top * (.72 + .45 * v[..., 0]) - .78) + tilt * top + big + rough * top
    if sink is not None:
        Z = Z - sink(X, Y)
    pal = np.array([rgb(c) for c in ("#8d7f76", "#9d8468", "#74707c", "#a88a6c", "#6a6568")]); C = pal[(v[..., 2] * 4.99).astype(int)] * (.62 + .5 * v[..., 1:2])
    C = C * np.clip(.35 + .75 * top, 0, 1)[..., None] + np.array(rgb("#2b211b")) * np.clip(.65 - .75 * top, 0, 1)[..., None]
    nx, ny = X.shape; V = np.c_[X.ravel(), Y.ravel(), Z.ravel()].astype(np.float32)
    g = np.arange(nx * ny).reshape(nx, ny); Q = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("stones"); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(Q.size); me.loops.foreach_set("vertex_index", Q.astype(np.int32).ravel()); me.polygons.add(len(Q)); me.polygons.foreach_set("loop_start", (np.arange(len(Q)) * 4).astype(np.int32))
    me.update(calc_edges=True)
    a = me.attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.c_[C.reshape(-1, 3), np.ones(len(V))].astype(np.float32).ravel())
    me.shade_smooth(); ob = bpy.data.objects.new("stones", me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(_stone())
    return ob


def _stone():
    m, t, b = S._new("Stone")
    if t:
        n = S.N(t); c = n.mix(n.ramp(n.noise(40, 6, .65), .3, .72), S._col(n), (.62, .58, .56), "MULTIPLY")
        n.link(c, b.inputs["Base Color"])
        n.link(n.ramp(n.noise(2.4, 5, .6), .38, .62, (.10,) * 3 + (1,), (.46,) * 3 + (1,)), b.inputs["Roughness"])             # wet here, damp there
        b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .35, .06
        n.bump([(n.noise(70, 5), .30, .004), (n.noise(420, 3), .18, .0008)], b)
    return m


def water(level=-.0160, size=30):
    m, t, b = S._new("Water")
    if t:
        n = S.N(t); b.inputs["Base Color"].default_value = (.030, .024, .020, 1); b.inputs["Roughness"].default_value = .025; b.inputs["IOR"].default_value = 1.33
        n.bump([(n.noise(16, 2), .05, .004)], b)
    return _ob("water", [(-size, -size, level), (size, -size, level), (size, size, level), (-size, size, level)], [(0, 1, 2, 3)], m)


def ground():
    stones(-3.2, 9.5, -3.3, .75, sink=lambda X, Y: .016 * np.exp(-((X + .9) / .8) ** 2 - ((Y + 1.35) / .35) ** 2) + .015 * np.exp(-((X - 2.2) / 1.1) ** 2 - ((Y + 1.7) / .3) ** 2) + .012 * np.exp(-((X - .5) / .5) ** 2 - ((Y + 2.3) / .4) ** 2))
    water()


PAINTS = ("#b98a4a", "#5d8076", "#a5583f", "#8f9a86", "#c2a878", "#6b6f86")


def _wall(paint, seed):
    """Painted plaster in two layers, fallen off in big patches; brick-coloured ground below."""
    m, t, b = S._new(f"Wall_{paint}_{seed}")
    if t:
        n = S.N(t); p = rgb(paint); geo = n.add("NewGeometry").outputs["Position"]
        mp = n.add("Mapping"); mp.inputs["Location"].default_value = (seed * 3.7, seed * 1.3, seed * 2.1); n.link(geo, mp.inputs["Vector"]); v = mp.outputs[0]
        big = n.noise(1.7, 9, .60, vec=v, dist=.35); fine = n.noise(7, 8, .65, vec=v)
        coat = n.mix(n.ramp(fine, .3, .7), tuple(x * .62 for x in p), tuple(min(1, x * 1.12) for x in p))
        under = n.mix(n.ramp(n.noise(11, 7, .7, vec=v), .3, .7), (.30, .20, .12), (.62, .47, .31))
        deep = n.mix(n.ramp(n.noise(5, 6, vec=v), .35, .65), (.17, .075, .045), (.30, .15, .085))
        a, a2 = n.ramp(big, .555, .568), n.ramp(big, .640, .652)
        c = n.mix(a2, n.mix(a, coat, under), deep)
        z = n.add("SeparateXYZ"); n.link(geo, z.inputs[0]); low = n.add("MapRange", i_From_Min=0, i_From_Max=.7, i_To_Min=.38, i_To_Max=1); n.link(z.outputs["Z"], low.inputs["Value"])
        c = n.mix(1.0, c, n.mix(low.outputs[0], (.30, .27, .26), (1, 1, 1)), "MULTIPLY")                                              # damp and dirt at the foot
        n.link(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .82
        ia, ib = n.add("Invert"), n.add("Invert"); n.link(a, ia.inputs["Color"]); n.link(a2, ib.inputs["Color"])
        n.bump([(ib.outputs[0], .8, .014), (ia.outputs[0], .9, .012), (fine, .45, .010), (n.noise(48, 6, vec=v), .30, .003)], b)
    return m


def house(x, side, w, h, paint, seed, deep=1.2, front=0.0, storeys=2, balcony=False, lit=(1,), door=True):
    """side +1: behind the stall row (front looks to -Y), -1: the other side of the street."""
    rnd = random.Random(seed); wood = S.painted_wood(f"Trim_{seed % 3}", ("#3f5a55", "#6b3a2a", "#4a4a5c")[seed % 3], worn=.6, grain=(4, 4, .6))
    glow = S.plain("Window_light", "#ffb45a", .5, glow=2.6); dark = S.plain("Window_dark", "#1b2436", .15)
    y0 = front; d = -side; f = "-Y" if side > 0 else "+Y"
    block(f"house{seed}", (x, y0 + side * deep / 2, h / 2 - .05), (w, deep, h + .1), _wall(paint, seed), (0, 0, rnd.uniform(-.8, .8)), .03, .018, .16, seed)
    stone = _wall("#a08c70", seed + 40)
    block("ledge", (x, y0 + d * .02, h - .02), (w + .12, .20, .10), stone, (0, 0, 0), .02, .008, seed=seed)
    block("ledge2", (x, y0 + d * .01, h * .52), (w + .03, .10, .055), stone, (0, 0, 0), .015, .006, seed=seed)
    for k in range(int(w / .13)):
        block("tooth", (x - w / 2 + .09 + k * .13, y0 + d * .045, h - .105), (.045, .10, .07), stone, soft=.008, wonky=.003, step=9, seed=k)
    n = max(1, int(w / .75)); q = 0
    for st in range(storeys):
        for i in range(n):
            wx = x + (i - (n - 1) / 2) * w / n + rnd.uniform(-.02, .02); z = h * (.60 if st else .16); on = q in lit; q += 1
            if st == 0 and door and i == 0:
                arch("door", (wx, y0 + d * .012, 0), .44, .90, .05, wood, f, .5); arch("doorframe", (wx, y0 + d * .03, 0), .56, .97, .09, stone, f, .5, .065); continue
            hh = .56 if st else .50
            arch("glass", (wx, y0 + d * .004, z), .30, hh, .03, glow if on else dark, f, .45)
            arch("frame", (wx, y0 + d * .035, z - .01), .42, hh + .07, .085, stone, f, .45, .055)
            for g in (-.05, .05):
                block("bar", (wx + g, y0 + d * .026, z + hh * .42), (.014, .018, hh * .84), wood, soft=.003, wonky=.001, step=9)
            block("bar", (wx, y0 + d * .026, z + hh * .5), (.30, .018, .014), wood, soft=.003, wonky=.001, step=9)
            block("sill", (wx, y0 + d * .055, z - .03), (.48, .13, .04), stone, soft=.01, wonky=.003)
            if rnd.random() < .7:
                for s in (-1, 1):
                    a = rnd.uniform(8, 50); block("shutter", (wx + s * (.21 + .07 * math.cos(math.radians(a))), y0 + d * (.07 + .07 * math.sin(math.radians(a))), z + hh * .42), (.15, .018, hh * .86), wood, (0, 0, s * d * a), .005, .003)
    if balcony:
        z = h * .56
        block("balcony", (x, y0 + d * .17, z), (w * .62, .36, .05), stone, soft=.015, wonky=.005)
        for i in range(int(w * .62 / .085) + 1):
            lathe("post", [(.012, 0), (.020, .05), (.010, .12), (.021, .19), (.012, .25)], wood, (x - w * .31 + i * .085, y0 + d * .33, z + .02), 10, 0)
        block("rail", (x, y0 + d * .33, z + .29), (w * .64, .045, .035), wood, soft=.01, wonky=.003)
    return h


def street():
    rows = [(-2.55, 1.7, 3.1, 0, .5), (2.35, 1.75, 3.6, 2, .28), (4.15, 1.7, 3.0, 5, .34), (5.95, 1.8, 3.9, 1, .22), (7.9, 1.9, 3.3, 4, .30)]
    for i, (x, w, h, p, fr) in enumerate(rows):
        house(x, 1, w, h, PAINTS[p], 11 + i, front=fr, balcony=i in (1, 3), lit=(3,) if i % 2 else (2,), storeys=2)
    for i, (x, w, h, p) in enumerate([(-2.3, 1.8, 3.3, 4), (-.35, 1.9, 2.9, 0), (1.6, 1.8, 3.5, 5), (3.5, 1.8, 3.0, 2), (5.4, 1.8, 3.7, 3), (7.3, 1.8, 3.2, 0)]):
        house(x, -1, w, h, PAINTS[p], 31 + i, front=-3.0, balcony=i in (1, 4), lit=(2, 0) if i % 2 else (3,))
    st = _wall("#8c8ea6", 77)                                                                            # the gate at the end, and a tower
    arch("gate", (10.6, -1.4, -.05), 5.2, 3.2, .7, st, "-X", .2, 1.55, soft=.03)
    block("gate_top", (10.6, -1.4, 3.3), (.8, 5.4, .22), st, soft=.03, wonky=.01)
    for i in range(9):
        block("crown", (10.4, -3.9 + i * .62, 3.55), (.30, .34, .30), st, soft=.03, wonky=.01)
    lathe("tower", [(.62, 0), (.60, 3.9), (.74, 4.0), (.74, 4.12), (.50, 4.2), (.48, 5.1), (.62, 5.2), (.60, 5.3), (.46, 5.65), (.20, 6.0), (.03, 6.35), (.01, 6.7)], st, (12.6, -.9, 0), 28, .02)
    lathe("clock", [(0, 0), (.30, 0), (.33, .05), (0, .05)], S.plain("Clock", "#ffd28a", .5, glow=2.2), (12.10, -.9, 4.65)).rotation_euler = (0, -math.pi / 2, 0)


def brass_lamp(at, turn=0.0, k=1.0, name="wish_lamp"):
    """The old lamp from the story."""
    c = Clay((-.16, -.07, -.01), (.17, .07, .17), .0017, .02); g = "#b98a3c"
    c.ball((0, 0, .050), (.066, .052, .034), g).limb((0, 0, .004), (0, 0, .022), .036, .020, g, .012).ball((0, 0, .004), (.038, .034, .006), g, .004)
    c.string([(.045, 0, .046), (.090, 0, .052), (.122, 0, .074), (.142, 0, .092)], [.026, .017, .0125, .0145], g, .018, 5).ball((.147, 0, .098), (.013, .011, .010), "#241a10", .003, cut=True)
    c.string([(-.050, 0, .064), (-.090, 0, .092), (-.128, 0, .080), (-.128, 0, .046), (-.095, 0, .034), (-.056, 0, .040)], [.008, .0075, .007, .007, .0075, .009], g, .008, 5)
    c.ball((0, 0, .084), (.030, .026, .014), g, .006).ball((0, 0, .102), .008, g, .006).ball((0, 0, .114), .0055, g, .002)
    for i in range(12):
        a = i * math.pi / 6; c.string([(math.cos(a) * .055, math.sin(a) * .043, .070), (math.cos(a) * .067, math.sin(a) * .053, .050), (math.cos(a) * .052, math.sin(a) * .041, .030)], [.001, .0026, .001], None, .004, cut=True)
    ob = c.mesh(name, S.plain("Brass", "#c9963f", .26, 1.0, .25)); ob.location, ob.scale, ob.rotation_euler = at, (k,) * 3, (0, 0, math.radians(turn))
    return ob


def hanging_lamp(at, drop=.35):
    m = S.plain("Tin", "#3c4a45", .45, 1.0, .3); x, y, z = at
    lathe("shade", [(.150, 0), (.152, .004), (.120, .040), (.060, .080), (.030, .100), (.028, .130), (.012, .140)], m, at, 40, .003).modifiers.new("t", "SOLIDIFY").thickness = .004
    lathe("bulb", [(0, -.052), (.022, -.046), (.034, -.022), (.030, .004), (.016, .030), (.014, .050)], S.plain("Bulb", "#ffc27a", .3, glow=26), at, 24, 0)
    tube("cable", [(x, y, z + .13), (x + .006, y, z + .13 + drop / 2), (x, y, z + .13 + drop)], .0045, S.plain("Cable", "#17130f", .7))
    l = bpy.data.lights.new("lamp", "POINT"); l.energy, l.color, l.shadow_soft_size = 30, (1, .77, .52), .05
    o = bpy.data.objects.new("lamp", l); bpy.context.scene.collection.objects.link(o); o.location = (x, y, z - .070)
    return o


def stall(name="THREE WISHES", awning=("#3d8278", "#dcc79a")):
    """Opening 1.9 m wide at y = 0 ... 1.0; counter top at 0.56 m; the seller stands at (0.25, 0.42), the customer at (-0.25, -0.62)."""
    rnd = random.Random(5); paint = S.painted_wood("Stall_paint", "#28605c", worn=.62, grain=(9, 9, .8)); beam = S.painted_wood("Beam", "#5a3a22", "#7a5230", .8, grain=(9, 9, .8))
    plank = S.painted_wood("Plank", "#6d4527", "#8a5c36", .85, grain=(.8, 9, 9)); wall = _wall("#c08f45", 3)
    block("back", (0, 1.02, .95), (2.1, .08, 2.0), _wall("#46362c", 5), soft=.01, wonky=.01); block("left", (-1.0, .52, 1.55), (.14, 1.0, 3.1), wall, soft=.03, wonky=.014, seed=2); block("right", (1.0, .52, 1.55), (.14, 1.0, 3.1), wall, soft=.03, wonky=.014, seed=3)
    block("above", (0, .55, 2.52), (2.14, .96, 1.20), _wall("#2d5f78", 4), soft=.03, wonky=.016, step=.12); block("roofline", (0, .06, 3.12), (2.3, .3, .10), _wall("#a08c70", 44), soft=.02, wonky=.008)
    block("ceiling", (0, .52, 1.88), (1.9, 1.0, .05), beam); block("floor", (0, .55, .01), (1.9, 1.0, .06), plank)
    for x in (-.45, .45):                                                                                # two windows over the stall
        arch("glass", (x, .062, 2.28), .30, .54, .03, S.plain("Window_dark", "#1b2436", .15) if x < 0 else S.plain("Window_light", "#ffb45a", .5, glow=2.6), "-Y", .45); arch("frame", (x, .045, 2.27), .42, .61, .085, _wall("#a08c70", 44), "-Y", .45, .055)
        block("sill", (x, .02, 2.25), (.5, .14, .04), beam)
    blue = S.painted_wood("Post_paint", "#234a78", worn=.42, grain=(9, 9, .8))                          # two painted posts frame the picture and give the warm faces a cool neighbour
    for x in (-.52, .52):
        block("frame_post", (x, .56, 1.20), (.10, .06, 1.30), blue, (0, 0, 0), .01, .006, .07, 3)
    block("frame_beam", (0, .56, 1.76), (1.9, .06, .12), blue, (0, 0, 0), .01, .006, .07, 4)
    # counter of single boards
    for i in range(13):
        x = -.90 + i * .15; block("board", (x, -.01, .265), (.142, .032, .53), paint, (rnd.uniform(-.6, .6), rnd.uniform(-.7, .7), 0), .007, .003, .07, i)
    for i in range(3):
        block("top", (0, -.035 + i * .098, .548 + rnd.uniform(-.002, .002)), (1.98, .094, .036), plank, (0, rnd.uniform(-.15, .15), rnd.uniform(-.2, .2)), .009, .004, .07, 20 + i)
    block("strip", (0, -.040, .09), (1.94, .03, .07), beam); block("strip", (0, -.040, .485), (1.94, .03, .05), beam)
    for x in (-.93, .93):                                                                                # bent posts
        tube("post", [(x, -.05, 0), (x + .02, -.07, .5), (x - .02, -.06, 1.1), (x + .01, -.10, 1.72)], [.040, .034, .031, .036], beam, 12)
        tube("strut", [(x, -.08, 1.42), (x, -.30, 1.60), (x, -.58, 1.70)], [.020, .018, .020], beam)
    tube("pole", [(-1.08, -.62, 1.70), (0, -.63, 1.685), (1.10, -.62, 1.70)], [.022, .019, .022], beam)
    # awning: heavy striped cloth, hanging between the ribs, patched, frayed at the edge
    edge = [.050 * (.5 + noise.noise(Vector((i * .085, 1, 4)))) + .030 * abs(noise.noise(Vector((i * .31, 5, 2)))) for i in range(181)]

    def cloth(u, v):
        x = -1.10 + 2.20 * u; sag = .030 * math.sin(math.pi * ((u * 4) % 1)) ** 2
        if v < .68:
            t = v / .68; y, z = .03 - .705 * t, 1.97 - .235 * t - sag * math.sin(math.pi * t) * 1.3
        else:
            t = (v - .68) / .32; y, z = -.677 - .018 * math.sin(t * 2) - .014 * math.sin(u * 47), 1.735 - .20 * t - sag * .5
        w = noise.noise(Vector((u * 13, v * 5, 1))) * .012 + noise.noise(Vector((u * 40, v * 16, 2))) * .005
        return x, y + w, z + w
    sheet("awning", cloth, 180, 60, S.cloth("Canvas", 900, .25), lambda u, v: awning[int(u * 11) % 2] if not (.33 < u < .40 and .30 < v < .55) else "#a5643a", .006,
          lambda u, v: v < 1 - edge[int(u * 180)] * 2.2)
    sign(name, (0, -.735, 1.475), .088, S.painted_wood("Sign", "#8d2f26", worn=.45, grain=(.8, 9, 9)), S.plain("Letters", "#f0d79a", .5), font=(__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/georgiab.ttf"), tilt=1.2)      # hangs under the cloth on two strings
    for x in (-.30, .30):
        tube("string", [(x, -.735, 1.53), (x * 1.02, -.70, 1.62), (x * 1.03, -.63, 1.69)], [.004, .004, .004], beam)
    # shelves with goods
    goods = [("#70442f", 0), ("#4e6b62", 0), ("#94784a", 0), ("#4b4656", 0), ("#c7b48e", 0)]
    for k, z in enumerate((.78, 1.10, 1.42)):
        block("shelf", (0, .86, z), (1.86, .24, .030), plank, (0, rnd.uniform(-.3, .3), 0), .007, .004, .1, k); x = -.80
        while x < .82:
            r = rnd.uniform(.034, .060); h = rnd.uniform(.10, .20); c, _ = rnd.choice(goods); t = rnd.random(); y = .85 + rnd.uniform(-.03, .03)
            if t < .45:
                lathe("jar", [(0, 0), (r * .8, 0), (r, h * .15), (r, h * .65), (r * .62, h * .85), (r * .68, h), (r * .55, h), (r * .5, h * .8)], S.plain(f"Glaze_{c}", c, .32, 0, .25), (x, y, z + .015), 28, .003, x * 9)
                lathe("lid", [(0, .018), (r * .4, .016), (r * .72, .006), (r * .72, 0), (0, 0)], S.plain("Cork", "#a37a4c", .9, 0, .6), (x, y, z + .015 + h), 20, .002)
            elif t < .72:
                lathe("tin", [(0, 0), (r, 0), (r, h * .8), (r * 1.05, h * .8), (r * 1.05, h * .92), (0, h * .92)], S.plain("Old_tin" if t < .6 else "Old_brass", "#8f8a80" if t < .6 else "#b0843c", .38, 1.0, .35), (x, y, z + .015), 28, .003, x * 7)
            else:
                for i in range(rnd.randint(2, 4)):
                    lathe("bowl", [(0, .0), (r * .5, 0), (r * 1.02, .034), (r * .95, .036), (r * .4, .008)], S.plain("Terra", "#8a5638", .8, 0, .4), (x + rnd.uniform(-.004, .004), y, z + .015 + i * .024), 28, .003, i)
            x += r * 2 + rnd.uniform(.022, .060)
    lamp = hanging_lamp((-.02, .12, 1.36), .38)
    for x, y, z, k, a in ((.62, .05, .566, .8, 200), (.42, .15, .566, .65, 20)):
        brass_lamp((x, y, z), a, k, "lamp_for_sale")
    # things in front: bench, barrel, sacks, crate
    for i in range(2):
        block("bench", (.62, -.40 + i * .115, .285), (.62, .108, .034), plank, (0, 1, rnd.uniform(-1, 1)), .009, .004, .07, 60 + i)
    for x in (.38, .86):
        for y in (-.40, -.28):
            block("leg", (x, y, .135), (.048, .048, .27), beam, (3 if y < -.35 else -3, 0, 0), .008, .003)
    lathe("pot", [(0, 0), (.09, 0), (.135, .10), (.14, .22), (.085, .33), (.092, .37), (.078, .37), (.07, .32)], S.plain("Glaze_big", "#3f6a80", .35, 0, .35), (-1.22, -.30, 0), 40, .008); lathe("potlid", [(0, .05), (.03, .045), (.10, .012), (.10, 0), (0, 0)], S.plain("Cork", "#a37a4c", .9, 0, .6), (-1.22, -.30, .37), 30, .004)
    lathe("pot", [(0, 0), (.08, 0), (.115, .08), (.11, .19), (.075, .25), (.082, .28), (.066, .28)], S.plain("Terra", "#8a5638", .8, 0, .4), (-1.02, -.44, 0), 36, .008)
    return {"lamp": lamp, "counter": .566}


def faces_light(at=(0, -1.9, 1.35), look=(0, 0, .9), energy=9):
    """Soft warm light from beside the camera, so that no face sinks into the dark."""
    return area("face_light", at, look, energy, .9, (1, .80, .62))


def haze(x, strength=.12, colour="#5c76b5"):
    """Evening air between the houses: a big veil the light passes through."""
    m = bpy.data.materials.new("Haze"); m.use_nodes = True; t = m.node_tree; n = S.N(t); t.nodes.remove(t.nodes["Principled BSDF"])
    e = n.add("Emission", i_Strength=.95); e.inputs["Color"].default_value = (*rgb(colour), 1); tr = n.add("BsdfTransparent"); mx = n.add("MixShader")
    z = n.add("SeparateXYZ"); n.link(n.add("NewGeometry").outputs["Position"], z.inputs[0]); f = n.add("MapRange", i_From_Min=0, i_From_Max=4.5, i_To_Min=strength * 1.5, i_To_Max=strength * .35); n.link(z.outputs["Z"], f.inputs["Value"])
    n.link(f.outputs[0], mx.inputs[0]); n.link(tr.outputs[0], mx.inputs[1]); n.link(e.outputs[0], mx.inputs[2]); n.link(mx.outputs[0], t.nodes["Material Output"].inputs["Surface"])
    ob = _ob("haze", [(x, -9, -1), (x, 9, -1), (x, 9, 9), (x, -9, 9)], [(0, 1, 2, 3)], m)
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    return ob


def area(name, at, look, energy, size, colour, shine=False):
    """shine=True: brass and glass mirror the lamp (needed in dark rooms, otherwise metal is black)."""
    l = bpy.data.lights.new(name, "AREA"); l.energy, l.size, l.color = energy, size, colour
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = at
    o.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); o.visible_glossy = shine or S.MAKE["shine"]
    return o


def dusk(st=None, sky=("#a9b9e2", "#5672b8", "#2c4384")):
    """Blue hour: cool sky, warm lamp. The lamp is always the brightest thing and faces are lit by it."""
    w = bpy.data.worlds.new("dusk"); bpy.context.scene.world = w; w.use_nodes = True; n = S.N(w.node_tree); bg = w.node_tree.nodes["Background"]
    z = n.add("SeparateXYZ"); n.link(n.add("TexCoord").outputs["Generated"], z.inputs[0]); r = n.add("ValToRGB"); e = r.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0, (*rgb(sky[0]), 1), .75, (*rgb(sky[2]), 1); m = e.new(.28); m.color = (*rgb(sky[1]), 1)
    n.link(z.outputs["Z"], r.inputs["Fac"]); c = n.mix(n.ramp(n.noise(2.6, 7, .6, vec=n.add("TexCoord").outputs["Generated"], stretch=(1, 1, 3.5)), .42, .78), r.outputs[0], tuple(min(1, x * 1.9) for x in rgb(sky[0])), "MIX")
    n.link(n.mix(.35, r.outputs[0], c), bg.inputs[0]); bg.inputs[1].default_value = 1.35
    area("sky_fill", (-2.5, -2.6, 3.2), (0, 0, .6), 110, 2.6, (.56, .68, 1)); area("rim", (3.2, -1.6, 2.6), (0, -.3, .8), 70, .9, (.62, .74, 1))
    for x, s in ((3.2, .07), (5.0, .12), (6.8, .16), (8.8, .20)):
        haze(x, s)
    for x, y, zz in ((2.9, .10, 1.75), (5.4, -2.8, 1.8), (6.6, .05, 1.7)):                                # small lamps along the street
        lathe("streetlamp", [(0, -.06), (.03, -.05), (.045, 0), (.02, .06)], S.plain("Bulb2", "#ffb765", .4, glow=18), (x, y, zz), 14, 0)
        l = bpy.data.lights.new("s", "POINT"); l.energy, l.color, l.shadow_soft_size = 22, (1, .62, .3), .06; o = bpy.data.objects.new("s", l); bpy.context.scene.collection.objects.link(o); o.location = (x, y - .12 if y > -1 else y + .12, zz)


def camera(at, look, lens=50, focus=None, blur=2.0, size=(1080, 1920), quick=False, out=None, samples=None):
    """focus: the place that is sharp; blur: small number = more blur behind."""
    sc = bpy.context.scene; c = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", c); sc.collection.objects.link(o); sc.camera = o
    o.location, o.rotation_euler, c.lens = at, (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler(), lens; c.clip_start = .02
    if focus:
        c.dof.use_dof, c.dof.aperture_fstop = True, blur; c.dof.focus_distance = (Vector(focus) - Vector(at)).dot((Vector(look) - Vector(at)).normalized())
    sc.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; kind = "METAL" if __import__("sys").platform == "darwin" else "OPTIX"; p.compute_device_type = kind; p.get_devices()
    for d in p.devices:
        d.use = d.type == kind
    y = sc.cycles; y.device, y.samples, y.use_adaptive_sampling, y.adaptive_threshold, y.use_denoising, y.denoiser = "GPU", samples or (48 if quick else 160), True, .03, True, "OPENIMAGEDENOISE"
    y.denoising_input_passes, y.max_bounces, y.sample_clamp_indirect, y.caustics_reflective, y.caustics_refractive, y.use_light_tree = "RGB_ALBEDO_NORMAL", 7, 4, False, False, True
    y.device = __import__("os").environ.get("ENGINE_GPU", "GPU"); y.denoising_use_gpu = y.device == "GPU"; sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = *size, 50 if quick else 100
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
    if out:
        sc.render.filepath = out
    return o


def passes(on=True):
    """For the drawn looks (draw.py): colour, depth, shape and light in one .exr. Every single part gets its own number."""
    sc = bpy.context.scene; v = sc.view_layers[0]; i = sc.render.image_settings
    if not on:
        i.media_type = "IMAGE"; i.file_format = "PNG"; return
    v.use_pass_z = v.use_pass_normal = v.use_pass_diffuse_color = v.use_pass_glossy_color = v.use_pass_emit = v.use_pass_object_index = True
    for k, o in enumerate(o for o in bpy.data.objects if o.type in ("MESH", "FONT")):
        o.pass_index = k + 1; o["n"] = k + 1
        if o.name.startswith("haze") or "_lens" in o.name:
            o.hide_render = True
    for o in bpy.data.objects:                                                                          # painted words belong to their board: colour, no second outline
        if (o.type == "FONT" or o.name.startswith("words")) and o.parent and o.parent.type == "MESH":
            o.pass_index = o.parent.pass_index
    for m in bpy.data.materials:                                                                        # a drawing shows the shape, not the pores
        for q in (m.node_tree.nodes if m.use_nodes else ()):
            if q.type == "BUMP":
                q.inputs["Strength"].default_value = 0
    i.media_type = "MULTI_LAYER_IMAGE"; i.file_format = "OPEN_EXR_MULTILAYER"; i.color_depth = "16"; i.exr_codec = "DWAA"


def quality(samples=64, percent=100):
    sc = bpy.context.scene; sc.cycles.samples, sc.render.resolution_percentage = samples, percent
