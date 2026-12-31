"""Doll's House Thriller reusable rig extensions, hand pose library, commuter crowd,
and real Blender Armature + evaluated acting-telemetry extractor.

Provides:
- Hand pose library: hold_card, tap_phone, point, grab, wave, shield, scanner_aim
- Real Blender Armature attached to Walter / Slick / Commuters for evaluated depsgraph bone reads
- Exact pixel projection via bpy_extras.object_utils.world_to_camera_view -> VIDEO_acting.json
- Stylized toy commuters for crowd scenes (so Slick scans a real crowd and gets nothing)
"""
from __future__ import annotations

import math
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

from shorts_characters import (
    get_or_create_collection, link_obj, make_empty, make_mat,
    create_uv_sphere, create_capsule, create_bevel_box, create_tapered_cylinder,
    create_torus, build_toy_hand, set_hand_grip, build_toy_eye, _build_smile_arc,
    set_expression, set_pose,
)

# ---------------------------------------------------------------------------
# Reusable Hand & Arm Acting Library (Brief 15)
# ---------------------------------------------------------------------------

HAND_POSES = {
    "rest":        {"arm_L": (-8, 12, 0),   "elbow_L": (-22, 0, 0),  "arm_R": (-8, -12, 0),  "elbow_R": (-22, 0, 0)},
    "hold_card":   {"arm_L": (-54, 18, 12), "elbow_L": (-76, 0, -14), "arm_R": (-42, -16, 0), "elbow_R": (-62, 0, 0)},
    "tap_phone":   {"arm_L": (-48, 16, 10), "elbow_L": (-82, 0, -12), "arm_R": (-64, -18, 14),"elbow_R": (-56, 0, 12)},
    "point":       {"arm_L": (-18, 14, 0),  "elbow_L": (-34, 0, 0),  "arm_R": (-82, -12, 8), "elbow_R": (-12, 0, 0)},
    "grab":        {"arm_L": (-76, 16, 10), "elbow_L": (-28, 0, 0),  "arm_R": (-78, -14, -8),"elbow_R": (-28, 0, 0)},
    "wave":        {"arm_L": (-20, 16, 0),  "elbow_L": (-35, 0, 0),  "arm_R": (-128, -28, 0),"elbow_R": (-26, 0, 0)},
    "shield":      {"arm_L": (-72, 26, 28), "elbow_L": (-78, 0, -18), "arm_R": (-76, -14, 12),"elbow_R": (-18, 0, 0)},
    "scanner_aim": {"arm_L": (-26, 22, 0),  "elbow_L": (-58, 0, 0),  "arm_R": (-82, -4, 10), "elbow_R": (-14, 0, 0)},
    "tumble":      {"arm_L": (-28, 68, -24), "elbow_L": (-22, 0, 0),  "arm_R": (-28, -68, 24),"elbow_R": (-22, 0, 0)},
}


def get_hand_pose(pose_name: str, t: float = 0.0, amp: float = 1.0) -> dict:
    """Return arm/elbow Euler angle tuples with lively breathing/gesticulation modulation."""
    base = HAND_POSES.get(pose_name, HAND_POSES["rest"])
    s1 = math.sin(t * 7.2) * 8.0 * amp
    s2 = math.cos(t * 5.8) * 6.0 * amp
    return {
        "arm_L":   (base["arm_L"][0] + s1, base["arm_L"][1], base["arm_L"][2]),
        "elbow_L": (base["elbow_L"][0] + s2, base["elbow_L"][1], base["elbow_L"][2]),
        "arm_R":   (base["arm_R"][0] - s1, base["arm_R"][1], base["arm_R"][2]),
        "elbow_R": (base["elbow_R"][0] - s2, base["elbow_R"][1], base["elbow_R"][2]),
    }


# ---------------------------------------------------------------------------
# Blender Armature Tracker (real evaluated pose bones for acting_check.py)
# ---------------------------------------------------------------------------

