"""Reusable sculpted stylized-planar portrait builder for Blender 5.1+.

Built on CC0 Blender Foundation Human Base Meshes (sources/human_base_meshes)
and Blender 5.1 Procedural Hair Node Assets (no doll spheres, no mesh hair blobs).

Local head space after load_head():
    origin (0, 0, 0) = midpoint between eye centers
    -Y = forward (face looks toward -Y)
    +X = character's left side, -X = character's right side
    +Z = up (eye level z=0, brow ~+0.020, nose tip ~-0.037, mouth ~-0.068, chin ~-0.115)
"""
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Vector, Matrix, noise

BASE_BLEND = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "sources", "human_base_meshes", "human_base_meshes_bundle.blend")
HAIR_NODES_BLEND = os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles", "assets", "nodes", "procedural_hair_node_assets.blend")


def _srgb_to_lin(c):
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)


def hex_lin(h):
    h = h.lstrip("#")
    return _srgb_to_lin((int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0))


def _gauss(d2, sigma):
    return np.exp(-d2 / (2.0 * sigma * sigma))


def _smoothstep(a, b, x):
    """Smooth ramp from 0 at a to 1 at b (supports scalar or array bounds, ascending or descending)."""
    if np.ndim(a) == 0 and np.ndim(b) == 0:
        if a <= b:
            t = np.clip((x - a) / max(1e-8, b - a), 0.0, 1.0)
        else:
            t = np.clip((a - x) / max(1e-8, a - b), 0.0, 1.0)
    else:
        diff = b - a
        safe = np.where(np.abs(diff) < 1e-8, 1e-8, diff)
        t = np.clip((x - a) / safe, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def load_head(name="EpicFace", collection=None):
    """Append CC0 Head (Animation) - Realistic, remove raw multires/eyes, center eye midpoint at origin."""
    with bpy.data.libraries.load(BASE_BLEND, link=False) as (src, dst):
        dst.collections = ["Head (Animation) - Realistic"]
    col = dst.collections[0]
    tmp_col = col
    target_col = collection or bpy.context.scene.collection

    src_head = bpy.data.objects["GEO-head_animation_realistic"]
    scL = bpy.data.objects["GEO-head_animation_realistic.sclera.L"]
    scR = bpy.data.objects["GEO-head_animation_realistic.sclera.R"]

    # Force world matrix computation via temporary link
    bpy.context.scene.collection.children.link(tmp_col)
    bpy.context.view_layer.update()

    eyeL_w = scL.matrix_world.translation.copy()
    eyeR_w = scR.matrix_world.translation.copy()
    origin = (eyeL_w + eyeR_w) * 0.5
    eye_half = abs(eyeL_w.x - eyeR_w.x) * 0.5

    # Bake transform into head mesh shifted so eye midpoint sits at (0, 0, 0)
    me = src_head.data.copy()
    me.name = name + "_Mesh"
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(Matrix.Translation(-origin) @ src_head.matrix_world)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()

    # Clean smooth shading on polygons
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()

    head_ob = bpy.data.objects.new(name, me)
    target_col.objects.link(head_ob)

    # Remove appended collection and temporary objects
    for o in list(tmp_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.scene.collection.children.unlink(tmp_col)
    bpy.data.collections.remove(tmp_col)

    eye_centers = {"L": Vector((eye_half, 0.0, 0.0)), "R": Vector((-eye_half, 0.0, 0.0))}
    return head_ob, eye_centers


def _subdivide_catmull(ob, levels=1):
    """Apply Catmull-Clark subdivision so facial plane breaks & age creases hold cleanly."""
    mod = ob.modifiers.new("PreSub", "SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    deps = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(deps)
    me = bpy.data.meshes.new_from_object(ev)
    me.name = ob.data.name + "_Hi"
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    ob.modifiers.remove(mod)
    old = ob.data
    ob.data = me
    bpy.data.meshes.remove(old)


def sculpt_epic_face(ob, eye_centers, spec=None, subdiv_before=1):
    """Push CC0 adult head into strong, dignified stylized planar anatomy with subtle held-back grief.

    Returns dict of key landmarks (eye centers, lid margins, nose tip, mouth corners, tear start).
    """
    s = {
        "skull_h": 1.035,
        "head_w": 1.015,
        "jaw_w": 1.028,
        "chin_len": 1.038,
        "chin_proj": 0.0046,
        "brow_proj": 0.0074,
        "brow_raise_in": 0.0056,
        "brow_drop_out": 0.0020,
        "nose_w": 1.12,
        "nose_len": 0.0034,
        "nose_proj": 0.0068,
        "nose_bridge_flat": 0.72,
        "nose_hump": 0.0018,
        "cheek_proj": 0.0080,
        "cheek_hollow": 0.0066,
        "mouth_w": 1.02,
        "mouth_down": 0.0062,
        "mouth_press": 0.0,
        "lip_full": 0.0034,
        "eye_open_up": 0.0020,
        "eye_open_lo": -0.0005,
        "age_folds": 1.38,
        "grief": 1.0,
    }
    if spec:
        s.update(spec)

    if subdiv_before > 0:
        _subdivide_catmull(ob, subdiv_before)

    me = ob.data
    n = len(me.vertices)
    V = np.empty(n * 3, dtype=np.float64)
    me.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3)

    x, y, z = V[:, 0].copy(), V[:, 1].copy(), V[:, 2].copy()
    ax = np.abs(x)
    sx = np.sign(x)
    front = _smoothstep(0.025, -0.020, y)
    ex = abs(eye_centers["L"].x)

    # 1. Tall dignified square-ish skull & neck proportions
    head_mask = _smoothstep(-0.145, -0.095, z)
    top_stretch = _smoothstep(0.015, 0.115, z)
    z += top_stretch * (s["skull_h"] - 1.0) * 0.115
    # Slight lower-face length (classic epic gravity, not compact baby doll)
    lo_stretch = _smoothstep(-0.025, -0.115, z) * head_mask
    z -= lo_stretch * (s["chin_len"] - 1.0) * 0.048
    # Broaden forehead temples slightly (square upper silhouette, less egg-like)
    temple_w = _gauss((z - 0.038) ** 2, 0.034) * _gauss((ax - 0.056) ** 2, 0.026) * front
    x += sx * temple_w * 0.0045
    x *= 1.0 + (s["head_w"] - 1.0) * head_mask

    # Strong dignified jawline & angular chin (gonial angle pushed slightly out & down)
    jaw_m = _gauss((z + 0.092) ** 2, 0.028) * _gauss((ax - 0.052) ** 2, 0.026) * _smoothstep(0.035, -0.035, y)
    x += sx * jaw_m * (s["jaw_w"] - 1.0) * 0.085
    y -= jaw_m * 0.0035
    # Subtle chin tension pad (held-back grief engages mentalis muscle right below lower lip!)
    chin_m = _gauss((z + 0.112) ** 2, 0.017) * _gauss(ax ** 2, 0.020) * front
    y -= chin_m * s["chin_proj"]
    z += _gauss((z + 0.106) ** 2, 0.011) * _gauss(ax ** 2, 0.016) * front * 0.0014 * s["grief"]
    # Flatten chin front subtly for strong carved plane
    chin_flat = _gauss((z + 0.110) ** 2, 0.011) * _gauss(ax ** 2, 0.012) * _smoothstep(-0.020, -0.034, y)
    y = y * (1.0 - 0.45 * chin_flat) + (-0.0365) * (0.45 * chin_flat)
    # Subtle mentolabial trough beneath lower lip
    ml_m = _gauss((z + 0.092) ** 2, 0.007) * _gauss(ax ** 2, 0.020) * front
    y += ml_m * 0.0028

    # 2. Sculpted brow ridge & soft orbital rim (no hard mid-forehead shelf)
    brow_arc_z = 0.019 + 0.0042 * np.exp(-((ax - 0.034) / 0.022) ** 2) - 0.0026 * _smoothstep(0.042, 0.068, ax)
    brow_m = _gauss((z - brow_arc_z) ** 2, 0.0145) * _gauss((ax - 0.033) ** 2, 0.032) * front
    y -= brow_m * s["brow_proj"]
    # Glabella keystone push (smooth bridge continuity into nose root)
    glab_m = _gauss((z - 0.016) ** 2, 0.012) * _gauss(ax ** 2, 0.013) * front
    y -= glab_m * s["brow_proj"] * 0.65

    # Raise inner brows & drop outer brow tail slightly (held-back grief)
    g = s["grief"]
    brow_in = _gauss((z - 0.020) ** 2, 0.016) * _gauss((ax - 0.016) ** 2, 0.015) * front
    brow_out = _gauss((z - 0.017) ** 2, 0.016) * _gauss((ax - 0.050) ** 2, 0.016) * front
    z += brow_in * s["brow_raise_in"] * g
    z -= brow_out * s["brow_drop_out"] * g
    # Deepen eye sockets subtly around orbital rim (NOT eyelids themselves)
    socket_ring = _gauss((ax - ex) ** 2 + (z - 0.001) ** 2, 0.020) * front
    lid_protect = _gauss(((ax - ex) / 0.017) ** 2 + ((z - 0.0) / 0.009) ** 2, 1.0)
    y += socket_ring * (1.0 - 0.88 * lid_protect) * 0.0036
    # Subtle supra-orbital fold crease overhang
    supra = _gauss((z - 0.0110) ** 2, 0.0038) * _gauss((ax - ex) ** 2, 0.018) * front
    y -= supra * 0.0016

    # 3. Bold planar nose (clean straight-to-subtle-aquiline bridge + crisp side-wall bevel + undercut)
    nose_z_m = _smoothstep(-0.048, -0.036, z) * _smoothstep(0.022, 0.006, z)
    nose_f = _smoothstep(-0.010, -0.025, y)
    # Widen nasal bridge subtly for planar strength
    x += sx * nose_z_m * _gauss((ax - 0.010) ** 2, 0.007) * nose_f * (s["nose_w"] - 1.0) * 0.016
    # Smoothly project nose bridge + tip from glabella (z=+0.015) down to tip (z=-0.036) with zero lumpy step!
    u_nose = np.clip((0.014 - z) / 0.050, 0.0, 1.0)
    bridge_env = _smoothstep(-0.048, -0.035, z) * _smoothstep(0.022, 0.004, z) * _gauss(ax ** 2, 0.0115) * nose_f
    y -= bridge_env * s["nose_proj"] * (0.42 + 0.58 * u_nose)
    tip_m = _gauss((z + 0.036) ** 2, 0.0105) * _gauss(ax ** 2, 0.0115) * nose_f
    z -= tip_m * s["nose_len"]
    # Gentle dignified nasal bone arch (high on bridge, smooth taper)
    hump_m = _gauss((z + 0.006) ** 2, 0.013) * _gauss(ax ** 2, 0.009) * nose_f
    y -= hump_m * s["nose_hump"]
    # Subtle front dorsal flattening WITHOUT hard horizontal jump at top/bottom
    dorsal_z = _smoothstep(-0.035, -0.022, z) * _smoothstep(0.016, -0.001, z) * nose_f
    dorsal_front = dorsal_z * _smoothstep(0.0085, 0.0038, ax)
    # Interpolate gently toward smooth planar slope aligned with projected nose line
    target_dorsal_y = -0.0265 - (0.008 - z) * 0.44 - s["nose_proj"] * (0.42 + 0.58 * u_nose)
    y = y * (1.0 - s["nose_bridge_flat"] * 0.55 * dorsal_front) + target_dorsal_y * (s["nose_bridge_flat"] * 0.55 * dorsal_front)
    # Crisp side-wall plane break on nose bridge so firelight stops sharply between front and side planes!
    nasal_side = dorsal_z * _gauss((ax - 0.0118) ** 2, 0.0034)
    y += nasal_side * 0.0036
    # Sculpted nostrils (alar wings) + clean bottom undercut
    ala_m = _gauss((z + 0.039) ** 2, 0.0068) * _gauss((ax - 0.0148) ** 2, 0.0058) * nose_f
    x += sx * ala_m * 0.0018 * s["nose_w"]
    y -= ala_m * 0.0014
    subnasale = _gauss((z + 0.048) ** 2, 0.0045) * _gauss(ax ** 2, 0.0125) * front
    y += subnasale * 0.0028

    # 4. High carved cheekbones (classic planar break!) + sub-malar hollows
    cheek_z = -0.024 - 0.004 * _smoothstep(0.028, 0.062, ax)
    cheek_m = _gauss((z - cheek_z) ** 2, 0.014) * _gauss((ax - 0.047) ** 2, 0.019) * front
    y -= cheek_m * s["cheek_proj"]
    x += sx * cheek_m * 0.0036
    # Subtle bevel ridge running from lower outer eye diagonally down-out
    ridge_line_z = -0.024 - (ax - 0.030) * 0.42
    ridge_m = _gauss((z - ridge_line_z) ** 2, 0.006) * _smoothstep(0.022, 0.036, ax) * _smoothstep(0.078, 0.056, ax) * front
    y -= ridge_m * 0.0022
    # Hollow beneath cheekbone (dignified weathered age, destroys baby-doll roundness!)
    hollow_m = _gauss((z + 0.060) ** 2, 0.020) * _gauss((ax - 0.052) ** 2, 0.019) * front
    y += hollow_m * s["cheek_hollow"]
    x -= sx * hollow_m * 0.0034

    # 5. Eyelid shaping — wide, startled, wet almond-round arch for genuine fear/grief (never droopy/tired!)
    for sgn in (-1.0, 1.0):
        dx = x - sgn * ex
        ey_front = _smoothstep(0.002, -0.007, y)
        ex_span = _gauss(dx ** 2, 0.0086) * _smoothstep(0.0178, 0.0112, np.abs(dx))
        # Upper lid arched wide open (gentle inner-mid lift for vulnerable fright/grief)
        in_bias = 1.0 + 0.16 * g * np.exp(-((dx + sgn * 0.0038) / 0.0068) ** 2)
        up_m = _smoothstep(-0.0005, 0.0020, z) * _smoothstep(0.0112, 0.0040, z) * ex_span * ey_front
        z += up_m * s["eye_open_up"] * in_bias
        y += up_m * 0.0006
        # Slightly thicken upper lid overhang forward so rim casts soft shadow onto sclera
        up_lip = _gauss((z - 0.0068) ** 2, 0.0021) * ex_span * ey_front
        y -= up_lip * 0.0012
        # Lower lid opened slightly downward & gently full with held tears
        lo_m = _smoothstep(0.0004, -0.0030, z) * _smoothstep(-0.0114, -0.0056, z) * ex_span * ey_front
        z += lo_m * s["eye_open_lo"] * 0.55
        lo_shelf = _gauss((z + 0.0072) ** 2, 0.0026) * ex_span * ey_front
        y -= lo_shelf * 0.0012

    # 6. Sculpted weathered mouth — clean rounded upper/lower vermilion pillows, cupid's bow & mentolabial valley!
    mouth_m = _gauss((z + 0.0715) ** 2, 0.015) * _gauss(ax ** 2, 0.032) * front
    x += sx * mouth_m * (s["mouth_w"] - 1.0) * 0.045
    # Broad smooth downward curve across outer lips & corners (quiet gravity, zero knife pinch!)
    corner_m = _gauss((z + 0.073) ** 2, 0.016) * _gauss((ax - 0.025) ** 2, 0.015) * front
    z -= corner_m * s["mouth_down"] * g
    # Upper vermilion roll with subtle cupid's bow arch (peaks at ax=0.006, slight center dip)
    cb_peak = 0.0012 * _gauss((ax - 0.0062) ** 2, 0.0042) - 0.0007 * _gauss(ax ** 2, 0.0028)
    up_lip_z = -0.0662 + cb_peak - 0.0052 * _smoothstep(0.010, 0.026, ax)
    up_vermil = _gauss((z - up_lip_z) ** 2, 0.0038) * _smoothstep(0.028, 0.016, ax) * front
    y -= up_vermil * (s["lip_full"] * 1.15)
    # Full curved lower-lip cushion (catches warm firelight from below cleanly!)
    lo_lip_z = -0.0785 - 0.0022 * _smoothstep(0.014, 0.026, ax)
    lo_vermil = _gauss((z - lo_lip_z) ** 2, 0.0058) * _smoothstep(0.027, 0.013, ax) * front
    y -= lo_vermil * (s["lip_full"] * 1.85)
    # Bring mid-mouth edge subtly closer so inner dark void slot narrows cleanly without vertex overlap
    inner_gap_up = _gauss((z + 0.0685) ** 2, 0.0036) * _smoothstep(0.025, 0.009, ax) * _smoothstep(-0.023, -0.032, y)
    z -= inner_gap_up * 0.0014
    inner_gap_lo = _gauss((z + 0.0748) ** 2, 0.0036) * _smoothstep(0.025, 0.009, ax) * _smoothstep(-0.023, -0.032, y)
    z += inner_gap_lo * 0.0016
    # Subtle soft oral commissure shadow dimples at mouth corners (zero pinching!)
    comm = _gauss((ax - 0.0265) ** 2, 0.0042) * _gauss((z + 0.0748) ** 2, 0.0042) * front
    y += comm * 0.0018
    # Deeper mentolabial shadow trough right beneath lower lip cushion
    ml_cut = _gauss((z + 0.0885) ** 2, 0.0052) * _gauss(ax ** 2, 0.019) * front
    y += ml_cut * 0.0026
    mp = s.get("mouth_press", 0.0)
    if mp > 0:
        up_press = _smoothstep(-0.0730, -0.0680, z) * _smoothstep(-0.056, -0.065, z) * _smoothstep(0.034, 0.012, ax) * front
        lo_press = _smoothstep(-0.0700, -0.0750, z) * _smoothstep(-0.089, -0.079, z) * _smoothstep(0.034, 0.012, ax) * front
        z -= up_press * mp
        z += lo_press * (mp * 0.72)
    # Subtle flat philtrum / long upper lip plane
    phil_plane = _gauss((z + 0.056) ** 2, 0.008) * _gauss(ax ** 2, 0.016) * front
    y -= phil_plane * 0.0012

    # 7. Carved age & emotion folds (catches warm bounce from below!)
    af = s["age_folds"]
    if af > 0:
        # Nasolabial fold: groove running diagonally from ala wing past mouth corner
        nl_x = 0.016 + np.clip((-0.038 - z) / 0.042, 0.0, 1.3) * 0.017
        nl_env = _smoothstep(-0.088, -0.072, z) * _smoothstep(-0.031, -0.042, z) * front
        nl_groove = _gauss((ax - nl_x) ** 2, 0.0024) * nl_env
        nl_upper = _gauss((ax - (nl_x + 0.0048)) ** 2, 0.0040) * nl_env
        y += nl_groove * 0.0023 * af
        y -= nl_upper * 0.0016 * af
        # Marionette crease extending subtly down from mouth corners
        mar_x = 0.025 + np.clip((-0.073 - z) / 0.035, 0.0, 1.0) * 0.005
        mar_env = _smoothstep(-0.106, -0.092, z) * _smoothstep(-0.068, -0.075, z) * front
        y += _gauss((ax - mar_x) ** 2, 0.0026) * mar_env * 0.0014 * af
        # Tear trough (diagonal curve under eye socket)
        tt_z = -0.0115 - (ax - 0.018) * 0.28
        tt_env = _smoothstep(0.014, 0.020, ax) * _smoothstep(0.046, 0.036, ax) * front
        y += _gauss((z - tt_z) ** 2, 0.0024) * tt_env * 0.0016 * af
        # Glabellar furrow (two vertical grief creases between raised inner brows)
        gf_env = _smoothstep(0.008, 0.015, z) * _smoothstep(0.040, 0.030, z) * front
        y += _gauss((ax - 0.0058) ** 2, 0.0016) * gf_env * 0.0018 * af * g
        # Crow's feet radiating subtly from outer eye corners (catches warm bounce!)
        dx_out = ax - 0.047
        cf_env = _smoothstep(-0.002, 0.004, dx_out) * _smoothstep(0.028, 0.015, dx_out) * front
        for slope in (0.30, 0.02, -0.26):
            y += _gauss((z - (0.0 + dx_out * slope)) ** 2, 0.0012) * cf_env * 0.00115 * af
        # Subtle curved horizontal forehead grief lines following raised inner brows
        for fz in (0.036, 0.048, 0.060):
            curve_z = fz + 0.0022 * np.exp(-(ax / 0.024) ** 2) - 0.0015 * _smoothstep(0.025, 0.055, ax)
            f_env = _smoothstep(0.052, 0.026, ax) * front
            y += _gauss((z - curve_z) ** 2, 0.0016) * f_env * 0.00036 * af * g

    # 8. Neck/sternocleidomastoid definition (graceful weathered strength)
    neck_env = _smoothstep(-0.185, -0.150, z) * _smoothstep(-0.095, -0.118, z) * front
    scm_x = 0.018 + (-z - 0.11) * 0.42
    y -= _gauss((ax - scm_x) ** 2, 0.009) * neck_env * 0.0028

    # Gentle dignified head tilt? Keep mesh straight so hair/eyes attach symmetrically; pose object rotation!
    V_new = np.stack([x, y, z], axis=1)
    me.vertices.foreach_set("co", V_new.ravel())
    me.update()

    # Keep smooth subdivision modifier for clean silhouettes at render time
    sub = ob.modifiers.new("RenderSub", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1

    # Compute vertex color anatomical skin-zone attribute ("SkinZones")
    _paint_skin_zones(me, V_new, eye_centers, s)

    # Sample actual sculpted eye socket landmarks (raycast later against evaluated object)
    return {
        "eye_centers": eye_centers,
        "nose_tip": Vector((0.0, float(V_new[(np.abs(x) < 0.006) & (np.abs(z + 0.038) < 0.012), 1].min()), -0.038)),
        "mouth_z": -0.072,
        "chin_z": -0.116,
    }


def _paint_skin_zones(me, V, eye_centers, spec):
    """Paint anatomical warmth/redness/shadow zones into float-color attribute 'SkinZones'.

    R = blush/warmth (nose, cheeks, ears, lower lid margin, chin)
    G = dark/cool socket/hollow (orbits, temples, jaw underside, under-nose, nasolabial shadow)
    B = lip mask (weathered muted clay-rose lips)
    A = wet/oil sheen factor (nose tip, lower lip, subtle brow ridge, tear trail)
    """
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    ax = np.abs(x)
    front = _smoothstep(0.03, -0.015, y)
    ex = abs(eye_centers["L"].x)

    # Warmth/redness: nose tip + wings, cheek apples, ears, lower lid margin, subtle brow blush, chin tip
    r = np.zeros(len(V), dtype=np.float32)
    r += 0.90 * _gauss((z + 0.038) ** 2, 0.016) * _gauss(ax ** 2, 0.018) * front  # nose tip & ala
    r += 0.65 * _gauss((z + 0.025) ** 2, 0.020) * _gauss((ax - 0.044) ** 2, 0.022) * front  # cheeks
    r += 0.80 * _smoothstep(0.068, 0.082, ax) * _gauss((z + 0.010) ** 2, 0.030)  # ears
    r += 0.55 * _gauss((z + 0.0075) ** 2, 0.0045) * _gauss((ax - ex) ** 2, 0.015) * front  # lower lid rim
    r += 0.40 * _gauss((z + 0.110) ** 2, 0.015) * _gauss(ax ** 2, 0.018) * front  # chin
    r += 0.25 * _gauss((z - 0.020) ** 2, 0.014) * _gauss((ax - 0.022) ** 2, 0.026) * front  # brow warmth
    r = np.clip(r, 0.0, 1.0)

    # Darker/cooler shadow zones (softened so forehead/temples/hair roots stay rich readable umber, NEVER crushed #000!)
    g = np.zeros(len(V), dtype=np.float32)
    g += 0.62 * _gauss((ax - ex) ** 2 + (z - 0.000) ** 2, 0.019) * front  # sculpted eye socket
    g += 0.38 * _gauss((z - 0.045) ** 2, 0.024) * _gauss((ax - 0.062) ** 2, 0.018) * front  # temples
    g += 0.42 * _gauss((z + 0.062) ** 2, 0.022) * _gauss((ax - 0.052) ** 2, 0.020) * front  # cheek hollow
    g += 0.56 * _gauss((z + 0.049) ** 2, 0.007) * _gauss(ax ** 2, 0.015) * front  # under nose
    g += 0.28 * _gauss((z + 0.130) ** 2, 0.022) * _gauss(ax ** 2, 0.042) * front  # soft neck shadow
    nl_x = 0.016 + np.clip((-0.038 - z) / 0.042, 0.0, 1.3) * 0.017
    g += 0.38 * _gauss((ax - nl_x) ** 2, 0.0038) * _smoothstep(-0.088, -0.072, z) * _smoothstep(-0.031, -0.042, z) * front
    g += 0.36 * _gauss((z + 0.092) ** 2, 0.007) * _gauss(ax ** 2, 0.020) * front  # mentolabial shadow
    # Darken under hair scalp & side roots moderately so zero pale scalp glows through strands
    g += 0.72 * _smoothstep(0.054, 0.074, z)
    g += 0.68 * _smoothstep(-0.008, 0.020, y) * _smoothstep(-0.020, 0.010, z)
    g = np.clip(g, 0.0, 1.0)

    # Distinct upper vs lower lip mask & painted age-wrinkle lines into 'Wrinkles' attribute
    lip_z = -0.0725 - 0.0048 * _smoothstep(0.012, 0.027, ax) * spec.get("grief", 1.0)
    b = _gauss(((z - lip_z) / 0.0085) ** 2, 1.0) * _smoothstep(0.030, 0.021, ax) * _smoothstep(-0.018, -0.027, y)
    b = np.clip(b * 1.25, 0.0, 1.0).astype(np.float32)

    # Subtle moisture/oil sheen ONLY on lower lip center cushion & thin tear trail
    a = np.zeros(len(V), dtype=np.float32)
    a += 0.25 * _gauss((z + 0.037) ** 2, 0.0075) * _gauss(ax ** 2, 0.008) * front  # faint nose tip
    a += 0.85 * _gauss((z + 0.077) ** 2, 0.0048) * _gauss(ax ** 2, 0.014) * front  # warm lower lip cushion
    a += 0.85 * _gauss((z + 0.0068) ** 2, 0.0030) * _gauss((ax - ex) ** 2, 0.014) * front  # wet lower lid rim
    a = np.clip(a, 0.0, 1.0)

    if "SkinZones" in me.color_attributes:
        me.color_attributes.remove(me.color_attributes["SkinZones"])
    attr = me.color_attributes.new("SkinZones", "FLOAT_COLOR", "POINT")
    rgba = np.stack([r, g, b, a], axis=1).astype(np.float32)
    attr.data.foreach_set("color", rgba.ravel())

    # Painterly 'Wrinkles' float attribute (survives OIDN denoising in Albedo + Bump!)
    wk = np.zeros(len(V), dtype=np.float32)
    # Horizontal forehead expression lines
    for fz in (0.034, 0.044, 0.054):
        cz = fz + 0.0022 * np.exp(-(ax / 0.024) ** 2) - 0.0014 * _smoothstep(0.025, 0.052, ax)
        wk += 0.65 * _gauss((z - cz) ** 2, 0.0014) * _smoothstep(0.050, 0.022, ax) * front
    # Glabellar frown creases between brows
    wk += 0.85 * _gauss((ax - 0.0055) ** 2, 0.0018) * _smoothstep(0.009, 0.016, z) * _smoothstep(0.036, 0.026, z) * front
    # Crow's feet radiating at outer eyes
    dx_o = ax - 0.047
    cf_e = _smoothstep(-0.001, 0.004, dx_o) * _smoothstep(0.028, 0.016, dx_o) * front
    for slope in (0.30, 0.02, -0.26):
        wk += 0.78 * _gauss((z - dx_o * slope) ** 2, 0.0013) * cf_e
    # Tear trough & under-eye pouch crease
    tt_z = -0.0110 - (ax - 0.018) * 0.28
    wk += 0.62 * _gauss((z - tt_z) ** 2, 0.0020) * _smoothstep(0.014, 0.020, ax) * _smoothstep(0.048, 0.036, ax) * front
    # Nasolabial fold line
    nl_x = 0.016 + np.clip((-0.038 - z) / 0.042, 0.0, 1.3) * 0.017
    wk += 0.72 * _gauss((ax - nl_x) ** 2, 0.0022) * _smoothstep(-0.088, -0.072, z) * _smoothstep(-0.031, -0.042, z) * front
    # Separate lower-lip cushion highlight mask stored in LipLo attribute
    lip_lo = np.clip(_gauss(((z - (lip_z - 0.0042)) / 0.0052) ** 2, 1.0) * _smoothstep(0.026, 0.016, ax) * _smoothstep(-0.020, -0.029, y), 0.0, 1.0).astype(np.float32)

    for nm_a, arr_a in (("Wrinkles", np.clip(wk, 0.0, 1.0).astype(np.float32)), ("LipLo", lip_lo)):
        if nm_a in me.attributes:
            me.attributes.remove(me.attributes[nm_a])
        at = me.attributes.new(nm_a, "FLOAT", "POINT")
        at.data.foreach_set("value", arr_a)


def _sample_lid_curve(head_ob, center, side_sgn, xs, is_lower=True):
    """Find exact sculpted eyelid rim points along X by raycasting from front (-Y) onto head_ob."""
    deps = bpy.context.evaluated_depsgraph_get()
    ev = head_ob.evaluated_get(deps)
    pts = []
    # Scan vertically from center.z outward to locate eyelid opening lip
    for x in xs:
        z_scan = np.linspace(-0.012, 0.010, 45)
        hits = []
        for zs in z_scan:
            origin = Vector((x, -0.05, center.z + zs))
            ok, loc, nor, _ = ev.ray_cast(origin, Vector((0, 1, 0)), distance=0.06)
            if ok and loc.y < center.y - 0.003:
                hits.append((zs, loc, nor))
        if not hits:
            continue
        # Lid margin is where surface turns sharply toward the eye cavity (normal.z changes or gap)
        # Approximate using eye sphere radius check: points right around eyeball surface (r ~ 0.0126..0.0155)
        if is_lower:
            cands = [h for h in hits if h[0] < 0.0 and h[2].z > 0.25]
            if cands:
                # highest z facing up = lower eyelid rim!
                best = max(cands, key=lambda h: h[1].z)
                pts.append(best[1].copy())
        else:
            cands = [h for h in hits if h[0] > -0.001 and h[2].z < -0.20]
            if cands:
                best = min(cands, key=lambda h: h[1].z)
                pts.append(best[1].copy())
    return pts


def _make_tube_curve(name, pts, radii, mat, collection, bevel_res=6):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = 16
    cu.bevel_depth = 1.0
    cu.bevel_resolution = bevel_res
    cu.fill_mode = "FULL"
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, (p, r) in enumerate(zip(pts, radii)):
        sp.points[i].co = (p.x, p.y, p.z, 1.0)
        sp.points[i].radius = r
    ob = bpy.data.objects.new(name, cu)
    collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def _eye_inner_mat(name="EyeInner", iris_hex="#4a2810", iris_edge="#1f1006"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    bsdf = t.nodes.new("ShaderNodeBsdfPrincipled")
    t.links.new(bsdf.outputs[0], out.inputs[0])

    # Eye local -Y is forward axis
    tc = t.nodes.new("ShaderNodeTexCoord")
    sep = t.nodes.new("ShaderNodeSeparateXYZ")
    t.links.new(tc.outputs["Object"], sep.inputs[0])

    # Angle from -Y axis via atan2(hypot(x, z), -y)
    comb_xz = t.nodes.new("ShaderNodeCombineXYZ")
    t.links.new(sep.outputs["X"], comb_xz.inputs["X"])
    t.links.new(sep.outputs["Z"], comb_xz.inputs["Y"])
    vlen = t.nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    t.links.new(comb_xz.outputs[0], vlen.inputs[0])

    negy = t.nodes.new("ShaderNodeMath")
    negy.operation = "MULTIPLY"
    negy.inputs[1].default_value = -1.0
    t.links.new(sep.outputs["Y"], negy.inputs[0])

    ang = t.nodes.new("ShaderNodeMath")
    ang.operation = "ARCTAN2"
    t.links.new(vlen.outputs["Value"], ang.inputs[0])
    t.links.new(negy.outputs[0], ang.inputs[1])

    # Radial iris fiber noise (rich high-contrast amber/espresso striations so iris glows inside wet glass!)
    map_rad = t.nodes.new("ShaderNodeMapping")
    map_rad.inputs["Scale"].default_value = (210.0, 1.0, 210.0)
    t.links.new(tc.outputs["Object"], map_rad.inputs["Vector"])
    n_fib = t.nodes.new("ShaderNodeTexNoise")
    n_fib.inputs["Scale"].default_value = 3.2
    n_fib.inputs["Detail"].default_value = 10.0
    n_fib.inputs["Roughness"].default_value = 0.68
    t.links.new(map_rad.outputs[0], n_fib.inputs["Vector"])
    fib_c = t.nodes.new("ShaderNodeMapRange")
    fib_c.inputs["From Min"].default_value = 0.34
    fib_c.inputs["From Max"].default_value = 0.68
    t.links.new(n_fib.outputs["Fac"], fib_c.inputs["Value"])

    # Soft amber-brown iris color ramp with crisp glowing striations
    mix_ir = t.nodes.new("ShaderNodeMix")
    mix_ir.data_type = "RGBA"
    mix_ir.inputs["A"].default_value = (*hex_lin(iris_edge), 1)
    mix_ir.inputs["B"].default_value = (*hex_lin(iris_hex), 1)
    t.links.new(fib_c.outputs["Result"], mix_ir.inputs["Factor"])

    # Sclera warm ivory with subtle faint redness near sides (ang > 0.7)
    scl_red = t.nodes.new("ShaderNodeMapRange")
    scl_red.inputs["From Min"].default_value = 0.68
    scl_red.inputs["From Max"].default_value = 1.45
    t.links.new(ang.outputs[0], scl_red.inputs["Value"])
    n_vein = t.nodes.new("ShaderNodeTexNoise")
    n_vein.inputs["Scale"].default_value = 45.0
    n_vein.inputs["Detail"].default_value = 6.0
    n_vein.inputs["Distortion"].default_value = 1.8
    t.links.new(tc.outputs["Object"], n_vein.inputs["Vector"])
    vein_r = t.nodes.new("ShaderNodeValToRGB")
    # Moist socket-shadowed warm-ivory sclera (balanced brightness — never flat white paper or dead grey!)
    vein_r.color_ramp.elements[0].position = 0.54
    vein_r.color_ramp.elements[0].color = (0.39, 0.34, 0.33, 1)
    vein_r.color_ramp.elements[1].position = 0.72
    vein_r.color_ramp.elements[1].color = (0.22, 0.09, 0.08, 1)
    t.links.new(n_vein.outputs["Fac"], vein_r.inputs["Fac"])
    scl_mix = t.nodes.new("ShaderNodeMix")
    scl_mix.data_type = "RGBA"
    scl_mix.inputs["A"].default_value = (0.42, 0.37, 0.36, 1)
    t.links.new(scl_red.outputs["Result"], scl_mix.inputs["Factor"])
    t.links.new(vein_r.outputs["Color"], scl_mix.inputs["B"])

    # Limbal ring (crisp dark outer edge around iris at ang ~ 0.43..0.48 rad)
    # Pupil (ang < 0.21 rad)
    iris_zone = t.nodes.new("ShaderNodeValToRGB")
    cr = iris_zone.color_ramp
    cr.elements[0].position = 0.195
    cr.elements[0].color = (0, 0, 0, 1)
    cr.elements[1].position = 0.49
    cr.elements[1].color = (1, 1, 1, 1)
    e1 = cr.elements.new(0.22)
    e1.color = (0.015, 0.01, 0.008, 1)
    e2 = cr.elements.new(0.415)
    e2.color = (1, 1, 1, 1)
    # Normalize angle / 1.0 (0..1)
    t.links.new(ang.outputs[0], iris_zone.inputs["Fac"])

    # Compose pupil -> iris -> limbal ring -> sclera (expressive full iris proportion with clear dark rim!)
    scl_fac = t.nodes.new("ShaderNodeMapRange")
    scl_fac.inputs["From Min"].default_value = 0.352
    scl_fac.inputs["From Max"].default_value = 0.386
    t.links.new(ang.outputs[0], scl_fac.inputs["Value"])

    limb_fac = t.nodes.new("ShaderNodeMapRange")
    limb_fac.inputs["From Min"].default_value = 0.324
    limb_fac.inputs["From Max"].default_value = 0.362
    t.links.new(ang.outputs[0], limb_fac.inputs["Value"])
    limb_inv = t.nodes.new("ShaderNodeMapRange")
    limb_inv.inputs["From Min"].default_value = 0.362
    limb_inv.inputs["From Max"].default_value = 0.398
    limb_inv.inputs["To Min"].default_value = 1.0
    limb_inv.inputs["To Max"].default_value = 0.0
    t.links.new(ang.outputs[0], limb_inv.inputs["Value"])
    limb_m = t.nodes.new("ShaderNodeMath")
    limb_m.operation = "MULTIPLY"
    t.links.new(limb_fac.outputs["Result"], limb_m.inputs[0])
    t.links.new(limb_inv.outputs["Result"], limb_m.inputs[1])

    pup_fac = t.nodes.new("ShaderNodeMapRange")
    pup_fac.inputs["From Min"].default_value = 0.155
    pup_fac.inputs["From Max"].default_value = 0.182
    t.links.new(ang.outputs[0], pup_fac.inputs["Value"])

    # iris_or_sclera
    c1 = t.nodes.new("ShaderNodeMix")
    c1.data_type = "RGBA"
    t.links.new(scl_fac.outputs["Result"], c1.inputs["Factor"])
    t.links.new(mix_ir.outputs["Result"], c1.inputs["A"])
    t.links.new(scl_mix.outputs["Result"], c1.inputs["B"])

    # darkened limbal ring
    c2 = t.nodes.new("ShaderNodeMix")
    c2.data_type = "RGBA"
    t.links.new(limb_m.outputs[0], c2.inputs["Factor"])
    t.links.new(c1.outputs["Result"], c2.inputs["A"])
    c2.inputs["B"].default_value = (0.015, 0.008, 0.006, 1)

    # deep pupil
    c3 = t.nodes.new("ShaderNodeMix")
    c3.data_type = "RGBA"
    t.links.new(pup_fac.outputs["Result"], c3.inputs["Factor"])
    c3.inputs["A"].default_value = (0.002, 0.002, 0.002, 1)
    t.links.new(c2.outputs["Result"], c3.inputs["B"])

    # Soft socket AO + natural upper-lid occlusion shadow (seats eyeballs cleanly in wet socket!)
    e_ao = t.nodes.new("ShaderNodeAmbientOcclusion")
    e_ao.samples = 6
    e_ao.inputs["Distance"].default_value = 0.016
    e_ao_mr = t.nodes.new("ShaderNodeMapRange")
    e_ao_mr.inputs["From Min"].default_value = 0.16
    e_ao_mr.inputs["From Max"].default_value = 0.92
    e_ao_mr.inputs["To Min"].default_value = 0.44
    e_ao_mr.inputs["To Max"].default_value = 1.0
    t.links.new(e_ao.outputs["AO"], e_ao_mr.inputs["Value"])

    # Gentle upper-eyelid shadow band (soft cinematic overhang without killing iris glow!)
    lid_sh = t.nodes.new("ShaderNodeMapRange")
    lid_sh.inputs["From Min"].default_value = 0.0016
    lid_sh.inputs["From Max"].default_value = 0.0082
    lid_sh.inputs["To Min"].default_value = 1.0
    lid_sh.inputs["To Max"].default_value = 0.34
    t.links.new(sep.outputs["Z"], lid_sh.inputs["Value"])

    sh_mul = t.nodes.new("ShaderNodeMath")
    sh_mul.operation = "MULTIPLY"
    t.links.new(e_ao_mr.outputs["Result"], sh_mul.inputs[0])
    t.links.new(lid_sh.outputs["Result"], sh_mul.inputs[1])

    c_sh = t.nodes.new("ShaderNodeMix")
    c_sh.data_type = "RGBA"
    c_sh.blend_type = "MULTIPLY"
    c_sh.inputs["Factor"].default_value = 1.0
    t.links.new(c3.outputs["Result"], c_sh.inputs["A"])
    t.links.new(sh_mul.outputs[0], c_sh.inputs["B"])

    t.links.new(c_sh.outputs["Result"], bsdf.inputs["Base Color"])
    # Physically matte inner iris/sclera tissue — ALL specular comes ONLY from clear outer EyeCornea (zero milky blobs!)
    bsdf.inputs["Roughness"].default_value = 0.92
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    bsdf.inputs["Coat Weight"].default_value = 0.0
    bsdf.inputs["Subsurface Weight"].default_value = 0.04
    bsdf.inputs["Subsurface Scale"].default_value = 0.004
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.35)
    # Subtle micro-bump on iris + faint sclera texture
    b = t.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.05
    b.inputs["Distance"].default_value = 0.0004
    t.links.new(n_fib.outputs["Fac"], b.inputs["Height"])
    t.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def _wet_glass_mat(name="WetTear", ior=1.35, rough=0.014, sheen=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    bsdf = t.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Transmission Weight"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    bsdf.inputs["Coat Weight"].default_value = 0.35
    bsdf.inputs["Coat Roughness"].default_value = 0.01
    t.links.new(bsdf.outputs[0], out.inputs[0])
    return m


def _cornea_mat(name="EyeCornea"):
    """Crisp refractive-free optical specular shell so inner iris stays super legible + ONE bright catchlight."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    tr = t.nodes.new("ShaderNodeBsdfTransparent")
    gl = t.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = (1.0, 0.94, 0.88, 1.0)
    gl.inputs["Roughness"].default_value = 0.008
    lw = t.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.14
    mr = t.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.045
    mr.inputs["To Max"].default_value = 0.78
    t.links.new(lw.outputs["Fresnel"], mr.inputs["Value"])
    mx = t.nodes.new("ShaderNodeMixShader")
    t.links.new(mr.outputs["Result"], mx.inputs["Fac"])
    t.links.new(tr.outputs[0], mx.inputs[1])
    t.links.new(gl.outputs[0], mx.inputs[2])
    t.links.new(mx.outputs[0], out.inputs[0])
    return m


def build_layered_eyes(head_ob, eye_centers, collection=None, look_deg=(0.0, 2.0), iris_hex="#3d2718", iris_edge="#100b0a", tear_drop=True):
    """Build precision layered eyeballs + cornea domes + lower-lid wet meniscus + optional glistening tear."""
    col = collection or bpy.context.scene.collection
    inner_mat = _eye_inner_mat("EyeInner", iris_hex=iris_hex, iris_edge=iris_edge)
    cornea_mat = _cornea_mat("EyeCornea")
    tear_mat = _wet_glass_mat("WetTear", ior=1.40, rough=0.012)

    # Caruncle moist pink-brown inner corner material
    car_mat = bpy.data.materials.new("Caruncle")
    car_mat.use_nodes = True
    cb = car_mat.node_tree.nodes["Principled BSDF"]
    cb.inputs["Base Color"].default_value = (*hex_lin("#6e2a22"), 1)
    cb.inputs["Roughness"].default_value = 0.48
    cb.inputs["Subsurface Weight"].default_value = 0.18

    created = []
    yaw, pitch = math.radians(look_deg[0]), math.radians(look_deg[1])
    # Slightly larger sphere shifted back keeps front cornea pole at -0.012m while sealing outer corner gap!
    r_eye = 0.0156

    for side, ctr in eye_centers.items():
        sgn = 1.0 if side == "L" else -1.0
        ec = ctr + Vector((sgn * 0.0005, 0.0038, 0.0003))

        # Inner eyeball (slightly flattened iris disc region so cornea shines over it!)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=r_eye)
        me = bpy.data.meshes.new(f"EyeInner_{side}")
        bm.to_mesh(me)
        bm.free()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        ob_in = bpy.data.objects.new(f"EyeInner_{side}", me)
        col.objects.link(ob_in)
        ob_in.location = ec
        ob_in.rotation_euler = (pitch, 0.0, yaw)
        ob_in.data.materials.append(inner_mat)
        ob_in.parent = head_ob
        created.append(ob_in)

        # Outer cornea shell with gentle bulge over iris (-Y)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=r_eye + 0.00038)
        for v in bm.verts:
            if v.co.y < -(r_eye - 0.0040):
                t = (-v.co.y - (r_eye - 0.0040)) / 0.0040
                v.co.y -= 0.00085 * max(0.0, t) ** 1.6
        me_c = bpy.data.meshes.new(f"EyeCornea_{side}")
        bm.to_mesh(me_c)
        bm.free()
        me_c.polygons.foreach_set("use_smooth", [True] * len(me_c.polygons))
        ob_c = bpy.data.objects.new(f"EyeCornea_{side}", me_c)
        col.objects.link(ob_c)
        ob_c.location = ec
        ob_c.rotation_euler = (pitch, 0.0, yaw)
        ob_c.visible_shadow = False
        ob_c.data.materials.append(cornea_mat)
        ob_c.parent = head_ob
        created.append(ob_c)

        # Wet tear meniscus nestled snugly right along sculpted lower lid rim (glints along curve!)
        xs = np.linspace(ec.x - 0.0124 * sgn, ec.x + 0.0130 * sgn, 28)
        xs = np.sort(xs)
        rim_pts = []
        rim_r = []
        for idx, x in enumerate(xs):
            u = (x - ec.x) / 0.0146
            if abs(u) > 0.96:
                continue
            dz = -0.0066 + 0.0052 * (u * u) + 0.00018 * math.sin(u * 17.0)
            if u * sgn < 0:
                dz -= 0.00038 * abs(u)
            y_sq = max(1e-6, (r_eye + 0.00044) ** 2 - (x - ec.x) ** 2 - dz ** 2)
            p = Vector((x, ec.y - math.sqrt(y_sq) - 0.00028, ec.z + dz))
            rim_pts.append(p)
            uu = idx / 27.0
            rim_r.append(0.00018 + 0.00026 * math.sin(uu * math.pi))
        if len(rim_pts) >= 4:
            men = _make_tube_curve(f"TearMeniscus_{side}", rim_pts, rim_r, tear_mat, col, bevel_res=6)
            men.visible_shadow = False
            men.parent = head_ob
            created.append(men)

        # Moist pink-umber caruncle tucked cleanly inside inner tear duct corner (never floating on nose!)
        car_x = ctr.x - sgn * 0.0110
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=0.0015)
        for v in bm.verts:
            v.co.y *= 0.50
            v.co.z *= 0.68
        me_car = bpy.data.meshes.new(f"Caruncle_{side}")
        bm.to_mesh(me_car)
        bm.free()
        me_car.polygons.foreach_set("use_smooth", [True] * len(me_car.polygons))
        ob_car = bpy.data.objects.new(f"Caruncle_{side}", me_car)
        col.objects.link(ob_car)
        ob_car.location = (car_x, ctr.y - 0.0078, ctr.z - 0.0018)
        ob_car.data.materials.append(car_mat)
        ob_car.parent = head_ob
        created.append(ob_car)

    # Subtle thin glistening wet film along lower lid meniscus only (no glass pebble sitting stiffly on skin!)
    return created


def _box_blur_2d(arr, r):
    """Fast separable box blur using cumulative sums (pure numpy, zero scipy)."""
    if r <= 0:
        return arr
    k = 2 * r + 1
    out = np.pad(arr, ((0, 0), (r, r)), mode="edge")
    cs = np.cumsum(out, axis=1, dtype=np.float32)
    out = np.empty_like(arr, dtype=np.float32)
    out[:, 0] = cs[:, k - 1] / k
    out[:, 1:] = (cs[:, k:] - cs[:, :-k]) / k
    out2 = np.pad(out, ((r, r), (0, 0)), mode="edge")
    cs2 = np.cumsum(out2, axis=0, dtype=np.float32)
    res = np.empty_like(arr, dtype=np.float32)
    res[0, :] = cs2[k - 1, :] / k
    res[1:, :] = (cs2[k:, :] - cs2[:-k, :]) / k
    return res


def _blur_aniso(arr, rx, ry):
    """Separable anisotropic box blur (elongates random noise into directional brushstrokes!)."""
    out = arr.astype(np.float32)
    if rx > 0:
        k = 2 * rx + 1
        p = np.pad(out, ((0, 0), (rx, rx)), mode="edge")
        c = np.cumsum(p, axis=1, dtype=np.float32)
        out = np.empty_like(arr, dtype=np.float32)
        out[:, 0] = c[:, k - 1] / k
        out[:, 1:] = (c[:, k:] - c[:, :-k]) / k
    if ry > 0:
        k = 2 * ry + 1
        p = np.pad(out, ((ry, ry), (0, 0)), mode="edge")
        c = np.cumsum(p, axis=0, dtype=np.float32)
        out2 = np.empty_like(out, dtype=np.float32)
        out2[0, :] = c[k - 1, :] / k
        out2[1:, :] = (c[k:, :] - c[:-k, :]) / k
        out = out2
    return out


def _fbm_2d(rng, h, w, scales_weights):
    """Multi-scale smooth value noise tiled over (h, w) in pure numpy."""
    acc = np.zeros((h, w), dtype=np.float32)
    wt = 0.0
    yy = np.linspace(0, 1, h, endpoint=False, dtype=np.float32)
    xx = np.linspace(0, 1, w, endpoint=False, dtype=np.float32)
    for (gy, gx), wgt in scales_weights:
        grid = rng.random((gy, gx)).astype(np.float32)
        fy = yy * gy
        fx = xx * gx
        iy = np.floor(fy).astype(np.int32)
        ix = np.floor(fx).astype(np.int32)
        ty = (fy - iy)[:, None]
        tx = (fx - ix)[None, :]
        sy = ty * ty * (3.0 - 2.0 * ty)
        sx = tx * tx * (3.0 - 2.0 * tx)
        iy1 = (iy + 1) % gy
        ix1 = (ix + 1) % gx
        c00 = grid[iy[:, None], ix[None, :]]
        c10 = grid[iy[:, None], ix1[None, :]]
        c01 = grid[iy1[:, None], ix[None, :]]
        c11 = grid[iy1[:, None], ix1[None, :]]
        v = (c00 * (1.0 - sx) + c10 * sx) * (1.0 - sy) + (c01 * (1.0 - sx) + c11 * sx) * sy
        acc += v * wgt
        wt += wgt
    return acc / max(1e-6, wt)


def _save_rgba_png(path, rgb_or_gray, is_color=True, colorspace="sRGB"):
    """Save numpy float32 array (H, W, 3) or (H, W) bottom-to-top to PNG via Blender image API.
    Note: Blender im.save() on 8-bit PNG writes im.pixels byte values directly without sRGB re-encoding.
    """
    h, w = rgb_or_gray.shape[:2]
    im = bpy.data.images.new(os.path.basename(path), width=w, height=h, alpha=False, float_buffer=False)
    im.colorspace_settings.name = colorspace
    if is_color:
        rgb = np.clip(rgb_or_gray, 0.0, 1.0).astype(np.float32)
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[..., :3] = rgb
    else:
        g = np.clip(rgb_or_gray, 0.0, 1.0).astype(np.float32)
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[..., 0] = g
        rgba[..., 1] = g
        rgba[..., 2] = g
    im.pixels.foreach_set(rgba.ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    return im


def _srgb_hex(h):
    h = h.lstrip("#")
    return np.array([int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0], dtype=np.float32)


def bake_painted_skin_maps(
    head_ob,
    eye_centers,
    out_dir,
    res=1536,
    seed=21,
    grief=1.0,
    base_hex="#7d4329",
    warm_hex="#9c4b2d",
    cool_hex="#3a2024",
    blush_hex="#8f3624",
    lip_up_hex="#592825",
    lip_lo_hex="#8c4433",
    crease_dark_hex="#260f0d",
    crease_hi_hex="#a6613e",
):
    """Rasterize head mesh UVMap -> 3D coordinates, then paint crisp directional gouache skin, pores, wrinkles, and organic lips!

    Zero TexWave stripes, zero low-res vertex blur — every stroke aligns to real sculpted 3D anatomy at full atlas resolution.
    Returns (albedo_path, rough_path, bump_path).
    """
    os.makedirs(out_dir, exist_ok=True)
    albedo_path = os.path.join(out_dir, "skin_albedo.png")
    rough_path = os.path.join(out_dir, "skin_rough.png")
    bump_path = os.path.join(out_dir, "skin_bump.png")

    me = head_ob.data
    me.calc_loop_triangles()
    uvl = me.uv_layers.active
    n_v = len(me.vertices)
    vco = np.empty(n_v * 3, dtype=np.float32)
    vnr = np.empty(n_v * 3, dtype=np.float32)
    me.vertices.foreach_get("co", vco)
    me.vertices.foreach_get("normal", vnr)
    vco = vco.reshape(-1, 3)
    vnr = vnr.reshape(-1, 3)

    n_l = len(me.loops)
    uvs = np.empty(n_l * 2, dtype=np.float32)
    uvl.data.foreach_get("uv", uvs)
    uvs = uvs.reshape(-1, 2)

    H = W = res
    pos = np.zeros((H, W, 3), dtype=np.float32)
    nrm = np.zeros((H, W, 3), dtype=np.float32)
    hit = np.zeros((H, W), dtype=bool)

    # Barycentric rasterization of base mesh UV triangles (fast: ~25k tris -> ~1.5s at 1536)
    for tri in me.loop_triangles:
        li0, li1, li2 = tri.loops
        vi0, vi1, vi2 = tri.vertices
        u0, v0 = uvs[li0] * (W - 1)
        u1, v1 = uvs[li1] * (W - 1)
        u2, v2 = uvs[li2] * (W - 1)
        det = (v1 - v2) * (u0 - u2) + (u2 - u1) * (v0 - v2)
        if abs(det) < 1e-6:
            continue
        x0 = max(0, int(math.floor(min(u0, u1, u2))) - 1)
        x1 = min(W - 1, int(math.ceil(max(u0, u1, u2))) + 1)
        y0 = max(0, int(math.floor(min(v0, v1, v2))) - 1)
        y1 = min(H - 1, int(math.ceil(max(v0, v1, v2))) + 1)
        if x1 < x0 or y1 < y0:
            continue
        xs = np.arange(x0, x1 + 1, dtype=np.float32)[None, :]
        ys = np.arange(y0, y1 + 1, dtype=np.float32)[:, None]
        inv_d = 1.0 / det
        w0 = ((v1 - v2) * (xs - u2) + (u2 - u1) * (ys - v2)) * inv_d
        w1 = ((v2 - v0) * (xs - u2) + (u0 - u2) * (ys - v2)) * inv_d
        w2 = 1.0 - w0 - w1
        m = (w0 >= -0.025) & (w1 >= -0.025) & (w2 >= -0.025)
        if not np.any(m):
            continue
        sl_hit = hit[y0:y1 + 1, x0:x1 + 1]
        sl_pos = pos[y0:y1 + 1, x0:x1 + 1]
        sl_nrm = nrm[y0:y1 + 1, x0:x1 + 1]
        sl_hit[m] = True
        p0, p1, p2 = vco[vi0], vco[vi1], vco[vi2]
        n0, n1, n2 = vnr[vi0], vnr[vi1], vnr[vi2]
        w0m, w1m, w2m = w0[m][:, None], w1[m][:, None], w2[m][:, None]
        sl_pos[m] = w0m * p0 + w1m * p1 + w2m * p2
        sl_nrm[m] = w0m * n0 + w1m * n1 + w2m * n2

    # 5-pass gutter dilation so UV seams never sample black background
    for _ in range(5):
        empty = ~hit
        if not np.any(empty):
            break
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh_h = np.roll(np.roll(hit, dy, axis=0), dx, axis=1)
            fill = empty & sh_h
            if np.any(fill):
                pos[fill] = np.roll(np.roll(pos, dy, axis=0), dx, axis=1)[fill]
                nrm[fill] = np.roll(np.roll(nrm, dy, axis=0), dx, axis=1)[fill]
                hit[fill] = True
                empty = ~hit

    rng = np.random.default_rng(seed)
    x = pos[..., 0]
    y = pos[..., 1]
    z = pos[..., 2]
    ax = np.abs(x)
    ny = nrm[..., 1]
    nz = nrm[..., 2]
    front = _smoothstep(0.032, -0.015, y)
    ex = abs(eye_centers["L"].x)

    # Anisotropic hand-painted gouache brushstroke fields (horizontal + diagonal + fine skin grain)
    raw_st1 = rng.standard_normal((H, W)).astype(np.float32)
    raw_st2 = rng.standard_normal((H, W)).astype(np.float32)
    brush_h = _blur_aniso(raw_st1, 18, 2)
    brush_h = np.clip(0.5 + brush_h * 1.45, 0.0, 1.0)
    brush_v = _blur_aniso(raw_st2, 3, 14)
    brush_v = np.clip(0.5 + brush_v * 1.35, 0.0, 1.0)
    # Large painter mottling & medium oil-paint dabs
    f_macro = _fbm_2d(rng, H, W, [((18, 18), 0.55), ((42, 42), 0.30), ((90, 90), 0.15)])
    f_med = _fbm_2d(rng, H, W, [((120, 120), 0.5), ((240, 240), 0.35), ((420, 420), 0.15)])
    # Natural micro-pores (high-frequency non-periodic grain concentrated slightly on nose/cheeks/chin)
    f_pore = _fbm_2d(rng, H, W, [((380, 380), 0.55), ((640, 640), 0.45)])
    # Subtle fine freckles/age spots (irregular weathered sun speckles, not uniform grid!)
    f_spot_hi = _fbm_2d(rng, H, W, [((210, 210), 0.65), ((420, 420), 0.35)])
    f_spot_env = _fbm_2d(rng, H, W, [((16, 16), 0.6), ((36, 36), 0.4)])
    freckles = np.clip((f_spot_hi - 0.66) * 5.2, 0.0, 1.0) * np.clip((f_spot_env - 0.38) * 2.4, 0.0, 1.0)
    freckle_zone = (
        _gauss((z + 0.025) ** 2, 0.032) * _gauss((ax - 0.030) ** 2, 0.034)
        + 0.7 * _gauss((z - 0.035) ** 2, 0.024) * _gauss(ax ** 2, 0.038)
    ) * front
    freckles = np.clip(freckles * freckle_zone, 0.0, 1.0)

    # Blend horizontal vs vertical brushwork smoothly across facial planes
    fore_zone = _smoothstep(0.015, 0.038, z) * front
    brush = brush_h * (0.45 + 0.55 * fore_zone) + brush_v * (0.55 - 0.55 * fore_zone)

    c_base = _srgb_hex(base_hex)
    c_warm = _srgb_hex(warm_hex)
    c_cool = _srgb_hex(cool_hex)
    c_blush = _srgb_hex(blush_hex)
    c_lip_u = _srgb_hex(lip_up_hex)
    c_lip_l = _srgb_hex(lip_lo_hex)
    c_cr_d = _srgb_hex(crease_dark_hex)
    c_cr_h = _srgb_hex(crease_hi_hex)

    # Start with rich directional gouache midtone variation
    albedo = np.empty((H, W, 3), dtype=np.float32)
    alb_fac = np.clip(0.28 + 0.44 * f_macro + 0.28 * brush, 0.0, 1.0)
    albedo[:] = c_base[None, None, :] * (0.76 + 0.48 * alb_fac[..., None])
    # Subtle warm highlight shifts along nose bridge, brow ridge, cheekbone planes, chin boss
    warm_m = (
        0.55 * _gauss(ax ** 2, 0.0085) * _smoothstep(-0.044, -0.028, z) * _smoothstep(0.018, 0.002, z)
        + 0.45 * _gauss((z + 0.020) ** 2, 0.014) * _gauss((ax - 0.044) ** 2, 0.018)
        + 0.40 * _gauss((z - 0.023) ** 2, 0.010) * _gauss((ax - 0.028) ** 2, 0.024)
        + 0.38 * _gauss((z + 0.110) ** 2, 0.014) * _gauss(ax ** 2, 0.016)
    ) * front
    warm_m = np.clip(warm_m * (0.65 + 0.45 * brush), 0.0, 0.72)[..., None]
    albedo = albedo * (1.0 - warm_m) + c_warm[None, None, :] * warm_m

    # Restrained natural warmth/blush (NOT neon-orange clown cheeks!)
    blush_m = (
        0.48 * _gauss((z + 0.037) ** 2, 0.012) * _gauss(ax ** 2, 0.015)  # nose tip/wings
        + 0.28 * _gauss((z + 0.026) ** 2, 0.018) * _gauss((ax - 0.045) ** 2, 0.020)  # muted outer cheek warmth
        + 0.42 * _gauss((z + 0.0068) ** 2, 0.0038) * _gauss((ax - ex) ** 2, 0.014)  # tender lower lid margin
    ) * front
    blush_m = np.clip(blush_m, 0.0, 0.55)[..., None]
    albedo = albedo * (1.0 - blush_m) + c_blush[None, None, :] * blush_m

    # Subtle plum-umber sculpted shadow zones (tight & restrained — never black raccoon cheeks!)
    cool_m = np.zeros((H, W), dtype=np.float32)
    cool_m += 0.34 * _gauss((ax - ex) ** 2 + (z - 0.002) ** 2, 0.013) * front
    cool_m += 0.24 * _gauss((z - 0.046) ** 2, 0.022) * _gauss((ax - 0.064) ** 2, 0.016) * front
    cool_m += 0.28 * _gauss((z + 0.062) ** 2, 0.018) * _gauss((ax - 0.054) ** 2, 0.016) * front
    cool_m += 0.38 * _gauss((z + 0.049) ** 2, 0.0055) * _gauss(ax ** 2, 0.013) * front
    cool_m += 0.36 * _gauss((z + 0.090) ** 2, 0.0055) * _gauss(ax ** 2, 0.018) * front
    cool_m += 0.22 * _gauss((z + 0.132) ** 2, 0.024) * _gauss(ax ** 2, 0.042) * front
    # Darken under hair scalp cleanly so zero pale scalp glows through parts
    cool_m += 0.58 * _smoothstep(0.058, 0.078, z)
    cool_m += 0.50 * _smoothstep(-0.002, 0.024, y) * _smoothstep(-0.020, 0.012, z)
    cool_m = np.clip(cool_m, 0.0, 0.65)[..., None]
    albedo = albedo * (1.0 - cool_m) + c_cool[None, None, :] * cool_m

    # Subtle weathered micro-pores & fine freckles baked into albedo so OIDN keeps rich age!
    pore_zone = np.clip(
        _gauss((z + 0.036) ** 2, 0.018) * _gauss(ax ** 2, 0.020)
        + 0.72 * _gauss((z + 0.022) ** 2, 0.025) * _gauss((ax - 0.036) ** 2, 0.028)
        + 0.60 * _gauss((z + 0.106) ** 2, 0.016) * _gauss(ax ** 2, 0.020)
        + 0.40 * _smoothstep(0.020, 0.055, z),
        0.0, 1.0,
    ) * front
    pore_dark = (f_pore - 0.50) * 0.20 * pore_zone
    albedo *= np.clip(1.0 + pore_dark, 0.84, 1.10)[..., None]
    albedo = albedo * (1.0 - freckles[..., None] * 0.30) + c_cr_d[None, None, :] * (freckles[..., None] * 0.30)

    # Soft organic dual-tone painted creases (rounded arcs, tapered ends, zero sharp Sharpie elbows!)
    wr_d = np.zeros((H, W), dtype=np.float32)
    wr_h = np.zeros((H, W), dtype=np.float32)
    warp = (f_med - 0.5) * 0.0020 + (f_macro - 0.5) * 0.0014
    # Rounded forehead furrows following gentle parabolic brow arc (NO spiky chevron V!)
    for fz, amp in ((0.035, 0.58), (0.045, 0.50), (0.055, 0.36)):
        cz = fz + 0.0028 * np.exp(-((ax / 0.028) ** 2.0)) - 0.0016 * (ax / 0.055) ** 2 + warp * 0.65
        env = _smoothstep(0.048, 0.014, ax) * front * (0.50 + 0.50 * f_macro)
        wr_d += amp * _gauss((z - cz) ** 2, 0.00135) * env
        wr_h += amp * 0.48 * _gauss((z - (cz - 0.0024)) ** 2, 0.0017) * env
    # Soft glabellar frown creases (gentle taper top & bottom)
    gf_env = _smoothstep(0.009, 0.017, z) * _smoothstep(0.036, 0.024, z) * front
    wr_d += 0.62 * _gauss((ax - 0.0058 - warp * 0.3) ** 2, 0.0015) * gf_env
    wr_h += 0.32 * _gauss((ax - 0.0028) ** 2, 0.0015) * gf_env
    # Gentle tapered crow's feet (natural uneven spacing & angles)
    dx_o = ax - 0.046
    cf_env = _smoothstep(-0.001, 0.005, dx_o) * _smoothstep(0.024, 0.011, dx_o) * front * (0.60 + 0.40 * f_med)
    for slope, off_z, amp in ((0.34, 0.0010, 0.46), (0.04, 0.0, 0.55), (-0.26, -0.0012, 0.40)):
        wr_d += amp * _gauss((z - (off_z + dx_o * slope + warp * 0.4)) ** 2, 0.00115) * cf_env
        wr_h += amp * 0.30 * _gauss((z - (off_z + dx_o * slope - 0.0018)) ** 2, 0.00135) * cf_env
    # Under-eye tear trough & gentle puff ridge
    tt_z = -0.0115 - 0.0042 * _smoothstep(0.016, 0.042, ax) + warp * 0.3
    tt_env = _smoothstep(0.014, 0.022, ax) * _smoothstep(0.046, 0.032, ax) * front
    wr_d += 0.52 * _gauss((z - tt_z) ** 2, 0.0018) * tt_env
    wr_h += 0.28 * _gauss((z - (tt_z - 0.0028)) ** 2, 0.0022) * tt_env
    # Smooth quadratic nasolabial arc (ZERO sharp elbow bend!)
    t_nl = np.clip((-0.036 - z) / 0.046, 0.0, 1.2)
    nl_x = 0.0165 + 0.0155 * (t_nl ** 0.78) + warp * 0.4
    nl_env = _smoothstep(-0.088, -0.068, z) * _smoothstep(-0.033, -0.045, z) * front
    wr_d += 0.62 * _gauss((ax - nl_x) ** 2, 0.0019) * nl_env
    wr_h += 0.38 * _gauss((ax - (nl_x + 0.0046)) ** 2, 0.0028) * nl_env
    # Subtle soft mouth-corner shadow drape
    t_mr = np.clip((-0.072 - z) / 0.030, 0.0, 1.0)
    mar_x = 0.025 + 0.005 * (t_mr ** 0.85)
    mar_env = _smoothstep(-0.102, -0.088, z) * _smoothstep(-0.070, -0.076, z) * front
    wr_d += 0.36 * _gauss((ax - mar_x) ** 2, 0.0022) * mar_env

    wr_d = np.clip(wr_d, 0.0, 1.0)
    wr_h = np.clip(wr_h, 0.0, 1.0)
    albedo = albedo * (1.0 - wr_h[..., None] * 0.20) + c_cr_h[None, None, :] * (wr_h[..., None] * 0.20)
    albedo = albedo * (1.0 - wr_d[..., None] * 0.32) + c_cr_d[None, None, :] * (wr_d[..., None] * 0.32)

    # STRICTLY BOUNDED anatomical vermilion lips (ZERO bleed above upper lip onto philtrum! ZERO corduroy stripes!)
    z_seam = -0.0716 - 0.0034 * _smoothstep(0.012, 0.027, ax) * grief
    cb_arch = 0.0012 * _gauss((ax - 0.0058) ** 2, 0.0040) - 0.0008 * _gauss(ax ** 2, 0.0026)
    z_up_edge = z_seam + (0.0062 + cb_arch) * np.clip(1.0 - (ax / 0.0265) ** 2.2, 0.0, 1.0)
    z_lo_edge = z_seam - 0.0102 * np.clip(1.0 - (ax / 0.0245) ** 1.9, 0.0, 1.0)
    # Soft feathered 1.1 mm vermilion border strictly matching mesh lip roll!
    lip_x = _smoothstep(0.0285, 0.0210, ax) * _smoothstep(-0.021, -0.029, y)
    lip_up_m = _smoothstep(z_up_edge + 0.0012, z_up_edge - 0.0010, z) * _smoothstep(z_seam - 0.0012, z_seam + 0.0005, z) * lip_x
    lip_lo_m = _smoothstep(z_seam + 0.0008, z_seam - 0.0010, z) * _smoothstep(z_lo_edge - 0.0014, z_lo_edge + 0.0012, z) * lip_x
    lip_all = np.clip(lip_up_m + lip_lo_m, 0.0, 1.0)
    # Soft inner lip shadow line right at seam (replaces harsh black slit!)
    seam_sh = _gauss((z - z_seam) ** 2, 0.0012) * lip_x

    # Organic broken, tapered, irregular vertical dry lip lines (NOT uniform wave stripes!)
    # Warped anisotropic noise blurred strongly along Z and narrowly along X!
    raw_cr = rng.standard_normal((H, W)).astype(np.float32)
    lip_cr_n = _blur_aniso(raw_cr, 1, 7)
    lip_cr_n = np.clip((lip_cr_n - 0.05) * 3.8, 0.0, 1.0)
    # Break cracks naturally with medium mask so cracks are short tapered creases inside vermilion ONLY
    lip_cr_break = np.clip((f_med - 0.34) * 2.2, 0.0, 1.0)
    lip_cracks = lip_cr_n * lip_cr_break * np.clip(lip_lo_m * 0.92 + lip_up_m * 0.40, 0.0, 1.0)
    # Smooth lip base blending
    albedo = albedo * (1.0 - lip_up_m[..., None] * 0.88) + c_lip_u[None, None, :] * (lip_up_m[..., None] * 0.88)
    # Center cushion subtle warm sunlit lift on lower lip
    lo_cush = lip_lo_m * (0.68 + 0.38 * _gauss(ax ** 2, 0.012))
    albedo = albedo * (1.0 - lo_cush[..., None] * 0.88) + c_lip_l[None, None, :] * (lo_cush[..., None] * 0.88)
    albedo = albedo * (1.0 - lip_cracks[..., None] * 0.28) + c_cr_d[None, None, :] * (lip_cracks[..., None] * 0.28)
    albedo = albedo * (1.0 - seam_sh[..., None] * 0.46) + c_cr_d[None, None, :] * (seam_sh[..., None] * 0.46)

    # Matching 1536x1536 Roughness map (matte dry weathered skin 0.62..0.88, soft satin lower lip 0.42 & nose ridge 0.56!)
    rough = 0.72 + 0.16 * (f_med - 0.5) - 0.08 * (brush - 0.5)
    # Natural faint oil sheen on nose tip/bridge, brow edge, center lower lip, lower lid margin
    sheen_m = (
        0.20 * _gauss((z + 0.036) ** 2, 0.008) * _gauss(ax ** 2, 0.008)
        + 0.30 * lip_lo_m * _gauss(ax ** 2, 0.013)
        + 0.22 * _gauss((z + 0.0068) ** 2, 0.0028) * _gauss((ax - ex) ** 2, 0.013)
    ) * front
    rough = np.clip(rough - sheen_m, 0.40, 0.90)

    # Matching 1536x1536 Height/Bump map (gouache strokes + subtle pores + crisp carved wrinkles + fine lip cracks)
    bump = 0.50 + 0.16 * (brush - 0.5) + 0.12 * (f_med - 0.5) + 0.18 * (f_pore - 0.5) * pore_zone
    bump -= 0.36 * wr_d
    bump += 0.16 * wr_h
    bump -= 0.24 * lip_cracks
    bump = np.clip(bump, 0.0, 1.0)

    _save_rgba_png(albedo_path, albedo, is_color=True, colorspace="sRGB")
    _save_rgba_png(rough_path, rough, is_color=False, colorspace="Non-Color")
    _save_rgba_png(bump_path, bump, is_color=False, colorspace="Non-Color")
    return albedo_path, rough_path, bump_path


def build_uv_painted_skin_material(name, albedo_path, rough_path, bump_path):
    """Cycles shader wired to baked 3D-registered painterly 1536x1536 skin maps + subtle AO & velvety matte finish."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    bsdf = t.nodes.new("ShaderNodeBsdfPrincipled")
    t.links.new(bsdf.outputs[0], out.inputs[0])

    tex_a = t.nodes.new("ShaderNodeTexImage")
    tex_a.image = bpy.data.images.load(albedo_path, check_existing=True)
    tex_a.image.colorspace_settings.name = "sRGB"

    tex_r = t.nodes.new("ShaderNodeTexImage")
    tex_r.image = bpy.data.images.load(rough_path, check_existing=True)
    tex_r.image.colorspace_settings.name = "Non-Color"

    tex_b = t.nodes.new("ShaderNodeTexImage")
    tex_b.image = bpy.data.images.load(bump_path, check_existing=True)
    tex_b.image.colorspace_settings.name = "Non-Color"

    ao = t.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.022
    ao_mr = t.nodes.new("ShaderNodeMapRange")
    ao_mr.inputs["From Min"].default_value = 0.16
    ao_mr.inputs["From Max"].default_value = 0.96
    ao_mr.inputs["To Min"].default_value = 0.62
    ao_mr.inputs["To Max"].default_value = 1.0
    t.links.new(ao.outputs["AO"], ao_mr.inputs["Value"])
    m_ao = t.nodes.new("ShaderNodeMix")
    m_ao.data_type = "RGBA"
    m_ao.blend_type = "MULTIPLY"
    m_ao.inputs["Factor"].default_value = 0.68
    t.links.new(tex_a.outputs["Color"], m_ao.inputs["A"])
    t.links.new(ao_mr.outputs["Result"], m_ao.inputs["B"])
    t.links.new(m_ao.outputs["Result"], bsdf.inputs["Base Color"])

    t.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
    bsdf.inputs["Coat Weight"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.16
    bsdf.inputs["Subsurface Weight"].default_value = 0.08
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.34, 0.14)
    bsdf.inputs["Subsurface Scale"].default_value = 0.0045
    bsdf.inputs["Sheen Weight"].default_value = 0.08
    bsdf.inputs["Sheen Roughness"].default_value = 0.78

    b = t.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.44
    b.inputs["Distance"].default_value = 0.0018
    t.links.new(tex_b.outputs["Color"], b.inputs["Height"])
    t.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def build_painted_skin_material(name="EpicSkin", base_hex="#7d4a31", blush_hex="#923b26", shadow_hex="#3c2220", lip_hex="#682f26", lip_lo_hex="#8f432c"):
    """Rich weathered hand-painted skin (survives OIDN denoising in Albedo + tactile Bump!):
    Gouache brush mottling, age freckles/spots, painted crow's-feet/forehead wrinkles, visible medium pores,
    distinct upper vs warm lower-lip cushion with vertical dry lip creases.
    """
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    bsdf = t.nodes.new("ShaderNodeBsdfPrincipled")
    t.links.new(bsdf.outputs[0], out.inputs[0])

    tc = t.nodes.new("ShaderNodeTexCoord")
    attr = t.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "SkinZones"
    sep = t.nodes.new("ShaderNodeSeparateColor")
    t.links.new(attr.outputs["Color"], sep.inputs[0])

    wk_attr = t.nodes.new("ShaderNodeAttribute")
    wk_attr.attribute_name = "Wrinkles"
    liplo_attr = t.nodes.new("ShaderNodeAttribute")
    liplo_attr.attribute_name = "LipLo"

    # 1. Directional gouache brush-dab mottling (strong visible albedo warmth/cool shifts!)
    map_br = t.nodes.new("ShaderNodeMapping")
    map_br.inputs["Scale"].default_value = (1.0, 1.0, 2.0)
    t.links.new(tc.outputs["Object"], map_br.inputs["Vector"])
    n_macro = t.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 46.0
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.72
    t.links.new(map_br.outputs[0], n_macro.inputs["Vector"])

    # 2. Medium weathered skin grain & pores (big enough to survive OIDN clearly at 1080x1920!)
    n_med = t.nodes.new("ShaderNodeTexNoise")
    n_med.inputs["Scale"].default_value = 115.0
    n_med.inputs["Detail"].default_value = 6.0
    n_med.inputs["Roughness"].default_value = 0.65
    t.links.new(tc.outputs["Object"], n_med.inputs["Vector"])

    n_pore = t.nodes.new("ShaderNodeTexNoise")
    n_pore.inputs["Scale"].default_value = 235.0
    n_pore.inputs["Detail"].default_value = 5.0
    n_pore.inputs["Roughness"].default_value = 0.68
    t.links.new(tc.outputs["Object"], n_pore.inputs["Vector"])

    # 3. Subtle clustered weathered freckles / age spots (Voronoi F1 -> sparse warm-umber flecks!)
    v_frec = t.nodes.new("ShaderNodeTexVoronoi")
    v_frec.inputs["Scale"].default_value = 195.0
    t.links.new(tc.outputs["Object"], v_frec.inputs["Vector"])
    frec_r = t.nodes.new("ShaderNodeMapRange")
    frec_r.inputs["From Min"].default_value = 0.08
    frec_r.inputs["From Max"].default_value = 0.30
    frec_r.inputs["To Min"].default_value = 1.0
    frec_r.inputs["To Max"].default_value = 0.0
    t.links.new(v_frec.outputs["Distance"], frec_r.inputs["Value"])
    frec_mask = t.nodes.new("ShaderNodeMapRange")
    frec_mask.inputs["From Min"].default_value = 0.44
    frec_mask.inputs["From Max"].default_value = 0.68
    t.links.new(n_macro.outputs["Fac"], frec_mask.inputs["Value"])
    frec_fac = t.nodes.new("ShaderNodeMath")
    frec_fac.operation = "MULTIPLY"
    t.links.new(frec_r.outputs["Result"], frec_fac.inputs[0])
    t.links.new(frec_mask.outputs["Result"], frec_fac.inputs[1])

    # 4. Vertical lip micro-creases (gives lips real tactile dry-skin texture!)
    w_lip = t.nodes.new("ShaderNodeTexWave")
    w_lip.bands_direction = "X"
    w_lip.inputs["Scale"].default_value = 190.0
    w_lip.inputs["Distortion"].default_value = 2.6
    w_lip.inputs["Detail"].default_value = 4.0
    t.links.new(tc.outputs["Object"], w_lip.inputs["Vector"])

    base_c = hex_lin(base_hex)
    m_base = t.nodes.new("ShaderNodeMix")
    m_base.data_type = "RGBA"
    m_base.inputs["A"].default_value = (*(x * 0.68 for x in base_c), 1)
    m_base.inputs["B"].default_value = (*(min(1.0, x * 1.32) for x in base_c), 1)
    t.links.new(n_macro.outputs["Fac"], m_base.inputs["Factor"])

    # Warm mottled grain & pore shadow baked right into Albedo (immune to denoiser blur!)
    p_mr = t.nodes.new("ShaderNodeMapRange")
    p_mr.inputs["From Min"].default_value = 0.28
    p_mr.inputs["From Max"].default_value = 0.72
    p_mr.inputs["To Min"].default_value = 0.80
    p_mr.inputs["To Max"].default_value = 1.06
    t.links.new(n_pore.outputs["Fac"], p_mr.inputs["Value"])
    m_pore = t.nodes.new("ShaderNodeMix")
    m_pore.data_type = "RGBA"
    m_pore.blend_type = "MULTIPLY"
    m_pore.inputs["Factor"].default_value = 0.85
    t.links.new(m_base.outputs["Result"], m_pore.inputs["A"])
    t.links.new(p_mr.outputs["Result"], m_pore.inputs["B"])

    # Freckles / age spots blend
    m_frec = t.nodes.new("ShaderNodeMix")
    m_frec.data_type = "RGBA"
    f_mul = t.nodes.new("ShaderNodeMath")
    f_mul.operation = "MULTIPLY"
    f_mul.inputs[1].default_value = 0.42
    t.links.new(frec_fac.outputs[0], f_mul.inputs[0])
    t.links.new(f_mul.outputs[0], m_frec.inputs["Factor"])
    t.links.new(m_pore.outputs["Result"], m_frec.inputs["A"])
    m_frec.inputs["B"].default_value = (*hex_lin("#36150c"), 1)

    # Warm blush zones (R)
    m_blush = t.nodes.new("ShaderNodeMix")
    m_blush.data_type = "RGBA"
    m_blush.blend_type = "MIX"
    t.links.new(sep.outputs["Red"], m_blush.inputs["Factor"])
    t.links.new(m_frec.outputs["Result"], m_blush.inputs["A"])
    m_blush.inputs["B"].default_value = (*hex_lin(blush_hex), 1)

    # Cooler darker orbits/temples/hollows (G)
    m_shad = t.nodes.new("ShaderNodeMix")
    m_shad.data_type = "RGBA"
    m_shad.blend_type = "MIX"
    g_mul = t.nodes.new("ShaderNodeMath")
    g_mul.operation = "MULTIPLY"
    g_mul.inputs[1].default_value = 0.65
    t.links.new(sep.outputs["Green"], g_mul.inputs[0])
    t.links.new(g_mul.outputs[0], m_shad.inputs["Factor"])
    t.links.new(m_blush.outputs["Result"], m_shad.inputs["A"])
    m_shad.inputs["B"].default_value = (*hex_lin(shadow_hex), 1)

    # Painted wrinkle crease darkening (crow's-feet, forehead furrows, frown lines, tear trough, nasolabial!)
    wk_mul = t.nodes.new("ShaderNodeMath")
    wk_mul.operation = "MULTIPLY"
    wk_mul.inputs[1].default_value = 0.46
    t.links.new(wk_attr.outputs["Fac"], wk_mul.inputs[0])
    m_wk = t.nodes.new("ShaderNodeMix")
    m_wk.data_type = "RGBA"
    t.links.new(wk_mul.outputs[0], m_wk.inputs["Factor"])
    t.links.new(m_shad.outputs["Result"], m_wk.inputs["A"])
    m_wk.inputs["B"].default_value = (*hex_lin("#260f0b"), 1)

    # Lips: upper darker maroon-rose, lower cushion lighter warm terracotta-rose + vertical dry creases!
    m_lip = t.nodes.new("ShaderNodeMix")
    m_lip.data_type = "RGBA"
    t.links.new(sep.outputs["Blue"], m_lip.inputs["Factor"])
    t.links.new(m_wk.outputs["Result"], m_lip.inputs["A"])
    m_lip.inputs["B"].default_value = (*hex_lin(lip_hex), 1)

    m_liplo = t.nodes.new("ShaderNodeMix")
    m_liplo.data_type = "RGBA"
    t.links.new(liplo_attr.outputs["Fac"], m_liplo.inputs["Factor"])
    t.links.new(m_lip.outputs["Result"], m_liplo.inputs["A"])
    m_liplo.inputs["B"].default_value = (*hex_lin(lip_lo_hex), 1)

    # Vertical dry lip line darkening inside lip mask
    lip_cr_f = t.nodes.new("ShaderNodeMath")
    lip_cr_f.operation = "MULTIPLY"
    t.links.new(sep.outputs["Blue"], lip_cr_f.inputs[0])
    t.links.new(w_lip.outputs["Fac"], lip_cr_f.inputs[1])
    lip_cr_s = t.nodes.new("ShaderNodeMath")
    lip_cr_s.operation = "MULTIPLY"
    lip_cr_s.inputs[1].default_value = 0.36
    t.links.new(lip_cr_f.outputs[0], lip_cr_s.inputs[0])
    m_lipc = t.nodes.new("ShaderNodeMix")
    m_lipc.data_type = "RGBA"
    t.links.new(lip_cr_s.outputs[0], m_lipc.inputs["Factor"])
    t.links.new(m_liplo.outputs["Result"], m_lipc.inputs["A"])
    m_lipc.inputs["B"].default_value = (*hex_lin("#30100d"), 1)

    # Warm umber AO in carved folds (softer minimum prevents harsh black mouth slit!)
    ao = t.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.024
    ao_mr = t.nodes.new("ShaderNodeMapRange")
    ao_mr.inputs["From Min"].default_value = 0.18
    ao_mr.inputs["From Max"].default_value = 0.96
    ao_mr.inputs["To Min"].default_value = 0.56
    ao_mr.inputs["To Max"].default_value = 1.0
    t.links.new(ao.outputs["AO"], ao_mr.inputs["Value"])
    m_ao = t.nodes.new("ShaderNodeMix")
    m_ao.data_type = "RGBA"
    m_ao.blend_type = "MULTIPLY"
    m_ao.inputs["Factor"].default_value = 0.72
    t.links.new(m_lipc.outputs["Result"], m_ao.inputs["A"])
    t.links.new(ao_mr.outputs["Result"], m_ao.inputs["B"])
    t.links.new(m_ao.outputs["Result"], bsdf.inputs["Base Color"])

    # Tactile matte painted roughness (dry weathered skin 0.68..0.94, satin lower lip cushion 0.44!)
    r_noise = t.nodes.new("ShaderNodeMapRange")
    r_noise.inputs["From Min"].default_value = 0.25
    r_noise.inputs["From Max"].default_value = 0.75
    r_noise.inputs["To Min"].default_value = 0.68
    r_noise.inputs["To Max"].default_value = 0.94
    t.links.new(n_med.outputs["Fac"], r_noise.inputs["Value"])
    r_wet = t.nodes.new("ShaderNodeMix")
    r_wet.data_type = "FLOAT"
    t.links.new(attr.outputs["Alpha"], r_wet.inputs["Factor"])
    t.links.new(r_noise.outputs["Result"], r_wet.inputs["A"])
    r_wet.inputs["B"].default_value = 0.46
    t.links.new(r_wet.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Coat Weight"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.14
    bsdf.inputs["Subsurface Weight"].default_value = 0.06
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.34, 0.14)
    bsdf.inputs["Subsurface Scale"].default_value = 0.004
    bsdf.inputs["Sheen Weight"].default_value = 0.14
    bsdf.inputs["Sheen Roughness"].default_value = 0.74

    # Medium-scale weathered bump (big enough to survive OIDN clearly!) + wrinkle groove + vertical lip lines
    b1 = t.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.36
    b1.inputs["Distance"].default_value = 0.0022
    t.links.new(n_med.outputs["Fac"], b1.inputs["Height"])
    b2 = t.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.26
    b2.inputs["Distance"].default_value = 0.0012
    t.links.new(n_pore.outputs["Fac"], b2.inputs["Height"])
    t.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    b3 = t.nodes.new("ShaderNodeBump")
    b3.inputs["Strength"].default_value = 0.45
    b3.inputs["Distance"].default_value = 0.0018
    b3.invert = True
    t.links.new(wk_attr.outputs["Fac"], b3.inputs["Height"])
    t.links.new(b2.outputs["Normal"], b3.inputs["Normal"])
    b4 = t.nodes.new("ShaderNodeBump")
    b4.inputs["Strength"].default_value = 0.32
    b4.inputs["Distance"].default_value = 0.0010
    t.links.new(lip_cr_f.outputs[0], b4.inputs["Height"])
    t.links.new(b3.outputs["Normal"], b4.inputs["Normal"])
    t.links.new(b4.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def _append_hair_groups(names):
    loaded = {}
    missing = [nm for nm in names if nm not in bpy.data.node_groups]
    if missing:
        with bpy.data.libraries.load(HAIR_NODES_BLEND, link=False) as (src, dst):
            dst.node_groups = [nm for nm in missing if nm in src.node_groups]
        for ng in dst.node_groups:
            if ng:
                loaded[ng.name] = ng
    return {nm: bpy.data.node_groups[nm] for nm in names if nm in bpy.data.node_groups}


def _hair_material(name="EpicHair", dark_hex="#120b09", tip_hex="#241814", silver_hex="#4e4b48", silver_frac=0.0, rough=0.72, spec=0.08, sheen=0.45, sheen_tint="#6d88b8"):
    """Velvety stylized matte hair shader — ZERO harsh white plastic specular bars across forehead/brows!
    Uses HairInfo.Random for rich natural strand variation, Intercept for darker roots, and subtle blue velvet Sheen on rim silhouettes.
    """
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    bsdf = t.nodes.new("ShaderNodeBsdfPrincipled")
    t.links.new(bsdf.outputs[0], out.inputs[0])

    info = t.nodes.new("ShaderNodeHairInfo")
    # Rich strand-to-strand warm espresso variation
    c_rand = t.nodes.new("ShaderNodeMix")
    c_rand.data_type = "RGBA"
    c_rand.inputs["A"].default_value = (*hex_lin(dark_hex), 1.0)
    c_rand.inputs["B"].default_value = (*hex_lin(tip_hex), 1.0)
    t.links.new(info.outputs["Random"], c_rand.inputs["Factor"])

    col_out = c_rand.outputs["Result"]
    if silver_frac > 0.01:
        sil_r = t.nodes.new("ShaderNodeValToRGB")
        sil_r.color_ramp.elements[0].position = max(0.0, 1.0 - silver_frac - 0.05)
        sil_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        sil_r.color_ramp.elements[1].position = min(1.0, 1.0 - silver_frac + 0.02)
        sil_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        t.links.new(info.outputs["Random"], sil_r.inputs["Fac"])
        c_sil = t.nodes.new("ShaderNodeMix")
        c_sil.data_type = "RGBA"
        t.links.new(sil_r.outputs["Color"], c_sil.inputs["Factor"])
        t.links.new(col_out, c_sil.inputs["A"])
        c_sil.inputs["B"].default_value = (*hex_lin(silver_hex), 1.0)
        col_out = c_sil.outputs["Result"]

    # Slightly darker roots for natural depth (Intercept 0=root -> 1=tip)
    rt_mr = t.nodes.new("ShaderNodeMapRange")
    rt_mr.inputs["From Min"].default_value = 0.0
    rt_mr.inputs["From Max"].default_value = 0.35
    rt_mr.inputs["To Min"].default_value = 0.52
    rt_mr.inputs["To Max"].default_value = 1.0
    t.links.new(info.outputs["Intercept"], rt_mr.inputs["Value"])

    c_root = t.nodes.new("ShaderNodeMix")
    c_root.data_type = "RGBA"
    c_root.blend_type = "MULTIPLY"
    c_root.inputs["Factor"].default_value = 1.0
    t.links.new(col_out, c_root.inputs["A"])
    t.links.new(rt_mr.outputs["Result"], c_root.inputs["B"])
    t.links.new(c_root.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = spec
    bsdf.inputs["Sheen Weight"].default_value = sheen
    bsdf.inputs["Sheen Roughness"].default_value = 0.58
    if "Sheen Tint" in bsdf.inputs:
        bsdf.inputs["Sheen Tint"].default_value = (*hex_lin(sheen_tint), 1.0)
    return m


def _make_hair_curves_ob(name, strands_pts, mat, head_ob, collection, radius_root=0.00022, tip_scale=0.18, root_scale=1.0, clump_radius=0.0, clump_factor=0.0, frizz_dist=0.0, noise_dist=0.0, noise_scale=16.0):
    """Create authentic Blender 5.1 Hair Curves object + optional official Procedural Hair Node modifiers."""
    hc = bpy.data.hair_curves.new(name)
    hc.add_curves([len(s) for s in strands_pts])
    flat_pts = []
    flat_rad = []
    for s in strands_pts:
        m = len(s)
        for i, p in enumerate(s):
            t = i / max(1, m - 1)
            flat_pts.extend((p.x, p.y, p.z))
            if root_scale < 0.999 and t < 0.12:
                u_r = t / 0.12
                rad_mul = root_scale + (1.0 - root_scale) * u_r
            else:
                rad_mul = 1.0 - t * (1.0 - tip_scale)
            flat_rad.append(radius_root * rad_mul)
    hc.points.foreach_set("position", np.array(flat_pts, dtype=np.float32))
    r_attr = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
    r_attr.data.foreach_set("value", np.array(flat_rad, dtype=np.float32))
    hc.materials.append(mat)

    ob = bpy.data.objects.new(name, hc)
    collection.objects.link(ob)
    ob.parent = head_ob

    # Attach official Blender 5.1 hair curve modifiers for organic clumping & stray wisps
    need = []
    if frizz_dist > 0:
        need.append("Frizz Hair Curves")
    if noise_dist > 0:
        need.append("Hair Curves Noise")
    if clump_factor > 0:
        need.append("Clump Hair Curves")
    if need:
        ngs = _append_hair_groups(need)
        if clump_factor > 0 and "Clump Hair Curves" in ngs:
            md = ob.modifiers.new("Clump", "NODES")
            md.node_group = ngs["Clump Hair Curves"]
            _set_mod_input(md, "Factor", clump_factor)
            _set_mod_input(md, "Shape", 0.55)
            _set_mod_input(md, "Tip Spread", clump_radius)
            _set_mod_input(md, "Guide Distance", max(0.012, clump_radius * 2.5))
            _set_mod_input(md, "Existing Guide Map", False)
            _set_mod_input(md, "Preserve Length", True)
        if noise_dist > 0 and "Hair Curves Noise" in ngs:
            md = ob.modifiers.new("Noise", "NODES")
            md.node_group = ngs["Hair Curves Noise"]
            _set_mod_input(md, "Distance", noise_dist)
            _set_mod_input(md, "Scale", noise_scale)
            _set_mod_input(md, "Shape", 0.65)
            _set_mod_input(md, "Preserve Length", True)
        if frizz_dist > 0 and "Frizz Hair Curves" in ngs:
            md = ob.modifiers.new("Frizz", "NODES")
            md.node_group = ngs["Frizz Hair Curves"]
            _set_mod_input(md, "Distance", frizz_dist)
            _set_mod_input(md, "Shape", 0.7)
            _set_mod_input(md, "Preserve Length", True)
    return ob


def _set_mod_input(mod, socket_name, value):
    for it in mod.node_group.interface.items_tree:
        if it.item_type == "SOCKET" and it.in_out == "INPUT" and it.name == socket_name:
            try:
                mod[it.identifier] = value
                return
            except Exception:
                pass


def build_hair_brows_lashes(head_ob, eye_centers, collection=None, seed=7, grief=1.0):
    """Build silky guide-lock hair curves + baby-hair hairline transition + Gaussian-feathered brows + velvety upper lashes."""
    col = collection or bpy.context.scene.collection
    rng = random.Random(seed)
    deps = bpy.context.evaluated_depsgraph_get()
    ev = head_ob.evaluated_get(deps)

    # Soft wavy natural hairline & grouped locks (ZERO ruler-straight inverted-V wig edge!)
    scalp_mat = _hair_material(
        "ScalpHair",
        dark_hex="#150f0d",
        tip_hex="#2d211b",
        silver_hex="#706c6a",
        silver_frac=0.14,
        rough=0.78,
        spec=0.05,
        sheen=0.32,
        sheen_tint="#5a76ab",
    )
    scalp_strands = []
    ctr = Vector((0.0, 0.016, 0.025))

    def try_root(p_out, direction):
        ok, loc, nor, _ = ev.ray_cast(p_out, direction, distance=0.25)
        return (loc, nor) if ok else (None, None)

    for sgn in (-1.0, 1.0):
        # 18 wavy overlapping thick lock clusters per side with natural dark valleys between locks!
        for lock_i in range(18):
            lu = lock_i / 17.0
            # Soft rounded organic hairline height (tight natural center part, wavy asymmetry!)
            wave_hl = 0.007 * math.sin(lu * 9.5 + sgn * 1.4) + 0.0035 * math.sin(lu * 19.0)
            az_base = sgn * (0.004 + lu * 1.40 + rng.uniform(-0.025, 0.025))
            el_base = 1.12 - 0.98 * (lu ** 0.88) + rng.uniform(-0.05, 0.12)
            # Group sub-guides around each big lock center for organic mass -> lock -> strand hierarchy!
            for sub_i in range(6):
                az = az_base + rng.gauss(0.0, 0.052)
                el = el_base + rng.gauss(0.0, 0.068)
                d_out = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))).normalized()
                root, nor = try_root(ctr + d_out * 0.22, -d_out)
                if root is None:
                    continue
                # Curved wavy rounded forehead margin with soft feathering (no blunt triangle cliff!)
                hl_z = 0.055 - 0.015 * (abs(root.x) / 0.068) ** 1.4 + wave_hl + rng.uniform(-0.006, 0.007)
                if root.y < -0.022 and root.z < hl_z:
                    continue
                length = rng.uniform(0.14, 0.22)
                n_seg = 16
                guide = [root.copy()]
                cur = root.copy()
                wave_phase = lock_i * 1.7 + rng.uniform(-0.35, 0.35)
                wave_amp = rng.uniform(0.0024, 0.0052)
                step = length / n_seg
                for k in range(1, n_seg + 1):
                    t = k / n_seg
                    ok_c, cp, cn, _ = ev.closest_point_on_mesh(cur)
                    if not ok_c:
                        cn = (cur - ctr).normalized()
                    down_w = 0.38 + 1.18 * t
                    back_w = 0.44 * (1.0 - 0.48 * t)
                    out_w = sgn * (0.56 * (1.0 - t * 0.62))
                    d_want = Vector((out_w, back_w, -down_w)).normalized()
                    d_tan = d_want - cn * d_want.dot(cn)
                    if d_tan.length < 1e-4:
                        d_tan = Vector((sgn, 0.3, -1.0))
                    d_tan.normalize()
                    wv_dir = cn.cross(d_tan).normalized()
                    wv = wv_dir * (math.sin(t * 5.2 + wave_phase) * wave_amp * math.sin(t * math.pi))
                    cand = cur + d_tan * step + wv * 0.28
                    ok_c2, cp2, cn2, _ = ev.closest_point_on_mesh(cand)
                    if ok_c2:
                        dist_out = (cand - cp2).dot(cn2)
                        want_out = 0.0026 + 0.0038 * t
                        if dist_out < want_out:
                            cand = cp2 + cn2 * want_out
                    guide.append(cand)
                    cur = cand

                lock_spread = rng.uniform(0.0022, 0.0040)
                for _ in range(38):
                    off_r = Vector((rng.gauss(0, lock_spread * 0.55), rng.gauss(0, lock_spread * 0.48), rng.gauss(0, lock_spread * 0.45)))
                    jit = Vector((rng.gauss(0, 0.0011), rng.gauss(0, 0.0010), rng.gauss(0, 0.0009)))
                    len_scale = rng.uniform(0.84, 1.06)
                    child = []
                    for k, gp in enumerate(guide):
                        tk = k / (len(guide) - 1)
                        env = 0.48 + 0.52 * math.sin(tk * math.pi * 0.85)
                        p = gp + off_r * env + jit * (tk ** 1.3)
                        if k > 0:
                            p = child[0].lerp(p, len_scale)
                            ok_s, cps, cns, _ = ev.closest_point_on_mesh(p)
                            if ok_s and (p - cps).dot(cns) < 0.0016:
                                p = cps + cns * 0.0018
                        child.append(p)
                    scalp_strands.append(child)

        # Wispy shorter tapered forehead & center-part baby hairs breaking up the hairline softly!
        for _ in range(340):
            u = rng.random() ** 1.25
            bx = sgn * (0.0002 + u * 0.062)
            # Slightly fuller near center part so zero bare stair-stepped orange triangle remains
            part_dip = 0.0045 * math.exp(-((abs(bx) / 0.014) ** 2))
            bz = 0.056 - part_dip - 0.015 * (abs(bx) / 0.068) ** 1.4 + 0.0065 * math.sin(u * 9.5 + sgn * 1.4) + rng.gauss(0.0, 0.0062)
            ok_b, loc_b, nor_b, _ = ev.ray_cast(Vector((bx, -0.09, bz)), Vector((0, 1, 0)), distance=0.14)
            if not ok_b:
                continue
            d_w = Vector((sgn * rng.uniform(0.50, 0.94), rng.uniform(0.16, 0.44), rng.uniform(-0.78, -0.18))).normalized()
            d_t = (d_w - nor_b * d_w.dot(nor_b)).normalized()
            blen = rng.uniform(0.016, 0.054)
            pts_b = [loc_b + nor_b * (0.0004 + 0.0014 * (k / 5.0)) + d_t * (blen * (k / 5.0)) for k in range(6)]
            # Follow skull smoothly along baby hairs
            for k in range(1, len(pts_b)):
                ok_bk, cpk, cnk, _ = ev.closest_point_on_mesh(pts_b[k])
                if ok_bk and (pts_b[k] - cpk).dot(cnk) < 0.0012:
                    pts_b[k] = cpk + cnk * 0.0014
            scalp_strands.append(pts_b)

    scalp_ob = _make_hair_curves_ob(
        "Hair_Scalp",
        scalp_strands,
        scalp_mat,
        head_ob,
        col,
        radius_root=0.000142,
        tip_scale=0.10,
        root_scale=0.22,
        noise_dist=0.0020,
        noise_scale=18.0,
        frizz_dist=0.0009,
    )

    # 2. Continuous organic feathery eyebrows (smooth inner->arch->tail flow, ZERO split gap, subtle skin peeking at edges!)
    brow_mat = _hair_material(
        "BrowHair",
        dark_hex="#150d0a",
        tip_hex="#342218",
        silver_hex="#766e66",
        silver_frac=0.09,
        rough=0.88,
        spec=0.04,
        sheen=0.10,
        sheen_tint="#4d3d35",
    )
    brow_strands = []
    for sgn in (-1.0, 1.0):
        # Slight natural left-right asymmetry for living character!
        asym = 0.0007 if sgn > 0 else -0.0005
        for i in range(2800):
            u = max(0.0, min(1.0, rng.betavariate(1.35, 1.95)))
            # Smooth continuous envelope (tapers gently at head & tail — NO sine tuft holes!)
            keep_p = (0.48 + 0.52 * math.sin(min(1.0, u * 1.15) * math.pi)) * (1.0 - 0.32 * (u ** 2.6))
            if rng.random() > min(1.0, keep_p):
                continue
            bx = sgn * (0.0112 + u * 0.0485)
            bz_ctr = 0.0196 + asym + 0.0044 * grief * math.exp(-((u) / 0.28) ** 2) + 0.0038 * math.sin(u * math.pi * 0.85) - 0.0056 * (u ** 1.65)
            # Full arched core tapering cleanly to a soft natural tail
            sigma_v = 0.0041 * (0.72 + 0.38 * math.sin(min(1.0, u * 1.15) * math.pi)) * (1.0 - 0.58 * (u ** 1.9))
            sigma_v = max(0.0012, sigma_v)
            dv = rng.gauss(0.0, sigma_v * 0.62)
            if abs(dv) > sigma_v * 1.85:
                continue
            bz = bz_ctr + dv
            ok, loc, nor, _ = ev.ray_cast(Vector((bx, -0.075, bz)), Vector((0, 1, 0)), distance=0.09)
            if not ok:
                continue
            root = loc + nor * 0.00010
            # Continuous smooth direction blend (NO instant 55-deg jump at u=0.22!):
            # u=0: upright-diagonal (+0.68 Z), u=0.35: diagonal (+0.26 Z), u=0.65+: swept flat/downward (-0.38 Z)
            up_blend = math.exp(-((u / 0.20) ** 1.8))
            edge_ang = (bz_ctr - bz) * 34.0
            arch_ang = 0.26 * (1.0 - u) - 0.44 * (u ** 1.25)
            dx_dir = sgn * (0.48 + 0.50 * (1.0 - up_blend))
            dz_dir = 0.72 * up_blend + (arch_ang + edge_ang) * (1.0 - 0.55 * up_blend) + rng.uniform(-0.14, 0.14)
            d_vec = Vector((dx_dir, 0.20, dz_dir)).normalized()
            d_tan = (d_vec - nor * d_vec.dot(nor)).normalized()
            hlen = rng.uniform(0.0052, 0.0094) * (0.76 + 0.32 * (1.0 - u))
            pts = [root + d_tan * (hlen * (k / 4.0)) + nor * (0.00028 * (k / 4.0) + 0.00008 * math.sin((k / 4.0) * math.pi)) for k in range(5)]
            brow_strands.append(pts)

    brow_ob = _make_hair_curves_ob(
        "Hair_Brows",
        brow_strands,
        brow_mat,
        head_ob,
        col,
        radius_root=0.000112,
        tip_scale=0.10,
        frizz_dist=0.00028,
    )

    # 3. Dense silky velvety upper lash-band (matte espresso-black, zero harsh lower-lid eyeliner!)
    lash_mat = _hair_material(
        "LashHair",
        dark_hex="#090605",
        tip_hex="#18100d",
        silver_frac=0.0,
        rough=0.76,
        spec=0.06,
        sheen=0.10,
    )
    lash_strands = []
    for side, ctr in eye_centers.items():
        sgn = 1.0 if side == "L" else -1.0
        for is_up, count in ((True, 260), (False, 0)):
            for i in range(count):
                u = (i + rng.uniform(-0.22, 0.22)) / max(1, count - 1)
                u = max(0.06, min(0.94, u))
                lx = ctr.x + sgn * (-0.0108 + u * 0.0235)
                arc = math.sin(u * math.pi)
                best = None
                z_vals = np.linspace(0.0015, 0.0110, 28)
                hits = []
                for zv in z_vals:
                    ok, loc, nor, _ = ev.ray_cast(Vector((lx, -0.05, ctr.z + zv)), Vector((0, 1, 0)), distance=0.06)
                    if ok and loc.y < ctr.y - 0.004:
                        hits.append((loc, nor))
                if hits:
                    cands = [h for h in hits if h[1].z < -0.15]
                    best = min(cands, key=lambda h: h[0].z)[0] if cands else None
                if best is None:
                    continue
                root = best + Vector((0, -0.0002, 0))
                hlen = rng.uniform(0.0028, 0.0046) * (0.48 + 0.56 * arc)
                out_x = sgn * ((u - 0.28) * 0.65 + rng.uniform(-0.06, 0.06))
                pts = []
                for k in range(5):
                    tk = k / 4.0
                    cy = -tk * hlen * 0.94
                    cz = hlen * (-0.06 * tk + 0.36 * tk * tk)  # soft velvety curve, zero upward wire spikes!
                    cx = out_x * hlen * tk
                    pts.append(root + Vector((cx, cy, cz)))
                lash_strands.append(pts)

    lash_ob = _make_hair_curves_ob(
        "Hair_Lashes",
        lash_strands,
        lash_mat,
        head_ob,
        col,
        radius_root=0.000084,
        tip_scale=0.12,
    )
    return {"scalp": scalp_ob, "brows": brow_ob, "lashes": lash_ob}


def build_woven_shawl(head_ob, collection=None, cloth_hex="#232c3d", hem_hex="#73482d"):
    """Heavy dark slate-indigo hand-woven wool cloak/shawl draped naturally over neck and shoulders."""
    col = collection or bpy.context.scene.collection
    m = bpy.data.materials.new("WovenWool")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    bsdf = t.nodes.new("ShaderNodeBsdfPrincipled")
    t.links.new(bsdf.outputs[0], out.inputs[0])

    tc = t.nodes.new("ShaderNodeTexCoord")
    w1 = t.nodes.new("ShaderNodeTexWave")
    w1.bands_direction = "X"
    w1.inputs["Scale"].default_value = 1650.0
    w1.inputs["Distortion"].default_value = 0.8
    t.links.new(tc.outputs["Object"], w1.inputs["Vector"])
    w2 = t.nodes.new("ShaderNodeTexWave")
    w2.bands_direction = "Z"
    w2.inputs["Scale"].default_value = 1650.0
    w2.inputs["Distortion"].default_value = 0.8
    t.links.new(tc.outputs["Object"], w2.inputs["Vector"])
    wm = t.nodes.new("ShaderNodeMix")
    wm.data_type = "FLOAT"
    wm.inputs["Factor"].default_value = 0.5
    t.links.new(w1.outputs["Fac"], wm.inputs["A"])
    t.links.new(w2.outputs["Fac"], wm.inputs["B"])

    base = hex_lin(cloth_hex)
    cm = t.nodes.new("ShaderNodeMix")
    cm.data_type = "RGBA"
    cm.inputs["A"].default_value = (*(x * 0.85 for x in base), 1)
    cm.inputs["B"].default_value = (*(min(1.0, x * 1.15) for x in base), 1)
    t.links.new(wm.outputs["Result"], cm.inputs["Factor"])

    # Subtle weathered dye variation
    nd = t.nodes.new("ShaderNodeTexNoise")
    nd.inputs["Scale"].default_value = 24.0
    nd.inputs["Detail"].default_value = 5.0
    t.links.new(tc.outputs["Object"], nd.inputs["Vector"])
    cd = t.nodes.new("ShaderNodeMix")
    cd.data_type = "RGBA"
    cd.blend_type = "MULTIPLY"
    cd.inputs["Factor"].default_value = 0.42
    t.links.new(cm.outputs["Result"], cd.inputs["A"])
    t.links.new(nd.outputs["Fac"], cd.inputs["B"])
    t.links.new(cd.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.96
    bsdf.inputs["Specular IOR Level"].default_value = 0.03
    bsdf.inputs["Sheen Weight"].default_value = 0.06
    bsdf.inputs["Sheen Roughness"].default_value = 0.72
    if "Sheen Tint" in bsdf.inputs:
        bsdf.inputs["Sheen Tint"].default_value = (*hex_lin("#202d48"), 1.0)

    b1 = t.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.08
    b1.inputs["Distance"].default_value = 0.0004
    t.links.new(wm.outputs["Result"], b1.inputs["Height"])
    b2 = t.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.14
    b2.inputs["Distance"].default_value = 0.0025
    t.links.new(nd.outputs["Fac"], b2.inputs["Height"])
    t.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    t.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])

    # Sculpted wrapped shawl torus/collar with layered soft draped folds hugging shoulders
    nu, nv = 64, 24
    V, F = [], []
    for i in range(nu):
        a = 2.0 * math.pi * i / nu  # 0 = front (-Y)
        for j in range(nv):
            v = j / (nv - 1)  # 0 = top rim near neck, 1 = broad draped shoulder skirt
            fold = 0.011 * math.sin(a * 5.0 + v * 2.2) + 0.006 * math.sin(a * 9.0 - v * 3.5 + 0.8) + 0.004 * math.cos(a * 3.0)
            rx = 0.072 + v * 0.145 + fold * 0.8
            ry = 0.068 + v * 0.105 + fold * 0.7
            # Raise back collar gently behind nape to frame neck and catch moonlight rim
            collar_rise = 0.042 * (0.5 - 0.5 * math.cos(a)) * (1.0 - v)
            front_dip = -0.022 * (0.5 + 0.5 * math.cos(a)) * (1.0 - v * 0.6)
            z = -0.145 - v * 0.145 + collar_rise + front_dip + 0.008 * math.sin(a * 6.0 + v * 4.0)
            px = rx * math.sin(a)
            py = -ry * math.cos(a) + 0.022
            V.append((px, py, z))
    for i in range(nu):
        i2 = (i + 1) % nu
        for j in range(nv - 1):
            a0 = i * nv + j
            b0 = i2 * nv + j
            F.append((a0, b0, b0 + 1, a0 + 1))

    me = bpy.data.meshes.new("WovenShawl")
    me.from_pydata(V, [], F)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    ob = bpy.data.objects.new("WovenShawl", me)
    col.objects.link(ob)
    ob.data.materials.append(m)
    sol = ob.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.0085
    sol.offset = 0.0
    sub = ob.modifiers.new("Sub", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    ob.parent = head_ob
    return ob


def build_traveler_hood(head_ob, collection=None, cloth_hex="#233048", trim_hex="#683d28"):
    """Sculpted loose draped hand-woven wool traveler's hood framing the forehead, temples, and jaw (Vermeer/Arcane firelight silhouette).

    Zero headband, zero forehead paint: soft thick rolled wool rim catches warm fire bounce underneath and cool moonlit blue on top!
    """
    col = collection or bpy.context.scene.collection
    m = bpy.data.materials.new("HoodWool")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    bsdf = t.nodes.new("ShaderNodeBsdfPrincipled")
    t.links.new(bsdf.outputs[0], out.inputs[0])

    tc = t.nodes.new("ShaderNodeTexCoord")
    # Slubby hand-spun wool warp/weft cross-grain (anisotropic Noise — zero periodic TexWave moiré rings!)
    mp1 = t.nodes.new("ShaderNodeMapping")
    mp1.inputs["Scale"].default_value = (240.0, 45.0, 45.0)
    t.links.new(tc.outputs["Object"], mp1.inputs["Vector"])
    w1 = t.nodes.new("ShaderNodeTexNoise")
    w1.inputs["Scale"].default_value = 1.8
    w1.inputs["Detail"].default_value = 6.0
    w1.inputs["Roughness"].default_value = 0.72
    t.links.new(mp1.outputs["Vector"], w1.inputs["Vector"])

    mp2 = t.nodes.new("ShaderNodeMapping")
    mp2.inputs["Scale"].default_value = (45.0, 45.0, 240.0)
    t.links.new(tc.outputs["Object"], mp2.inputs["Vector"])
    w2 = t.nodes.new("ShaderNodeTexNoise")
    w2.inputs["Scale"].default_value = 1.8
    w2.inputs["Detail"].default_value = 6.0
    w2.inputs["Roughness"].default_value = 0.72
    t.links.new(mp2.outputs["Vector"], w2.inputs["Vector"])

    wm = t.nodes.new("ShaderNodeMix")
    wm.data_type = "FLOAT"
    wm.inputs["Factor"].default_value = 0.5
    t.links.new(w1.outputs["Fac"], wm.inputs["A"])
    t.links.new(w2.outputs["Fac"], wm.inputs["B"])

    base = hex_lin(cloth_hex)
    cm = t.nodes.new("ShaderNodeMix")
    cm.data_type = "RGBA"
    cm.inputs["A"].default_value = (*(x * 0.70 for x in base), 1.0)
    cm.inputs["B"].default_value = (*(min(1.0, x * 1.24) for x in base), 1.0)
    t.links.new(wm.outputs["Result"], cm.inputs["Factor"])

    nd = t.nodes.new("ShaderNodeTexNoise")
    nd.inputs["Scale"].default_value = 58.0
    nd.inputs["Detail"].default_value = 8.0
    nd.inputs["Roughness"].default_value = 0.78
    t.links.new(tc.outputs["Object"], nd.inputs["Vector"])
    cd = t.nodes.new("ShaderNodeMix")
    cd.data_type = "RGBA"
    cd.blend_type = "MULTIPLY"
    cd.inputs["Factor"].default_value = 0.42
    t.links.new(cm.outputs["Result"], cd.inputs["A"])
    t.links.new(nd.outputs["Fac"], cd.inputs["B"])

    # Soft weathered russet-ochre worn thread warmth right along front rolled edge (Attr 'RimTrim')
    tr_attr = t.nodes.new("ShaderNodeAttribute")
    tr_attr.attribute_name = "RimTrim"
    c_tr = t.nodes.new("ShaderNodeMix")
    c_tr.data_type = "RGBA"
    t.links.new(tr_attr.outputs["Fac"], c_tr.inputs["Factor"])
    t.links.new(cd.outputs["Result"], c_tr.inputs["A"])
    c_tr.inputs["B"].default_value = (*hex_lin(trim_hex), 1.0)
    t.links.new(c_tr.outputs["Result"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.98
    bsdf.inputs["Specular IOR Level"].default_value = 0.015
    # Low dark-tinted matte wool sheen eliminates smooth rubbery glare & bright cream bonnet halo!
    bsdf.inputs["Sheen Weight"].default_value = 0.08
    bsdf.inputs["Sheen Roughness"].default_value = 0.88
    if "Sheen Tint" in bsdf.inputs:
        bsdf.inputs["Sheen Tint"].default_value = (*hex_lin("#182438"), 1.0)

    b1 = t.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.28
    b1.inputs["Distance"].default_value = 0.0012
    t.links.new(wm.outputs["Result"], b1.inputs["Height"])
    b2 = t.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.22
    b2.inputs["Distance"].default_value = 0.0038
    t.links.new(nd.outputs["Fac"], b2.inputs["Height"])
    t.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    t.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])

    # OPEN-bottom draped medieval/epic wool traveler's hood (ZERO astronaut spacesuit chin ring!)
    # Arches gently peaked above crown, overhangs upper forehead, drapes softly downward outside cheeks into cloak shoulders!
    nu, nv = 52, 24
    V, F, TRIM = [], [], []
    a_min, a_max = -2.28, 2.28  # open below jawline -> flares seamlessly down onto shawl/shoulders!
    for i in range(nu):
        u = i / (nu - 1)
        a = a_min + (a_max - a_min) * u  # 0 = top crown peak, +/-pi/2 = sides of face
        ca, sa = math.cos(a), math.sin(a)
        top_m = max(0.0, ca)
        side_m = abs(sa)
        open_m = max(0.0, -ca)
        for j in range(nv):
            v = j / (nv - 1)  # 0 = front draped rim -> 1 = rear hood drape
            # Strong organic wool gravity folds
            fold = (
                0.0115 * math.sin(a * 3.6 + v * 3.4 + 0.5)
                + 0.0068 * math.sin(a * 6.5 - v * 4.8 + 1.2)
                + 0.0042 * math.cos(a * 2.0 - 0.3)
            ) * (0.42 + 0.58 * v)
            # Subtle soft Gothic/epic peak at crown (breaks circular spacesuit silhouette!)
            peak_z = 0.024 * (top_m ** 3.0)
            flare_x = 0.055 * (open_m ** 1.2)  # flares outward into draped cloak lapels across shoulders!
            rx = (0.092 + 0.010 * side_m + flare_x) * (1.0 + 0.28 * v) + fold * 0.72
            rz = (0.098 + peak_z) * (1.0 + 0.16 * v * (1.0 - open_m)) + fold * 0.55
            # Soft subtle fabric drape turnback (ZERO rolled nun-bonnet ring!)
            lip_curl = 0.0020 * math.sin(min(1.0, v / 0.14) * math.pi)
            px = (rx + lip_curl) * sa
            pz = -0.004 + (rz + lip_curl) * ca - 0.068 * open_m
            # Crown edge drapes slightly forward (-0.056) casting moody Rembrandt shadow over hairline!
            y_front = -0.056 * (top_m ** 0.8) - 0.022 * side_m + 0.014 * open_m
            y_back = 0.175 + 0.032 * top_m
            py = y_front * (1.0 - v) + y_back * (v ** 0.86) + fold * 0.8
            if v > 0.72:
                tb = (v - 0.72) / 0.28
                px *= 1.0 - 0.42 * tb * top_m
                pz -= 0.050 * tb * top_m
            V.append((px, py, pz))
            TRIM.append(max(0.0, 1.0 - v / 0.055) * 0.35 if v < 0.055 else 0.0)
    for i in range(nu - 1):
        for j in range(nv - 1):
            a0 = i * nv + j
            b0 = (i + 1) * nv + j
            F.append((a0, b0, b0 + 1, a0 + 1))

    me = bpy.data.meshes.new("TravelerHood")
    me.from_pydata(V, [], F)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    attr = me.attributes.new("RimTrim", "FLOAT", "POINT")
    attr.data.foreach_set("value", np.array(TRIM, dtype=np.float32))
    ob = bpy.data.objects.new("TravelerHood", me)
    col.objects.link(ob)
    ob.data.materials.append(m)
    sol = ob.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.0062
    sol.offset = 0.0
    sub = ob.modifiers.new("Sub", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    ob.parent = head_ob
    return ob
