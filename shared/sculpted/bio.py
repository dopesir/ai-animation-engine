"""Biological macro world for Blender Cycles (OptiX + AgX): biconcave red blood cells, glowing Voronoi endothelial walls,
opalescent platelets with filopodia arms, refractive glassy vesicles, radial fibrin/chromatin silk nets, and optical Fog Glow.
All procedural, zero external assets."""
import math
import random
import bpy
import bmesh
import numpy as np
from mathutils import Vector, noise
import place as L
import stuff as S
from clay import rgb


def glare(strength=0.32, threshold=1.35, size=0.68):
    """Subtle optical Fog Glow bloom in Blender 5.1 compositor so glowing junctions and fibrin nets radiate cleanly."""
    sc = bpy.context.scene
    g = bpy.data.node_groups.new("BioComp", "CompositorNodeTree")
    sc.compositing_node_group = g
    g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = g.nodes.new("CompositorNodeRLayers")
    gl = g.nodes.new("CompositorNodeGlare")
    out = g.nodes.new("NodeGroupOutput")
    gl.inputs["Type"].default_value = "Fog Glow"
    gl.inputs["Quality"].default_value = "High"
    gl.inputs["Threshold"].default_value = threshold
    gl.inputs["Strength"].default_value = strength
    gl.inputs["Size"].default_value = size
    g.links.new(rl.outputs["Image"], gl.inputs["Image"])
    g.links.new(gl.outputs["Image"], out.inputs["Image"])
    sc.render.use_compositing = True
    return g


def rbc_mat(name="BioRBC", dark="#5c0301", mid="#b81002", rim="#ff5208", rough=0.14, emit_rim=0.58):
    """Wet translucent biconcave red blood cell: lush ruby subsurface + glossy lipid coat + warm backlit edge."""
    m, t, b = S._new(name)
    if t:
        n = S.N(t)
        lw = n.add("LayerWeight", i_Blend=0.48)
        c = n.mix(n.ramp(lw.outputs["Facing"], 0.10, 0.72), (*rgb(dark), 1), (*rgb(mid), 1))
        c = n.mix(n.ramp(lw.outputs["Fresnel"], 0.52, 0.94), c, (*rgb(rim), 1))
        n.link(c, b.inputs["Base Color"])
        b.inputs["Subsurface Weight"].default_value = 0.88
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.28, 0.05)
        b.inputs["Subsurface Scale"].default_value = 0.18
        b.inputs["Roughness"].default_value = rough
        b.inputs["IOR"].default_value = 1.42
        b.inputs["Specular IOR Level"].default_value = 0.90
        b.inputs["Coat Weight"].default_value = 1.0
        b.inputs["Coat Roughness"].default_value = 0.038
        # Subtle internal hemoglobin glow + bright backlit rim so cells read ruby, never dark chocolate
        e_col = n.mix(n.ramp(lw.outputs["Facing"], 0.22, 0.88), (*rgb("#8a0a02"), 1), (*rgb("#ff5c08"), 1))
        n.link(e_col, b.inputs["Emission Color"])
        e_fac = n.ramp(lw.outputs["Facing"], 0.15, 0.96, (0.14, 0.14, 0.14, 1), (1, 1, 1, 1))
        em = n.add("Math", operation="MULTIPLY"); em.inputs[1].default_value = emit_rim
        n.link(e_fac, em.inputs[0]); n.link(em.outputs[0], b.inputs["Emission Strength"])
        n.bump([(n.noise(28, 3, 0.45), 0.06, 0.002)], b)
    return m


