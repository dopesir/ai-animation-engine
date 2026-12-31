"""Reusable 2D hand-drawn face system for 3D characters.

Generates sharp, ink-outlined 2D facial sprites (eyes open/closed/blink, brows,
5 mouth shapes) matched to the 2D Paper Theatre channel precision, conforms them
cleanly onto 3D heads with zero z-fighting, and drives Blender Armature +
mouth_box telemetry for shared/acting_check.py.
"""
from __future__ import annotations

import math
import os
import bpy
import bmesh
from mathutils import Vector

from shorts_characters import get_or_create_collection, link_obj, make_empty

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures", "drawn_faces")
FACE_SPECS = [
    "walter_eye_open", "slick_eye_open", "eye_closed_proud", "eye_blink",
    "walter_brow", "slick_brow",
    "mouth_0_closed", "mouth_1_smirk", "mouth_2_small", "mouth_3_mid", "mouth_4_wide",
    "cheek_blush",
]


def ensure_drawn_face_textures(force: bool = False) -> dict[str, str]:
    """Return paths to crisp 512x512 RGBA 2D ink-drawn face sprites (generating via mix_sprites if needed)."""
    paths = {k: os.path.join(TEX_DIR, f"{k}.png") for k in FACE_SPECS}
    if not force and all(os.path.isfile(p) for p in paths.values()):
        return paths
    import mix_sprites
    return mix_sprites.ensure_drawn_face_textures(force=force)