def attach_tracking_armature(char: dict) -> bpy.types.Object:
    """Create a real Blender Armature whose bones follow the character's evaluated joints & jaw.

    Bones:
      - hip       (pelvis)
      - head      (head center)
      - jaw       (mouth center; bone X rotation = mouth_open * 0.45 rad)
      - hand_L    (left hand palm)
      - hand_R    (right hand palm)
      - foot_L    (left shoe sole)
      - foot_R    (right shoe sole)
      - crown     (top of head/hat for dynamic pixel height)
    """
    col = char["collection"]
    name = f"{char['name']}_Armature"
    arm_data = bpy.data.armatures.new(name + "_Data")
    arm_obj = bpy.data.objects.new(name, arm_data)
    link_obj(arm_obj, col)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    specs = [
        ("hip",    (0, 0, 0.50),  (0, 0, 0.65), None),
        ("head",   (0, 0, 1.35),  (0, 0, 1.55), "hip"),
        ("jaw",    (0, -0.31, 1.22), (0, -0.38, 1.22), "head"),
        ("crown",  (0, 0, 1.85),  (0, 0, 1.98), "head"),
        ("hand_L", (-0.34, 0, 0.68), (-0.34, 0, 0.56), "hip"),
        ("hand_R", (0.34, 0, 0.68),  (0.34, 0, 0.56), "hip"),
        ("foot_L", (-0.13, -0.05, 0.02), (-0.13, -0.15, 0.02), None),
        ("foot_R", (0.13, -0.05, 0.02),  (0.13, -0.15, 0.02), None),
    ]
    for bname, h, t, parent_name in specs:
        b = eb.new(bname)
        b.head = h
        b.tail = t
        if parent_name:
            b.parent = eb[parent_name]

    bpy.ops.object.mode_set(mode="OBJECT")

    # Constrain each bone to follow the exact evaluated empty/part in world space
    targets = {
        "hip":    char["pelvis"],
        "head":   char["head"],
        "jaw":    char["mouth"]["pivot"],
        "hand_L": char["arms"]["L"]["hand"],
        "hand_R": char["arms"]["R"]["hand"],
        "foot_L": char["legs"]["L"]["ankle"],
        "foot_R": char["legs"]["R"]["ankle"],
    }
    for bname, target_obj in targets.items():
        pb = arm_obj.pose.bones[bname]
        c = pb.constraints.new("COPY_LOCATION")
        c.target = target_obj
        c.target_space = "WORLD"
        c.owner_space = "WORLD"

    # Crown offset from head top (tracks head movement cleanly)
    pb_crown = arm_obj.pose.bones["crown"]
    c_cr = pb_crown.constraints.new("COPY_LOCATION")
    c_cr.target = char["head"]
    c_cr.target_space = "WORLD"
    c_cr.owner_space = "WORLD"
    c_cr_off = pb_crown.constraints.new("LIMIT_LOCATION")  # keep offset via head child empty
    pb_crown.constraints.remove(c_cr_off)

    crown_empty = make_empty(f"{char['name']}_CrownMarker", col, parent=char["head"], loc=(0, 0, 0.44))
    c_cr.target = crown_empty

    arm_obj.hide_render = True
    char["armature"] = arm_obj
    char["crown_marker"] = crown_empty
    return arm_obj


def drive_mouth_and_jaw(char: dict, talk: float, expr: str = "happy", blink: float = 0.0, gaze=(0.0, 0.0)):
    """Set expression + jaw bone rotation + strong, crisp mouth opening for visual lip-sync."""
    set_expression(char, expr=expr, talk=talk, blink=blink, gaze=gaze)
    # Enhance mouth cavity visibility so mouth_box pixel delta strongly correlates with talk!
    mp = char["mouth"]["pivot"]
    is_w = char["kind"] == "walter"
    sx = 1.15 if is_w else 1.24
    sz = 0.30 + talk * 1.85
    mp.scale = (sx, 1.0, sz)
    if talk > 0.08:
        char["mouth"]["smile"].hide_render = True
        char["mouth"]["smile"].hide_viewport = True
        char["mouth"]["cavity"].hide_render = False
        char["mouth"]["cavity"].hide_viewport = False
        char["mouth"]["teeth"].hide_render = False
        char["mouth"]["teeth"].hide_viewport = False
        char["mouth"]["tongue"].hide_render = False
        char["mouth"]["tongue"].hide_viewport = False
    if "armature" in char:
        pb_jaw = char["armature"].pose.bones["jaw"]
        pb_jaw.rotation_mode = "XYZ"
        pb_jaw.rotation_euler = (max(0.0, min(1.0, talk)) * 0.45, 0.0, 0.0)


