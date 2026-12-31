"""Reusable high-craft stylized vinyl-diorama 3D characters & hero props.

Art direction: "Sunny Vinyl Diorama" — rich saturated matte-vinyl toy figures, oversized glossy
eyes with dual catchlights, smooth sculpted curves (Catmull-Rom resampled brows, mustache, smile,
hair), rounded soft-beveled silhouettes, seamless limbs, and 5 expressive facial presets.

Blender 5.1+ compatible (BLENDER_EEVEE, AgX). Zero external assets — 100% original procedural models.
"""
from __future__ import annotations

import math
import bpy
import bmesh
from mathutils import Vector


# ---------------------------------------------------------------------------
# Material & Geometry Utilities
# ---------------------------------------------------------------------------

def get_or_create_collection(name: str, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    target = parent if parent is not None else bpy.context.scene.collection
    target.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def set_char_visible(char, visible: bool):
    """Recursively show/hide every object in a character's collection."""
    for obj in char["collection"].objects:
        obj.hide_render = not visible
        obj.hide_viewport = not visible


def make_empty(name: str, col, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_size = 0.08
    emp.location = loc
    emp.rotation_euler = rot
    link_obj(emp, col)
    if parent is not None:
        emp.parent = parent
    return emp


def set_smooth(mesh):
    for poly in mesh.polygons:
        poly.use_smooth = True


def make_mat(
    name: str,
    color=(0.8, 0.8, 0.8, 1.0),
    roughness=0.5,
    metallic=0.0,
    subsurface=0.0,
    subsurface_radius=(1.0, 0.42, 0.24),
    coat=0.0,
    sheen=0.0,
    bump_scale=0.0,
    bump_strength=0.08,
    emission=None,
    emission_strength=0.0,
    alpha=1.0,
):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    rgba = color if len(color) == 4 else (*color, 1.0)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    if "Subsurface Weight" in bsdf.inputs and subsurface > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if "Subsurface Radius" in bsdf.inputs:
            bsdf.inputs["Subsurface Radius"].default_value = subsurface_radius
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.035
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.05
    if "Sheen Weight" in bsdf.inputs and sheen > 0.0:
        bsdf.inputs["Sheen Weight"].default_value = sheen
        if "Sheen Roughness" in bsdf.inputs:
            bsdf.inputs["Sheen Roughness"].default_value = 0.52
    if emission is not None and emission_strength > 0.0:
        e_rgba = emission if len(emission) == 4 else (*emission, 1.0)
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = e_rgba
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
    if bump_scale > 0.0 and bump_strength > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 4.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.012
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_image_mat(name: str, image_path: str, roughness=0.45, emission_strength=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(image_path, check_existing=True)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    if emission_strength > 0.0 and "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_uv_sphere(name, col, mat, radius=0.1, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0),
                     parent=None, segs=32, rings=20):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    obj.location = loc
    obj.rotation_euler = rot
    obj.scale = scale
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def create_capsule(name, col, mat, radius=0.08, depth=0.3, loc=(0, 0, 0), rot=(0, 0, 0),
                   parent=None, segs=24, rings=10):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings * 2, radius=radius)
    half = max(0.0, (depth - 2.0 * radius) * 0.5)
    for v in bm.verts:
        if v.co.z > 0.001:
            v.co.z += half
        elif v.co.z < -0.001:
            v.co.z -= half
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def create_bevel_box(name, col, mat, size=(0.3, 0.3, 0.3), bevel=0.025, loc=(0, 0, 0),
                     rot=(0, 0, 0), parent=None, segs=4):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    bmesh.ops.bevel(
        bm, geom=bm.edges[:], offset=min(bevel, min(size) * 0.42),
        segments=segs, affect="EDGES", clamp_overlap=True
    )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def create_torus(name, col, mat, major_r=0.1, minor_r=0.015, loc=(0, 0, 0), rot=(0, 0, 0),
                 parent=None, major_seg=36, minor_seg=14, arc_deg=360.0):
    bm = bmesh.new()
    full = arc_deg >= 359.0
    steps = major_seg if full else major_seg + 1
    ring_loops = []
    for i in range(steps):
        ang = math.radians(arc_deg) * (i / major_seg) - math.radians(arc_deg) * 0.5
        ca, sa = math.cos(ang), math.sin(ang)
        loop = []
        for j in range(minor_seg):
            phi = 2.0 * math.pi * j / minor_seg
            r = major_r + minor_r * math.cos(phi)
            loop.append(bm.verts.new((r * ca, r * sa, minor_r * math.sin(phi))))
        ring_loops.append(loop)
    for i in range(steps - (0 if full else 1)):
        a = ring_loops[i]
        b = ring_loops[(i + 1) % len(ring_loops)]
        for j in range(minor_seg):
            jn = (j + 1) % minor_seg
            bm.faces.new((a[j], b[j], b[jn], a[jn]))
    if not full:
        bm.faces.new(ring_loops[0][::-1])
        bm.faces.new(ring_loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def create_tapered_cylinder(name, col, mat, r_bottom=0.2, r_top=0.14, height=0.5, loc=(0, 0, 0),
                             rot=(0, 0, 0), parent=None, segs=32, cap_ends=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
        radius1=r_bottom, radius2=r_top, depth=height
    )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def create_hemisphere_shell(name, col, mat, radius=0.085, thick=0.008, parent=None, loc=(0, 0, 0),
                            rot=(0, 0, 0), segs=24, rings=10):
    """Hemisphere dome covering z >= 0. Rotate X negative to open toward -Y camera!"""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings * 2, radius=radius)
    to_del = [v for v in bm.verts if v.co.z < -0.002]
    bmesh.ops.delete(bm, geom=to_del, context="VERTS")
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    mod = obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = thick
    mod.offset = 1.0
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def _catmull_resample(points, radii, subdiv=4):
    """Smooth Catmull-Rom interpolation for sculpted brows, hair, mustache, smile."""
    pts = [Vector(p) for p in points]
    if len(pts) < 3:
        return pts, list(radii)
    ext_p = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    ext_r = [radii[0]] + list(radii) + [radii[-1]]
    out_p, out_r = [], []
    for i in range(1, len(ext_p) - 2):
        p0, p1, p2, p3 = ext_p[i - 1], ext_p[i], ext_p[i + 1], ext_p[i + 2]
        r0, r1, r2, r3 = ext_r[i - 1], ext_r[i], ext_r[i + 1], ext_r[i + 2]
        steps = subdiv if i < len(ext_p) - 3 else subdiv + 1
        for s in range(steps):
            t = s / subdiv
            t2, t3 = t * t, t * t * t
            pos = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                         + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            rad = max(0.003, 0.5 * ((2 * r1) + (-r0 + r2) * t + (2 * r0 - 5 * r1 + 4 * r2 - r3) * t2
                                    + (-r0 + 3 * r1 - 3 * r2 + r3) * t3))
            out_p.append(pos)
            out_r.append(rad)
    return out_p, out_r


def create_curved_tube(name, col, mat, points, radii, segs=16, parent=None, smooth_subdiv=4):
    if smooth_subdiv > 1:
        points, radii = _catmull_resample(points, radii, subdiv=smooth_subdiv)
    bm = bmesh.new()
    n = len(points)
    loops = []
    for i, (pt, rad) in enumerate(zip(points, radii)):
        p = Vector(pt)
        if i == 0:
            tangent = (Vector(points[1]) - p).normalized()
        elif i == n - 1:
            tangent = (p - Vector(points[i - 1])).normalized()
        else:
            tangent = (Vector(points[i + 1]) - Vector(points[i - 1])).normalized()
        ref = Vector((0, 0, 1)) if abs(tangent.z) < 0.92 else Vector((0, 1, 0))
        side = tangent.cross(ref).normalized()
        up = side.cross(tangent).normalized()
        ring = []
        for j in range(segs):
            a = 2.0 * math.pi * j / segs
            ring.append(bm.verts.new(p + (side * math.cos(a) + up * math.sin(a)) * rad))
        loops.append(ring)
    for i in range(n - 1):
        a, b = loops[i], loops[i + 1]
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((a[j], a[jn], b[jn], b[j]))
    bm.faces.new(loops[0][::-1])
    bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


# ---------------------------------------------------------------------------
# Articulated Hand & Glossy Toy Eye Helpers
# ---------------------------------------------------------------------------

def build_toy_hand(prefix, col, mat, side=1, parent=None, loc=(0, 0, -0.22), scale=1.0):
    """Articulated stylized toy hand (1.5x larger): thumb + 4 fingers that close around props.
    Finger 0 is the index finger, 3 the little finger; index and thumb do the holding."""
    s = scale * 1.5
    pivot = make_empty(f"{prefix}_hand", col, parent, loc=loc)
    create_uv_sphere(
        f"{prefix}_palm", col, mat, radius=0.056 * s,
        scale=(0.94, 0.56, 0.94), loc=(0, 0, -0.036 * s), parent=pivot, segs=22, rings=14
    )
    knuckles = []
    for i, (fx, fl) in enumerate(zip([-0.043, -0.0145, 0.0145, 0.043], [0.082, 0.094, 0.089, 0.070])):
        kp = make_empty(f"{prefix}_knuckle_{i}", col, pivot,
                        loc=(fx * side * s, -0.004 * s, -0.070 * s),
                        rot=(0.0, math.radians(-side * (i - 1.5) * 7.5), 0.0))
        create_capsule(
            f"{prefix}_f{i}", col, mat, radius=(0.0148, 0.0152, 0.0148, 0.0132)[i] * s, depth=fl * s,
            loc=(0, -0.004 * s, -fl * 0.44 * s),
            rot=(math.radians(10), 0, 0),
            parent=kp, segs=14, rings=6
        )
        knuckles.append(kp)
    thumb_piv = make_empty(f"{prefix}_thumb_piv", col, pivot,
                           loc=(-0.054 * side * s, -0.014 * s, -0.032 * s),
                           rot=(math.radians(16), math.radians(-side * 42), 0))
    create_capsule(
        f"{prefix}_thumb", col, mat, radius=0.018 * s, depth=0.078 * s,
        loc=(0, -0.006 * s, -0.032 * s),
        parent=thumb_piv, segs=14, rings=6
    )
    pivot["finger_knuckles"] = [k.name for k in knuckles]
    pivot["thumb_piv"] = thumb_piv.name
    pivot["side"] = side
    turn_thumb(pivot, 0.0)
    return pivot


def turn_thumb(hand_pivot, thumb_deg: float):
    """Open or relaxed hand (up to 16): the thumb stands out to the side, so all five fingers can be counted. Gripping (28 and more): it lies across the palm."""
    tp = bpy.data.objects.get(hand_pivot.get("thumb_piv", ""))
    hand_pivot.scale.x = abs(hand_pivot.scale.x)                   # hold_flat() in acting.py turns the hand over
    if tp is not None:
        tp.scale.z = 1.0
        tp.location.y = -abs(tp.location.x) * 14 / 54
        inward = min(1.0, max(0.0, (abs(thumb_deg) - 16.0) / 12.0))
        tp.rotation_euler.x = math.radians(16.0 - abs(thumb_deg))
        tp.rotation_euler.y = math.radians(hand_pivot.get("side", 1) * (38.0 - 80.0 * inward))


def set_hand_grip(hand_pivot, curl_deg: float = 0.0, thumb_deg: float = 0.0):
    """Curl the 4 fingers and opposable thumb cleanly around held props (cards, sleeve, scanner, scissors)."""
    for kname in hand_pivot.get("finger_knuckles", []):
        k = bpy.data.objects.get(kname)
        if k is not None:
            k.rotation_euler.x = math.radians(-abs(curl_deg))
    turn_thumb(hand_pivot, thumb_deg)


def build_toy_eye(prefix, col, sclera_mat, iris_mat, pupil_mat, catch_mat, lid_mat,
                  parent, loc, eye_r=0.095, side=1):
    """Big expressive glossy eye facing -Y. Upper lid opens with NEGATIVE X rotation!"""
    socket = make_empty(f"{prefix}_socket", col, parent, loc=loc)
    gaze = make_empty(f"{prefix}_gaze", col, socket, loc=(0, 0, 0))

    create_uv_sphere(f"{prefix}_sclera", col, sclera_mat, radius=eye_r,
                     loc=(0, 0, 0), parent=gaze, segs=32, rings=20)
    create_uv_sphere(f"{prefix}_iris", col, iris_mat, radius=eye_r * 0.62,
                     scale=(1.0, 0.28, 1.0), loc=(0, -eye_r * 0.85, 0), parent=gaze, segs=28, rings=14)
    pupil = create_uv_sphere(f"{prefix}_pupil", col, pupil_mat, radius=eye_r * 0.37,
                             scale=(1.0, 0.30, 1.0), loc=(0, -eye_r * 0.94, 0), parent=gaze, segs=22, rings=12)
    # Crisp dual sparkle catchlights!
    create_uv_sphere(f"{prefix}_catch1", col, catch_mat, radius=eye_r * 0.175,
                     scale=(1.0, 0.35, 1.0),
                     loc=(-eye_r * 0.25, -eye_r * 1.01, eye_r * 0.28), parent=gaze, segs=14, rings=8)
    create_uv_sphere(f"{prefix}_catch2", col, catch_mat, radius=eye_r * 0.088,
                     scale=(1.0, 0.35, 1.0),
                     loc=(eye_r * 0.24, -eye_r * 1.01, -eye_r * 0.20), parent=gaze, segs=10, rings=6)

    # Open resting angles: upper tilted BACK (-58 deg), lower tilted BACK (+242 deg)
    upper_lid = create_hemisphere_shell(
        f"{prefix}_ulid", col, lid_mat, radius=eye_r * 1.06, thick=0.009,
        parent=socket, loc=(0, 0, 0), rot=(math.radians(-58), 0, 0)
    )
    lower_lid = create_hemisphere_shell(
        f"{prefix}_llid", col, lid_mat, radius=eye_r * 1.05, thick=0.009,
        parent=socket, loc=(0, 0, 0), rot=(math.radians(242), 0, 0)
    )
    return {
        "socket": socket,
        "gaze": gaze,
        "pupil": pupil,
        "upper_lid": upper_lid,
        "lower_lid": lower_lid,
    }


def _build_smile_arc(name, col, mat, width=0.085, depth=0.032, rad=0.015, parent=None, loc=(0, -0.025, 0.005)):
    """Clean U-smile sculpted directly in the XZ plane facing -Y (zero rotation ambiguity!)."""
    pts = [
        (-width, 0.018, depth),
        (-width * 0.55, -0.008, -depth * 0.55),
        (0.0, -0.014, -depth),
        (width * 0.55, -0.008, -depth * 0.55),
        (width, 0.018, depth),
    ]
    rads = [rad * 0.65, rad, rad * 1.1, rad, rad * 0.65]
    obj = create_curved_tube(name, col, mat, pts, rads, segs=12, parent=parent, smooth_subdiv=4)
    obj.location = loc
    return obj


# ---------------------------------------------------------------------------
# Hero Character 1: WALTER (Stubborn, funny, lovable retired hero)
# ---------------------------------------------------------------------------

def build_walter(name="Walter", outfit="cardigan", loc=(0, 0, 0), rot_z=0.0):
    col = get_or_create_collection(name)

    # Rich saturated linear-RGB toy colors (pop vibrantly under AgX - Punchy!)
    m_skin = make_mat("W_Skin", (0.86, 0.48, 0.30), roughness=0.42, subsurface=0.22, coat=0.06)
    m_blush = make_mat("W_Blush", (0.82, 0.22, 0.18), roughness=0.58, subsurface=0.18)
    m_hair = make_mat("W_Hair", (0.86, 0.87, 0.92), roughness=0.72, sheen=0.55, bump_scale=28.0, bump_strength=0.10)
    m_sclera = make_mat("W_Sclera", (0.98, 0.96, 0.92), roughness=0.06, coat=1.0)
    m_iris = make_mat("W_Iris", (0.24, 0.11, 0.03), roughness=0.06, coat=1.0)
    m_pupil = make_mat("W_Pupil", (0.015, 0.015, 0.02), roughness=0.04, coat=1.0)
    m_catch = make_mat("W_Catch", (1.0, 1.0, 1.0), roughness=0.02, emission=(1.0, 1.0, 1.0), emission_strength=3.0)
    m_mouth_in = make_mat("W_MouthIn", (0.22, 0.03, 0.04), roughness=0.70)
    m_tongue = make_mat("W_Tongue", (0.76, 0.16, 0.18), roughness=0.38)
    m_teeth = make_mat("W_Teeth", (0.98, 0.96, 0.90), roughness=0.20, coat=0.35)
    m_brass = make_mat("W_Brass", (0.88, 0.56, 0.10), roughness=0.20, metallic=0.94)
    m_pants = make_mat("W_Pants", (0.18, 0.11, 0.06), roughness=0.80, bump_scale=24.0, bump_strength=0.06)
    m_shoe = make_mat("W_Shoe", (0.34, 0.14, 0.05), roughness=0.26, coat=0.45)
    m_sole = make_mat("W_Sole", (0.86, 0.74, 0.54), roughness=0.68)

    if outfit == "jacket":
        m_top = make_mat("W_PufferCoral", (0.90, 0.12, 0.06), roughness=0.34, coat=0.28, bump_scale=20.0, bump_strength=0.04)
        m_top_trim = make_mat("W_ScarfCobalt", (0.04, 0.24, 0.78), roughness=0.78, sheen=0.50, bump_scale=30.0, bump_strength=0.10)
        m_shirt = make_mat("W_BeanieMustard", (0.92, 0.54, 0.04), roughness=0.80, sheen=0.45, bump_scale=32.0, bump_strength=0.12)
        m_accent = make_mat("W_ZipCream", (0.94, 0.89, 0.76), roughness=0.38)
    else:
        m_top = make_mat("W_CardiganSage", (0.05, 0.34, 0.24), roughness=0.82, sheen=0.55, bump_scale=34.0, bump_strength=0.12)
        m_top_trim = make_mat("W_CardiganTrim", (0.03, 0.22, 0.16), roughness=0.84, sheen=0.45)
        m_shirt = make_mat("W_ShirtMustard", (0.92, 0.56, 0.06), roughness=0.68)
        m_accent = make_mat("W_BowtieRed", (0.82, 0.06, 0.06), roughness=0.45, sheen=0.35)

    root = make_empty(f"{name}_Root", col, loc=loc, rot=(0, 0, rot_z))
    pelvis = make_empty(f"{name}_Pelvis", col, root, loc=(0, 0, 0.50))
    torso = make_empty(f"{name}_Torso", col, pelvis, loc=(0, 0, 0.03))

    # --- Seamless chunky legs & loafers grounded cleanly at Z=0 ---
    legs = {}
    for side, tag in [(-1, "L"), (1, "R")]:
        hip = make_empty(f"{name}_{tag}_Hip", col, pelvis, loc=(side * 0.130, 0, -0.01))
        create_capsule(f"{name}_{tag}_Thigh", col, m_pants, radius=0.112, depth=0.34,
                       loc=(0, 0, -0.13), parent=hip)
        knee = make_empty(f"{name}_{tag}_Knee", col, hip, loc=(0, 0, -0.23))
        create_capsule(f"{name}_{tag}_Shin", col, m_pants, radius=0.098, depth=0.28,
                       loc=(0, 0, -0.10), parent=knee)
        ankle = make_empty(f"{name}_{tag}_Ankle", col, knee, loc=(0, 0, -0.20))
        create_uv_sphere(f"{name}_{tag}_ShoeBody", col, m_shoe, radius=0.100,
                         scale=(0.88, 1.50, 0.64), loc=(0, -0.055, -0.005), parent=ankle)
        create_uv_sphere(f"{name}_{tag}_Sole", col, m_shoe, radius=0.090,
                         scale=(0.86, 1.44, 0.24), loc=(0, -0.055, -0.044), parent=ankle)
        legs[tag] = {"hip": hip, "knee": knee, "ankle": ankle}

    # --- Cozy continuous torso ---
    if outfit == "jacket":
        create_tapered_cylinder(f"{name}_JktCore", col, m_top, r_bottom=0.275, r_top=0.245, height=0.46,
                                loc=(0, 0, 0.25), parent=torso, segs=32)
        for rz, rr, sy in [(0.08, 0.305, 0.90), (0.20, 0.330, 0.94), (0.33, 0.318, 0.92), (0.45, 0.275, 0.88)]:
            create_uv_sphere(f"{name}_Puff_{rz:.2f}", col, m_top, radius=rr,
                             scale=(1.04, sy, 0.44), loc=(0, 0, rz), parent=torso, segs=32, rings=16)
        create_bevel_box(f"{name}_Zipper", col, m_accent, size=(0.036, 0.045, 0.44),
                         bevel=0.012, loc=(0, -0.295, 0.26), parent=torso)
        create_bevel_box(f"{name}_ZipPull", col, m_brass, size=(0.034, 0.022, 0.064),
                         bevel=0.007, loc=(0, -0.322, 0.43), parent=torso)
        create_torus(f"{name}_ScarfRing", col, m_top_trim, major_r=0.215, minor_r=0.072,
                     loc=(0, 0, 0.50), parent=torso, major_seg=32, minor_seg=14)
        create_bevel_box(f"{name}_ScarfTail", col, m_top_trim, size=(0.125, 0.056, 0.30),
                         bevel=0.026, loc=(0.135, -0.275, 0.38), rot=(0.12, -0.14, 0.10), parent=torso)
        create_bevel_box(f"{name}_PocketFlap", col, m_top_trim, size=(0.165, 0.05, 0.105),
                         bevel=0.018, loc=(-0.17, -0.295, 0.17), rot=(-0.08, 0, 0.18), parent=torso)
    else:
        create_uv_sphere(f"{name}_Belly", col, m_top, radius=0.32,
                         scale=(1.04, 0.92, 1.04), loc=(0, 0.01, 0.25), parent=torso, segs=38, rings=24)
        create_torus(f"{name}_Hem", col, m_top_trim, major_r=0.265, minor_r=0.048,
                     loc=(0, 0.01, 0.035), parent=torso, major_seg=32, minor_seg=12)
        create_uv_sphere(f"{name}_ShirtFront", col, m_shirt, radius=0.18,
                         scale=(0.68, 0.48, 1.25), loc=(0, -0.215, 0.36), parent=torso, segs=24, rings=16)
        for sx in [-1, 1]:
            create_capsule(f"{name}_Trim_{sx}", col, m_top_trim, radius=0.034, depth=0.36,
                           loc=(sx * 0.082, -0.272, 0.22), rot=(0.10, sx * 0.08, 0), parent=torso)
        for bi, bz in enumerate([0.11, 0.20, 0.29]):
            create_uv_sphere(f"{name}_Btn_{bi}", col, m_brass, radius=0.024,
                             scale=(1.0, 0.5, 1.0), loc=(0.082, -0.305, bz), parent=torso, segs=16, rings=10)
        # Bow tie clearly proud in front of shirt!
        bowtie = make_empty(f"{name}_Bowtie", col, torso, loc=(0, -0.305, 0.455))
        create_uv_sphere(f"{name}_BT_Knot", col, m_accent, radius=0.034, parent=bowtie, segs=16, rings=10)
        for sx in [-1, 1]:
            create_tapered_cylinder(
                f"{name}_BT_{sx}", col, m_accent, r_bottom=0.058, r_top=0.024, height=0.095,
                loc=(sx * 0.058, 0, 0), rot=(0, math.radians(sx * -90), 0), parent=bowtie, segs=16
            )
        create_torus(f"{name}_Collar", col, m_top_trim, major_r=0.20, minor_r=0.052,
                     loc=(0, 0.0, 0.49), parent=torso, major_seg=32, minor_seg=12)

    # --- Seamless Arms tucked smoothly into torso ---
    arms = {}
    for side, tag in [(-1, "L"), (1, "R")]:
        sh = make_empty(f"{name}_{tag}_Shoulder", col, torso, loc=(side * 0.265, 0.0, 0.40))
        create_uv_sphere(f"{name}_{tag}_ShCap", col, m_top, radius=0.102, parent=sh, segs=22, rings=14)
        create_capsule(f"{name}_{tag}_UpperArm", col, m_top, radius=0.090, depth=0.28,
                       loc=(side * 0.035, 0, -0.10), rot=(0, math.radians(side * 12), 0), parent=sh)
        el = make_empty(f"{name}_{tag}_Elbow", col, sh, loc=(side * 0.055, 0, -0.21))
        create_capsule(f"{name}_{tag}_Forearm", col, m_top, radius=0.084, depth=0.27,
                       loc=(0, 0, -0.10), parent=el)
        create_torus(f"{name}_{tag}_Cuff", col, m_top_trim, major_r=0.075, minor_r=0.022,
                     loc=(0, 0, -0.195), parent=el, major_seg=22, minor_seg=10)
        hand = build_toy_hand(f"{name}_{tag}", col, m_skin, side=side, parent=el, loc=(0, 0, -0.22), scale=1.08)
        arms[tag] = {"shoulder": sh, "elbow": el, "hand": hand}

    # --- Big Expressive Head ---
    neck = make_empty(f"{name}_Neck", col, torso, loc=(0, 0.0, 0.50))
    create_tapered_cylinder(f"{name}_NeckCyl", col, m_skin, r_bottom=0.125, r_top=0.115, height=0.14,
                            loc=(0, 0, 0.04), parent=neck)
    head = make_empty(f"{name}_Head", col, neck, loc=(0, -0.01, 0.36))

    create_uv_sphere(f"{name}_Skull", col, m_skin, radius=0.35,
                     scale=(1.04, 0.96, 1.00), loc=(0, 0, 0.02), parent=head, segs=44, rings=28)

    for side, tag in [(-1, "L"), (1, "R")]:
        create_uv_sphere(f"{name}_Ear_{tag}", col, m_skin, radius=0.088,
                         scale=(0.55, 0.78, 1.08), loc=(side * 0.355, 0.02, 0.01), parent=head, segs=20, rings=14)
        create_uv_sphere(f"{name}_EarIn_{tag}", col, m_blush, radius=0.052,
                         scale=(0.40, 0.50, 0.85), loc=(side * 0.362, -0.015, 0.005), parent=head, segs=16, rings=10)

    for side, tag in [(-1, "L"), (1, "R")]:
        for idx, (ox, oy, oz, rr) in enumerate([
            (0.32, 0.06, 0.14, 0.105),
            (0.33, 0.16, 0.07, 0.095),
            (0.28, 0.24, 0.02, 0.092),
        ]):
            create_uv_sphere(f"{name}_Tuft_{tag}_{idx}", col, m_hair, radius=rr,
                             scale=(0.85, 1.05, 0.92), loc=(side * ox, oy, oz), parent=head, segs=18, rings=12)
    for idx, ox in enumerate([-0.18, -0.07, 0.07, 0.18]):
        create_uv_sphere(f"{name}_BackHair_{idx}", col, m_hair, radius=0.105,
                         loc=(ox, 0.28, 0.04 + (0.03 if abs(ox) < 0.1 else 0.0)), parent=head, segs=18, rings=12)

    if outfit == "jacket":
        create_uv_sphere(f"{name}_Beanie", col, m_shirt, radius=0.355,
                         scale=(1.04, 0.99, 0.72), loc=(0, 0.03, 0.30), parent=head, segs=32, rings=16)
        create_torus(f"{name}_BeanieRim", col, m_shirt, major_r=0.335, minor_r=0.065,
                     loc=(0, 0.01, 0.232), rot=(math.radians(-10), 0, 0), parent=head, major_seg=32, minor_seg=12)  # above the brows
        create_uv_sphere(f"{name}_PomPom", col, m_top_trim, radius=0.095,
                         loc=(0, 0.10, 0.575), parent=head, segs=20, rings=12)

    cheeks = []
    for side, tag in [(-1, "L"), (1, "R")]:
        ch = create_uv_sphere(f"{name}_Cheek_{tag}", col, m_blush, radius=0.076,
                              scale=(1.15, 0.40, 0.68), loc=(side * 0.220, -0.286, -0.055),
                              parent=head, segs=18, rings=12)
        cheeks.append(ch)

    create_uv_sphere(f"{name}_Nose", col, m_skin, radius=0.080,
                     scale=(1.04, 1.18, 0.85), loc=(0, -0.355, -0.005), parent=head, segs=26, rings=18)

    eye_L = build_toy_eye(f"{name}_EyeL", col, m_sclera, m_iris, m_pupil, m_catch, m_skin,
                          head, loc=(-0.125, -0.278, 0.072), eye_r=0.096, side=-1)
    eye_R = build_toy_eye(f"{name}_EyeR", col, m_sclera, m_iris, m_pupil, m_catch, m_skin,
                          head, loc=(0.125, -0.278, 0.072), eye_r=0.096, side=1)

    glasses = make_empty(f"{name}_Glasses", col, head, loc=(0, -0.372, 0.068))
    for side, tag in [(-1, "L"), (1, "R")]:
        create_torus(f"{name}_LensRim_{tag}", col, m_brass, major_r=0.114, minor_r=0.011,
                     loc=(side * 0.125, 0, 0), rot=(math.radians(90), 0, 0), parent=glasses,
                     major_seg=36, minor_seg=10)
    create_torus(f"{name}_Bridge", col, m_brass, major_r=0.025, minor_r=0.009,
                 loc=(0, 0, 0.012), rot=(math.radians(90), 0, 0), parent=glasses,
                 major_seg=16, minor_seg=8, arc_deg=180.0)
    for side, tag in [(-1, "L"), (1, "R")]:
        a, b = Vector((side * 0.238, 0.0, 0.010)), Vector((side * 0.378, 0.372, 0.030))  # rim to the top of the ear
        create_capsule(f"{name}_Temple_{tag}", col, m_brass, radius=0.008, depth=(b - a).length,
                       loc=tuple((a + b) / 2), rot=tuple((b - a).to_track_quat("Z", "Y").to_euler()),
                       parent=glasses, segs=10, rings=4)

    # Smooth Catmull-Rom bushy silver eyebrows! (visible_shadow=False eliminates duplicate shadow brow on forehead!)
    brows = {}
    for side, tag in [(-1, "L"), (1, "R")]:
        bp = make_empty(f"{name}_Brow_{tag}", col, head, loc=(side * 0.125, -0.292, 0.205))
        pts = [
            (-side * 0.080, -0.016, -0.006),
            (-side * 0.025, -0.026, 0.018),
            (side * 0.035, -0.020, 0.016),
            (side * 0.086, 0.002, -0.014),
        ]
        rads = [0.028, 0.036, 0.030, 0.016]
        brow_obj = create_curved_tube(f"{name}_BrowMesh_{tag}", col, m_hair, pts, rads, segs=14, parent=bp, smooth_subdiv=5)
        brow_obj.visible_shadow = False
        brows[tag] = bp

    # Sculpted fluffy swooping mustache
    mustache = make_empty(f"{name}_Mustache", col, head, loc=(0, -0.335, -0.084))
    for side, tag in [(-1, "L"), (1, "R")]:
        pts = [
            (side * 0.008, -0.036, 0.014),
            (side * 0.068, -0.034, 0.016),
            (side * 0.138, -0.012, -0.016),
            (side * 0.192, 0.014, 0.002),
        ]
        rads = [0.044, 0.056, 0.042, 0.014]
        create_curved_tube(f"{name}_Stache_{tag}", col, m_hair, pts, rads, segs=16, parent=mustache, smooth_subdiv=5)

    # Expressive articulated mouth + clean U-smile tube!
    mouth_piv = make_empty(f"{name}_Mouth", col, head, loc=(0, -0.312, -0.145))
    mouth_cav = create_uv_sphere(f"{name}_MouthCav", col, m_mouth_in, radius=0.072,
                                 scale=(1.22, 0.42, 0.36), loc=(0, 0, 0), parent=mouth_piv, segs=24, rings=14)
    teeth = create_bevel_box(f"{name}_Teeth", col, m_teeth, size=(0.105, 0.030, 0.026),
                             bevel=0.009, loc=(0, -0.014, 0.020), parent=mouth_piv)
    # Tongue neatly tucked INSIDE mouth cavity!
    tongue = create_uv_sphere(f"{name}_Tongue", col, m_tongue, radius=0.036,
                              scale=(1.1, 0.65, 0.42), loc=(0, -0.006, -0.018), parent=mouth_piv, segs=16, rings=10)
    smile_bar = _build_smile_arc(f"{name}_SmileBar", col, m_mouth_in, width=0.082, depth=0.028,
                                 rad=0.014, parent=mouth_piv, loc=(0, -0.022, 0.008))

    return {
        "name": name, "kind": "walter", "collection": col,
        "root": root, "pelvis": pelvis, "torso": torso, "neck": neck, "head": head,
        "arms": arms, "legs": legs, "eyes": {"L": eye_L, "R": eye_R},
        "brows": brows, "glasses": glasses, "mustache": mustache, "cheeks": cheeks,
        "mouth": {"pivot": mouth_piv, "cavity": mouth_cav, "teeth": teeth, "tongue": tongue, "smile": smile_bar},
    }


# ---------------------------------------------------------------------------
# Hero Character 2: SLICK (Cheeky cartoon scammer villain!)
# ---------------------------------------------------------------------------

def build_scammer(name="Slick", loc=(0, 0, 0), rot_z=0.0, variant="default"):
    col = get_or_create_collection(name)
    is_partner = variant in ("partner", "female", "slick_b")

    m_skin = make_mat("S_Skin", (0.82, 0.50, 0.34), roughness=0.42, subsurface=0.18, coat=0.06)
    m_blush = make_mat("S_Blush", (0.78, 0.24, 0.20), roughness=0.58, subsurface=0.16)
    if is_partner:
        m_coat = make_mat("SB_CoatBerry", (0.54, 0.08, 0.30), roughness=0.60, sheen=0.42, bump_scale=28.0, bump_strength=0.08)
        m_lapel = make_mat("SB_LapelWine", (0.28, 0.03, 0.16), roughness=0.64, sheen=0.35)
        m_pants = make_mat("SB_PantsSlate", (0.06, 0.14, 0.28), roughness=0.72)
        m_glove = make_mat("SB_GloveCream", (0.88, 0.80, 0.68), roughness=0.44, coat=0.12)
        m_hair = make_mat("SB_HairAuburn", (0.24, 0.07, 0.04), roughness=0.48, sheen=0.48)
    else:
        m_coat = make_mat("S_CoatPlum", (0.28, 0.05, 0.40), roughness=0.58, sheen=0.35, bump_scale=22.0, bump_strength=0.05)
        m_lapel = make_mat("S_LapelDeep", (0.16, 0.03, 0.24), roughness=0.62, sheen=0.30)
        m_pants = make_mat("S_PantsTeal", (0.04, 0.28, 0.36), roughness=0.72)
        m_glove = make_mat("S_GloveLav", (0.48, 0.40, 0.62), roughness=0.42, coat=0.15)
        m_hair = make_mat("S_HairIndigo", (0.06, 0.07, 0.16), roughness=0.46, sheen=0.45)
    m_turtle = make_mat("S_TurtleDark", (0.06, 0.07, 0.11), roughness=0.82, sheen=0.35)
    m_boot = make_mat("S_Boot", (0.04, 0.04, 0.06), roughness=0.18, coat=0.65)
    m_gold = make_mat("S_Gold", (0.94, 0.64, 0.10), roughness=0.18, metallic=0.95)
    m_hair = make_mat("S_HairIndigo", (0.06, 0.07, 0.16), roughness=0.46, sheen=0.45)
    m_sclera = make_mat("S_Sclera", (0.98, 0.96, 0.92), roughness=0.06, coat=1.0)
    m_iris = make_mat("S_IrisEmerald", (0.06, 0.58, 0.20), roughness=0.06, coat=1.0)
    m_pupil = make_mat("S_Pupil", (0.015, 0.015, 0.02), roughness=0.04, coat=1.0)
    m_catch = make_mat("S_Catch", (1.0, 1.0, 1.0), roughness=0.02, emission=(1.0, 1.0, 1.0), emission_strength=3.0)
    m_shade_lens = make_mat("S_ShadeAmber", (0.92, 0.40, 0.04, 0.48), roughness=0.06, coat=1.0, alpha=0.48)
    m_shade_frame = make_mat("S_ShadeFrame", (0.05, 0.05, 0.07), roughness=0.22, metallic=0.4)
    m_mouth_in = make_mat("S_MouthIn", (0.22, 0.03, 0.04), roughness=0.65)
    m_teeth = make_mat("S_Teeth", (0.98, 0.96, 0.90), roughness=0.18, coat=0.45)
    m_tongue = make_mat("S_Tongue", (0.76, 0.16, 0.18), roughness=0.38)

    root = make_empty(f"{name}_Root", col, loc=loc, rot=(0, 0, rot_z))
    pelvis = make_empty(f"{name}_Pelvis", col, root, loc=(0, 0, 0.62))
    torso = make_empty(f"{name}_Torso", col, pelvis, loc=(0, 0, 0.06))

    legs = {}
    for side, tag in [(-1, "L"), (1, "R")]:
        hip = make_empty(f"{name}_{tag}_Hip", col, pelvis, loc=(side * 0.115, 0, -0.02))
        create_capsule(f"{name}_{tag}_Thigh", col, m_pants, radius=0.088, depth=0.38,
                       loc=(0, 0, -0.17), parent=hip)
        knee = make_empty(f"{name}_{tag}_Knee", col, hip, loc=(0, 0, -0.31))
        create_capsule(f"{name}_{tag}_Shin", col, m_pants, radius=0.078, depth=0.30,
                       loc=(0, 0, -0.11), parent=knee)
        ankle = make_empty(f"{name}_{tag}_Ankle", col, knee, loc=(0, 0, -0.23))
        create_uv_sphere(f"{name}_{tag}_Boot", col, m_boot, radius=0.088,
                         scale=(0.82, 1.72, 0.58), loc=(0, -0.07, -0.012), parent=ankle)
        legs[tag] = {"hip": hip, "knee": knee, "ankle": ankle}

    create_tapered_cylinder(f"{name}_CoatSkirt", col, m_coat, r_bottom=0.33, r_top=0.21, height=0.42,
                            loc=(0, 0, -0.05), parent=torso, segs=36)
    create_torus(f"{name}_Belt", col, m_lapel, major_r=0.215, minor_r=0.032,
                 loc=(0, 0, 0.13), parent=torso, major_seg=32, minor_seg=10)
    create_bevel_box(f"{name}_Buckle", col, m_gold, size=(0.105, 0.045, 0.082),
                     bevel=0.014, loc=(0, -0.228, 0.13), parent=torso)
    create_tapered_cylinder(f"{name}_Chest", col, m_coat, r_bottom=0.21, r_top=0.275, height=0.40,
                            loc=(0, 0, 0.32), parent=torso, segs=36)
    # Closed sculpted coat shoulders (recessed cleanly behind flat shirt panel so zero Z-overlap!)
    create_uv_sphere(f"{name}_ShoulderYoke", col, m_coat, radius=0.280,
                     scale=(1.04, 0.80, 0.46), loc=(0, 0.03, 0.53), parent=torso, segs=32, rings=18)
    # Clean white shirt panel 2mm proud in front of the sloped chest surface (slope +9.23 deg),
    # one simple crimson tie in front of the shirt, and two flat lapels cleanly overlapping the edges.
    m_shirt_w = make_mat("S_ShirtWhite", (0.96, 0.95, 0.92), roughness=0.42)
    m_tie = make_mat("S_TieCrimson", (0.64, 0.05, 0.12), roughness=0.36, sheen=0.25)
    chest_slope = math.radians(9.23)
    create_bevel_box(f"{name}_ShirtFront", col, m_shirt_w, size=(0.155, 0.010, 0.25),
                     bevel=0.004, loc=(0, -0.264, 0.445), rot=(chest_slope, 0, 0), parent=torso)
    create_bevel_box(f"{name}_TieKnot", col, m_tie, size=(0.048, 0.018, 0.042),
                     bevel=0.007, loc=(0, -0.288, 0.545), rot=(chest_slope, 0, 0), parent=torso)
    create_bevel_box(f"{name}_TieBlade", col, m_tie, size=(0.040, 0.014, 0.175),
                     bevel=0.005, loc=(0, -0.273, 0.445), rot=(chest_slope, 0, 0), parent=torso)
    # Smooth wrap-around coat collar resting cleanly around the neck and joining flat lapels
    create_torus(f"{name}_NeckCollar", col, m_lapel, major_r=0.165, minor_r=0.046,
                 loc=(0, 0.01, 0.61), rot=(math.radians(14), 0, 0), parent=torso,
                 major_seg=28, minor_seg=12, arc_deg=240.0)
    for side, tag in [(-1, "L"), (1, "R")]:
        # Flat lapels lying cleanly 2mm in front of the shirt edges, angled to meet the collar
        create_bevel_box(f"{name}_Lapel_{tag}", col, m_lapel, size=(0.080, 0.016, 0.24),
                         bevel=0.006, loc=(side * 0.082, -0.271, 0.468),
                         rot=(chest_slope, math.radians(side * -14), math.radians(side * 10)), parent=torso)
        for bi, bz in enumerate([0.20, 0.29]):
            create_uv_sphere(f"{name}_Btn_{tag}_{bi}", col, m_gold, radius=0.022,
                             scale=(1, 0.5, 1), loc=(side * 0.090, -0.262, bz), parent=torso, segs=14, rings=8)

    # Brass wind-up key in Slick's back (OURS.md #2: turns & ticks when stealing, runs down when busted)
    key_piv = make_empty(f"{name}_WindupKey", col, torso, loc=(0, 0.26, 0.46), rot=(math.radians(-14), 0, 0))
    key_spin = make_empty(f"{name}_WindupSpin", col, key_piv, loc=(0, 0.12, 0))
    create_tapered_cylinder(f"{name}_KeyShaft", col, m_gold, r_bottom=0.028, r_top=0.024, height=0.22,
                            loc=(0, 0.02, 0), rot=(math.radians(90), 0, 0), parent=key_piv, segs=16)
    create_bevel_box(f"{name}_KeyCross", col, m_gold, size=(0.11, 0.030, 0.036), bevel=0.008,
                     loc=(0, 0.04, 0), parent=key_spin)
    for ks in (-1, 1):
        create_torus(f"{name}_KeyBow_{ks}", col, m_gold, major_r=0.095, minor_r=0.022,
                     loc=(ks * 0.105, 0.10, 0), rot=(0, 0, 0), parent=key_spin, major_seg=24, minor_seg=10)

    arms = {}
    for side, tag in [(-1, "L"), (1, "R")]:
        sh = make_empty(f"{name}_{tag}_Shoulder", col, torso, loc=(side * 0.285, 0, 0.53))
        create_uv_sphere(f"{name}_{tag}_ShCap", col, m_coat, radius=0.105, parent=sh, segs=22, rings=14)
        create_capsule(f"{name}_{tag}_UpperArm", col, m_coat, radius=0.078, depth=0.32,
                       loc=(side * 0.025, 0, -0.13), rot=(0, math.radians(side * 10), 0), parent=sh)
        el = make_empty(f"{name}_{tag}_Elbow", col, sh, loc=(side * 0.045, 0, -0.255))
        create_capsule(f"{name}_{tag}_Forearm", col, m_coat, radius=0.070, depth=0.30,
                       loc=(0, 0, -0.12), parent=el)
        hand = build_toy_hand(f"{name}_{tag}", col, m_glove, side=side, parent=el, loc=(0, 0, -0.255), scale=1.02)
        arms[tag] = {"shoulder": sh, "elbow": el, "hand": hand}

    neck = make_empty(f"{name}_Neck", col, torso, loc=(0, 0, 0.60))
    create_tapered_cylinder(f"{name}_NeckCyl", col, m_skin, r_bottom=0.115, r_top=0.105, height=0.16,
                            loc=(0, 0, 0.03), parent=neck)
    head = make_empty(f"{name}_Head", col, neck, loc=(0, -0.01, 0.29))
    create_uv_sphere(f"{name}_Skull", col, m_skin, radius=0.30,
                     scale=(0.94, 0.94, 1.12), loc=(0, 0, 0.02), parent=head, segs=40, rings=26)
    create_uv_sphere(f"{name}_Chin", col, m_skin, radius=0.14,
                     scale=(0.95, 0.85, 0.92), loc=(0, -0.08, -0.21), parent=head, segs=22, rings=14)
    for side, tag in [(-1, "L"), (1, "R")]:
        create_uv_sphere(f"{name}_Ear_{tag}", col, m_skin, radius=0.078,
                         scale=(0.54, 0.78, 1.10), loc=(side * 0.292, 0.02, 0.01), parent=head, segs=18, rings=12)
        create_uv_sphere(f"{name}_EarIn_{tag}", col, m_blush, radius=0.044,
                         scale=(0.40, 0.48, 0.84), loc=(side * 0.298, -0.010, 0.008), parent=head, segs=14, rings=10)
        if is_partner:
            create_torus(f"{name}_Hoop_{tag}", col, m_gold, major_r=0.042, minor_r=0.009,
                         loc=(side * 0.302, 0.015, -0.088), rot=(0, math.radians(90), 0), parent=head, major_seg=20, minor_seg=8)

    # Distinct hair: sleek pompadour for Slick, full bob + ribbon bow for partner
    if is_partner:
        create_uv_sphere(f"{name}_HairCap", col, m_hair, radius=0.305,
                         scale=(1.04, 1.04, 0.78), loc=(0, 0.04, 0.255), parent=head, segs=32, rings=18)
        for side, tag in [(-1, "L"), (1, "R")]:
            create_uv_sphere(f"{name}_Bob_{tag}", col, m_hair, radius=0.145,
                             scale=(0.68, 1.05, 1.48), loc=(side * 0.245, 0.06, -0.01), parent=head, segs=20, rings=14)
        create_uv_sphere(f"{name}_BobBack", col, m_hair, radius=0.225,
                         scale=(1.08, 0.72, 1.18), loc=(0, 0.20, 0.04), parent=head, segs=20, rings=14)
        m_bow = make_mat("SB_BowGold", (0.94, 0.64, 0.10), roughness=0.72, sheen=0.45)
        for side in (-1, 1):
            create_uv_sphere(f"{name}_Bow_{side}", col, m_bow, radius=0.115, scale=(1.05, 0.48, 0.68),
                             loc=(0.11 + side * 0.105, -0.08, 0.42), rot=(0, side * 0.32, 0.18), parent=head, segs=18, rings=12)
        create_uv_sphere(f"{name}_BowKnot", col, m_bow, radius=0.052, loc=(0.11, -0.125, 0.42), parent=head, segs=14, rings=10)
    else:
        create_uv_sphere(f"{name}_HairCap", col, m_hair, radius=0.295,
                         scale=(0.98, 1.02, 0.72), loc=(0, 0.04, 0.268), parent=head, segs=32, rings=18)
        pomp_pts = [
            (0.0, 0.20, 0.26),
            (0.0, 0.04, 0.36),
            (0.03, -0.14, 0.39),
            (0.07, -0.27, 0.34),
            (0.10, -0.32, 0.29),
        ]
        pomp_rads = [0.16, 0.18, 0.15, 0.10, 0.04]
        create_curved_tube(f"{name}_Pompadour", col, m_hair, pomp_pts, pomp_rads, segs=18, parent=head, smooth_subdiv=5)
        for side in [-1, 1]:
            create_bevel_box(f"{name}_Burn_{side}", col, m_hair, size=(0.04, 0.08, 0.22),
                             bevel=0.016, loc=(side * 0.262, -0.04, 0.11), parent=head)

    create_tapered_cylinder(f"{name}_Nose", col, m_skin, r_bottom=0.056, r_top=0.024, height=0.14,
                            loc=(0, -0.32, 0.01), rot=(math.radians(96), 0, 0), parent=head, segs=18)

    eye_L = build_toy_eye(f"{name}_EyeL", col, m_sclera, m_iris, m_pupil, m_catch, m_skin,
                          head, loc=(-0.105, -0.236, 0.086), eye_r=0.084, side=-1)
    eye_R = build_toy_eye(f"{name}_EyeR", col, m_sclera, m_iris, m_pupil, m_catch, m_skin,
                          head, loc=(0.105, -0.236, 0.086), eye_r=0.084, side=1)

    # Shady amber sunglasses seated snugly on the nose bridge with temples reaching both ears
    glasses = make_empty(f"{name}_Shades", col, head, loc=(0, -0.298, 0.062))
    for side, tag in [(-1, "L"), (1, "R")]:
        create_bevel_box(f"{name}_ShadeFrame_{tag}", col, m_shade_frame, size=(0.168, 0.024, 0.084),
                         bevel=0.020, loc=(side * 0.114, 0.008, 0), parent=glasses)
        create_bevel_box(f"{name}_ShadeLens_{tag}", col, m_shade_lens, size=(0.140, 0.030, 0.060),
                         bevel=0.014, loc=(side * 0.114, 0.0, 0), parent=glasses)
        a, b = Vector((side * 0.194, 0.012, 0.014)), Vector((side * 0.305, 0.318, 0.014))
        create_capsule(f"{name}_Temple_{tag}", col, m_shade_frame, radius=0.009, depth=(b - a).length,
                       loc=tuple((a + b) / 2), rot=tuple((b - a).to_track_quat("Z", "Y").to_euler()),
                       parent=glasses, segs=10, rings=4)
    create_bevel_box(f"{name}_ShadeBridge", col, m_shade_frame, size=(0.072, 0.022, 0.020),
                     bevel=0.006, loc=(0, 0.008, 0.022), parent=glasses)

    brows = {}
    for side, tag in [(-1, "L"), (1, "R")]:
        bp = make_empty(f"{name}_Brow_{tag}", col, head, loc=(side * 0.105, -0.268, 0.195))
        pts = [(-side * 0.070, -0.02, -0.012), (0.0, -0.028, 0.018), (side * 0.074, -0.01, 0.020)]
        rads = [0.022, 0.026, 0.012]
        create_curved_tube(f"{name}_BrowMesh_{tag}", col, m_hair, pts, rads, segs=12, parent=bp, smooth_subdiv=5)
        brows[tag] = bp

    mouth_piv = make_empty(f"{name}_Mouth", col, head, loc=(0, -0.258, -0.108))
    mouth_cav = create_uv_sphere(f"{name}_MouthCav", col, m_mouth_in, radius=0.084,
                                 scale=(1.38, 0.42, 0.42), loc=(0, 0, 0), parent=mouth_piv, segs=24, rings=12)
    teeth = create_bevel_box(f"{name}_Teeth", col, m_teeth, size=(0.155, 0.036, 0.034),
                             bevel=0.010, loc=(0, -0.016, 0.020), parent=mouth_piv)
    tongue = create_uv_sphere(f"{name}_Tongue", col, m_tongue, radius=0.038,
                              scale=(1.15, 0.60, 0.40), loc=(0, -0.006, -0.018), parent=mouth_piv, segs=14, rings=8)
    smile_bar = _build_smile_arc(f"{name}_SmileBar", col, m_mouth_in, width=0.095, depth=0.030,
                                 rad=0.013, parent=mouth_piv, loc=(0, -0.022, 0.010))

    return {
        "name": name, "kind": "scammer", "collection": col,
        "root": root, "pelvis": pelvis, "torso": torso, "neck": neck, "head": head,
        "arms": arms, "legs": legs, "eyes": {"L": eye_L, "R": eye_R},
        "brows": brows, "glasses": glasses, "mustache": None, "cheeks": [],
        "windup_key": key_spin,
        "mouth": {"pivot": mouth_piv, "cavity": mouth_cav, "teeth": teeth, "tongue": tongue, "smile": smile_bar},
    }


# ---------------------------------------------------------------------------
# Expression & Pose Animation Helpers (NEGATIVE ulid X-rot = WIDE OPEN!)
# ---------------------------------------------------------------------------

EXPRESSION_PRESETS = {
    "happy": {
        "brow_L": (0.028, -0.10), "brow_R": (0.028, 0.10),
        "ulid": -56.0, "llid": 240.0, "pupil_s": 1.06,
        "mouth_scale": (1.08, 1.0, 0.85), "smile_hide": False, "cav_hide": True,
        "teeth_hide": True, "head_tilt": (0.04, 0.06), "glasses_dz": 0.0,
    },
    "shock": {
        "brow_L": (0.068, -0.18), "brow_R": (0.068, 0.18),
        "ulid": -82.0, "llid": 256.0, "pupil_s": 0.72,
        "mouth_scale": (0.78, 1.0, 2.05), "smile_hide": True, "cav_hide": False,
        "teeth_hide": False, "head_tilt": (-0.10, -0.04), "glasses_dz": -0.022,
    },
    "suspicious": {
        "brow_L": (-0.026, 0.28), "brow_R": (0.052, 0.12),
        "ulid": 18.0, "llid": 190.0, "pupil_s": 0.94,
        "mouth_scale": (0.85, 1.0, 0.42), "smile_hide": True, "cav_hide": False,
        "teeth_hide": True, "head_tilt": (0.06, -0.12), "glasses_dz": -0.036,
    },
    "smug": {
        "brow_L": (0.008, 0.12), "brow_R": (0.046, -0.16),
        "ulid": 4.0, "llid": 212.0, "pupil_s": 0.98,
        "mouth_scale": (1.16, 1.0, 0.75), "smile_hide": False, "cav_hide": False,
        "teeth_hide": False, "head_tilt": (-0.05, 0.11), "glasses_dz": -0.018,
    },
    "determined": {
        "brow_L": (-0.034, 0.34), "brow_R": (-0.034, -0.34),
        "ulid": -18.0, "llid": 208.0, "pupil_s": 1.02,
        "mouth_scale": (1.02, 1.0, 0.65), "smile_hide": True, "cav_hide": False,
        "teeth_hide": False, "head_tilt": (0.08, 0.0), "glasses_dz": 0.006,
    },
}


def set_expression(char, expr="happy", talk=0.0, blink=0.0, gaze=(0.0, 0.0), frame=None):
    """Apply one of 5 lively expressions. Negative ulid X-rot = open eye; +90 = blink shut."""
    p = EXPRESSION_PRESETS.get(expr, EXPRESSION_PRESETS["happy"])
    is_w = char["kind"] == "walter"
    base_bz = 0.205 if is_w else 0.195
    base_gz = 0.068 if is_w else 0.062

    for tag, (dz, ry) in [("L", p["brow_L"]), ("R", p["brow_R"])]:
        b = char["brows"][tag]
        b.location.z = base_bz + dz
        b.rotation_euler = (0.0, ry, 0.0)
        if frame is not None:
            b.keyframe_insert("location", frame=frame)
            b.keyframe_insert("rotation_euler", frame=frame)

    ul_deg = p["ulid"] * (1.0 - blink) + 92.0 * blink
    ll_deg = p["llid"] * (1.0 - blink) + 90.0 * blink
    for tag in ("L", "R"):
        e = char["eyes"][tag]
        e["upper_lid"].rotation_euler = (math.radians(ul_deg), 0.0, 0.0)
        e["lower_lid"].rotation_euler = (math.radians(ll_deg), 0.0, 0.0)
        e["gaze"].rotation_euler = (math.radians(gaze[1]), 0.0, math.radians(gaze[0]))
        ps = p["pupil_s"]
        e["pupil"].scale = (ps, 0.30, ps)
        if frame is not None:
            e["upper_lid"].keyframe_insert("rotation_euler", frame=frame)
            e["lower_lid"].keyframe_insert("rotation_euler", frame=frame)
            e["gaze"].keyframe_insert("rotation_euler", frame=frame)
            e["pupil"].keyframe_insert("scale", frame=frame)

    g = char["glasses"]
    g.location.z = base_gz + p["glasses_dz"]
    if frame is not None:
        g.keyframe_insert("location", frame=frame)

    mp = char["mouth"]["pivot"]
    sx, sy, sz = p["mouth_scale"]
    sz_final = max(0.32, sz + talk * 1.15)
    mp.scale = (sx, sy, sz_final)
    hide_smile = p["smile_hide"] or (talk > 0.25)
    hide_cav = False if talk > 0.12 else p["cav_hide"]
    hide_teeth = False if talk > 0.18 else p["teeth_hide"]
    for key, hide in [("smile", hide_smile), ("cavity", hide_cav), ("teeth", hide_teeth), ("tongue", hide_cav)]:
        obj = char["mouth"][key]
        obj.hide_render = hide
        obj.hide_viewport = hide
        if frame is not None:
            obj.keyframe_insert("hide_render", frame=frame)
    if frame is not None:
        mp.keyframe_insert("scale", frame=frame)
    return p["head_tilt"]


def set_pose(char, loc=None, rot_z=None, pelvis_z=None, torso_rot=(0, 0, 0),
             head_rot=(0, 0, 0), arm_L=(0, 0, 0), elbow_L=(0, 0, 0),
             arm_R=(0, 0, 0), elbow_R=(0, 0, 0), leg_L=(0, 0, 0), knee_L=(0, 0, 0),
             leg_R=(0, 0, 0), knee_R=(0, 0, 0), frame=None):
    def _rot(obj, deg3):
        obj.rotation_euler = tuple(math.radians(a) for a in deg3)
        if frame is not None:
            obj.keyframe_insert("rotation_euler", frame=frame)

    if loc is not None:
        char["root"].location = loc
        if frame is not None:
            char["root"].keyframe_insert("location", frame=frame)
    if rot_z is not None:
        char["root"].rotation_euler.z = math.radians(rot_z)
        if frame is not None:
            char["root"].keyframe_insert("rotation_euler", frame=frame)
    if pelvis_z is not None:
        char["pelvis"].location.z = pelvis_z
        if frame is not None:
            char["pelvis"].keyframe_insert("location", frame=frame)

    _rot(char["torso"], torso_rot)
    _rot(char["head"], head_rot)
    _rot(char["arms"]["L"]["shoulder"], arm_L)
    _rot(char["arms"]["L"]["elbow"], elbow_L)
    _rot(char["arms"]["R"]["shoulder"], arm_R)
    _rot(char["arms"]["R"]["elbow"], elbow_R)
    _rot(char["legs"]["L"]["hip"], leg_L)
    _rot(char["legs"]["L"]["knee"], knee_L)
    _rot(char["legs"]["R"]["hip"], leg_R)
    _rot(char["legs"]["R"]["knee"], knee_R)


# ---------------------------------------------------------------------------
# Hero Props
# ---------------------------------------------------------------------------

def _create_uv_quad(name, col, mat, w, h, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    bm = bmesh.new()
    v0 = bm.verts.new((-w * 0.5, -h * 0.5, 0))
    v1 = bm.verts.new((w * 0.5, -h * 0.5, 0))
    v2 = bm.verts.new((w * 0.5, h * 0.5, 0))
    v3 = bm.verts.new((-w * 0.5, h * 0.5, 0))
    f = bm.faces.new((v0, v1, v2, v3))
    uvl = bm.loops.layers.uv.new("UVMap")
    for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uvl].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def build_cash_bundle(name, col, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    """Crisp rectangular banknote stack with printed $100 top/bottom faces & stacked-bill edge stripes."""
    import os
    tex_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
    top_img = os.path.join(tex_dir, "banknote_top.png")
    side_img = os.path.join(tex_dir, "banknote_side.png")
    root = make_empty(name, col, parent, loc=loc, rot=rot)
    w, d, h = 0.23, 0.115, 0.044
    m_edge = make_image_mat("Prop_BillEdge", side_img, roughness=0.62) if os.path.isfile(side_img) else make_mat("Prop_CashGreen", (0.24, 0.62, 0.28), roughness=0.62)
    m_top = make_image_mat("Prop_BillTop", top_img, roughness=0.52) if os.path.isfile(top_img) else make_mat("Prop_CashTop", (0.34, 0.72, 0.36), roughness=0.55)
    m_band = make_mat("Prop_CashBand", (0.98, 0.86, 0.48), roughness=0.52)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    uvl = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        v.co.x *= w
        v.co.y *= d
        v.co.z *= h
    for f in bm.faces:
        if abs(f.normal.z) > 0.7:
            f.material_index = 1
            for lp in f.loops:
                lp[uvl].uv = ((lp.vert.co.x / w) + 0.5, (lp.vert.co.y / d) + 0.5)
        else:
            f.material_index = 0
            for lp in f.loops:
                u = (lp.vert.co.x / w + 0.5) if abs(f.normal.y) > 0.5 else (lp.vert.co.y / d + 0.5)
                lp[uvl].uv = (u, lp.vert.co.z / h + 0.5)
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"{name}_Stack", mesh)
    obj.data.materials.append(m_edge)
    obj.data.materials.append(m_top)
    link_obj(obj, col)
    obj.parent = root
    # Crisp flat cream strap wrapping snugly around center
    create_bevel_box(f"{name}_Band", col, m_band, size=(0.036, d + 0.006, h + 0.005), bevel=0.002, parent=root)
    return root


def build_shoebox(name="Shoebox", col=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, label_img=None):
    import os
    col = col or get_or_create_collection("Props")
    m_box = make_mat("Prop_BoxKraft", (0.60, 0.36, 0.16), roughness=0.78, bump_scale=28.0, bump_strength=0.08)
    m_lid = make_mat("Prop_BoxLidRed", (0.86, 0.14, 0.10), roughness=0.52)
    if label_img is None:
        auto_lbl = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures", "shoebox_label.png")
        if os.path.isfile(auto_lbl):
            label_img = auto_lbl

    root = make_empty(name, col, parent, loc=loc, rot=rot)
    create_bevel_box(f"{name}_Bot", col, m_box, size=(0.50, 0.33, 0.026), bevel=0.006, loc=(0, 0, 0.013), parent=root)
    create_bevel_box(f"{name}_Front", col, m_box, size=(0.50, 0.024, 0.21), bevel=0.005, loc=(0, -0.153, 0.115), parent=root)
    create_bevel_box(f"{name}_Back", col, m_box, size=(0.50, 0.024, 0.21), bevel=0.005, loc=(0, 0.153, 0.115), parent=root)
    create_bevel_box(f"{name}_Left", col, m_box, size=(0.024, 0.30, 0.21), bevel=0.005, loc=(-0.238, 0, 0.115), parent=root)
    create_bevel_box(f"{name}_Right", col, m_box, size=(0.024, 0.30, 0.21), bevel=0.005, loc=(0.238, 0, 0.115), parent=root)

    if label_img:
        m_lbl = make_image_mat("Prop_BoxLabelImg", label_img, roughness=0.48)
        _create_uv_quad(f"{name}_Label", col, m_lbl, 0.34, 0.135,
                        loc=(0, -0.167, 0.115), rot=(math.radians(90), 0, 0), parent=root)
    else:
        m_tape = make_mat("Prop_BoxTape", (0.95, 0.82, 0.44), roughness=0.45)
        create_bevel_box(f"{name}_Label", col, m_tape, size=(0.30, 0.010, 0.115), bevel=0.003,
                         loc=(0, -0.166, 0.115), parent=root)

    # Clear fanned rectangular banknote bundles overflowing proudly above the box rim!
    bundles = []
    specs = [
        ((-0.11, -0.05, 0.15), (0.28, -0.18, 0.16)),
        ((0.11, -0.04, 0.16), (0.22, 0.22, -0.22)),
        ((-0.09, 0.05, 0.20), (-0.18, -0.24, -0.30)),
        ((0.09, 0.04, 0.22), (0.16, 0.28, 0.24)),
        ((0.0, -0.03, 0.25), (0.42, -0.08, 0.10)),
        ((-0.03, 0.02, 0.28), (0.34, 0.18, -0.18)),
    ]
    for i, (bl, br) in enumerate(specs):
        bundles.append(build_cash_bundle(f"{name}_Cash{i}", col, loc=bl, rot=br, parent=root))

    lid_piv = make_empty(f"{name}_LidPivot", col, root, loc=(0, 0.165, 0.22))
    create_bevel_box(f"{name}_LidTop", col, m_lid, size=(0.53, 0.36, 0.044), bevel=0.009,
                     loc=(0, -0.165, 0.02), parent=lid_piv)
    return {"root": root, "lid": lid_piv, "bundles": bundles}


def build_rogue_scanner(name="RogueScanner", col=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    """Chunky oversized comic red-orange tap scanner; handle at origin, dish pointing -Y."""
    col = col or get_or_create_collection("Props")
    m_body = make_mat("Prop_ScanRed", (0.90, 0.10, 0.07), roughness=0.28, coat=0.45)
    m_grip = make_mat("Prop_ScanDark", (0.08, 0.09, 0.12), roughness=0.60)
    m_ring = make_mat("Prop_ScanGlow", (1.0, 0.72, 0.06), roughness=0.18,
                      emission=(1.0, 0.65, 0.05), emission_strength=3.6)
    m_dish = make_mat("Prop_ScanDish", (0.94, 0.95, 0.97), roughness=0.20, coat=0.5)

    root = make_empty(name, col, parent, loc=loc, rot=rot)
    create_capsule(f"{name}_Handle", col, m_grip, radius=0.036, depth=0.22, loc=(0, 0, -0.02), parent=root)
    create_bevel_box(f"{name}_Head", col, m_body, size=(0.18, 0.22, 0.095), bevel=0.024,
                     loc=(0, -0.03, 0.12), rot=(math.radians(12), 0, 0), parent=root)
    create_tapered_cylinder(f"{name}_Dish", col, m_dish, r_bottom=0.072, r_top=0.130, height=0.065,
                            loc=(0, -0.155, 0.135), rot=(math.radians(-90), 0, 0), parent=root, segs=32)
    create_torus(f"{name}_GlowRing", col, m_ring, major_r=0.112, minor_r=0.016,
                 loc=(0, -0.190, 0.135), rot=(math.radians(90), 0, 0), parent=root, major_seg=28, minor_seg=10)
    return root


def build_contactless_card(name="BankCard", col=None, loc=(0, 0, 0), rot=(0, 0, 0),
                           parent=None, xray=False):
    col = col or get_or_create_collection("Props")
    m_card = make_mat("Prop_CardTeal", (0.04, 0.42, 0.86), roughness=0.24, coat=0.60)
    m_shell = make_mat("Prop_CardXray", (0.20, 0.78, 0.98, 0.28), roughness=0.14, coat=0.9, alpha=0.28)
    m_gold = make_mat("Prop_ChipGold", (0.98, 0.72, 0.10), roughness=0.20, metallic=0.94)
    m_copper = make_mat("Prop_CoilCopper", (0.96, 0.34, 0.06), roughness=0.22, metallic=0.88,
                        emission=(1.0, 0.40, 0.06), emission_strength=1.1)
    m_chip_glow = make_mat("Prop_ChipGlow", (0.10, 0.96, 0.42), roughness=0.18,
                           emission=(0.10, 0.96, 0.42), emission_strength=2.8)

    root = make_empty(name, col, parent, loc=loc, rot=rot)
    body = create_bevel_box(f"{name}_Body", col, m_shell if xray else m_card,
                            size=(0.56, 0.020, 0.35), bevel=0.025, segs=4, parent=root)
    chip = create_bevel_box(f"{name}_Chip", col, m_chip_glow if xray else m_gold,
                            size=(0.105, 0.028, 0.085), bevel=0.008, loc=(-0.15, 0.0, 0.03), parent=root)
    loops = []
    for li, (lw, lh) in enumerate([(0.48, 0.27), (0.44, 0.23), (0.40, 0.19)]):
        t = 0.009
        for sname, sz, lx, lz in [
            (f"T{li}", (lw, 0.014, t), 0, lh * 0.5),
            (f"B{li}", (lw, 0.014, t), 0, -lh * 0.5),
            (f"L{li}", (t, 0.014, lh), -lw * 0.5, 0),
            (f"R{li}", (t, 0.014, lh), lw * 0.5, 0),
        ]:
            seg = create_bevel_box(f"{name}_Coil_{sname}", col, m_copper, size=sz, bevel=0.003,
                                   loc=(lx, 0, lz), parent=root)
            seg.hide_render = not xray
            seg.hide_viewport = not xray
            loops.append(seg)
    return {"root": root, "body": body, "chip": chip, "coils": loops}


def build_rfid_sleeve(name="RFIDSleeve", col=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    col = col or get_or_create_collection("Props")
    m_foil = make_mat("Prop_FoilSilver", (0.86, 0.90, 0.96), roughness=0.16, metallic=0.96, coat=0.45,
                      bump_scale=42.0, bump_strength=0.14)
    m_rim = make_mat("Prop_FoilEdge", (0.06, 0.72, 0.34), roughness=0.32)
    root = make_empty(name, col, parent, loc=loc, rot=rot)
    create_bevel_box(f"{name}_Body", col, m_foil, size=(0.64, 0.048, 0.42), bevel=0.018, parent=root)
    create_bevel_box(f"{name}_Trim", col, m_rim, size=(0.65, 0.054, 0.046), bevel=0.008, loc=(0, 0, 0.17), parent=root)
    return root