def _make_sprite_mat(name: str, image_path: str, roughness: float = 0.85, emit_boost: float = 0.12):
    """Alpha-blended crisp 2D sprite material that responds to scene lighting cleanly."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(image_path, check_existing=True)
    tex.extension = "CLIP"

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12
    if emit_boost > 0.0 and "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_boost
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _create_curved_patch(name: str, col, mat, width: float, height: float,
                         curve_rx: float, curve_rz: float, parent=None,
                         loc=(0, 0, 0), rot=(0, 0, 0), mirror_x: bool = False):
    """Create a 12x8 UV patch curved along an ellipsoid so 2D drawings hug the 3D head cleanly."""
    bm = bmesh.new()
    nx, nz = 12, 8
    verts = []
    for iz in range(nz + 1):
        v = iz / nz
        z = (v - 0.5) * height
        row = []
        for ix in range(nx + 1):
            u = ix / nx
            x = (u - 0.5) * width
            # Gentle spherical wrap curving back (+Y) away from center
            dy = ((x / max(0.08, curve_rx)) ** 2) * 0.075 + ((z / max(0.08, curve_rz)) ** 2) * 0.045
            row.append(bm.verts.new((x, dy, z)))
        verts.append(row)
    uvl = bm.loops.layers.uv.new("UVMap")
    for iz in range(nz):
        for ix in range(nx):
            f = bm.faces.new((verts[iz][ix], verts[iz][ix + 1], verts[iz + 1][ix + 1], verts[iz + 1][ix]))
            uvs = [
                (ix / nx, iz / nz),
                ((ix + 1) / nx, iz / nz),
                ((ix + 1) / nx, (iz + 1) / nz),
                (ix / nx, (iz + 1) / nz),
            ]
            if mirror_x:
                uvs = [(1.0 - uu, vv) for (uu, vv) in uvs]
            for lp, uv in zip(f.loops, uvs):
                lp[uvl].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    obj.location = loc
    obj.rotation_euler = rot
    obj.visible_shadow = False
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


# Head shapes in head space: (centre, radii). Same numbers as the skull, chin, hair and hat rim in shorts_characters.py.
HEAD_SHAPES = {
    "walter": [((0, 0, 0.02), (0.364, 0.336, 0.35))],
    "scammer": [((0, 0, 0.02), (0.282, 0.282, 0.336)), ((0, -0.08, -0.21), (0.133, 0.119, 0.129)),
                ((0, 0.04, 0.268), (0.289, 0.301, 0.212))],
}


def head_front_y(kind: str, x: float, z: float) -> float:
    """How far to the front (-Y) the head reaches at this place."""
    best = 0.0
    for (cx, cy, cz), (rx, ry, rz) in HEAD_SHAPES["walter" if kind == "walter" else "scammer"]:
        k = 1.0 - ((x - cx) / rx) ** 2 - ((z - cz) / rz) ** 2
        if k > 0.0:
            best = min(best, cy - ry * math.sqrt(k))
    return best


def _in_head(obj, head):
    """Matrix from the patch to the head, without needing a scene update."""
    m = obj.matrix_basis.copy()
    p = obj.parent
    while p is not None and p != head:
        m = p.matrix_basis @ m
        p = p.parent
    return m


def _hug(obj, head, kind: str, gap: float):
    """Lay a drawn patch on the head, so nothing floats beside the face when the head turns."""
    m = _in_head(obj, head)
    back = m.inverted()
    for v in obj.data.vertices:
        p = m @ v.co
        p.y = head_front_y(kind, p.x, p.z) - gap
        v.co = back @ p
    obj.data.update()


def head_faults(char: dict) -> list:
    """Measured on the real shapes: does every drawn part lie on the head, do the glasses reach the ears, is no ear near an eye?"""
    from mathutils.bvhtree import BVHTree
    head, name, faults = char["head"], char["name"], []
    parts = {o.name[len(name) + 1:]: o for o in char["collection"].all_objects if o.type == "MESH" and o.name.startswith(name + "_")}

    def pts(o):
        m = _in_head(o, head)
        return [m @ v.co for v in o.data.vertices]

    solid = [parts[k] for k in ("Skull", "Chin", "HairCap", "Nose") if k in parts]
    trees = [BVHTree.FromPolygons(pts(o), [tuple(p.vertices) for p in o.data.polygons]) for o in solid]
    ears = [p for k, o in parts.items() if k in ("Ear_L", "Ear_R") for p in pts(o)]
    if len([k for k in parts if k in ("Ear_L", "Ear_R")]) != 2:
        faults.append("not two ears")
    if len([k for k in parts if k in ("EarIn_L", "EarIn_R")]) != 2:
        faults.append("missing inner ear detail (side-view ear blends into head)")
    for k, o in parts.items():
        if k.startswith(("DEye", "DBrow", "DMouth", "DBlush")):
            off = max(min(t.find_nearest(p)[3] for t in trees) for p in pts(o))
            if off > 0.03:
                faults.append(f"{k} floats {off * 100:.0f} cm off the face")
        if k.startswith("DEye") and ears and min((p - q).length for p in pts(o) for q in ears) < 0.05:
            faults.append(f"{k} touches an ear")
        if k.startswith(("ShadeFrame_", "LensRim_")) and not o.hide_render and len(o.data.vertices) > 0:
            near = min(min(t.find_nearest(p)[3] for t in trees) for p in pts(o))
            if near > 0.035:
                faults.append(f"{k} floats {near * 100:.1f} cm forward off the head/nose")
        if k.startswith("Temple_") and ears and not o.hide_render and len(o.data.vertices) > 0:
            seen = [p for p in pts(o) if all((p - t.find_nearest(p)[0]).dot(t.find_nearest(p)[1]) > 0 for t in trees)]  # not inside the head
            gap = min(((p - q).length for p in seen for q in ears), default=1.0)
            if gap > 0.04:
                faults.append(f"{k}: the glasses end {gap * 100:.0f} cm before the ear")
    vis_frames = [k for k, o in parts.items() if k.startswith(("ShadeFrame_", "LensRim_")) and not o.hide_render and len(o.data.vertices) > 0]
    if vis_frames:
        for ttag in ("Temple_L", "Temple_R"):
            to = parts.get(ttag)
            if to is None or to.hide_render or len(to.data.vertices) == 0:
                faults.append(f"glasses missing visible {ttag} reaching the ear")
    return faults


def _gone(obj):
    """Away for good: the shape itself is taken out. A scene that shows a whole figure again (set_vis, set_char_visible) used to bring the
    old 3D eyes and Slick's sunglasses back, floating in front of the drawn face (found 28 Dec 2026)."""
    if obj is not None and obj.type == "MESH":
        obj.data = bpy.data.meshes.get("Gone") or bpy.data.meshes.new("Gone")
    _hide_obj(obj, True)


def _hide_obj(obj, hidden: bool = True):
    obj.hide_render = hidden
    obj.hide_viewport = hidden