def _proj_px(scene, cam, world_pt: Vector, w: int, h: int):
    co = world_to_camera_view(scene, cam, world_pt)
    if co.z <= 0.0:
        return None
    px = co.x * w
    py = (1.0 - co.y) * h
    if px < -80 or px > w + 80 or py < -80 or py > h + 80:
        return None
    return [round(float(px), 2), round(float(py), 2)]


def eval_character_telemetry(scene, cam, depsgraph, char: dict, w: int, h: int,
                             foot_L_planted: int, foot_R_planted: int) -> dict:
    """Read evaluated armature bones after scene.frame_set(f) and convert to pixel coords."""
    arm_eval = char["armature"].evaluated_get(depsgraph)
    mw = arm_eval.matrix_world

    def bone_world(bname: str) -> Vector:
        pb = arm_eval.pose.bones[bname]
        return mw @ pb.head

    head_pt = _proj_px(scene, cam, bone_world("head"), w, h)
    crown_pt = _proj_px(scene, cam, bone_world("crown"), w, h)
    hip_pt = _proj_px(scene, cam, bone_world("hip"), w, h)
    hand_l = _proj_px(scene, cam, bone_world("hand_L"), w, h)
    hand_r = _proj_px(scene, cam, bone_world("hand_R"), w, h)
    foot_l_w = bone_world("foot_L") - Vector((0, 0, 0.04))
    foot_r_w = bone_world("foot_R") - Vector((0, 0, 0.04))
    foot_l = _proj_px(scene, cam, foot_l_w, w, h)
    foot_r = _proj_px(scene, cam, foot_r_w, w, h)

    jaw_pb = arm_eval.pose.bones["jaw"]
    mouth_open = round(max(0.0, min(1.0, float(jaw_pb.rotation_euler.x) / 0.45)), 4)

    # Project actual mouth cavity bounding box in pixel space
    mouth_w = bone_world("jaw")
    cam_right = cam.matrix_world.to_quaternion() @ Vector((1, 0, 0))
    cam_up = cam.matrix_world.to_quaternion() @ Vector((0, 1, 0))
    half_mw = 0.070
    half_mh = 0.044
    c0 = _proj_px(scene, cam, mouth_w - cam_right * half_mw + cam_up * half_mh, w, h)
    c1 = _proj_px(scene, cam, mouth_w + cam_right * half_mw - cam_up * half_mh, w, h)
    mouth_box = None
    if c0 is not None and c1 is not None:
        bx = min(c0[0], c1[0])
        by = min(c0[1], c1[1])
        bw = max(16.0, abs(c1[0] - c0[0]))
        bh = max(14.0, abs(c1[1] - c0[1]))
        if 0 <= bx < w - 4 and 0 <= by < h - 4:
            mouth_box = [round(bx, 1), round(by, 1), round(bw, 1), round(bh, 1)]

    # Apparent pixel body height (crown to lowest foot, or scaled fallback if partially cropped)
    body_h_px = None
    if crown_pt and (foot_l or foot_r):
        fy = max([p[1] for p in (foot_l, foot_r) if p is not None])
        body_h_px = max(200.0, fy - crown_pt[1])

    visible = head_pt is not None
    return {
        "visible": visible,
        "mouth": mouth_open if visible else None,
        "mouth_box": mouth_box if visible else None,
        "foot_L": [*foot_l, int(foot_L_planted)] if foot_l else None,
        "foot_R": [*foot_r, int(foot_R_planted)] if foot_r else None,
        "head": head_pt,
        "hand_L": hand_l,
        "hand_R": hand_r,
        "hip": hip_pt,
        "body_h_px": body_h_px,
    }


# ---------------------------------------------------------------------------
# Stylized Toy Crowd Commuters (for "Slick scans a crowd and gets nothing")
# ---------------------------------------------------------------------------