def vessel_mat(name="BioVessel", dark="#140100", warm="#380501", glow_col="#7c1602", emit=0.0):
    """Deep velvety burgundy vessel wall — calm dark crimson tissue with zero mottled shiny blotches."""
    m, t, b = S._new(name)
    if t:
        n = S.N(t)
        f = n.noise(2.2, 4, 0.55, dist=0.35)
        f2 = n.noise(10.0, 3, 0.55, dist=0.25)
        c = n.mix(n.ramp(f, 0.25, 0.78), (*rgb(dark), 1), (*rgb(warm), 1))
        n.link(c, b.inputs["Base Color"])
        b.inputs["Subsurface Weight"].default_value = 0.25
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.24, 0.04)
        b.inputs["Subsurface Scale"].default_value = 0.05
        b.inputs["Roughness"].default_value = 0.56
        b.inputs["Coat Weight"].default_value = 0.22
        b.inputs["Coat Roughness"].default_value = 0.28
        if emit > 0:
            b.inputs["Emission Color"].default_value = (*rgb(glow_col), 1)
            em = n.add("Math", operation="MULTIPLY"); em.inputs[1].default_value = emit
            n.link(n.ramp(f, 0.55, 0.90), em.inputs[0]); n.link(em.outputs[0], b.inputs["Emission Strength"])
        n.bump([(f, 0.30, 0.020), (f2, 0.20, 0.006)], b)
    return m


def mosaic_mat(name="BioMosaic", emit=4.2):
    """Endothelial mosaic tile material reading vertex color 'Col' and fiery molten-gold tight-junction 'Seam'."""
    m, t, b = S._new(name)
    if t:
        n = S.N(t)
        col = n.add("VertexColor", layer_name="Col").outputs["Color"]
        seam = n.add("Attribute", attribute_name="Seam").outputs["Fac"]
        f = n.noise(14, 5, 0.68, dist=0.45)
        c = n.mix(n.ramp(f, 0.22, 0.78), col, (0.28, 0.09, 0.02), "MULTIPLY")
        n.link(n.mix(0.45, col, c), b.inputs["Base Color"])
        b.inputs["Subsurface Weight"].default_value = 0.28
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.06)
        b.inputs["Subsurface Scale"].default_value = 0.05
        b.inputs["Roughness"].default_value = 0.34
        b.inputs["Coat Weight"].default_value = 0.85
        b.inputs["Coat Roughness"].default_value = 0.10
        ec = n.ramp(seam, 0.12, 0.96, (*rgb("#992201"), 1), (*rgb("#ff9e18"), 1))
        n.link(ec, b.inputs["Emission Color"])
        em = n.add("Math", operation="MULTIPLY"); em.inputs[1].default_value = emit
        pw = n.add("Math", operation="POWER"); pw.inputs[1].default_value = 1.6
        n.link(seam, pw.inputs[0]); n.link(pw.outputs[0], em.inputs[0]); n.link(em.outputs[0], b.inputs["Emission Strength"])
        n.bump([(n.noise(22, 5, 0.65), 0.45, 0.015), (n.noise(68, 3, 0.55), 0.22, 0.005)], b)
    return m


def opal_mat(name="BioPlatelet", core="#4e3d3a", rim="#e6ccb0", emit=0.32, core_alpha=0.22):
    """Translucent gelatinous living membrane: wispy smoked-pearl interior, delicate warm ivory Fresnel edge."""
    m, t, b = S._new(name)
    if t:
        t.nodes.remove(b)
        n = S.N(t)
        lw = n.add("LayerWeight", i_Blend=0.40)
        tr = n.add("BsdfTransparent")
        gl = n.add("BsdfPrincipled")
        c = n.mix(n.ramp(lw.outputs["Facing"], 0.18, 0.82), (*rgb(core), 1), (*rgb(rim), 1))
        n.link(c, gl.inputs["Base Color"])
        gl.inputs["Subsurface Weight"].default_value = 0.65
        gl.inputs["Subsurface Radius"].default_value = (1.0, 0.72, 0.52)
        gl.inputs["Subsurface Scale"].default_value = 0.05
        gl.inputs["Roughness"].default_value = 0.16
        gl.inputs["Coat Weight"].default_value = 1.0
        gl.inputs["Coat Roughness"].default_value = 0.05
        gl.inputs["Sheen Weight"].default_value = 0.65
        gl.inputs["Emission Color"].default_value = (*rgb(rim), 1)
        em = n.add("Math", operation="MULTIPLY"); em.inputs[1].default_value = emit
        n.link(n.ramp(lw.outputs["Facing"], 0.35, 0.96, (0.05, 0.05, 0.05, 1), (1, 1, 1, 1)), em.inputs[0])
        n.link(em.outputs[0], gl.inputs["Emission Strength"])
        n.bump([(n.noise(38, 4, 0.62, dist=0.7), 0.36, 0.010)], gl)
        fac = n.ramp(lw.outputs["Facing"], 0.15, 0.92, (core_alpha, core_alpha, core_alpha, 1), (0.94, 0.94, 0.94, 1))
        mx = n.add("MixShader")
        n.link(fac, mx.inputs[0]); n.link(tr.outputs[0], mx.inputs[1]); n.link(gl.outputs[0], mx.inputs[2])
        n.link(mx.outputs[0], t.nodes["Material Output"].inputs["Surface"])
    return m