def attach_drawn_face(char: dict, roughness: float = 0.85, emit_boost: float = 0.14):
    """Replace 3D sphere eyes/mouth/brows on Walter or Slick with crisp 2D drawn-face patches."""
    paths = ensure_drawn_face_textures()
    col = char["collection"]
    name = char["name"]
    head = char["head"]
    kind = char["kind"]
    is_w = kind == "walter"
    sprite_who = "walter" if is_w else "slick"

    # Hide original 3D eyes, brows, and 3D mouth tubes (keep glasses/shades/mustache/nose!)
    for tag in ("L", "R"):
        e = char["eyes"][tag]
        for part in ("socket", "gaze", "pupil", "upper_lid", "lower_lid"):
            _gone(e[part])
        for ch in e["socket"].children_recursive:
            _gone(ch)
        for ch in char["brows"][tag].children_recursive:
            _gone(ch)
    for mpart in ("cavity", "teeth", "tongue", "smile"):
        _gone(char["mouth"][mpart])
    for ch_obj in char.get("cheeks") or []:
        _gone(ch_obj)

    # Skull front surface Y offset at eye/mouth height
    rx = 0.35 if is_w else 0.285
    rz = 0.35 if is_w else 0.335
    eye_y = -0.346 if is_w else -0.286
    eye_x = 0.125 if is_w else 0.106
    eye_z = 0.072 if is_w else 0.082
    brow_y = -0.326 if is_w else -0.268
    brow_z = 0.195 if is_w else 0.185
    mouth_y = -0.338 if is_w else -0.282
    mouth_z = -0.148 if is_w else -0.118

    if not is_w and char.get("glasses"):
        # Hide sunglasses so Slick's drawn eyes (closed or open) read with 2D precision
        _gone(char["glasses"])
        for ch in char["glasses"].children_recursive:
            _gone(ch)

    drawn_eyes = {}
    drawn_brows = {}
    for side, tag in [(-1, "L"), (1, "R")]:
        epiv = make_empty(f"{name}_DrawnEye_{tag}", col, parent=head, loc=(side * eye_x, eye_y, eye_z),
                          rot=(0.0, 0.0, 0.0))
        m_open = _make_sprite_mat(f"{sprite_who}_EyeOpenMat", paths[f"{sprite_who}_eye_open"], roughness, emit_boost)
        m_closed = _make_sprite_mat("DF_EyeClosedMat", paths["eye_closed_proud"], roughness, emit_boost)
        m_blink = _make_sprite_mat("DF_EyeBlinkMat", paths["eye_blink"], roughness, emit_boost)
        w_e, h_e = (0.175, 0.175) if is_w else (0.160, 0.160)
        p_open = _create_curved_patch(f"{name}_DEyeOpen_{tag}", col, m_open, w_e, h_e, rx, rz, parent=epiv)
        p_closed = _create_curved_patch(f"{name}_DEyeClosed_{tag}", col, m_closed, w_e, h_e, rx, rz, parent=epiv)
        p_blink = _create_curved_patch(f"{name}_DEyeBlink_{tag}", col, m_blink, w_e, h_e, rx, rz, parent=epiv)
        _hide_obj(p_closed, True)
        _hide_obj(p_blink, True)
        drawn_eyes[tag] = {"pivot": epiv, "open": p_open, "closed": p_closed, "blink": p_blink}

        bpiv = make_empty(f"{name}_DrawnBrow_{tag}", col, parent=head, loc=(side * eye_x, brow_y, brow_z),
                          rot=(0.0, 0.0, 0.0))
        m_brow = _make_sprite_mat(f"{sprite_who}_BrowMat", paths[f"{sprite_who}_brow"], roughness, emit_boost * 0.5)
        b_patch = _create_curved_patch(f"{name}_DBrow_{tag}", col, m_brow, 0.165, 0.085, rx, rz,
                                       parent=bpiv, mirror_x=(side == 1))
        drawn_brows[tag] = {"pivot": bpiv, "patch": b_patch, "base_z": brow_z}

    mpiv = make_empty(f"{name}_DrawnMouth", col, parent=head, loc=(0.0, mouth_y, mouth_z))
    mouth_variants = {}
    mw, mh = (0.195, 0.140) if is_w else (0.215, 0.150)
    for idx, mkey in enumerate(["mouth_0_closed", "mouth_1_smirk", "mouth_2_small", "mouth_3_mid", "mouth_4_wide"]):
        mm = _make_sprite_mat(f"DF_{mkey}", paths[mkey], roughness, emit_boost)
        po = _create_curved_patch(f"{name}_DMouth_{idx}", col, mm, mw, mh, rx, rz, parent=mpiv)
        _hide_obj(po, idx != 0)
        mouth_variants[idx] = po

    # Soft drawn cheek blushes
    m_blush = _make_sprite_mat("DF_Blush", paths["cheek_blush"], roughness, 0.0)
    for side, tag in [(-1, "L"), (1, "R")]:
        _create_curved_patch(f"{name}_DBlush_{tag}", col, m_blush, 0.14, 0.10, rx, rz,
                             parent=head, loc=(side * (0.215 if is_w else 0.165), eye_y + 0.032, -0.055),
                             rot=(0, 0, 0))

    for ob in col.all_objects:  # blush lowest, then mouth, eyes, brows
        for tag, gap in (("_DBlush_", 0.007), ("_DMouth_", 0.016), ("_DEye", 0.011), ("_DBrow_", 0.018)):
            if ob.name.startswith(name + tag):
                _hug(ob, head, kind, gap)

    char["drawn_face"] = {
        "eyes": drawn_eyes,
        "brows": drawn_brows,
        "mouth_pivot": mpiv,
        "mouths": mouth_variants,
        "mouth_w": mw,
        "mouth_h": mh,
    }
    faults = head_faults(char)
    if faults:  # stop before anything is rendered
        raise RuntimeError(f"{name}: the head is built wrong: " + "; ".join(faults))
    return char["drawn_face"]