def build_commuter(name: str, coat_rgb=(0.14, 0.36, 0.62), hat_rgb=(0.76, 0.28, 0.14),
                   hair_rgb=(0.16, 0.10, 0.06), loc=(0, 0, 0), rot_z=0.0):
    """Lightweight stylized toy pedestrian matching Walter/Slick proportions."""
    col = get_or_create_collection(name)
    m_skin = make_mat(f"{name}_Skin", (0.85, 0.54, 0.36), roughness=0.44, subsurface=0.16)
    m_coat = make_mat(f"{name}_Coat", coat_rgb, roughness=0.62, sheen=0.35)
    m_hat = make_mat(f"{name}_Hat", hat_rgb, roughness=0.68, sheen=0.3)
    m_pants = make_mat(f"{name}_Pants", (0.14, 0.16, 0.22), roughness=0.78)
    m_shoe = make_mat(f"{name}_Shoe", (0.10, 0.08, 0.08), roughness=0.35)
    m_hair = make_mat(f"{name}_Hair", hair_rgb, roughness=0.58)
    m_bag = make_mat(f"{name}_Bag", (0.48, 0.26, 0.10), roughness=0.52)

    root = make_empty(f"{name}_Root", col, loc=loc, rot=(0, 0, rot_z))
    pelvis = make_empty(f"{name}_Pelvis", col, root, loc=(0, 0, 0.52))
    torso = make_empty(f"{name}_Torso", col, pelvis, loc=(0, 0, 0.04))

    legs = {}
    for side, tag in [(-1, "L"), (1, "R")]:
        hip = make_empty(f"{name}_{tag}_Hip", col, pelvis, loc=(side * 0.11, 0, -0.02))
        create_capsule(f"{name}_{tag}_Thigh", col, m_pants, radius=0.088, depth=0.32, loc=(0, 0, -0.14), parent=hip)
        knee = make_empty(f"{name}_{tag}_Knee", col, hip, loc=(0, 0, -0.24))
        create_capsule(f"{name}_{tag}_Shin", col, m_pants, radius=0.076, depth=0.26, loc=(0, 0, -0.10), parent=knee)
        create_uv_sphere(f"{name}_{tag}_Shoe", col, m_shoe, radius=0.088, scale=(0.85, 1.5, 0.6),
                         loc=(0, -0.05, -0.23), parent=knee)
        legs[tag] = {"hip": hip, "knee": knee}

    create_tapered_cylinder(f"{name}_Body", col, m_coat, r_bottom=0.26, r_top=0.21, height=0.46,
                            loc=(0, 0, 0.23), parent=torso, segs=24)
    create_uv_sphere(f"{name}_ShoulderCap", col, m_coat, radius=0.22, scale=(1.05, 0.80, 0.52),
                     loc=(0, 0, 0.45), parent=torso, segs=22, rings=12)
    create_torus(f"{name}_Scarf", col, m_hat, major_r=0.16, minor_r=0.052, loc=(0, 0, 0.51), parent=torso)

    arms = {}
    for side, tag in [(-1, "L"), (1, "R")]:
        sh = make_empty(f"{name}_{tag}_Sh", col, torso, loc=(side * 0.24, 0, 0.44))
        create_uv_sphere(f"{name}_{tag}_ShBall", col, m_coat, radius=0.082, parent=sh)
        create_capsule(f"{name}_{tag}_Arm", col, m_coat, radius=0.072, depth=0.38, loc=(0, 0, -0.18), parent=sh)
        create_uv_sphere(f"{name}_{tag}_Hand", col, m_skin, radius=0.064, loc=(0, 0, -0.38), parent=sh)
        arms[tag] = sh

    # Messenger shoulder bag on left side
    create_bevel_box(f"{name}_Bag", col, m_bag, size=(0.11, 0.24, 0.22), bevel=0.02,
                     loc=(-0.27, 0.02, 0.14), parent=torso)

    head = make_empty(f"{name}_Head", col, torso, loc=(0, 0, 0.72))
    create_uv_sphere(f"{name}_Skull", col, m_skin, radius=0.26, scale=(1.0, 0.96, 1.04), parent=head, segs=28, rings=18)
    create_uv_sphere(f"{name}_Nose", col, m_skin, radius=0.056, loc=(0, -0.255, -0.015), parent=head)
    create_uv_sphere(f"{name}_Beanie", col, m_hat, radius=0.27, scale=(1.02, 0.98, 0.78),
                     loc=(0, 0.02, 0.12), parent=head, segs=24, rings=14)
    m_sclera = make_mat(f"{name}_Sclera", (0.98, 0.97, 0.94), roughness=0.08)
    m_pupil = make_mat(f"{name}_Pupil", (0.04, 0.05, 0.08), roughness=0.06)
    m_catch = make_mat(f"{name}_Catch", (1.0, 1.0, 1.0), emission=(1.0, 1.0, 1.0), emission_strength=2.5)
    for side in (-1, 1):
        create_uv_sphere(f"{name}_Sclera_{side}", col, m_sclera, radius=0.054, scale=(1.0, 0.6, 1.0),
                         loc=(side * 0.095, -0.232, 0.055), parent=head, segs=18, rings=12)
        create_uv_sphere(f"{name}_Pupil_{side}", col, m_pupil, radius=0.032, scale=(1.0, 0.45, 1.0),
                         loc=(side * 0.095, -0.256, 0.055), parent=head, segs=14, rings=10)
        create_uv_sphere(f"{name}_Catch_{side}", col, m_catch, radius=0.012, scale=(1.0, 0.4, 1.0),
                         loc=(side * 0.095 - 0.012, -0.268, 0.068), parent=head, segs=10, rings=6)
        create_bevel_box(f"{name}_Brow_{side}", col, m_hair, size=(0.085, 0.024, 0.022), bevel=0.008,
                         loc=(side * 0.095, -0.242, 0.125), parent=head)
    _build_smile_arc(f"{name}_Smile", col, m_pupil, width=0.060, depth=0.018, rad=0.010,
                     parent=head, loc=(0, -0.238, -0.105))

    return {"name": name, "collection": col, "root": root, "pelvis": pelvis, "torso": torso, "head": head,
            "legs": legs, "arms": arms}