def fibrin_mat(name="BioFibrin", tint="#ffdfaa", emit=1.45, core_a=0.14):
    """Gossamer translucent fibrin/chromatin silk: airy transparent body with shimmering warm pearl Fresnel rim."""
    m, t, b = S._new(name)
    if t:
        t.nodes.remove(b)
        n = S.N(t)
        lw = n.add("LayerWeight", i_Blend=0.35)
        tr = n.add("BsdfTransparent")
        gl = n.add("BsdfPrincipled")
        gl.inputs["Base Color"].default_value = (*rgb(tint), 1)
        gl.inputs["Roughness"].default_value = 0.08
        gl.inputs["Coat Weight"].default_value = 1.0
        gl.inputs["Emission Color"].default_value = (*rgb(tint), 1)
        gl.inputs["Emission Strength"].default_value = emit
        fac = n.ramp(lw.outputs["Facing"], 0.18, 0.94, (core_a, core_a, core_a, 1), (0.90, 0.90, 0.90, 1))
        mx = n.add("MixShader")
        n.link(fac, mx.inputs[0]); n.link(tr.outputs[0], mx.inputs[1]); n.link(gl.outputs[0], mx.inputs[2])
        n.link(mx.outputs[0], t.nodes["Material Output"].inputs["Surface"])
    return m


def bubble_mat(name="BioVesicle", rim="#ffe6b8"):
    """Iridescent dark-glass phagosome/vesicle shell: crystal-clear center, razor-crisp pearlescent rim sheen."""
    m, t, b = S._new(name)
    if t:
        t.nodes.remove(b)
        n = S.N(t)
        lw = n.add("LayerWeight", i_Blend=0.30)
        tr = n.add("BsdfTransparent")
        gl = n.add("BsdfPrincipled")
        gl.inputs["Base Color"].default_value = (*rgb(rim), 1)
        gl.inputs["Roughness"].default_value = 0.03
        gl.inputs["Coat Weight"].default_value = 1.0
        gl.inputs["Coat Roughness"].default_value = 0.015
        gl.inputs["Emission Color"].default_value = (*rgb(rim), 1)
        gl.inputs["Emission Strength"].default_value = 0.85
        fac = n.ramp(lw.outputs["Facing"], 0.56, 0.97, (0.015, 0.015, 0.015, 1), (0.88, 0.88, 0.88, 1))
        mx = n.add("MixShader")
        n.link(fac, mx.inputs[0]); n.link(tr.outputs[0], mx.inputs[1]); n.link(gl.outputs[0], mx.inputs[2])
        n.link(mx.outputs[0], t.nodes["Material Output"].inputs["Surface"])
    return m


