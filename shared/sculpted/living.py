"""LIVING THINGS THAT LOOK FILMED: translucent frosted-glass blood cells, ruffled white cells, platelets, vessel folds, drifting veils, spun-glass fibrin bundles, real backlit haze. Measured against a filmed-looking reference on 29 December.

    import living as V
    V.cells(1100, seed=4)                      a vessel packed tight with translucent red cells, no two alike, near to far (lens looks along +Y)
    V.crowd_bio(platelets=24, whites=8)        pale translucent platelets and ruffled macrophages filling the space left between red cells
    V.vessel_wall()                            curved biological vessel tunnel with longitudinal folds that let the deep light shine through
    V.veils(16)                                drifting translucent membranous folds catching the deep amber glow across depth layers
    V.light()                                  one strong lamp deep behind in thin forward-scattering haze, thin wet strip glints in front
    V.camera_look(cam)                         focus, Filmic High Contrast, optical Fog Glow halation, fast OptiX bounce limits
    V.net(points_box=((-2.2, 3.8, -3.8), (2.2, 8, 3.8)))    gossamer spun-glass fibrin bundles with webbed junctions and wet micro-beads
    V.wet("name", "#c41e06")                   translucent frosted-glass wet material alone, for any living thing. V.cell_mesh(k) one cell alone
Try it in ~20 seconds:  blender -b --factory-startup -P shared/sculpted/living.py -- OUT.png [net]

WHY IT LOOKS REAL, and what made four versions look like biscuits:
1. NEVER paint a glow on the outline (Layer Weight or Fresnel into Emission). It gives every cell the same bright ring, like an X-ray. The edge and thin dimple glow by themselves when a real lamp stands BEHIND a translucent thing.
2. REAL translucency + frosted-glass surface: Transmission + Volume Absorption (Beer-Lambert: thin dimples glow lighter, thick rims turn deeper ruby, objects behind show faintly through) under fine sandpaper micro-grain and a thin hard clear coat (broken razor-thin wet streaks, never leather or plastic).
3. ONE strong lamp deep in the picture, in thin forward-scattering haze, shining through a packed river of cells, translucent vessel folds, and drifting membranous veils.
4. NO TWO ALIKE, and bent by real forces (cell_press.py: red_cells_flow.npz gentle shear mixed with red_cells.npz stronger squeezes). Never dent a cell with noise.
5. Inhabited plasma: red cells packed tight near, middle, and far; spaces between filled by translucent pale platelets (thin arms) and macrophages/white blood cells (ruffled folded skin, reaching arms).
"""
import bmesh, math, os, random, sys
import bpy, numpy as np
from mathutils import Vector, Euler, noise
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def rgb(h):
    return tuple((v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))) + (1,)


def _put(o, parent=None):
    bpy.context.scene.collection.objects.link(o); o.parent = parent; return o


def _new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    return m, nt, b, out


_CELL_CACHE = {}
_MAT_CACHE = {}


def _get_cached_mat(key, builder):
    m = _MAT_CACHE.get(key)
    if m is not None:
        try:
            _ = m.name
            if bpy.data.materials.get(m.name) is m:
                return m
        except ReferenceError:
            pass
    m = builder()
    _MAT_CACHE[key] = m
    return m


def cell_mesh(k=0, clean=False, flow_mix=0.72, subdiv=0):
    """One red blood cell, radius 1, from parts/red_cells_flow.npz (gentle flow-sheared biconcave discs) mixed with parts/red_cells.npz (harder pressed cups/slippers).
    Cached across stages so all shots share one lightweight mesh bank (3,360 smooth tris each; pass subdiv=1 only if a hero fills the frame). Never dent a cell with noise."""
    p_flow = os.path.join(HERE, "parts", "red_cells_flow.npz")
    p_hard = os.path.join(HERE, "parts", "red_cells.npz")
    use_flow = (not clean) and os.path.exists(p_flow) and ((k * 37) % 100 < int(flow_mix * 100))
    idx = 0 if clean else (k % (24 if use_flow else 18))
    ckey = (use_flow, clean, idx, subdiv)
    hit = _CELL_CACHE.get(ckey)
    if hit is not None:
        try:
            if bpy.data.meshes.get(hit.name) is hit:
                return hit
        except ReferenceError:
            pass
    d = np.load(p_flow if use_flow else p_hard)
    P, F = d["rest"] if clean else d["P"][k % len(d["P"])], d["F"]
    me = bpy.data.meshes.new(f"cell_{'f' if use_flow else 'h'}_{idx}_{subdiv}")
    me.from_pydata([tuple(map(float, p)) for p in P], [], [tuple(map(int, f)) for f in F])
    me.validate()
    bm = bmesh.new(); bm.from_mesh(me)
    for _ in range(2):
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=.32, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    if subdiv > 0:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=subdiv, use_grid_fill=True, smooth=1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for f in me.polygons:
        f.use_smooth = True
    _CELL_CACHE[ckey] = me
    return me


def wet(name="living", paint="#c41e06", through=(1, .20, .035), deep=.15, coat=1.0, grain=2.8, bump=.11, skin=.52, blotch=.18, see=.44, frost=.28, ior=1.39, absorb=None, absorb_density=3.0):
    """Frosted-glass living wet material: real translucency (Transmission + Random Walk SSS + optional Beer-Lambert Volume Absorption so thin places glow lighter and behind shows faintly through),
    fine sandpaper micro-grain (never leather or plastic), and a thin hard clear coat that breaks highlights into crisp wet flecks. Zero Emission."""
    m, nt, b, out = _new_mat(name)
    I, N, L = b.inputs, nt.nodes.new, nt.links.new
    b.subsurface_method = "RANDOM_WALK"
    for k, v in {
        "Subsurface Weight": max(0.0, 1.0 - see * 0.50),
        "Subsurface Radius": through,
        "Subsurface Scale": deep,
        "Subsurface Anisotropy": .68,
        "Transmission Weight": see,
        "IOR": ior,
        "Specular IOR Level": .66,
        "Coat Weight": coat,
        "Coat IOR": 1.44,
    }.items():
        if k in I:
            I[k].default_value = v
    co = N("ShaderNodeTexCoord").outputs["Object"]
    who = N("ShaderNodeObjectInfo").outputs["Random"]

    def cloud(scale, detail, rough=.68, twist=0.):
        n = N("ShaderNodeTexNoise"); n.noise_dimensions = "4D"
        L(co, n.inputs["Vector"]); L(who, n.inputs["W"])
        for k, v in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", twist)):
            n.inputs[k].default_value = v
        return n.outputs[0]

    def turn(x, a, b_, c, d):
        q = N("ShaderNodeMapRange")
        [setattr(q.inputs[i], "default_value", v) for i, v in ((1, a), (2, b_), (3, c), (4, d))]
        L(x, q.inputs[0]); return q.outputs[0]

    # Subtle large hemoglobin density shift + tactile frosted-glass sandpaper micro-grain (visible even after denoising & on a phone!)
    big = cloud(grain, 3, .50, .14)
    sand = cloud(grain * 13.0, 6, .78, .08)
    micro = cloud(grain * 29.0, 4, .75, .04)

    mix = N("ShaderNodeMix"); mix.data_type = "RGBA"; c = rgb(paint)
    L(turn(big, .30, .70, .5 - blotch / 2, .5 + blotch / 2), mix.inputs[0])
    A, B = [x for x in mix.inputs if x.type == "RGBA"]
    A.default_value = tuple(v * .68 for v in c[:3]) + (1,)
    B.default_value = tuple(min(1, v * 1.32) for v in c[:3]) + (1,)
    L(next(x for x in mix.outputs if x.type == "RGBA"), I["Base Color"])

    # Frosted-glass rough body vs crisp wet lipid clearcoat whose roughness ripples to shatter large cream reflections into sharp wet streaks
    L(turn(sand, .26, .74, max(.08, frost - .08), min(.68, frost + .14)), I["Roughness"])
    L(turn(sand, .30, .70, .014, .014 + .082 * min(skin, 1.2)), I["Coat Roughness"])

    last = None
    for x, s, d in ((big, bump * .24, .012), (sand, bump * 1.45 * skin, .005), (micro, bump * 1.15 * skin, .0022)):
        u = N("ShaderNodeBump"); u.inputs["Strength"].default_value, u.inputs["Distance"].default_value = s, d
        L(x, u.inputs["Height"])
        if last:
            L(last, u.inputs["Normal"])
        last = u.outputs[0]
    L(last, I["Normal"])
    coat_bp = N("ShaderNodeBump"); coat_bp.inputs["Strength"].default_value = bump * .55 * skin; coat_bp.inputs["Distance"].default_value = .0038
    L(sand, coat_bp.inputs["Height"]); L(coat_bp.outputs[0], I["Coat Normal"])

    # Analytical Beer-Lambert Volume Absorption (closed manifold meshes only!): thin dimples glow lighter, thick rims richer ruby!
    if absorb is not None:
        va = N("ShaderNodeVolumeAbsorption")
        va.inputs["Color"].default_value = rgb(absorb)
        va.inputs["Density"].default_value = absorb_density
        L(va.outputs[0], out.inputs["Volume"])
    return m