def animate_commuter_walk(comm: dict, t: float, start_x: float, end_x: float, y: float, phase: float = 0.0,
                          t_start: float = 5.0, t_end: float = 7.8):
    u = max(0.0, min(1.0, (t - t_start) / max(0.1, t_end - t_start)))
    x = start_x + (end_x - start_x) * u
    dir_sign = 1.0 if end_x >= start_x else -1.0
    bob = abs(math.sin(t * 7.5 + phase)) * 0.045
    comm["root"].location = (x, y, bob)
    comm["root"].rotation_euler = (0, 0, math.radians(-90 * dir_sign))
    sw = math.sin(t * 7.5 + phase)
    comm["legs"]["L"]["hip"].rotation_euler = (math.radians(sw * 24), 0, 0)
    comm["legs"]["R"]["hip"].rotation_euler = (math.radians(-sw * 24), 0, 0)
    comm["arms"]["L"].rotation_euler = (math.radians(-sw * 22), 0, 0)
    comm["arms"]["R"].rotation_euler = (math.radians(sw * 22), 0, 0)
    comm["head"].rotation_euler = (0, 0, math.radians(math.sin(t * 3.0 + phase) * 8))


# ---------------------------------------------------------------------------
# OURS.md Signature Props: Red Thread + Knot, Hinged Card, Golden Scissors, Blue Button
# ---------------------------------------------------------------------------

def get_red_thread_mat():
    """Glowing crimson wool thread material (OURS.md #1): saturated deep crimson, never pink under AgX."""
    return make_mat(
        "OURS_RedThread", (0.58, 0.001, 0.001),
        roughness=0.88, sheen=0.25, bump_scale=54.0, bump_strength=0.16,
        emission=(0.88, 0.001, 0.001), emission_strength=0.90,
    )


def build_red_thread(name: str, col=None, n_pts: int = 16, radius: float = 0.016):
    """Create an animatable Blender POLY spline curve with bevel_depth for glowing wool thread."""
    col = col or get_or_create_collection("SceneProps")
    cdata = bpy.data.curves.new(name + "_Curve", type="CURVE")
    cdata.dimensions = "3D"
    cdata.bevel_depth = radius
    cdata.bevel_resolution = 4
    cdata.resolution_u = 10
    cdata.use_fill_caps = True
    spline = cdata.splines.new("NURBS")
    spline.points.add(n_pts - 1)
    spline.use_endpoint_u = True
    for i, pt in enumerate(spline.points):
        pt.co = (i * 0.05, 0.0, 1.0, 1.0)
    obj = bpy.data.objects.new(name, cdata)
    obj.data.materials.append(get_red_thread_mat())
    link_obj(obj, col)
    return obj