def halo_disc(name, at, radius, colour="#d95206", strength=2.4, soft=2.6, parent=None, face_y=True):
    """True radial Gaussian glow disc using Object coordinates (ZERO hard square/rectangle edges ever)."""
    m = bpy.data.materials.new(name + "_M"); m.use_nodes = True; t = m.node_tree; n = S.N(t)
    t.nodes.remove(t.nodes["Principled BSDF"])
    tr = n.add("BsdfTransparent")
    em = n.add("Emission", i_Strength=strength)
    em.inputs["Color"].default_value = (*rgb(colour), 1)
    tc = n.add("TexCoord").outputs["Object"]
    mp = n.add("Mapping"); mp.inputs["Scale"].default_value = (1.0 / radius, 1.0 / radius, 1.0 / radius)
    n.link(tc, mp.inputs["Vector"])
    ln = n.add("VectorMath", operation="LENGTH"); n.link(mp.outputs[0], ln.inputs[0])
    sub = n.add("Math", operation="SUBTRACT", use_clamp=True); sub.inputs[0].default_value = 1.0
    n.link(ln.outputs["Value"], sub.inputs[1])
    pw = n.add("Math", operation="POWER"); pw.inputs[1].default_value = soft
    n.link(sub.outputs[0], pw.inputs[0])
    mx = n.add("MixShader")
    n.link(pw.outputs[0], mx.inputs[0]); n.link(tr.outputs[0], mx.inputs[1]); n.link(em.outputs[0], mx.inputs[2])
    n.link(mx.outputs[0], t.nodes["Material Output"].inputs["Surface"])
    V = [(-radius, 0, -radius), (radius, 0, -radius), (radius, 0, radius), (-radius, 0, radius)]
    ob = L._ob(name, V, [(0, 1, 2, 3)], m, smooth=False, parent=parent)
    ob.location = at
    if not face_y:
        ob.rotation_euler.x = math.pi / 2
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    return ob


def rbc_mesh(name="RBC_Mesh", radius=0.22, n_seg=48, n_rad=22):
    """Exact Evans-Fung mathematical biconcave erythrocyte profile with GUARANTEED outward normals."""
    c0, c1, c2 = 0.207, 2.003, -1.123
    pts = []
    for k in range(n_rad + 1):
        u = math.sin(math.pi * k / n_rad)
        sgn = 1.0 if k < n_rad / 2 else -1.0
        if k == n_rad // 2 and n_rad % 2 == 0:
            r, z = radius, 0.0
        else:
            r = radius * u
            z = sgn * 0.5 * radius * math.sqrt(max(0.0, 1.0 - u * u)) * (c0 + c1 * u * u + c2 * u ** 4)
        pts.append((max(0.0005, r), z))
    bm = bmesh.new()
    rings = []
    for r, z in pts:
        ring = []
        for i in range(n_seg):
            a = 2 * math.pi * i / n_seg
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0012)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.shade_smooth()
    me.materials.append(rbc_mat())
    return me