def drive_drawn_face(char: dict, talk: float = 0.0, expr: str = "happy",
                     blink: float = 0.0, eyes_closed: bool = False):
    """Drive drawn 2D eyes, brows, mouth sprites, and armature jaw bone."""
    df = char.get("drawn_face")
    if df is None:
        return
    t = max(0.0, min(1.0, float(talk)))
    is_blink = blink > 0.5

    for tag in ("L", "R"):
        e = df["eyes"][tag]
        _hide_obj(e["open"], is_blink or eyes_closed)
        _hide_obj(e["closed"], not eyes_closed or is_blink)
        _hide_obj(e["blink"], not is_blink)

        b = df["brows"][tag]
        dz = 0.015 if expr in ("shock", "smug") else (-0.012 if expr == "determined" else 0.0)
        tilt = (-12 if tag == "L" else 12) if expr == "determined" else (8 if expr == "smug" and tag == "R" else 0)
        b["pivot"].location.z = b["base_z"] + dz
        b["pivot"].rotation_euler.y = math.radians(tilt)

    # Pick mouth sprite index (0..4)
    if t < 0.08:
        active_idx = 1 if expr == "smug" else 0
    elif t < 0.34:
        active_idx = 2
    elif t < 0.68:
        active_idx = 3
    else:
        active_idx = 4

    for idx, obj in df["mouths"].items():
        _hide_obj(obj, idx != active_idx)
    df["mouth_pivot"].scale = (1.0 + t * 0.10, 1.0, 1.0 + t * 0.22)

    if "armature" in char:
        pb_jaw = char["armature"].pose.bones["jaw"]
        pb_jaw.rotation_mode = "XYZ"
        pb_jaw.rotation_euler = (t * 0.45, 0.0, 0.0)
        # Keep existing mouth pivot aligned so bone jaw head tracks drawn mouth center
        char["mouth"]["pivot"].location = df["mouth_pivot"].location.copy()


def set_hand_pinch(hand_pivot, pinch_deg: float = 52.0):
    """Pinch thumb + index finger cleanly onto a thin card while curling remaining 3 fingers."""
    knuckles = hand_pivot.get("finger_knuckles", [])
    for idx, kname in enumerate(knuckles):
        k = bpy.data.objects.get(kname)
        if k is not None:
            # Index finger (idx 0) pinches lightly; remaining fingers curl further back
            k.rotation_euler.x = math.radians(-(pinch_deg if idx == 0 else pinch_deg + 24.0))
    tname = hand_pivot.get("thumb_piv")
    if tname:
        tp = bpy.data.objects.get(tname)
        if tp is not None:
            tp.rotation_euler.x = math.radians(16.0 - pinch_deg * 0.65)
            tp.rotation_euler.y = math.radians(-hand_pivot.get("side", 1) * 42.0)      # across the palm, to the index finger