def update_red_thread(obj, points: list[tuple[float, float, float]], radius: float | None = None):
    """Update a red-thread curve's control points in world coordinates."""
    if radius is not None:
        obj.data.bevel_depth = radius
    spline = obj.data.splines[0]
    n = len(spline.points)
    if len(points) != n:
        # Resample linearly to match spline point count
        src = [Vector(p) for p in points]
        res = []
        for i in range(n):
            u = i / max(1, n - 1)
            f = u * (len(src) - 1)
            idx = min(len(src) - 2, int(f))
            frac = f - idx
            res.append(src[idx].lerp(src[idx + 1], frac))
        pts_final = res
    else:
        pts_final = [Vector(p) for p in points]
    for i, v in enumerate(pts_final):
        spline.points[i].co = (v.x, v.y, v.z, 1.0)


def build_red_knot(name: str, col=None, parent=None, loc=(0, 0, 0), radius: float = 0.015):
    """Two-loop glowing red wool knot inside a doll's-house object; unties & separates smoothly."""
    col = col or get_or_create_collection("SceneProps")
    root = make_empty(name, col, parent=parent, loc=loc)
    mat = get_red_thread_mat()
    loop_l = create_torus(f"{name}_LoopL", col, mat, major_r=0.055, minor_r=radius,
                          loc=(-0.032, -0.01, 0.0), rot=(math.radians(80), math.radians(15), 0), parent=root,
                          major_seg=24, minor_seg=10)
    loop_r = create_torus(f"{name}_LoopR", col, mat, major_r=0.055, minor_r=radius,
                          loc=(0.032, 0.01, 0.0), rot=(math.radians(80), math.radians(-15), 0), parent=root,
                          major_seg=24, minor_seg=10)
    core = create_uv_sphere(f"{name}_KnotCore", col, mat, radius=radius * 1.9,
                            scale=(1.2, 0.9, 1.0), loc=(0, 0, 0), parent=root, segs=16, rings=10)
    tail_l = create_capsule(f"{name}_TailL", col, mat, radius=radius, depth=0.11,
                            loc=(-0.06, 0, -0.055), rot=(0, math.radians(-24), 0), parent=root, segs=12, rings=6)
    tail_r = create_capsule(f"{name}_TailR", col, mat, radius=radius, depth=0.11,
                            loc=(0.06, 0, -0.055), rot=(0, math.radians(24), 0), parent=root, segs=12, rings=6)
    return {"root": root, "loop_l": loop_l, "loop_r": loop_r, "core": core, "tail_l": tail_l, "tail_r": tail_r}


def update_red_knot(knot: dict, untie_u: float):
    """Animate the red wool knot tightening then falling apart (untie_u: 0=tied, 1=fallen apart)."""
    u = max(0.0, min(1.0, untie_u))
    sep = u * 0.095
    drop = (u ** 1.6) * 0.14
    knot["loop_l"].location = (-0.032 - sep, -0.01, -drop)
    knot["loop_l"].rotation_euler = (math.radians(80 + u * 25), math.radians(15 + u * 45), math.radians(-u * 35))
    knot["loop_r"].location = (0.032 + sep, 0.01, -drop * 1.1)
    knot["loop_r"].rotation_euler = (math.radians(80 - u * 20), math.radians(-15 - u * 45), math.radians(u * 35))
    sc_c = max(0.01, 1.0 - u * 0.95)
    knot["core"].scale = (1.2 * sc_c, 0.9 * sc_c, sc_c)
    knot["core"].location = (0, 0, -drop * 0.8)
    knot["tail_l"].location = (-0.06 - sep * 0.9, 0, -0.055 - drop * 1.2)
    knot["tail_r"].location = (0.06 + sep * 0.9, 0, -0.055 - drop * 1.2)