def opal_wet(name="opal", paint="#fff8f2", tint="#f6efe8", see=.58, frost=.26, coat=.0, grain=9.0, bump=.18, veil_alpha=.75):
    """Wispy translucent frosted-jelly material for platelets and macrophages (NO coat dark outline, NO play-doh matte tan look — soft backlit glow!)."""
    m = wet(name, paint=paint, through=(1.0, .92, .84), deep=.38, coat=coat, grain=grain, bump=bump, skin=.65, blotch=.14, see=see, frost=frost, ior=1.22, absorb=None)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    b.inputs["Subsurface Weight"].default_value = .78
    b.inputs["Specular IOR Level"].default_value = .25
    tl = nt.nodes.new("ShaderNodeBsdfTranslucent"); tl.inputs["Color"].default_value = rgb(paint)
    if b.inputs["Normal"].is_linked:
        nt.links.new(b.inputs["Normal"].links[0].from_socket, tl.inputs["Normal"])
    ms = nt.nodes.new("ShaderNodeMixShader"); ms.inputs[0].default_value = .48
    nt.links.new(b.outputs[0], ms.inputs[1]); nt.links.new(tl.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs["Surface"])
    return m


def translucent_wall_mat(name="vessel_wall", paint="#7a1504", thin="#ff6c1a", see=.28, frost=.34, grain=1.8, seam_attr=None):
    """Translucent living vessel wall: thin folds (and optional vertex 'seam' attribute for glowing intercellular borders) let the deep golden lamp glow right through, while thick cell domes hold rich crimson-burgundy."""
    m, nt, b, out = _new_mat(name)
    I, N, L = b.inputs, nt.nodes.new, nt.links.new
    b.subsurface_method = "RANDOM_WALK"
    co = N("ShaderNodeTexCoord").outputs["Object"]
    n1 = N("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = grain; n1.inputs["Detail"].default_value = 5; n1.inputs["Roughness"].default_value = .60; n1.inputs["Distortion"].default_value = .55
    n2 = N("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = grain * 14; n2.inputs["Detail"].default_value = 5; n2.inputs["Roughness"].default_value = .68
    L(co, n1.inputs["Vector"]); L(co, n2.inputs["Vector"])

    def turn(x, a, b_, c, d):
        q = N("ShaderNodeMapRange"); [setattr(q.inputs[i], "default_value", v) for i, v in ((1, a), (2, b_), (3, c), (4, d))]
        L(x, q.inputs[0]); return q.outputs[0]

    mix = N("ShaderNodeMix"); mix.data_type = "RGBA"; c = rgb(paint)
    L(turn(n1.outputs[0], .25, .75, .0, 1.0), mix.inputs[0])
    A, B = [x for x in mix.inputs if x.type == "RGBA"]
    A.default_value = tuple(v * .42 for v in c[:3]) + (1,)
    B.default_value = tuple(min(1, v * 1.65) for v in c[:3]) + (1,)
    L(next(x for x in mix.outputs if x.type == "RGBA"), I["Base Color"])
    I["Subsurface Weight"].default_value = .82
    I["Subsurface Radius"].default_value = (1.0, .28, .05)
    I["Subsurface Scale"].default_value = .24
    I["Transmission Weight"].default_value = see
    I["IOR"].default_value = 1.38
    I["Coat Weight"].default_value = .68
    I["Coat IOR"].default_value = 1.42
    L(turn(n2.outputs[0], .25, .75, max(.14, frost - .10), frost + .16), I["Roughness"])
    L(turn(n2.outputs[0], .25, .75, .06, .18), I["Coat Roughness"])
    bp1 = N("ShaderNodeBump"); bp1.inputs["Strength"].default_value = .32; bp1.inputs["Distance"].default_value = .032
    bp2 = N("ShaderNodeBump"); bp2.inputs["Strength"].default_value = .16; bp2.inputs["Distance"].default_value = .007
    L(n1.outputs[0], bp1.inputs["Height"]); L(n2.outputs[0], bp2.inputs["Height"]); L(bp1.outputs[0], bp2.inputs["Normal"])
    L(bp2.outputs[0], I["Normal"]); L(bp2.outputs[0], I["Coat Normal"])

    # Real translucent pass-through modulated by organic noise (and physical intercellular thin-seam attribute when given) so backlit borders radiate deep amber light naturally
    tr = N("ShaderNodeBsdfTranslucent")
    L(bp2.outputs[0], tr.inputs["Normal"])
    tc = N("ShaderNodeMix"); tc.data_type = "RGBA"; t_rgb = rgb(thin)
    L(turn(n1.outputs[0], .20, .80, .0, 1.0), tc.inputs[0])
    TA, TB = [x for x in tc.inputs if x.type == "RGBA"]
    TA.default_value = tuple(v * .38 for v in t_rgb[:3]) + (1,)
    TB.default_value = t_rgb
    L(next(x for x in tc.outputs if x.type == "RGBA"), tr.inputs["Color"])

    ms = N("ShaderNodeMixShader")
    if seam_attr:
        at = N("ShaderNodeAttribute"); at.attribute_name = seam_attr
        sm = N("ShaderNodeMath"); sm.operation = "MAXIMUM"
        L(turn(n1.outputs[0], .22, .78, .12, .26), sm.inputs[0])
        L(turn(at.outputs["Fac"], .05, .95, .05, .94), sm.inputs[1])
        L(sm.outputs[0], ms.inputs[0])
        # Deeper velvet-garnet domes vs glowing backlit amber-gold thin cell borders
        dm = N("ShaderNodeMix"); dm.data_type = "RGBA"
        L(turn(at.outputs["Fac"], .08, .92, .0, 1.0), dm.inputs[0])
        DA, DB = [x for x in dm.inputs if x.type == "RGBA"]
        DA.default_value = tuple(v * .34 for v in c[:3]) + (1,)
        DB.default_value = tuple(min(1, v * 1.15) for v in t_rgb[:3]) + (1,)
        L(next(x for x in dm.outputs if x.type == "RGBA"), I["Base Color"])
        L(turn(at.outputs["Fac"], .08, .92, .18, .66), I["Transmission Weight"])
        L(turn(at.outputs["Fac"], .10, .90, .52, .18), I["Coat Weight"])
    else:
        L(turn(n1.outputs[0], .22, .78, .28, .54), ms.inputs[0])
    L(b.outputs[0], ms.inputs[1]); L(tr.outputs[0], ms.inputs[2])
    L(ms.outputs[0], out.inputs["Surface"])
    return m


def veil_mat(name="plasma_veil", paint="#ff9842", alpha_hi=.24):
    """Whisper-thin translucent drifting plasma membrane feathered smoothly to zero at all edges so no straight sheet edge ever shows."""
    m, nt, b, out = _new_mat(name)
    N, L = nt.nodes.new, nt.links.new
    tc = N("ShaderNodeTexCoord")
    co, gen = tc.outputs["Object"], tc.outputs["Generated"]
    who = N("ShaderNodeObjectInfo").outputs["Random"]
    n1 = N("ShaderNodeTexNoise"); n1.noise_dimensions = "4D"; n1.inputs["Scale"].default_value = 2.6; n1.inputs["Detail"].default_value = 5; n1.inputs["Roughness"].default_value = .62; n1.inputs["Distortion"].default_value = .85
    L(co, n1.inputs["Vector"]); L(who, n1.inputs["W"])

    def turn(x, a, b_, c, d):
        q = N("ShaderNodeMapRange"); [setattr(q.inputs[i], "default_value", v) for i, v in ((1, a), (2, b_), (3, c), (4, d))]
        L(x, q.inputs[0]); return q.outputs[0]

    # Radial soft edge mask in Generated X-Z space so every veil melts invisibly into the golden haze (zero hard quad edges!)
    sep = N("ShaderNodeSeparateXYZ"); L(gen, sep.inputs["Vector"])
    dx = N("ShaderNodeMath"); dx.operation = "SUBTRACT"; dx.inputs[1].default_value = .5; L(sep.outputs["X"], dx.inputs[0])
    dz = N("ShaderNodeMath"); dz.operation = "SUBTRACT"; dz.inputs[1].default_value = .5; L(sep.outputs["Z"], dz.inputs[0])
    dx2 = N("ShaderNodeMath"); dx2.operation = "MULTIPLY"; L(dx.outputs[0], dx2.inputs[0]); L(dx.outputs[0], dx2.inputs[1])
    dz2 = N("ShaderNodeMath"); dz2.operation = "MULTIPLY"; L(dz.outputs[0], dz2.inputs[0]); L(dz.outputs[0], dz2.inputs[1])
    r2 = N("ShaderNodeMath"); r2.operation = "ADD"; L(dx2.outputs[0], r2.inputs[0]); L(dz2.outputs[0], r2.inputs[1])
    edge_fade = turn(r2.outputs[0], .06, .22, 1.0, .0)

    b.inputs["Base Color"].default_value = rgb(paint)
    b.inputs["Roughness"].default_value = .24
    b.inputs["Coat Weight"].default_value = .65
    b.inputs["Coat Roughness"].default_value = .10
    b.inputs["Transmission Weight"].default_value = .50
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = .14; bp.inputs["Distance"].default_value = .012
    L(n1.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])

    tl = N("ShaderNodeBsdfTranslucent"); tl.inputs["Color"].default_value = rgb(paint); L(bp.outputs[0], tl.inputs["Normal"])
    ms1 = N("ShaderNodeMixShader"); ms1.inputs[0].default_value = .68
    L(b.outputs[0], ms1.inputs[1]); L(tl.outputs[0], ms1.inputs[2])

    mul = N("ShaderNodeMath"); mul.operation = "MULTIPLY"
    L(turn(n1.outputs[0], .32, .74, .0, alpha_hi), mul.inputs[0])
    L(edge_fade, mul.inputs[1])
    tr = N("ShaderNodeBsdfTransparent")
    ms2 = N("ShaderNodeMixShader")
    L(mul.outputs[0], ms2.inputs[0])
    L(tr.outputs[0], ms2.inputs[1]); L(ms1.outputs[0], ms2.inputs[2])
    L(ms2.outputs[0], out.inputs["Surface"])
    return m


def _mesh_tube(bm, pts, radii, seg=10):
    """Appends one smooth tapering organic tube into an existing bmesh."""
    rings = []
    for k, (p, r) in enumerate(zip(pts, radii)):
        if k == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif k == len(pts) - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[k + 1] - pts[k - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(tan.z) < .92 else Vector((1, 0, 0))
        u = tan.cross(up).normalized(); v = tan.cross(u).normalized()
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * i / seg) + v * math.sin(2 * math.pi * i / seg)) * r) for i in range(seg)])
    for j in range(len(rings) - 1):
        for i in range(seg):
            m = (i + 1) % seg
            bm.faces.new((rings[j][i], rings[j][m], rings[j + 1][m], rings[j + 1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def platelet_mesh(seed=0, arm_n=6, arm_len=1.0, mat=None):
    """Real activated platelet in suspension: single seamless closed sculpted ruffled star-membrane with bumpy central dome and undulating wavy rim lobes (ZERO glued-on toothpick tubes!)."""
    R = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=.88)
    n_arms = R.randint(max(5, arm_n), arm_n + 2)
    lobes = [(Vector((math.cos(i * 6.283 / n_arms + R.uniform(-.35, .35)), math.sin(i * 6.283 / n_arms + R.uniform(-.35, .35)), R.uniform(-.28, .28))).normalized(), R.uniform(.32, .65), R.uniform(.22, .38)) for i in range(n_arms)]
    for v in bm.verts:
        p = v.co; d = p.normalized()
        r_xy = math.hypot(d.x, d.y)
        dome = .38 * math.exp(-((r_xy / .46) ** 2))
        ext = sum(amp * (max(0.0, d.dot(ld)) ** (1.0 / max(.16, wid))) for ld, amp, wid in lobes)
        gran = .08 * noise.noise(d * 8.5 + Vector((seed * 2.1, .9, 1.4))) * math.exp(-((r_xy / .54) ** 2))
        wav = .18 * noise.noise(d * 2.8 + Vector((seed * 1.3, 2.2, .5)))
        ang = math.atan2(d.y, d.x)
        ruffle = .14 * math.sin(ang * 5 + seed) * (r_xy ** 1.4)
        scale_xy = .74 + wav + ext + ruffle * .5
        p.x = d.x * scale_xy * 1.06
        p.y = d.y * scale_xy * .95
        p.z = d.z * (.24 + dome * .55) + gran + ruffle * .65
    for _ in range(3):
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=.34, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"platelet_{seed}"); bm.to_mesh(me); bm.free()
    for f in me.polygons:
        f.use_smooth = True
    if mat is not None:
        me.materials.append(mat)
    return me


def white_cell_mesh(seed=0, arm_n=4, arm_len=.75, mat=None):
    """Floating human macrophage/leukocyte (closed smooth volumetric sculpted mesh — ZERO flat floating cards!):
    Soft milky globular cell sculpted with continuous undulating dorsal ruffle ridges and rounded fleshy folds."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=.92)
    for v in bm.verts:
        p = v.co; d = p.normalized()
        w1 = noise.noise(d * 1.9 + Vector((seed * 2.3, 1.1, .7)))
        w2 = noise.noise(d * 3.8 + Vector((.9, seed * 1.4, 3.2)))
        w3 = noise.noise(d * 6.5 + Vector((2.5, .4, seed * 1.7)))
        # Continuous smooth rounded dorsal ruffle ridges (closed organic surface, like real rounded suspension leukocytes!)
        fold = .16 * math.sin((d.x * 4.2 + w1 * 2.6)) * math.cos((d.y * 3.8 + w2 * 2.2))
        ridge = .14 * (1.0 - abs(w2)) ** 1.6
        p *= .86 + .16 * w1 + fold + ridge + .05 * w3
    for _ in range(3):
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=.36, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"white_cell_{seed}"); bm.to_mesh(me); bm.free()
    for f in me.polygons:
        f.use_smooth = True
    if mat is not None:
        me.materials.append(mat)
    return me


def _mesh_bound_r(me):
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v)
    return float(np.linalg.norm(v.reshape(-1, 3), axis=1).max())


class _SpatialGrid:
    def __init__(self, cell_sz=0.95):
        self.s = cell_sz; self.g = {}

    def _k(self, p):
        s = self.s; return (int(math.floor(p.x / s)), int(math.floor(p.y / s)), int(math.floor(p.z / s)))

    def fits(self, p, r, pad=.94):
        s = self.s; cx, cy, cz = self._k(p)
        rr = min(3, max(1, int(math.ceil((r + .65) / s))))
        for dx in range(-rr, rr + 1):
            for dy in range(-rr, rr + 1):
                for dz in range(-rr, rr + 1):
                    for q, qr in self.g.get((cx + dx, cy + dy, cz + dz), ()):
                        if (p - q).length < (r + qr) * pad:
                            return False
        return True

    def add(self, p, r):
        self.g.setdefault(self._k(p), []).append((p, r))


def gummy(name="gummy", size=.32, ink="#a82205", milk_col="#e0460d", eat=6.4, milk=3.0, frost=.35, ior=1.14, sand=.14, coat=1.0, coat_ior=1.46, scatter=True):
    """True silky hemoglobin living cell: light passes through a softly frosted nearly-white wet skin (zero fake outline).
    Deep ruby absorption + restrained crimson scatter keep thin dimples glowing rich scarlet-amber (NO synthetic yellow LED bullseye hotspots!) and thick rims velvety dark garnet.
    Subtle fine sandpaper noise (sand=.14) breaks pale-cream window reflections into crisp liquid wet streaks (never harsh dimpled orange-peel plastic)."""
    m, nt, b, out = _new_mat(name)
    I, N, L = b.inputs, nt.nodes.new, nt.links.new
    for k, v in {
        "Base Color": rgb("#ffe8da"),
        "Transmission Weight": 1.0,
        "Roughness": frost,
        "IOR": ior,
        "Coat Weight": coat,
        "Coat IOR": coat_ior,
        "Coat Roughness": .05,
        "Specular IOR Level": .52,
    }.items():
        if k in I:
            I[k].default_value = v
    co = N("ShaderNodeTexCoord").outputs["Object"]
    who = N("ShaderNodeObjectInfo").outputs["Random"]

    def n4(sc, det, r=.58):
        n = N("ShaderNodeTexNoise"); n.noise_dimensions = "4D"
        L(co, n.inputs["Vector"]); L(who, n.inputs["W"])
        n.inputs["Scale"].default_value = sc; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = r
        return n.outputs[0]

    def rng(x, a, b_, c, d):
        q = N("ShaderNodeMapRange")
        [setattr(q.inputs[i], "default_value", v) for i, v in ((1, a), (2, b_), (3, c), (4, d))]
        L(x, q.inputs[0]); return q.outputs[0]

    soft, pits = n4(4.8, 3, .55), n4(36.0, 3, .68)
    last = None
    for x, st, d in ((soft, .18, .022), (pits, sand, .0045)):
        u = N("ShaderNodeBump"); u.inputs["Strength"].default_value = st; u.inputs["Distance"].default_value = d
        L(x, u.inputs["Height"])
        if last:
            L(last, u.inputs["Normal"])
        last = u.outputs[0]
    L(last, I["Normal"]); L(last, I["Coat Normal"])
    L(rng(soft, .35, .65, .028, .12), I["Coat Roughness"])

    inv = 1.0 / max(.06, float(size))
    va = N("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = rgb(ink)
    va.inputs["Density"].default_value = eat * inv
    if scatter and milk > 0:
        vs = N("ShaderNodeVolumeScatter")
        vs.inputs["Color"].default_value = rgb(milk_col)
        vs.inputs["Density"].default_value = milk * inv
        vs.inputs["Anisotropy"].default_value = .78
        add = N("ShaderNodeAddShader")
        L(va.outputs[0], add.inputs[0]); L(vs.outputs[0], add.inputs[1])
        L(add.outputs[0], out.inputs["Volume"])
    else:
        L(va.outputs[0], out.inputs["Volume"])
    return m


def cells(count=1250, near=2.6, far=22.0, size=(.20, .38), seed=4, paint="#c41e06", skin=.54, kinds=24, middle=.0, parent=None, wide=.42, tall=1.45, avoid=(), pad=1.06, flow_mix=.96, see=.46, frost=.35, absorb="#a82205", absorb_density=3.1, use_gummy=True, gummy_near=10.5, eat=6.4, milk=3.0, sand=.14):
    """Packs translucent cells tightly near, middle, and far (spatial grid accelerated).
    use_gummy=True applies Beer-Lambert gummy() volume shading (density divided by exact cell size!) to near/middle cells; distant blurred cells skip volume scatter for speed."""
    R = random.Random(seed)
    kind = [cell_mesh(k, flow_mix=flow_mix) for k in range(kinds)]
    brs = [_mesh_bound_r(me) for me in kind]
    buckets = [round(size[0] + (size[1] - size[0]) * f, 3) for f in (.15, .42, .70, .98)]
    if use_gummy:
        g_mats = [_get_cached_mat(("gummy", bs, absorb, eat, milk, frost, sand, True), lambda bs=bs, i=i: gummy(f"red_gummy_{i}", size=bs, ink=absorb, eat=eat, milk=milk, frost=frost, sand=sand, scatter=True)) for i, bs in enumerate(buckets)]
        f_mats = [_get_cached_mat(("gummy", bs, absorb, round(eat * .95, 2), 0.0, frost, round(sand * .6, 2), False), lambda bs=bs, i=i: gummy(f"red_gummy_far_{i}", size=bs, ink=absorb, eat=eat * .95, milk=0.0, frost=frost, sand=sand * .6, scatter=False)) for i, bs in enumerate(buckets)]
    else:
        M = _get_cached_mat(("wet", paint, skin, see, frost, absorb, absorb_density), lambda: wet("red cell", paint=paint, deep=.15, skin=skin, see=see, frost=frost, absorb=absorb, absorb_density=absorb_density))
        for me in kind:
            me.materials or me.materials.append(M)
    grid = _SpatialGrid(.95)
    for ap, ar in avoid:
        grid.add(Vector(ap), float(ar))
    out = []
    # Biased sampling fills foreground framing, dense midground, AND packed deep tunnel core!
    for attempt in range(count * 38):
        tier = attempt % 10
        if tier < 2:
            y = R.uniform(near, near + 2.6)
            w = wide * y + .65
            a = R.uniform(0, 6.283)
            q = math.sqrt(R.uniform(.28, 1.0))
            v = Vector((math.cos(a) * q * w * .88, y, math.sin(a) * q * w * tall))
            r = R.uniform(size[1] * .88, size[1] * 1.16)
        elif tier < 6:
            y = R.uniform(near + 1.8, far * .55)
            w = wide * y + .55
            a = R.uniform(0, 6.283)
            q = math.sqrt(R.uniform(middle, 1.0))
            v = Vector((math.cos(a) * q * w * .86, y, math.sin(a) * q * w * tall))
            r = R.uniform(size[0] * .92, size[1] * .98)
        else:
            y = R.uniform(far * .35, far)
            w = wide * y + .45
            a = R.uniform(0, 6.283)
            q = math.sqrt(R.uniform(0.0, .92))
            v = Vector((math.cos(a) * q * w * .76, y, math.sin(a) * q * w * (tall * .88)))
            r = R.uniform(size[0] * .62, size[0] * 1.08)
        idx = R.randrange(kinds)
        me = kind[idx]
        eff = r * brs[idx]
        if not grid.fits(v, eff, pad=pad):
            continue
        o = _put(bpy.data.objects.new(f"red_cell_{len(out)}", me), parent)
        o.location = v; o.scale = (r, r, r); o.rotation_euler = (R.uniform(0, 6.28), R.uniform(0, 6.28), R.uniform(0, 6.28))
        if use_gummy:
            bi = min(range(len(buckets)), key=lambda i: abs(buckets[i] - r))
            o.data.materials or o.data.materials.append(g_mats[0])
            o.material_slots[0].link = "OBJECT"
            o.material_slots[0].material = g_mats[bi] if y < gummy_near else f_mats[bi]
        grid.add(v, eff)
        out.append(o)
        if len(out) >= count:
            break
    return out


def crowd_bio(platelets=24, whites=9, near=4.2, far=18.5, seed=17, wide=.40, tall=1.35, avoid=(), parent=None, p_scale=(.12, .19), w_scale=(.28, .42)):
    """Fills remaining spaces between red blood cells with small pale milky platelets and large ruffled macrophages/white cells."""
    R = random.Random(seed)
    m_pl = opal_wet("living_platelet", paint="#fff6ee", see=.62, frost=.26, coat=.0, grain=9.5, bump=.18)
    m_wc = opal_wet("living_white_cell", paint="#fff4ec", see=.60, frost=.28, coat=.0, grain=8.0, bump=.18)
    m_nuc = opal_wet("living_white_nuc", paint="#f6eae6", see=.35, frost=.36, coat=.0, grain=7.5, bump=.10)
    p_meshes = [platelet_mesh(seed + k, mat=m_pl) for k in range(5)]
    w_meshes = [white_cell_mesh(seed + 100 + k, mat=m_wc) for k in range(4)]
    p_brs = [_mesh_bound_r(me) for me in p_meshes]
    w_brs = [_mesh_bound_r(me) for me in w_meshes]
    nuc_bm = bmesh.new(); bmesh.ops.create_icosphere(nuc_bm, subdivisions=3, radius=.48)
    for v in nuc_bm.verts:
        v.co *= 1.0 + .26 * noise.noise(v.co * 3.5 + Vector((2.1, .7, 1.3)))
    nuc_me = bpy.data.meshes.new("white_nuc_me"); nuc_bm.to_mesh(nuc_me); nuc_bm.free()
    for f in nuc_me.polygons:
        f.use_smooth = True
    nuc_me.materials.append(m_nuc)

    grid = _SpatialGrid(1.1)
    for ap, ar in avoid:
        grid.add(Vector(ap), float(ar))
    out_p, out_w = [], []
    # White cells / macrophages (larger, ruffled, translucent, tucked across midground & edges)
    for _ in range(whites * 80):
        y = R.uniform(near + .8, far * .82)
        w = wide * y + .55
        a = R.uniform(0, 6.283)
        q = math.sqrt(R.uniform(.18, .92))
        v = Vector((math.cos(a) * q * w * .84, y, math.sin(a) * q * w * tall))
        r = R.uniform(*w_scale)
        idx = R.randrange(len(w_meshes)); eff = r * w_brs[idx]
        if not grid.fits(v, eff, pad=.92):
            continue
        o = _put(bpy.data.objects.new(f"macrophage_{len(out_w)}", w_meshes[idx]), parent)
        o.location = v; o.scale = (r, r, r); o.rotation_euler = (R.uniform(0, 6.28), R.uniform(0, 6.28), R.uniform(0, 6.28))
        o["may_touch"] = 1; o["corners_ok"] = 1; o["_bound_r"] = eff
        nu = _put(bpy.data.objects.new(f"macrophage_nuc_{len(out_w)}", nuc_me), o)
        nu.scale = (.52, .52, .52); nu["may_touch"] = 1; nu["corners_ok"] = 1; nu.visible_shadow = False
        grid.add(v, eff)
        out_w.append(o)
        if len(out_w) >= whites:
            break
    # Small pale platelets scattered in plasma pockets near, middle, and far
    for _ in range(platelets * 70):
        y = R.uniform(near, far * .92)
        w = wide * y + .55
        a = R.uniform(0, 6.283)
        q = math.sqrt(R.uniform(.04, .96))
        v = Vector((math.cos(a) * q * w * .84, y, math.sin(a) * q * w * tall))
        r = R.uniform(*p_scale)
        idx = R.randrange(len(p_meshes)); eff = r * p_brs[idx]
        if not grid.fits(v, eff, pad=.88):
            continue
        o = _put(bpy.data.objects.new(f"bg_platelet_{len(out_p)}", p_meshes[idx]), parent)
        o.location = v; o.scale = (r, r, r); o.rotation_euler = (R.uniform(0, 6.28), R.uniform(0, 6.28), R.uniform(0, 6.28))
        o["may_touch"] = 1; o["corners_ok"] = 1; o["_bound_r"] = eff
        grid.add(v, eff)
        out_p.append(o)
        if len(out_p) >= platelets:
            break
    return out_p, out_w


def vessel_wall(name="vessel_wall", near=-2.8, far=23.5, rx=2.6, rz=3.9, flare=.24, bend_x=.65, bend_z=.20, paint="#7a1504", thin="#ff6c1a", seed=5, parent=None):
    """Curved watertight biological vessel tunnel with longitudinal muscular folds that let the deep golden light shine through."""
    bm = bmesh.new(); sa, sl = 64, 52; grid = []
    for j in range(sl):
        u = j / (sl - 1)
        y = near + (far - near) * u
        taper = math.sqrt(max(0.0, 1.0 - max(0.0, (u - .82) / .18) ** 2))
        grow = 1.0 + flare * (max(0.0, y) * .18)
        cx = bend_x * (u ** 1.9); cz = bend_z * (u ** 1.8)
        row = []
        for i in range(sa):
            a = 2 * math.pi * i / sa
            fold = .11 * math.sin(a * 7 + y * .32 + seed) + .06 * math.cos(a * 11 - y * .45)
            bump = .09 * noise.noise(Vector((math.cos(a) * 2.2 + seed, y * .28, math.sin(a) * 2.2)))
            rr = (1.0 + fold + bump) * grow * taper
            row.append(bm.verts.new((cx + math.cos(a) * rx * rr, y, cz + math.sin(a) * rz * rr)))
        grid.append(row)
    for j in range(sl - 1):
        for i in range(sa):
            k = (i + 1) % sa
            bm.faces.new((grid[j][i], grid[j][k], grid[j + 1][k], grid[j + 1][i]))
    bmesh.ops.remove_doubles(bm, verts=grid[-1], dist=.05)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_me"); bm.to_mesh(me); bm.free()
    for f in me.polygons:
        f.use_smooth = True
    me.materials.append(translucent_wall_mat(name + "_mat", paint=paint, thin=thin))
    ob = _put(bpy.data.objects.new(name, me), parent)
    ob["corners_ok"] = 1; ob["may_touch"] = 1
    return ob


def veils(count=14, near=2.6, far=16.5, seed=9, paint="#ff8c38", wide=.42, tall=1.35, parent=None):
    """Thin undulating translucent plasma membrane veils drifting around mid and far depth layers, letting deep golden light pour through."""
    R = random.Random(seed)
    M = veil_mat("living_veil", paint=paint, alpha_hi=.28)
    out = []
    for k in range(count):
        bm = bmesh.new(); nx, nz = 20, 26; grid = []
        w = R.uniform(1.1, 2.5); h = R.uniform(1.6, 3.6)
        for j in range(nz):
            v = (j / (nz - 1)) - .5; row = []
            for i in range(nx):
                u = (i / (nx - 1)) - .5
                y = .32 * math.sin(u * 4.5 + k) + .22 * math.cos(v * 3.8 + k * .7) + .28 * noise.noise(Vector((u * 2.5 + k, v * 2.5, k * .4)))
                row.append(bm.verts.new((u * w, y, v * h)))
            grid.append(row)
        for j in range(nz - 1):
            for i in range(nx - 1):
                bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f"veil_{k}"); bm.to_mesh(me); bm.free()
        for f in me.polygons:
            f.use_smooth = True
        me.materials.append(M)
        ob = _put(bpy.data.objects.new(f"veil_{k}", me), parent)
        y = R.uniform(near, far); rad = R.uniform(.55, 1.05) * (wide * y + .55); ang = R.uniform(0, 6.283)
        ob.location = (math.cos(ang) * rad * .86, y, math.sin(ang) * rad * tall)
        ob.rotation_euler = (R.uniform(-.5, .5), R.uniform(-.6, .6), R.uniform(0, 6.28))
        ob.visible_shadow = False; ob["corners_ok"] = 1; ob["may_touch"] = 1
        out.append(ob)
    return out


def lamp(name, at, watts, colour, size, parent=None):
    l = bpy.data.lights.new(name, "POINT"); l.energy, l.color, l.shadow_soft_size = watts, rgb(colour)[:3], size
    o = _put(bpy.data.objects.new(name, l), parent); o.location = at; return o


def _strip(name, at, to, watts, colour, sx, sy, parent=None):
    l = bpy.data.lights.new(name, "AREA"); l.shape = "RECTANGLE"
    l.size, l.size_y, l.energy, l.color = sx, sy, watts, rgb(colour)[:3]
    o = _put(bpy.data.objects.new(name, l), parent); o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    return o


def check_lamps(target=(0, 4.5, 0), only_parent=None):
    """Prints a warning whenever a vessel wall or solid obstacle stands between a lamp and the star area."""
    sc = bpy.context.scene; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    tgt = Vector(target); blocked = []
    pool = (only_parent.children_recursive if only_parent is not None else bpy.data.objects)
    for o in pool:
        if o.type != "LIGHT":
            continue
        a = o.matrix_world.translation; d = tgt - a
        if d.length < .05:
            continue
        hit, _, _, _, obj, _ = sc.ray_cast(dg, a + d.normalized() * .03, d.normalized(), distance=d.length - .05)
        if hit and obj and not any(obj.name.startswith(p) for p in ("haze", "red_cell", "veil", "bg_platelet", "macrophage", "net", "s1_sp", "s1_hero")):
            print(f"WARNING: LAMP {o.name} BLOCKED by {obj.name}!")
            blocked.append((o.name, obj.name))
    return blocked


def light(deep=4300, colour="#ff8c20", at=(.22, 16.5, .36), haze=.020, front=48, low=20, parent=None, check_target=(0, 4.5, 0), warn=True):
    """Deep fiery amber-copper lamp in thin forward-scattering haze carries the picture (visible_glossy=False so wet skins do NOT draw thin yellow rim outlines!).
    Front lamps stand INSIDE the vessel wall; prints a warning if any wall blocks a lamp."""
    sc = bpy.context.scene; sc.world = w = bpy.data.worlds.new("living"); w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = rgb("#280800"), .28
    dp = lamp("deep", at, deep, colour, 2.4, parent)
    wy = lamp("way", (-at[0] * 1.4, at[1] * .55, at[2] * .50), deep * .20, "#ff7418", 1.4, parent)
    ff = lamp("far_fill", (0, at[1] * .90, -.6), deep * .14, "#cc4c0c", 2.6, parent)
    for o_ in (dp, wy, ff):
        o_.visible_glossy = False
    # Kept strictly INSIDE vessel_wall so the wet front actually sees them!
    wp = lamp("wet_pin", (-1.15, .30, 1.65), front * .55, "#ebd0be", .08, parent)
    wp.visible_diffuse = wp.visible_transmission = wp.visible_volume_scatter = False
    fr = _strip("front_ribbon", (-1.18, -.15, 1.85), (0, 4.8, 0), front * .65, "#e6c2aa", .12, 2.4, parent)
    fr.visible_volume_scatter = False
    sr = _strip("side_ribbon", (1.28, .35, -1.55), (0, 5.2, .15), low * .75, "#d89268", .10, 2.0, parent)
    sr.visible_volume_scatter = False

    me = bpy.data.meshes.new("haze"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bm.to_mesh(me); bm.free()
    o = _put(bpy.data.objects.new("haze", me), parent); o.scale, o.location = (44, 30, 48), (0, 12.5, 0)
    o["corners_ok"] = 1; o["may_touch"] = 1
    m = bpy.data.materials.new("haze"); m.use_nodes = True; nt = m.node_tree
    [nt.nodes.remove(n) for n in list(nt.nodes) if n.type == "BSDF_PRINCIPLED"]
    v = nt.nodes.new("ShaderNodeVolumeScatter")
    v.inputs["Color"].default_value, v.inputs["Density"].default_value, v.inputs["Anisotropy"].default_value = rgb("#e87e1c"), haze, .72
    nt.links.new(v.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Volume"])
    me.materials.append(m)
    if warn:
        check_lamps(check_target, only_parent=parent)


def windows(strength=.78, colour="#ecccb6", parent=None):
    """Bright pale-cream glossy-only reflection rig riding INSIDE the vessel wall beside and behind the lens.
    Seen by reflections only (zero diffuse/transmission/haze flattening) so near cell faces carry crisp, broken pale-cream wet streaks across sandpaper-frosted gummy coats without blown-out white corners.
    Use follow_camera(rig, cam) inside pose() so they travel with every shot and camera move."""
    rig = bpy.data.objects.new("windows_rig", None)
    bpy.context.scene.collection.objects.link(rig); rig.parent = parent
    specs = (
        ("window_key_a", (-1.32, -.65, 1.88), (.18, 4.8, .22), 920, .54, 1.85, colour),
        ("window_key_b", (-.52, -.78, 2.15), (.08, 4.6, .10), 540, .28, 1.65, "#f4d8c4"),
        ("window_side", (1.42, -.25, .48), (0, 5.2, 0), 340, .38, 1.85, "#e0b090"),
        ("window_low", (.45, -.75, -1.85), (0, 4.8, .05), 220, 1.25, .32, "#d89c78"),
    )
    for n, at, to, w, sx, sy, c in specs:
        o = _strip(n, at, to, w * strength, c, sx, sy, rig)
        o.visible_diffuse = o.visible_transmission = o.visible_volume_scatter = o.visible_shadow = o.visible_camera = False
    return rig


def follow_camera(rig, cam):
    """Moves the windows_rig to travel with the camera (rig local +Y aligns with camera forward -Z)."""
    if rig is None or cam is None:
        return
    rig.location = cam.matrix_world.translation
    rig.rotation_euler = (cam.matrix_world.to_3x3() @ Euler((-math.pi / 2, 0, 0)).to_matrix()).to_euler()


def net(points_box=((-2.2, 3.6, -3.6), (2.2, 8.2, 3.6)), nodes=58, thick=.95, seed=4, clear=None, parent=None, beads=True, strand_count=6, avoid_spheres=()):
    """Gossamer spun-glass fibrin silk web: continuous sweeping multi-span NURBS silk bundles with smooth organic curves (zero angular V-kinks!), studded with tiny wet refractive droplets.
    Removes cells (clear=) or routes cleanly outside cell bounding radii so zero threads pierce any cell."""
    R = random.Random(seed); lo, hi = points_box; P, tries = [], 0
    while len(P) < nodes and tries < 10000:
        tries += 1; q = Vector([R.uniform(a, b) for a, b in zip(lo, hi)])
        if all((q - p).length > .82 for p in P):
            P.append(q)
    deg = [0] * len(P); adj = [[] for _ in range(len(P))]; used = set(); raw_edges = []
    for d, i, j in sorted(((P[i] - P[j]).length, i, j) for i in range(len(P)) for j in range(i)):
        if d < 2.75 and deg[i] < 3 and deg[j] < 3:
            raw_edges.append((i, j)); deg[i] += 1; deg[j] += 1; adj[i].append(j); adj[j].append(i)
    # Chain edges into continuous smooth multi-node paths preferring shallow continuation angles (eliminates abrupt V bends!)
    chains = []
    def _step(prev, curr):
        din = (P[curr] - P[prev]).normalized()
        cands = [nb for nb in adj[curr] if (min(curr, nb), max(curr, nb)) not in used]
        if not cands:
            return None
        return max(cands, key=lambda nb: din.dot((P[nb] - P[curr]).normalized()))
    for i, j in raw_edges:
        key_e = (min(i, j), max(i, j))
        if key_e in used:
            continue
        used.add(key_e); chain = [i, j]
        while len(chain) < 5:
            nxt = _step(chain[-2], chain[-1])
            if nxt is None:
                break
            used.add((min(chain[-1], nxt), max(chain[-1], nxt))); chain.append(nxt)
        chain.reverse()
        while len(chain) < 6:
            nxt = _step(chain[-2], chain[-1])
            if nxt is None:
                break
            used.add((min(chain[-1], nxt), max(chain[-1], nxt))); chain.append(nxt)
        if len(chain) >= 3:
            chains.append(chain)

    cu = bpy.data.curves.new("net", "CURVE"); cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", 1, 3
    cu.resolution_u = 12; cu.use_fill_caps = True
    ways = []; bead_pts = []

    for ci, chain in enumerate(chains):
        # Smooth Catmull/Chaikin-like organic sweep through node neighborhoods so curves flow seamlessly like spun silk!
        ctrl = [P[idx].copy() for idx in chain]
        # Extend BOTH ends laterally (X/Z) off-screen, clamping Y so strands NEVER shoot deep into background RBC layers!
        d_start = (ctrl[0] - ctrl[1]); d_start.y *= .15; d_start = d_start.normalized() if d_start.length > 1e-4 else Vector((1, 0, 0))
        d_end = (ctrl[-1] - ctrl[-2]); d_end.y *= .15; d_end = d_end.normalized() if d_end.length > 1e-4 else Vector((-1, 0, 0))
        ctrl = [ctrl[0] + d_start * 3.0] + ctrl + [ctrl[-1] + d_end * 3.0]
        for _ in range(2):
            sm = [ctrl[0]]
            for k in range(1, len(ctrl) - 1):
                sm.append(ctrl[k - 1] * .22 + ctrl[k] * .56 + ctrl[k + 1] * .22)
            sm.append(ctrl[-1]); ctrl = sm
        pts = []
        for k in range(len(ctrl) - 1):
            a, b = ctrl[k], ctrl[k + 1]; span = (b - a).length
            side = Vector([R.uniform(-1, 1) for _ in range(3)]) * (.09 * min(span, 2.2))
            steps = 5
            for s in range(steps):
                u = s / float(steps); e = math.sin(math.pi * u)
                nv = Vector((noise.noise(Vector((u * 2.5 + k, ci * .7, k * .5))), noise.noise(Vector((ci * .7, u * 2.5 + k, k * .5))), noise.noise(Vector((k * .5, ci * .7, u * 2.5 + k)))))
                pts.append(a.lerp(b, u) + side * e + nv * (.05 * e))
        pts.append(ctrl[-1].copy())
        # Push smoothly outside EVERY protected cell BOTH in 3D AND around camera X-Z silhouette so strands wrap around cells instead of slicing visually across their centers!
        for _ in range(12):
            for k in range(1, len(pts) - 1):
                p = pts[k]
                for c, cr in avoid_spheres:
                    if abs(p.y - c.y) < 1.15:
                        dx, dz = p.x - c.x, p.z - c.z; d2 = math.hypot(dx, dz); m2 = cr * 1.48
                        if d2 < m2:
                            ux, uz = (1.0, 0.0) if d2 < 1e-4 else (dx / d2, dz / d2)
                            p = Vector((c.x + ux * (m2 * 1.04), p.y, c.z + uz * (m2 * 1.04)))
                    dv = p - c; dl = dv.length
                    if dl < cr * 1.48:
                        dv = Vector((1, 0, 0)) if dl < 1e-4 else dv / dl
                        p = c + dv * (cr * 1.52)
                pts[k] = p
            sm = [pts[0]]
            for k in range(1, len(pts) - 1):
                sm.append(pts[k - 1] * .20 + pts[k] * .60 + pts[k + 1] * .20)
            sm.append(pts[-1]); pts = sm
        ways.append(pts)
        for k in range(6, len(pts) - 6, 4):
            if beads and R.random() < .68:
                bead_pts.append((pts[k], R.uniform(.004, .011) * thick))
        tang = (pts[-1] - pts[0]).normalized()
        ref_up = Vector((0, 0, 1)) if abs(tang.z) < .9 else Vector((1, 0, 0))
        uax = tang.cross(ref_up).normalized(); vax = tang.cross(uax).normalized()
        # Ultra-fine gossamer spun-glass fibrin silk (NOT thick yellow-white noodles!)
        for q in range(strand_count):
            spread = .0 if q == 0 else R.uniform(.008, .028) * thick
            ang = q * (6.283 / max(1, strand_count - 1)) + R.uniform(-.35, .35)
            off_dir = uax * math.cos(ang) + vax * math.sin(ang)
            sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True
            for k, (pt, v) in enumerate(zip(sp.points, pts)):
                u = k / max(1, len(pts) - 1)
                end_taper = min(1.0, u * 10.0, (1.0 - u) * 10.0)
                pinch = .28 + .85 * abs(math.sin(math.pi * u * (len(chain) + 1)))
                pos = v + off_dir * (spread * pinch)
                pt.co = (pos.x, pos.y, pos.z, 1.0)
                w = (.0026 + .0058 * ((.5 + .5 * math.cos(math.pi * 2 * u * (len(chain) + 1))) ** 2)) * thick
                pt.radius = max(.0006, w * end_taper * (.85 if q == 0 else R.uniform(.26, .48)))

    # Translucent wispy spun-glass fibrin silk (RI 1.54 -> delicate sparkling wet edge, never opaque yellow noodles!)
    m_silk = wet("fibrin", paint="#fff6e6", through=(1, .86, .66), deep=.08, coat=.85, grain=12.0, bump=.06, skin=.30, blotch=.10, see=.72, frost=.14, ior=1.54, absorb="#f8e4c8", absorb_density=.35)
    cu.materials.append(m_silk)
    o = _put(bpy.data.objects.new("net", cu), parent); o.visible_shadow = False; o["corners_ok"] = 1; o["may_touch"] = 1

    if beads and bead_pts:
        bm = bmesh.new()
        for bp, br in bead_pts:
            ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=br)
            for v in ret["verts"]:
                v.co += bp
        bme = bpy.data.meshes.new("net_beads"); bm.to_mesh(bme); bm.free()
        for f in bme.polygons:
            f.use_smooth = True
        bme.materials.append(wet("net_dew", paint="#fff5e4", through=(1, .85, .68), deep=.04, coat=1.0, grain=18, bump=.02, skin=.10, blotch=.06, see=.86, frost=.05, ior=1.44))
        bo = _put(bpy.data.objects.new("net_beads", bme), parent)
        bo.visible_shadow = False; bo["corners_ok"] = 1; bo["may_touch"] = 1

    left = []
    for c in clear or []:
        cr = max(c.scale) * 1.24
        if any((v - c.location).length < cr for pts in ways for v in pts):
            bpy.data.objects.remove(c)
        else:
            left.append(c)
    return o, left


def camera_look(cam, focus=5.2, fstop=.75, glare=True, glare_strength=.28, glare_threshold=1.15, exposure=-.04):
    """Warm, deep, and rich: Filmic High Contrast + gummy volume bounces (14/12/3) + subtle optical Fog Glow halation (AgX turns strong orange light pink)."""
    cam.data.dof.use_dof, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = True, focus, fstop
    sc = bpy.context.scene
    v = sc.view_settings; v.view_transform, v.look, v.exposure = "Filmic", "High Contrast", exposure
    cy = sc.cycles
    cy.max_bounces = 14; cy.diffuse_bounces = 2; cy.glossy_bounces = 4; cy.transmission_bounces = 12; cy.transparent_max_bounces = 10
    cy.volume_bounces = 2; cy.volume_step_rate = 3.0; cy.volume_max_steps = 48
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = .034
    cy.sample_clamp_direct = 14.0; cy.sample_clamp_indirect = 5.0
    if glare:
        cg = bpy.data.node_groups.new("LivingGlow", "CompositorNodeTree")
        sc.compositing_node_group = cg
        cg.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = cg.nodes.new("CompositorNodeRLayers")
        gl = cg.nodes.new("CompositorNodeGlare")
        out = cg.nodes.new("NodeGroupOutput")
        gl.inputs["Type"].default_value = "Fog Glow"
        gl.inputs["Quality"].default_value = "High"
        gl.inputs["Threshold"].default_value = glare_threshold
        gl.inputs["Strength"].default_value = glare_strength
        gl.inputs["Size"].default_value = .82
        cg.links.new(rl.outputs["Image"], gl.inputs["Image"])
        cg.links.new(gl.outputs["Image"], out.inputs["Image"])
        sc.render.use_compositing = True


if __name__ == "__main__" and "--" in sys.argv:
    out, *more = sys.argv[sys.argv.index("--") + 1:]
    O = dict(a.split("=") for a in more if "=" in a)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA", "HIP", "METAL"):
        try:
            p.compute_device_type = t; p.get_devices(); [setattr(d, "use", d.type == t) for d in p.devices]; s.cycles.device = __import__("os").environ.get("ENGINE_GPU", "GPU"); break
        except Exception:
            pass
    s.render.resolution_x, s.render.resolution_y, s.cycles.samples, s.cycles.use_denoising, s.cycles.time_limit, s.render.filepath = 540, 960, int(O.get("spp", 140)), True, 60, out
    cam = _put(bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))); s.camera = cam
    cam.rotation_euler = (math.pi / 2, 0, 0); cam.data.lens, cam.data.sensor_width = 26 * float(O.get("zoom", 1)), 24
    vessel_wall()
    veils()
    pl, wc = crowd_bio(platelets=24, whites=8)
    avoid_bio = [(o.location, float(o.get("_bound_r", max(o.scale) * 2.0))) for o in pl + wc]
    C = cells(count=int(O.get("count", 1250)), paint=O.get("paint", "#c41e06"), skin=float(O.get("skin", .54)), see=float(O.get("see", .46)), frost=float(O.get("frost", .35)), absorb="#d63a0c", avoid=avoid_bio)
    light(deep=float(O.get("deep", 3000)), haze=float(O.get("haze", .020)), front=float(O.get("front", 55)))
    windows(strength=float(O.get("win", 1.0)))
    camera_look(cam)
    print("CELLS", len(C), "PLATELETS", len(pl), "WHITES", len(wc))
    if "net" in more:
        print("LEFT", len(net(clear=C)[1]))
    bpy.ops.render.render(write_still=True)