def spawn_rbc(name, mesh, at, scale=1.0, rot=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = at
    ob.scale = (scale, scale, scale)
    ob.rotation_euler = rot
    ob.parent = parent
    return ob


def endothelial_vault(name, origin, width=4.8, depth=6.8, nu=136, nv=136, cell=0.56, arch=0.52, rift_center=(0.0, 2.4), rift_w=0.22, seed=7):
    """Curved 3D Voronoi endothelial cobblestone wall with molten golden-amber tight-junction seams and breach cleft."""
    rnd = np.random.default_rng(seed)
    us = np.linspace(-1, 1, nu)
    vs = np.linspace(0, 1, nv)
    U, V = np.meshgrid(us, vs, indexing="ij")
    X = U * (width * 0.5)
    Y = V * depth
    Z_base = 1.65 - arch * (U ** 2) * 1.38 - 0.14 * np.sin(V * math.pi * 1.15)
    wx = X + 0.09 * np.sin(Y * 2.1 + 0.4) + 0.06 * np.cos(X * 3.4)
    wy = Y + 0.09 * np.cos(X * 2.4 + 0.8) + 0.06 * np.sin(Y * 2.8)
    gi, gj = np.floor(wx / cell).astype(int), np.floor(wy / cell).astype(int)
    f1, f2, idx = np.full(X.shape, 9.0), np.full(X.shape, 9.0), np.zeros(X.shape, int)
    M = 64
    jit = rnd.uniform(0.18, 0.82, (M, M, 2))
    val = rnd.random((M, M))
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            ii, jj = gi + a, gj + b
            p = jit[ii % M, jj % M]
            dx = wx - (ii + p[..., 0]) * cell
            dy = wy - (jj + p[..., 1]) * cell
            d = np.hypot(dx, dy * 1.08)
            near = d < f1
            f2 = np.where(near, f1, np.minimum(f2, d))
            idx = np.where(near, (ii % M) * M + (jj % M), idx)
            f1 = np.where(near, d, f1)
    edge_d = f2 - f1
    e = np.clip(edge_d / (cell * 0.28), 0.0, 1.0)
    dome = np.sqrt(1.0 - (1.0 - e) ** 2.2)
    seam = np.clip(1.0 - edge_d / (cell * 0.095), 0.0, 1.0) ** 1.45
    wrinkle = 0.025 * np.sin(X * 13.0 + Y * 8.5) * np.cos(Y * 10.5 - X * 7.5)
    rx = X - rift_center[0] - 0.14 * np.sin((Y - rift_center[1]) * 3.8)
    ry = (Y - rift_center[1]) * 0.72
    rd = np.hypot(rx / (rift_w * 0.85), ry / (rift_w * 2.0))
    rift_mask = np.clip(1.0 - rd, 0.0, 1.0)
    rift_rim = np.exp(-((rd - 0.94) / 0.24) ** 2)
    Z = Z_base - 0.20 * dome + wrinkle * dome + 0.34 * (rift_mask ** 1.4)
    seam = np.clip(np.maximum(seam, rift_rim * 1.1), 0.0, 1.0)
    tone = val.reshape(-1)[idx][..., None]
    interior = np.array(rgb("#2e0401")) * (0.62 + 0.65 * tone)
    rim_c = np.array(rgb("#c83d03"))
    C = interior * (1.0 - seam[..., None] * 0.88) + rim_c * (seam[..., None] * 0.88)
    pts = np.c_[X.ravel() + origin[0], Y.ravel() + origin[1], Z.ravel() + origin[2]].astype(np.float32)
    g = np.arange(nu * nv).reshape(nu, nv)
    Q = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(pts)); me.vertices.foreach_set("co", pts.ravel())
    me.loops.add(Q.size); me.loops.foreach_set("vertex_index", Q.astype(np.int32).ravel())
    me.polygons.add(len(Q)); me.polygons.foreach_set("loop_start", (np.arange(len(Q)) * 4).astype(np.int32))
    me.update(calc_edges=True)
    ca = me.attributes.new("Col", "FLOAT_COLOR", "POINT")
    ca.data.foreach_set("color", np.c_[C.reshape(-1, 3), np.ones(len(pts))].astype(np.float32).ravel())
    sa = me.attributes.new("Seam", "FLOAT", "POINT")
    sa.data.foreach_set("value", seam.ravel().astype(np.float32))
    me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mosaic_mat(emit=4.2))
    return ob


def platelet_cluster(name, at, scale=1.0, parent=None, arm_count=6, seed=3):
    """Translucent pearlescent platelet body with tapering curved filopodia tendrils."""
    rnd = random.Random(seed)
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = at
    root.scale = (scale,) * 3
    root.parent = parent
    mat = opal_mat("BioPlatelet_" + name, "#5d4c49", "#f0d8be", emit=0.38, core_alpha=0.28)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.13)
    for v in bm.verts:
        p = v.co
        p.z *= 0.58
        n = noise.noise(p * 12.0 + Vector((seed * 3.1, 1.7, 2.3)))
        p *= 1.0 + 0.30 * n
    me = bpy.data.meshes.new(name + "_body"); bm.to_mesh(me); bm.free(); me.shade_smooth()
    me.materials.append(mat)
    core = bpy.data.objects.new(name + "_body", me); bpy.context.scene.collection.objects.link(core); core.parent = root
    arms = []
    for i in range(arm_count):
        ang = (i / arm_count) * math.pi * 2 + rnd.uniform(-0.22, 0.22)
        dx, dy, dz = math.cos(ang), math.sin(ang) * 0.45 + 0.35, math.sin(ang) * 0.65
        v = Vector((dx, dy, dz)).normalized()
        pts = [
            v * 0.08,
            v * 0.22 + Vector((rnd.uniform(-0.04, 0.04), rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03))),
            v * 0.40 + Vector((rnd.uniform(-0.05, 0.05), rnd.uniform(-0.04, 0.04), rnd.uniform(-0.05, 0.05))),
            v * 0.58,
        ]
        rad = [0.022, 0.012, 0.006, 0.0025]
        a = L.tube(f"{name}_arm_{i}", pts, rad, mat, n=10, fine=6, parent=root)
        arms.append(a)
    return {"root": root, "body": core, "arms": arms}