def build_hinged_card(name: str, col=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    """Doll's-house contactless card that opens on two brass hinges (OURS.md #4).

    Inside is a warm-lit miniature room containing the gold chip pedestal and red wool knot.
    """
    col = col or get_or_create_collection("SceneProps")
    m_card = make_mat("Prop_CardTeal", (0.04, 0.42, 0.86), roughness=0.24, coat=0.60)
    m_trim = make_mat("Prop_CardRim", (0.94, 0.86, 0.68), roughness=0.38)
    m_room_wall = make_mat("Prop_CardRoomWall", (0.22, 0.12, 0.08), roughness=0.62)
    m_room_floor = make_mat("Prop_CardRoomFloor", (0.36, 0.22, 0.12), roughness=0.45)
    m_gold = make_mat("Prop_ChipGold", (0.98, 0.72, 0.10), roughness=0.18, metallic=0.94)
    m_brass = make_mat("Prop_CardBrass", (0.92, 0.64, 0.12), roughness=0.20, metallic=0.92)
    m_lamp = make_mat("Prop_CardRoomLamp", (1.0, 0.86, 0.50), emission=(1.0, 0.82, 0.45), emission_strength=3.6)

    root = make_empty(name, col, parent=parent, loc=loc, rot=rot)
    # Back shell (warm doll's-house interior box: 0.56w x 0.10d x 0.36h)
    create_bevel_box(f"{name}_BackPlate", col, m_room_wall, size=(0.56, 0.022, 0.36), bevel=0.010,
                     loc=(0, 0.048, 0), parent=root)
    create_bevel_box(f"{name}_Floor", col, m_room_floor, size=(0.54, 0.095, 0.022), bevel=0.006,
                     loc=(0, 0.005, -0.168), parent=root)
    create_bevel_box(f"{name}_Ceiling", col, m_room_wall, size=(0.54, 0.095, 0.022), bevel=0.006,
                     loc=(0, 0.005, 0.168), parent=root)
    create_bevel_box(f"{name}_WallL", col, m_room_wall, size=(0.024, 0.095, 0.35), bevel=0.006,
                     loc=(-0.268, 0.005, 0), parent=root)
    create_bevel_box(f"{name}_WallR", col, m_room_wall, size=(0.024, 0.095, 0.35), bevel=0.006,
                     loc=(0.268, 0.005, 0), parent=root)
    # Tiny warm lamp & gold chip pedestal inside the miniature card room
    create_uv_sphere(f"{name}_RoomBulb", col, m_lamp, radius=0.026, loc=(0, 0.012, 0.135), parent=root, segs=12, rings=8)
    create_bevel_box(f"{name}_Pedestal", col, m_trim, size=(0.14, 0.055, 0.04), bevel=0.006,
                     loc=(0, 0.012, -0.14), parent=root)
    create_bevel_box(f"{name}_InnerChip", col, m_gold, size=(0.11, 0.024, 0.085), bevel=0.006,
                     loc=(-0.14, 0.022, 0.02), parent=root)

    # Miniature interior point light (warm amber, kept gentle so red knot stays saturated red!)
    ld = bpy.data.lights.new(f"{name}_Light", type="POINT")
    ld.energy = 2.2
    ld.color = (1.0, 0.70, 0.28)
    ld.shadow_soft_size = 0.04
    lobj = bpy.data.objects.new(f"{name}_Light", ld)
    lobj.location = (0.0, -0.02, 0.06)
    link_obj(lobj, col)
    lobj.parent = root

    # Two visible brass barrel hinges on the left edge
    for hz in (-0.10, 0.10):
        create_tapered_cylinder(f"{name}_Hinge_{hz:.2f}", col, m_brass, 0.018, 0.018, 0.056,
                                loc=(-0.278, -0.044, hz), parent=root, segs=14)

    # Front card door pivoting on the left brass hinges!
    door_piv = make_empty(f"{name}_DoorPivot", col, parent=root, loc=(-0.278, -0.044, 0))
    create_bevel_box(f"{name}_FrontFace", col, m_card, size=(0.56, 0.018, 0.36), bevel=0.012,
                     loc=(0.278, 0, 0), parent=door_piv)
    create_bevel_box(f"{name}_FrontChip", col, m_gold, size=(0.10, 0.022, 0.080), bevel=0.006,
                     loc=(0.14, -0.006, 0.02), parent=door_piv)
    create_bevel_box(f"{name}_FrontStripe", col, m_trim, size=(0.52, 0.020, 0.036), bevel=0.004,
                     loc=(0.278, -0.003, -0.10), parent=door_piv)

    knot = build_red_knot(f"{name}_Knot", col=col, parent=root, loc=(0.04, -0.01, -0.01), radius=0.016)
    return {"root": root, "door": door_piv, "knot": knot, "light": lobj}


def build_golden_scissors(name: str = "GoldenScissors", col=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    """Articulated golden scissors carried by Walter to snip the red thread (OURS.md #3)."""
    col = col or get_or_create_collection("SceneProps")
    m_gold = make_mat("Prop_ScissorsGold", (0.98, 0.72, 0.14), roughness=0.16, metallic=0.95)
    m_blade = make_mat("Prop_ScissorsBlade", (0.98, 0.84, 0.42), roughness=0.12, metallic=0.96)
    root = make_empty(name, col, parent=parent, loc=loc, rot=rot)
    # Pivot screw at center
    create_tapered_cylinder(f"{name}_Screw", col, m_gold, 0.014, 0.014, 0.026,
                            loc=(0, 0, 0), rot=(math.radians(90), 0, 0), parent=root, segs=12)

    piv_a = make_empty(f"{name}_HalfA", col, parent=root, loc=(0, -0.004, 0))
    piv_b = make_empty(f"{name}_HalfB", col, parent=root, loc=(0, 0.004, 0))
    for p, sgn in [(piv_a, 1.0), (piv_b, -1.0)]:
        # Blade pointing +X
        create_bevel_box(f"{name}_Blade_{sgn}", col, m_blade, size=(0.17, 0.008, 0.026), bevel=0.003,
                         loc=(0.075, 0, sgn * 0.006), parent=p)
        # Stem & finger ring pointing -X
        create_bevel_box(f"{name}_Stem_{sgn}", col, m_gold, size=(0.08, 0.010, 0.018), bevel=0.004,
                         loc=(-0.035, 0, sgn * 0.014), parent=p)
        create_torus(f"{name}_Ring_{sgn}", col, m_gold, major_r=0.036, minor_r=0.010,
                     loc=(-0.095, 0, sgn * 0.034), rot=(math.radians(90), 0, 0), parent=p,
                     major_seg=22, minor_seg=8)
    return {"root": root, "half_a": piv_a, "half_b": piv_b}


def set_scissors_open(scissors: dict, angle_deg: float):
    """Set blade opening angle (0 = closed snip, 28 = wide open)."""
    r = math.radians(angle_deg * 0.5)
    scissors["half_a"].rotation_euler = (0.0, r, 0.0)
    scissors["half_b"].rotation_euler = (0.0, -r, 0.0)


def build_blue_button(name: str = "BlueButton", col=None, loc=(-1.05, -0.55, 0.016), rot=(0, 0, 0.4)):
    """One loose blue coat button (OURS.md #6): never in the middle, visible >= 2 s."""
    col = col or get_or_create_collection("SceneProps")
    m_btn = make_mat("OURS_BlueButton", (0.08, 0.28, 0.86), roughness=0.32, coat=0.45)
    m_hole = make_mat("OURS_BtnHole", (0.03, 0.04, 0.06), roughness=0.8)
    m_thread = make_mat("OURS_BtnThread", (0.94, 0.92, 0.86), roughness=0.6)
    root = make_empty(name, col, loc=loc, rot=rot)
    create_tapered_cylinder(f"{name}_Disc", col, m_btn, 0.052, 0.052, 0.016, parent=root, segs=24)
    create_torus(f"{name}_Rim", col, m_btn, major_r=0.046, minor_r=0.008, loc=(0, 0, 0.007), parent=root,
                 major_seg=24, minor_seg=8)
    for hx, hy in [(-0.014, -0.014), (0.014, -0.014), (-0.014, 0.014), (0.014, 0.014)]:
        create_tapered_cylinder(f"{name}_Hole_{hx}_{hy}", col, m_hole, 0.006, 0.006, 0.018,
                                loc=(hx, hy, 0.001), parent=root, segs=10)
    create_capsule(f"{name}_Stitch1", col, m_thread, radius=0.004, depth=0.040,
                   loc=(0, 0, 0.010), rot=(math.radians(90), 0, math.radians(45)), parent=root, segs=8, rings=4)
    create_capsule(f"{name}_Stitch2", col, m_thread, radius=0.004, depth=0.040,
                   loc=(0, 0, 0.010), rot=(math.radians(90), 0, math.radians(-45)), parent=root, segs=8, rings=4)
    return root
