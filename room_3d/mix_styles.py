"""Reusable style-mix builders (Mix A Felt, Mix B Ink+Light, Mix C Matte Toy)
and one story hero props.

Palette strictly capped at 5 main colours:
  1. Warm Cream / Parchment  (0.93, 0.87, 0.74)
  2. Deep Teal / Slate       (0.08, 0.34, 0.38)
  3. Rich Gold / Mustard     (0.92, 0.64, 0.10)
  4. Warm Plum / Terracotta  (0.38, 0.08, 0.28) / (0.68, 0.24, 0.14)
  5. Crimson Red Thread      (0.62, 0.01, 0.01) -> glowing wool clue
"""
from __future__ import annotations

import math
import os
import random
import bpy
import bmesh
from mathutils import Vector

from shorts_characters import (
    get_or_create_collection, link_obj, make_empty, make_mat,
    create_bevel_box, create_uv_sphere, create_capsule, create_torus,
    create_tapered_cylinder, set_smooth, _create_uv_quad, make_image_mat,
)

PALETTE = {
    "cream":      (0.92, 0.85, 0.70),
    "teal":       (0.035, 0.23, 0.27),
    "teal_dark":  (0.020, 0.14, 0.18),
    "gold":       (0.92, 0.64, 0.10),
    "gold_dark":  (0.68, 0.42, 0.06),
    "plum":       (0.22, 0.035, 0.24),
    "plum_dark":  (0.13, 0.020, 0.15),
    "terra":      (0.28, 0.14, 0.08),
    "red":        (0.62, 0.01, 0.01),
    "ink":        (0.03, 0.02, 0.02),
}

PROP_TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures", "mix_props")


def ensure_gift_card_texture() -> str:
    """Return path to plain $500 gift card texture (generating via mix_sprites if needed)."""
    out_p = os.path.join(PROP_TEX_DIR, "plain_gift_card_500.png")
    if os.path.isfile(out_p):
        return out_p
    import mix_sprites
    return mix_sprites.ensure_gift_card_texture()


# ---------------------------------------------------------------------------
# Hero Props one story
# ---------------------------------------------------------------------------

def build_coin_mountain(name: str = "CoinMountain", col=None, loc=(0.35, 0.55, 0.0),
                        height: float = 1.62, base_r: float = 1.25, felt_mode: bool = False):
    """Build a house-sized mountain of gold coins (sculpted core + ~220 beveled 3D coins)."""
    col = col or get_or_create_collection("SceneProps")
    root = make_empty(name, col, loc=loc)

    if felt_mode:
        m_gold_a = make_mat("Coin_FeltGoldA", (0.86, 0.52, 0.06), roughness=0.88, sheen=0.75, bump_scale=65.0, bump_strength=0.26)
        m_gold_b = make_mat("Coin_FeltGoldB", (0.72, 0.40, 0.04), roughness=0.90, sheen=0.70, bump_scale=65.0, bump_strength=0.26)
        m_core = make_mat("Coin_FeltCore", (0.64, 0.36, 0.04), roughness=0.92, sheen=0.75, bump_scale=55.0, bump_strength=0.26)
    else:
        m_gold_a = make_mat("Coin_GoldA", (0.96, 0.68, 0.12), roughness=0.38, metallic=0.65, bump_scale=24.0, bump_strength=0.05)
        m_gold_b = make_mat("Coin_GoldB", (0.84, 0.54, 0.08), roughness=0.44, metallic=0.55, bump_scale=24.0, bump_strength=0.05)
        m_core = make_mat("Coin_Core", (0.74, 0.46, 0.06), roughness=0.65, metallic=0.25)

    # Tiered mound core so zero gaps show between coins
    bm_core = bmesh.new()
    bmesh.ops.create_cone(bm_core, cap_ends=True, cap_tris=False, segments=28,
                          radius1=base_r * 0.94, radius2=0.40, depth=height)
    for v in bm_core.verts:
        v.co.z += height * 0.5
        if v.co.z > height * 0.85:
            v.co.x *= 1.15
            v.co.y *= 1.05
    mesh_c = bpy.data.meshes.new(f"{name}_CoreMesh")
    bm_core.to_mesh(mesh_c)
    bm_core.free()
    set_smooth(mesh_c)
    core_obj = bpy.data.objects.new(f"{name}_Core", mesh_c)
    core_obj.data.materials.append(m_core)
    link_obj(core_obj, col)
    core_obj.parent = root

    # Single merged bmesh of ~260 stacked/overlapping beveled gold coins covering the slope + seat plateau
    rng = random.Random(42)
    bm = bmesh.new()
    coin_r = 0.135
    coin_h = 0.038

    def _add_coin(cx, cy, cz, rx, ry, rz, rad_s=1.0):
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=18,
            radius1=coin_r * rad_s, radius2=coin_r * rad_s, depth=coin_h,
        )
        verts = ret["verts"]
        from mathutils import Euler
        mat_rot = Euler((rx, ry, rz), "XYZ").to_matrix().to_4x4()
        for v in verts:
            if abs(v.co.z) > coin_h * 0.45 and (v.co.x ** 2 + v.co.y ** 2) > (coin_r * rad_s * 0.7) ** 2:
                v.co.z *= 1.15
            v.co = mat_rot @ v.co + Vector((cx, cy, cz))

    # Concentric shingled layers climbing up the mound (gently tilted flat-ish stacks, never spiky!)
    layers = 14
    for li in range(layers):
        u = li / (layers - 1)
        z_lvl = 0.04 + u * (height - 0.06)
        r_ring = base_r * (1.0 - u) + 0.44 * u
        n_coins = max(12, int(round(32 * (1.0 - 0.50 * u))))
        for ci in range(n_coins):
            ang = (2.0 * math.pi * ci / n_coins) + li * 0.34
            rr = max(0.20, r_ring + rng.uniform(-0.06, 0.06))
            cx = math.cos(ang) * rr
            cy = math.sin(ang) * rr * 0.90
            cz = z_lvl + rng.uniform(-0.025, 0.025)
            # Gentle shingle tilt outward along normal so coin faces show cleanly!
            tilt_x = math.sin(ang) * rng.uniform(0.08, 0.24)
            tilt_y = -math.cos(ang) * rng.uniform(0.08, 0.24)
            _add_coin(cx, cy, cz, tilt_x, tilt_y, ang, rad_s=rng.uniform(0.95, 1.14))

    # Extra foreground spill coins at base & flat seat cushion at top
    for si in range(36):
        ang = rng.uniform(-math.pi * 0.92, -math.pi * 0.08)
        rr = base_r + rng.uniform(0.04, 0.34)
        _add_coin(math.cos(ang) * rr, math.sin(ang) * rr * 0.86, 0.02 + rng.uniform(0.0, 0.03),
                  rng.uniform(-0.10, 0.10), rng.uniform(-0.10, 0.10), rng.uniform(0, 6.28), rad_s=rng.uniform(0.95, 1.15))

    for ti in range(22):
        ang = 2.0 * math.pi * ti / 22.0
        rr = rng.uniform(0.08, 0.42)
        _add_coin(math.cos(ang) * rr, math.sin(ang) * rr * 0.84, height + rng.uniform(-0.015, 0.015),
                  rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), ang, rad_s=1.02)

    mesh_coins = bpy.data.meshes.new(f"{name}_CoinsMesh")
    bm.to_mesh(mesh_coins)
    bm.free()
    set_smooth(mesh_coins)
    coins_obj = bpy.data.objects.new(f"{name}_Coins", mesh_coins)
    coins_obj.data.materials.append(m_gold_a)
    coins_obj.data.materials.append(m_gold_b)
    # Assign alternate coin material to roughly half the faces for subtle tone variation
    for idx, poly in enumerate(mesh_coins.polygons):
        if (idx // 20) % 2 == 1:
            poly.material_index = 1
    link_obj(coins_obj, col)
    coins_obj.parent = root
    return {"root": root, "core": core_obj, "coins": coins_obj, "top_z": height}


def build_gift_card(name: str = "GiftCard", col=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    """Plain $500 gift card with zero shop name or logo."""
    col = col or get_or_create_collection("SceneProps")
    tex_p = ensure_gift_card_texture()
    m_edge = make_mat("Prop_GiftEdge", PALETTE["teal"], roughness=0.65)
    m_face = make_image_mat("Prop_GiftFace", tex_p, roughness=0.55)
    root = make_empty(name, col, parent=parent, loc=loc, rot=rot)
    w, h, th = 0.28, 0.175, 0.014
    create_bevel_box(f"{name}_Body", col, m_edge, size=(w, th, h), bevel=0.004, parent=root)
    _create_uv_quad(f"{name}_Front", col, m_face, w * 0.96, h * 0.96,
                    loc=(0, -th * 0.52, 0), rot=(math.radians(90), 0, 0), parent=root)
    _create_uv_quad(f"{name}_Back", col, m_face, w * 0.96, h * 0.96,
                    loc=(0, th * 0.52, 0), rot=(math.radians(90), 0, math.radians(180)), parent=root)
    thread_port = make_empty(f"{name}_ThreadPort", col, parent=root, loc=(w * 0.36, 0.0, -h * 0.38))
    return {"root": root, "port": thread_port}


def build_hairbrush(name: str = "Hairbrush", col=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    """Chunky toy hairbrush for Slick to rap into like a microphone."""
    col = col or get_or_create_collection("SceneProps")
    m_wood = make_mat("Prop_BrushWood", PALETTE["terra"], roughness=0.55)
    m_pad = make_mat("Prop_BrushPad", PALETTE["teal_dark"], roughness=0.75)
    m_pin = make_mat("Prop_BrushPin", PALETTE["cream"], roughness=0.45)

    root = make_empty(name, col, parent=parent, loc=loc, rot=rot)
    create_capsule(f"{name}_Handle", col, m_wood, radius=0.030, depth=0.24, loc=(0, 0, 0.06), parent=root, segs=16)
    create_uv_sphere(f"{name}_Head", col, m_wood, radius=0.095, scale=(0.82, 0.34, 1.18),
                     loc=(0, 0, 0.24), parent=root, segs=20, rings=12)
    create_uv_sphere(f"{name}_Pad", col, m_pad, radius=0.080, scale=(0.76, 0.28, 1.06),
                     loc=(0, -0.022, 0.24), parent=root, segs=16, rings=10)
    for px in (-0.036, 0.0, 0.036):
        for pz in (0.18, 0.24, 0.30):
            create_capsule(f"{name}_Pin_{px:.2f}_{pz:.2f}", col, m_pin, radius=0.006, depth=0.038,
                           loc=(px, -0.044, pz), rot=(math.radians(90), 0, 0), parent=root, segs=8, rings=4)
    return root


def build_foreground_cafe_props(col, loc=(0.45, -1.10, 0.0)):
    """Foreground table corner, coffee cup, saucer, and satchel bag filling the lower third."""
    m_wood = make_mat("FG_TableWood", PALETTE["terra"], roughness=0.58)
    m_cloth = make_mat("FG_TableCloth", PALETTE["cream"], roughness=0.88, sheen=0.65)
    m_cup = make_mat("FG_CupCream", PALETTE["cream"], roughness=0.35)
    m_coffee = make_mat("FG_Coffee", (0.16, 0.08, 0.04), roughness=0.18)
    m_bag = make_mat("FG_SatchelTeal", PALETTE["teal"], roughness=0.82, sheen=0.50)
    m_strap = make_mat("FG_BagStrap", PALETTE["gold"], roughness=0.65)

    root = make_empty("FG_TableCorner", col, loc=loc)
    # Low foreground cafe bistro table edge in lower-right foreground (doesn't block Walter on the left!)
    create_bevel_box("FG_TableTop", col, m_wood, size=(0.95, 0.68, 0.065), bevel=0.022, loc=(0, 0, 0.34), parent=root)
    create_bevel_box("FG_TableCloth", col, m_cloth, size=(0.82, 0.56, 0.022), bevel=0.010, loc=(-0.03, -0.02, 0.380), parent=root)
    create_tapered_cylinder("FG_TableLeg", col, m_wood, 0.055, 0.045, 0.34, loc=(-0.22, -0.10, 0.17), parent=root, segs=16)

    # Ceramic cup + saucer on the foreground table
    create_tapered_cylinder("FG_Saucer", col, m_cup, 0.095, 0.125, 0.022, loc=(-0.18, -0.06, 0.402), parent=root, segs=22)
    create_tapered_cylinder("FG_Cup", col, m_cup, 0.058, 0.078, 0.11, loc=(-0.18, -0.06, 0.465), parent=root, segs=22)
    create_torus("FG_CupHdl", col, m_cup, 0.032, 0.011, loc=(-0.105, -0.06, 0.468), rot=(math.radians(90), 0, 0), parent=root)
    create_tapered_cylinder("FG_CoffeePool", col, m_coffee, 0.066, 0.066, 0.010, loc=(-0.18, -0.06, 0.514), parent=root, segs=18)

    # Stitched satchel / bag resting beside the table leg
    create_bevel_box("FG_BagBody", col, m_bag, size=(0.30, 0.18, 0.28), bevel=0.035,
                     loc=(0.12, -0.08, 0.14), rot=(0, 0, math.radians(-18)), parent=root)
    create_bevel_box("FG_BagFlap", col, m_strap, size=(0.28, 0.19, 0.09), bevel=0.022,
                     loc=(0.12, -0.08, 0.23), rot=(math.radians(8), 0, math.radians(-18)), parent=root)
    create_bevel_box("FG_BagBuckle", col, make_mat("FG_BuckleGold", PALETTE["gold"], roughness=0.4),
                     size=(0.055, 0.03, 0.045), bevel=0.008,
                     loc=(0.09, -0.175, 0.18), rot=(0, 0, math.radians(-18)), parent=root)
    return root


# ---------------------------------------------------------------------------
# Mix A: Felt and Needle + Drawn Faces (fast bump + soft fuzz sheen, zero hair particles)
# ---------------------------------------------------------------------------

def _convert_mat_to_felt(mat: bpy.types.Material):
    if not mat or not mat.use_nodes:
        return
    if any(k in mat.name for k in ("OURS_RedThread", "EyeOpenMat", "EyeClosedMat", "EyeBlinkMat", "BrowMat", "DF_", "Prop_GiftFace")):
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    if "Alpha" in bsdf.inputs and bsdf.inputs["Alpha"].default_value < 0.99:
        return
    # Keep metallic only on brass key/scissors/glasses; convert everything else to soft fuzzy felt!
    is_brass = any(k in mat.name for k in ("Brass", "Scissors", "Windup", "Buckle"))
    if is_brass:
        bsdf.inputs["Roughness"].default_value = 0.34
        return

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.16
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.90
    if "Sheen Roughness" in bsdf.inputs:
        bsdf.inputs["Sheen Roughness"].default_value = 0.44
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.08

    # Woven felt fiber bump (visible tactile wool weave + soft sheen)
    if not any(n.type == "BUMP" for n in nt.nodes):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = 55.0
        n1.inputs["Detail"].default_value = 6.0
        n1.inputs["Roughness"].default_value = 0.72
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.36
        bump.inputs["Distance"].default_value = 0.018
        nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
        nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def add_felt_seam_details(walter: dict, slick: dict, table_root, gift_card: dict):
    """Add visible sewn whipstitch seams & stitched cloth details for Mix A."""
    col = get_or_create_collection("FeltSeams")
    m_stitch = make_mat("Felt_StitchCream", PALETTE["cream"], roughness=0.88, sheen=0.7)
    m_stitch_gold = make_mat("Felt_StitchGold", PALETTE["gold"], roughness=0.86, sheen=0.65)
    m_stitch_dark = make_mat("Felt_StitchDark", (0.14, 0.10, 0.08), roughness=0.88)

    # 1. Running stitches along Walter's beanie rim & scarf & cardigan/jacket front
    for i in range(14):
        ang = math.radians(-85 + i * 13)
        sx = math.sin(ang) * 0.398
        sy = 0.01 - math.cos(ang) * 0.398
        create_capsule(f"W_BeanieStitch_{i}", col, m_stitch, radius=0.008, depth=0.032,
                       loc=(sx, sy, 0.232 - (sy - 0.01) * 0.176), rot=(0, math.radians(90), ang), parent=walter["head"], segs=8, rings=4)
    for i in range(6):
        create_capsule(f"W_CoatStitchL_{i}", col, m_stitch, radius=0.007, depth=0.036,
                       loc=(-0.055, -0.312, 0.10 + i * 0.068), rot=(math.radians(8), 0, 0), parent=walter["torso"], segs=8, rings=4)
        create_capsule(f"W_CoatStitchR_{i}", col, m_stitch, radius=0.007, depth=0.036,
                       loc=(0.055, -0.312, 0.10 + i * 0.068), rot=(math.radians(8), 0, 0), parent=walter["torso"], segs=8, rings=4)

    # 2. Running stitches on Slick's coat lapels, cuffs & hem
    for i in range(5):
        create_capsule(f"S_LapelStitchL_{i}", col, m_stitch_gold, radius=0.007, depth=0.030,
                       loc=(-0.095, -0.280, 0.38 + i * 0.045), rot=(math.radians(10), 0, math.radians(14)), parent=slick["torso"], segs=8, rings=4)
        create_capsule(f"S_LapelStitchR_{i}", col, m_stitch_gold, radius=0.007, depth=0.030,
                       loc=(0.095, -0.280, 0.38 + i * 0.045), rot=(math.radians(10), 0, math.radians(-14)), parent=slick["torso"], segs=8, rings=4)
    for i in range(12):
        ang = math.radians(-70 + i * 13)
        create_capsule(f"S_HemStitch_{i}", col, m_stitch_gold, radius=0.008, depth=0.038,
                       loc=(math.sin(ang) * 0.318, -math.cos(ang) * 0.318, -0.22),
                       rot=(0, math.radians(90), ang), parent=slick["torso"], segs=8, rings=4)

    # 3. Stitches around foreground tablecloth & gift card
    for i in range(10):
        tx = -0.40 + i * 0.082
        create_capsule(f"FG_ClothStitch_{i}", col, m_stitch_dark, radius=0.006, depth=0.034,
                       loc=(tx, -0.285, 0.388), rot=(0, math.radians(90), 0), parent=table_root, segs=8, rings=4)
    for i in range(6):
        gx = -0.11 + i * 0.044
        create_capsule(f"GC_Stitch_{i}", col, m_stitch, radius=0.003, depth=0.018,
                       loc=(gx, -0.010, 0.078), rot=(0, math.radians(90), 0), parent=gift_card["root"], segs=6, rings=4)


def apply_felt_style(walter: dict, slick: dict, table_root, gift_card: dict):
    """Apply Mix A (Felt & Needle + Drawn Faces) across all scene materials and seams."""
    for mat in list(bpy.data.materials):
        _convert_mat_to_felt(mat)
    add_felt_seam_details(walter, slick, table_root, gift_card)


# ---------------------------------------------------------------------------
# Mix B: Ink Lines + Real Light (EEVEE 2-tone cel shading + flipped-hull outlines)
# ---------------------------------------------------------------------------

def _convert_mat_to_two_tone(mat: bpy.types.Material):
    """Convert a Principled material to real-light 2-tone cel shading (EEVEE ShaderToRGB)."""
    if not mat or not mat.use_nodes:
        return
    # Keep red thread glowing real wool + keep drawn face sprites sharp + keep gift card text crisp
    if any(k in mat.name for k in ("OURS_RedThread", "EyeOpenMat", "EyeClosedMat", "EyeBlinkMat",
                                   "BrowMat", "DF_", "Prop_GiftFace", "InkOutline")):
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    if "Alpha" in bsdf.inputs and bsdf.inputs["Alpha"].default_value < 0.99:
        return
    # Keep bright glowing lamps as bright warm tone
    if "Emission Strength" in bsdf.inputs and bsdf.inputs["Emission Strength"].default_value > 1.0:
        return

    base = tuple(bsdf.inputs["Base Color"].default_value)
    lit = (min(1.0, base[0] * 1.12), min(1.0, base[1] * 1.12), min(1.0, base[2] * 1.12), 1.0)
    # Cool-tinted deep shadow tone (real cel shadow!)
    shad = (max(0.01, base[0] * 0.44), max(0.01, base[1] * 0.42), max(0.015, base[2] * 0.50), 1.0)

    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "LINEAR"
    ramp.color_ramp.elements[0].position = 0.16
    ramp.color_ramp.elements[0].color = shad
    ramp.color_ramp.elements[1].position = 0.21
    ramp.color_ramp.elements[1].color = lit
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0

    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])
    nt.links.new(s2rgb.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])


def _get_ink_outline_mat():
    name = "MixB_InkOutline"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (0.018, 0.012, 0.010, 1.0)
    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def apply_ink_toon_style(sc):
    """Apply Mix B (flipped-hull hand-drawn ink outlines + real-light 2-tone shading in EEVEE)."""
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 32
    sc.eevee.use_shadows = True
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = -0.10

    for mat in list(bpy.data.materials):
        _convert_mat_to_two_tone(mat)

    ink_mat = _get_ink_outline_mat()
    skip_tokens = ("DEye", "DBrow", "DMouth", "DBlush", "MainRedThread", "GiftCard_Front", "GiftCard_Back",
                   "PastryGlass", "SteamPuff", "Shadow", "CoinMountain_Core", "DH_BackWall", "DH_SidewalkBase")
    for obj in list(bpy.data.objects):
        if obj.type != "MESH":
            continue
        if any(tok in obj.name for tok in skip_tokens):
            continue
        if any(m.type == "SOLIDIFY" for m in obj.modifiers):
            continue
        # Ensure base material slots exist before adding outline slot at index 1
        if len(obj.data.materials) == 0:
            continue
        # Clean outline slot at end
        ink_idx = len(obj.data.materials)
        obj.data.materials.append(ink_mat)
        mod = obj.modifiers.new("InkHull", "SOLIDIFY")
        # Scale thickness slightly by object size so tiny fingers & large torsos both get crisp ink lines
        dim = max(obj.dimensions) if max(obj.dimensions) > 0.01 else 0.2
        if "CoinMountain_Coins" in obj.name:
            mod.thickness = -0.0038
        else:
            mod.thickness = -min(0.013, max(0.0045, dim * 0.016))
        mod.offset = -1.0
        mod.use_flip_normals = True
        mod.use_rim = False
        mod.material_offset = ink_idx
        mod.material_offset_rim = ink_idx


# ---------------------------------------------------------------------------
# Mix C: The Toys of Today + Drawn Faces (Matte material instead of plastic, <=5 colors)
# ---------------------------------------------------------------------------

def apply_matte_toy_style():
    """Apply Mix C (same toy models, matte clay/vinyl finish instead of shiny plastic, fewer colors)."""
    for mat in list(bpy.data.materials):
        if not mat or not mat.use_nodes:
            continue
        if any(k in mat.name for k in ("OURS_RedThread", "EyeOpenMat", "EyeClosedMat", "EyeBlinkMat", "BrowMat", "DF_", "Prop_GiftFace")):
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        if "Alpha" in bsdf.inputs and bsdf.inputs["Alpha"].default_value < 0.99:
            continue
        if "Emission Strength" in bsdf.inputs and bsdf.inputs["Emission Strength"].default_value > 1.0:
            continue
        is_brass = any(k in mat.name for k in ("Brass", "Scissors", "Windup", "Buckle", "Coin_"))
        if is_brass:
            bsdf.inputs["Roughness"].default_value = 0.42
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.0
        else:
            bsdf.inputs["Roughness"].default_value = 0.80
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.0
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.18
            if "Sheen Weight" in bsdf.inputs:
                bsdf.inputs["Sheen Weight"].default_value = 0.15


# ---------------------------------------------------------------------------
# Chosen "MIX" (A Felt + C Matte Toys & Real Metal + B Hit of Ink)
# ---------------------------------------------------------------------------

def create_beveled_coin_bmesh(bm, cx: float, cy: float, cz: float,
                              rx: float, ry: float, rz: float,
                              radius: float = 0.118, height: float = 0.036,
                              segs: int = 22) -> None:
    """Append a single whole round gold coin with raised rim & beveled edge into bm."""
    from mathutils import Euler
    mat_rot = Euler((rx, ry, rz), "XYZ").to_matrix().to_4x4()
    hh = height * 0.5
    rim_h = hh + 0.0045
    r_inner = radius * 0.78
    r_outer = radius * 0.94

    # Build top & bottom concentric rings + outer rim bevel
    rings = [
        (0.0, -hh * 0.85),       # 0: bottom center
        (r_inner, -hh * 0.85),   # 1: bottom inner face
        (r_outer, -rim_h),       # 2: bottom raised rim
        (radius, -hh * 0.65),    # 3: bottom outer bevel
        (radius, hh * 0.65),     # 4: top outer bevel
        (r_outer, rim_h),        # 5: top raised rim
        (r_inner, hh * 0.85),    # 6: top inner face
        (0.0, hh * 0.85),        # 7: top center
    ]
    bot_c = bm.verts.new(Vector((0, 0, rings[0][1])))
    top_c = bm.verts.new(Vector((0, 0, rings[7][1])))
    loop_verts = []
    for rr, zz in rings[1:7]:
        ring_v = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ring_v.append(bm.verts.new(Vector((rr * math.cos(a), rr * math.sin(a), zz))))
        loop_verts.append(ring_v)

    # Transform all new verts cleanly
    all_new = [bot_c, top_c] + [v for rv in loop_verts for v in rv]
    offset_v = Vector((cx, cy, cz))
    for v in all_new:
        v.co = mat_rot @ v.co + offset_v

    # Bottom fan & top fan
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((bot_c, loop_verts[0][sn], loop_verts[0][s]))
        bm.faces.new((top_c, loop_verts[5][s], loop_verts[5][sn]))
    # Connect adjacent rings
    for ri in range(len(loop_verts) - 1):
        r0, r1 = loop_verts[ri], loop_verts[ri + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))


def build_single_coin(name: str = "GoldCoin", col=None, loc=(0, 0, 0), rot=(0, 0, 0),
                      radius: float = 0.118, height: float = 0.036, parent=None):
    """Create an individual whole beveled metallic gold coin object for cascades/tumbling."""
    col = col or get_or_create_collection("SceneProps")
    m_gold = make_mat("Coin_MetalGoldA", (0.96, 0.72, 0.16), roughness=0.22, metallic=1.0, coat=0.25)
    bm = bmesh.new()
    create_beveled_coin_bmesh(bm, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, radius=radius, height=height, segs=22)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(m_gold)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def _coin_sample_points(c: Vector, axis_z: Vector, r: float, hh: float) -> list[Vector]:
    ref = Vector((1, 0, 0)) if abs(axis_z.z) > 0.9 else Vector((0, 0, 1))
    t1 = axis_z.cross(ref).normalized()
    t2 = axis_z.cross(t1).normalized()
    pts = [c, c + axis_z * hh, c - axis_z * hh]
    for z_off in (-hh * 0.85, 0.0, hh * 0.85):
        for k in range(6):
            a = k * (math.pi / 3.0)
            pts.append(c + axis_z * z_off + (t1 * math.cos(a) + t2 * math.sin(a)) * (r * 0.96))
    return pts


def _pt_in_coin(p: Vector, c: Vector, axis_z: Vector, r: float, hh: float, pad: float = 0.002) -> bool:
    d = p - c
    dz = d.dot(axis_z)
    if abs(dz) >= hh + pad:
        return False
    perp = d - axis_z * dz
    return perp.length < (r + pad)


def build_coin_mountain_whole(name: str = "CoinMountain", col=None, loc=(0.34, 0.65, 0.0),
                              height: float = 1.72, base_r: float = 1.15, seed: int = 42):
    """Build a house-high mountain of whole, non-intersecting shiny gold coins.

    - Zero coins cut into each other (verified by 3D oriented-cylinder collision check).
    - Includes neat coin stacks, tilted leaning coins, standing/sliding edge coins,
      and a slightly pressed top plateau for Slick's boots.
    """
    from mathutils import Euler
    col = col or get_or_create_collection("SceneProps")
    root = make_empty(name, col, loc=loc)

    m_gold_a = make_mat("Coin_MetalGoldA", (0.96, 0.72, 0.16), roughness=0.22, metallic=1.0, coat=0.25)
    m_gold_b = make_mat("Coin_MetalGoldB", (0.86, 0.60, 0.12), roughness=0.28, metallic=1.0, coat=0.20)
    m_core = make_mat("Coin_MetalCore", (0.48, 0.30, 0.05), roughness=0.52, metallic=0.88)

    # Recessed inner core (kept inside the outer shell so it NEVER pokes through outer coins)
    core_h = height - 0.16
    core_r1 = base_r * 0.56
    core_r2 = 0.20
    bm_core = bmesh.new()
    bmesh.ops.create_cone(bm_core, cap_ends=True, cap_tris=False, segments=28,
                          radius1=core_r1, radius2=core_r2, depth=core_h)
    for v in bm_core.verts:
        v.co.z += core_h * 0.5
    mesh_c = bpy.data.meshes.new(f"{name}_CoreMesh")
    bm_core.to_mesh(mesh_c)
    bm_core.free()
    set_smooth(mesh_c)
    core_obj = bpy.data.objects.new(f"{name}_Core", mesh_c)
    core_obj.data.materials.append(m_core)
    link_obj(core_obj, col)
    core_obj.parent = root

    def _core_radius_at(z: float) -> float:
        if z < 0.0 or z > core_h:
            return 0.0
        u = z / core_h
        return core_r1 * (1.0 - u) + core_r2 * u

    rng = random.Random(seed)
    placed: list[tuple[Vector, Vector, float, float, list[Vector], tuple]] = []
    coin_r = 0.116
    coin_h = 0.036

    def _try_place(cx: float, cy: float, cz: float, rx: float, ry: float, rz: float,
                   rad_s: float = 1.0, mat_idx: int = 0) -> bool:
        r = coin_r * rad_s
        hh = coin_h * 0.5
        eul = Euler((rx, ry, rz), "XYZ")
        axis_z = (eul.to_matrix() @ Vector((0.0, 0.0, 1.0))).normalized()
        c = Vector((cx, cy, cz))
        pts = _coin_sample_points(c, axis_z, r, hh)
        for pt in pts:
            if pt.z < 0.008:
                return False
            cr = _core_radius_at(pt.z)
            if cr > 0.0 and math.hypot(pt.x, pt.y) < cr - 0.012:
                return False
        for oc, oax, orad, ohh, opts, _ in placed:
            if (c - oc).length > r + orad + hh + ohh + 0.005:
                continue
            if any(_pt_in_coin(pt, oc, oax, orad, ohh, pad=0.0018) for pt in pts):
                return False
            if any(_pt_in_coin(opt, c, axis_z, r, hh, pad=0.0018) for opt in opts):
                return False
            if abs(axis_z.dot(oax)) > 0.90 and abs((c - oc).dot(axis_z)) < (hh + ohh + 0.001):
                if (c - oc).length < (r + orad - 0.002):
                    return False
        placed.append((c, axis_z, r, hh, pts, (cx, cy, cz, rx, ry, rz, rad_s, mat_idx)))
        return True

    # 1. Pressed top plateau (dense flat coins under Slick's boots + raised outer rim!)
    plateau_z = height - 0.020
    # Center pressed coins directly under Slick's boots (pressed ~3.5 cm lower than outer rim)
    for bx, by in [(-0.125, -0.02), (0.125, -0.02), (0.0, 0.14), (0.0, -0.14)]:
        _try_place(bx, by, plateau_z - 0.032, rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), rng.uniform(0, 6.28), rad_s=1.02, mat_idx=0)
        _try_place(bx, by, plateau_z - 0.072, 0.0, 0.0, rng.uniform(0, 6.28), rad_s=1.04, mat_idx=1)
    for ti in range(14):
        ang = 2.0 * math.pi * ti / 14.0
        rr = 0.31
        _try_place(math.cos(ang) * rr, math.sin(ang) * rr * 0.88, plateau_z + rng.uniform(-0.004, 0.012),
                   math.sin(ang) * 0.06, -math.cos(ang) * 0.06, ang, rad_s=0.98, mat_idx=ti % 2)
        _try_place(math.cos(ang) * rr, math.sin(ang) * rr * 0.88, plateau_z - 0.042,
                   0.0, 0.0, ang, rad_s=0.98, mat_idx=(ti + 1) % 2)

    # 2. Inner + outer staggered concentric stacks (eliminates all bare-core gaps!)
    for shell_idx, (r_mul, stack_max, z_off) in enumerate([(0.68, 4, 0.020), (0.88, 3, 0.024)]):
        layers = 14
        for li in range(layers):
            u = li / (layers - 1)
            z_lvl = z_off + u * (height - 0.15)
            r_ring = base_r * r_mul * (1.0 - u) + (0.28 if shell_idx == 0 else 0.39) * u
            circumf = 2.0 * math.pi * r_ring
            n_stacks = max(7, int(circumf / (coin_r * 2.10)))
            for si in range(n_stacks):
                ang = (2.0 * math.pi * si / n_stacks) + (li % 2) * (math.pi / n_stacks) + shell_idx * 0.18
                sx = math.cos(ang) * r_ring
                sy = math.sin(ang) * r_ring * 0.90
                stack_k = rng.choice(range(2, stack_max + 1))
                for k in range(stack_k):
                    jx = sx + rng.uniform(-0.012, 0.012)
                    jy = sy + rng.uniform(-0.012, 0.012)
                    jz = z_lvl + k * (coin_h + 0.0025)
                    if jz > height - 0.05:
                        break
                    tilt_x = math.sin(ang) * rng.uniform(0.02, 0.12)
                    tilt_y = -math.cos(ang) * rng.uniform(0.02, 0.12)
                    _try_place(jx, jy, jz, tilt_x, tilt_y, ang + rng.uniform(-0.3, 0.3),
                               rad_s=rng.uniform(0.95, 1.05), mat_idx=(si + k + shell_idx) % 2)

    # 3. Dense front & side tilted/leaning coins covering the visible slopes
    for _ in range(720):
        u = rng.uniform(0.02, 0.90)
        z_lvl = 0.03 + u * (height - 0.15)
        ang = rng.uniform(-math.pi * 1.02, math.pi * 0.15)
        r_surf = (base_r * 0.86 * (1.0 - u) + 0.36 * u) + rng.uniform(-0.04, 0.16)
        cx = math.cos(ang) * r_surf
        cy = math.sin(ang) * r_surf * 0.90
        tilt = rng.uniform(0.14, 0.72)
        rx = math.sin(ang) * tilt + rng.uniform(-0.10, 0.10)
        ry = -math.cos(ang) * tilt + rng.uniform(-0.10, 0.10)
        _try_place(cx, cy, z_lvl, rx, ry, rng.uniform(0, 6.28), rad_s=rng.uniform(0.94, 1.06), mat_idx=rng.randint(0, 1))

    # 4. Foreground spill flat coins & standing/leaning coins on the rug around the mountain foot
    for _ in range(140):
        ang = rng.uniform(-math.pi * 0.95, -math.pi * 0.05)
        rr = base_r * 0.90 + rng.uniform(0.04, 0.36)
        cx = math.cos(ang) * rr
        cy = math.sin(ang) * rr * 0.88
        is_standing = rng.random() < 0.30
        if is_standing:
            lean = rng.uniform(math.radians(68), math.radians(88))
            _try_place(cx, cy, coin_r * math.sin(lean) + 0.015,
                       lean, 0.0, ang + rng.uniform(-0.6, 0.6),
                       rad_s=rng.uniform(0.96, 1.05), mat_idx=rng.randint(0, 1))
        else:
            _try_place(cx, cy, 0.028 + rng.uniform(0.0, 0.036),
                       rng.uniform(-0.10, 0.10), rng.uniform(-0.10, 0.10), rng.uniform(0, 6.28),
                       rad_s=rng.uniform(0.96, 1.06), mat_idx=rng.randint(0, 1))

    # Build the two clean non-intersecting coin meshes (Gold A & Gold B)
    bm_a, bm_b = bmesh.new(), bmesh.new()
    for _, _, _, _, _, (cx, cy, cz, rx, ry, rz, rad_s, mat_idx) in placed:
        target = bm_a if mat_idx == 0 else bm_b
        create_beveled_coin_bmesh(target, cx, cy, cz, rx, ry, rz, radius=coin_r * rad_s, height=coin_h, segs=22)

    objs_out = []
    for suffix, bm_part, mat in [("CoinsA", bm_a, m_gold_a), ("CoinsB", bm_b, m_gold_b)]:
        bmesh.ops.recalc_face_normals(bm_part, faces=bm_part.faces[:])
        msh = bpy.data.meshes.new(f"{name}_{suffix}Mesh")
        bm_part.to_mesh(msh)
        bm_part.free()
        set_smooth(msh)
        o = bpy.data.objects.new(f"{name}_{suffix}", msh)
        o.data.materials.append(mat)
        link_obj(o, col)
        o.parent = root
        objs_out.append(o)

    print(f"[COIN_MOUNTAIN_WHOLE] Placed {len(placed)} non-intersecting whole coins (height={height:.2f}m)")
    return {"root": root, "core": core_obj, "coins": objs_out, "top_z": plateau_z, "count": len(placed)}


def build_tiny_felt_house(name: str = "TinyHouse", col=None, loc=(1.10, -0.32, 0.015), rot_z: float = math.radians(-28)):
    """Tiny toy felt house next to the coin mountain (~0.43m tall, 4x shorter than mountain!)."""
    col = col or get_or_create_collection("SceneProps")
    m_wall = make_mat("TinyHouse_WallCream", PALETTE["cream"], roughness=0.90, sheen=0.85, bump_scale=65.0, bump_strength=0.35)
    m_roof = make_mat("TinyHouse_RoofPlum", PALETTE["plum"], roughness=0.90, sheen=0.85, bump_scale=65.0, bump_strength=0.35)
    m_door = make_mat("TinyHouse_DoorTeal", PALETTE["teal"], roughness=0.88, sheen=0.80, bump_scale=65.0, bump_strength=0.35)
    m_glow = make_mat("Room_WarmGlow", (1.0, 0.84, 0.46), roughness=0.2,
                      emission=(1.0, 0.80, 0.40), emission_strength=2.4)
    m_knob = make_mat("TinyHouse_BrassKnob", PALETTE["gold"], roughness=0.24, metallic=1.0)
    m_stitch = make_mat("Felt_StitchGold", PALETTE["gold"], roughness=0.86, sheen=0.65)

    root = make_empty(name, col, loc=loc, rot=(0, 0, rot_z))
    # Walls (0.38w x 0.30d x 0.24h)
    create_bevel_box(f"{name}_Walls", col, m_wall, size=(0.38, 0.30, 0.24), bevel=0.015, loc=(0, 0, 0.12), parent=root)
    # Exact triangular gable prism tucked cleanly beneath the roof slabs (zero poke-through!)
    bm_g = bmesh.new()
    gw, gd, gz0, gz1 = 0.172, 0.142, 0.232, 0.352
    v_fl = bm_g.verts.new((-gw, -gd, gz0))
    v_fr = bm_g.verts.new((gw, -gd, gz0))
    v_ft = bm_g.verts.new((0.0, -gd, gz1))
    v_bl = bm_g.verts.new((-gw, gd, gz0))
    v_br = bm_g.verts.new((gw, gd, gz0))
    v_bt = bm_g.verts.new((0.0, gd, gz1))
    bm_g.faces.new((v_fl, v_fr, v_ft))
    bm_g.faces.new((v_br, v_bl, v_bt))
    bm_g.faces.new((v_fl, v_ft, v_bt, v_bl))
    bm_g.faces.new((v_fr, v_br, v_bt, v_ft))
    bm_g.faces.new((v_bl, v_br, v_fr, v_fl))
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces[:])
    mg = bpy.data.meshes.new(f"{name}_GableMesh")
    bm_g.to_mesh(mg)
    bm_g.free()
    gobj = bpy.data.objects.new(f"{name}_Gable", mg)
    gobj.data.materials.append(m_wall)
    link_obj(gobj, col)
    gobj.parent = root
    for side in (-1, 1):
        create_bevel_box(f"{name}_Roof_{side}", col, m_roof, size=(0.30, 0.35, 0.036), bevel=0.010,
                         loc=(side * 0.115, 0, 0.328), rot=(0, math.radians(-side * 42), 0), parent=root)
    # Chimney
    create_bevel_box(f"{name}_Chimney", col, m_roof, size=(0.065, 0.065, 0.12), bevel=0.008,
                     loc=(0.11, 0.06, 0.39), parent=root)
    # Front teal door + brass doorknob
    create_bevel_box(f"{name}_Door", col, m_door, size=(0.095, 0.022, 0.155), bevel=0.008,
                     loc=(-0.06, -0.152, 0.082), parent=root)
    create_uv_sphere(f"{name}_DoorKnob", col, m_knob, radius=0.011, loc=(-0.028, -0.165, 0.082), parent=root, segs=12, rings=8)
    # Glowing front & side windows
    for wname, wloc, wrot in [
        ("WinFront", (0.095, -0.152, 0.145), (0, 0, 0)),
        ("WinSide", (-0.192, 0.0, 0.145), (0, 0, math.radians(90))),
    ]:
        create_bevel_box(f"{name}_{wname}Frame", col, m_roof, size=(0.092, 0.022, 0.092), bevel=0.006,
                         loc=wloc, rot=wrot, parent=root)
        create_bevel_box(f"{name}_{wname}Glow", col, m_glow, size=(0.068, 0.026, 0.068), bevel=0.004,
                         loc=wloc, rot=wrot, parent=root)
    # Chunky ridge stitches on the roof
    for i in range(5):
        cy = -0.12 + i * 0.06
        create_capsule(f"{name}_RidgeStitch_{i}", col, m_stitch, radius=0.006, depth=0.032,
                       loc=(0.0, cy, 0.428), rot=(math.radians(90), 0, 0), parent=root, segs=8, rings=4)
    return root


def build_room_story_dressing(col=None):
    """Add story details replacing blank wall/square: felt collage (coin+brush) & plain parcels."""
    col = col or get_or_create_collection("FiveColorCafe")
    m_cream = make_mat("Room_Cream", PALETTE["cream"], roughness=0.88, sheen=0.70)
    m_teal = make_mat("Room_Teal", PALETTE["teal"], roughness=0.86, sheen=0.75)
    m_plum = make_mat("Room_Plum", PALETTE["plum"], roughness=0.88, sheen=0.75)
    m_gold = make_mat("Room_ArtGold", PALETTE["gold"], roughness=0.25, metallic=0.95)
    m_kraft = make_mat("Parcels_Kraft", (0.58, 0.40, 0.24), roughness=0.84)
    m_tape = make_mat("Parcels_Tape", (0.76, 0.62, 0.40), roughness=0.65)

    # 1. Felt geometric collage inside Room_ArtFrame (loc=(1.18, 2.20, 2.38)):
    # Replace blank yellow square with cream felt mat + one gold coin circle + simple teal hairbrush silhouette
    art_root = make_empty("Room_StoryCollage", col, loc=(1.18, 2.18, 2.38))
    old_art = bpy.data.objects.get("Room_ArtIn")
    if old_art:
        old_art.hide_render = True
        old_art.hide_viewport = True
    create_bevel_box("Room_ArtBacking", col, m_cream, size=(0.66, 0.04, 0.48), bevel=0.008, loc=(0, 0.02, 0), parent=art_root)
    create_bevel_box("Room_ArtInset", col, m_plum, size=(0.56, 0.03, 0.38), bevel=0.006, loc=(0, 0.005, 0), parent=art_root)
    # Left motif: gold coin circle
    create_tapered_cylinder("Room_ArtCoin", col, m_gold, 0.11, 0.11, 0.03,
                            loc=(-0.13, -0.015, 0.0), rot=(math.radians(90), 0, 0), parent=art_root, segs=24)
    # Right motif: simple teal hairbrush silhouette (oval + handle)
    create_uv_sphere("Room_ArtBrushHead", col, m_teal, radius=0.082, scale=(0.78, 0.26, 1.05),
                     loc=(0.13, -0.015, 0.055), rot=(0, math.radians(-18), 0), parent=art_root, segs=18, rings=10)
    create_capsule("Room_ArtBrushHandle", col, m_teal, radius=0.024, depth=0.14,
                   loc=(0.10, -0.015, -0.075), rot=(0, math.radians(-18), 0), parent=art_root, segs=12, rings=6)

    # 2. Two plain unbranded brown shipping parcels in back-left corner (foreshadowing deliveries!)
    p_root = make_empty("Parcels_Stack", col, loc=(-1.72, 1.38, 0.0))
    create_bevel_box("Parcels_BotBox", col, m_kraft, size=(0.54, 0.40, 0.28), bevel=0.015,
                     loc=(0, 0, 0.14), rot=(0, 0, math.radians(14)), parent=p_root)
    create_bevel_box("Parcels_BotTape", col, m_tape, size=(0.55, 0.08, 0.29), bevel=0.004,
                     loc=(0, 0, 0.14), rot=(0, 0, math.radians(14)), parent=p_root)
    create_bevel_box("Parcels_TopBox", col, m_kraft, size=(0.38, 0.30, 0.20), bevel=0.012,
                     loc=(0.03, -0.02, 0.38), rot=(0, 0, math.radians(-22)), parent=p_root)
    create_bevel_box("Parcels_TopTape", col, m_tape, size=(0.39, 0.07, 0.21), bevel=0.004,
                     loc=(0.03, -0.02, 0.38), rot=(0, 0, math.radians(-22)), parent=p_root)

    return {"art": art_root, "parcels": p_root}


def build_lockbox(name: str = "TableLockbox", col=None, parent=None, loc=(0.08, 0.05, 0.392), rot_z: float = math.radians(-16)):
    """Small teal-and-purple wooden/felt lockbox with two shiny brass barrel hinges on back edge."""
    col = col or get_or_create_collection("SceneProps")
    m_body = make_mat("Lockbox_Teal", PALETTE["teal"], roughness=0.72)
    m_lid = make_mat("Lockbox_Plum", PALETTE["plum"], roughness=0.72)
    m_in = make_mat("Lockbox_DarkFelt", (0.04, 0.06, 0.08), roughness=0.92, sheen=0.7)
    m_brass = make_mat("Lockbox_BrassHinge", PALETTE["gold"], roughness=0.22, metallic=1.0)

    root = make_empty(name, col, parent=parent, loc=loc, rot=(0, 0, rot_z))
    w, d, h = 0.26, 0.19, 0.095
    wall = 0.018
    # Open hollow box walls + bottom + dark felt lining
    create_bevel_box(f"{name}_Bot", col, m_body, size=(w, d, 0.018), bevel=0.004, loc=(0, 0, 0.009), parent=root)
    create_bevel_box(f"{name}_Front", col, m_body, size=(w, wall, h), bevel=0.004, loc=(0, -d * 0.5 + wall * 0.5, h * 0.5), parent=root)
    create_bevel_box(f"{name}_Back", col, m_body, size=(w, wall, h), bevel=0.004, loc=(0, d * 0.5 - wall * 0.5, h * 0.5), parent=root)
    create_bevel_box(f"{name}_Left", col, m_body, size=(wall, d - wall, h), bevel=0.004, loc=(-w * 0.5 + wall * 0.5, 0, h * 0.5), parent=root)
    create_bevel_box(f"{name}_Right", col, m_body, size=(wall, d - wall, h), bevel=0.004, loc=(w * 0.5 - wall * 0.5, 0, h * 0.5), parent=root)
    create_bevel_box(f"{name}_InnerFelt", col, m_in, size=(w - wall * 2.1, d - wall * 2.1, 0.012), bevel=0.002, loc=(0, 0, 0.020), parent=root)
    # Front brass clasp plate
    create_bevel_box(f"{name}_Clasp", col, m_brass, size=(0.042, 0.014, 0.036), bevel=0.003, loc=(0, -d * 0.5 - 0.003, h - 0.010), parent=root)
    # Two shiny brass barrel hinges along back edge (+Y)
    for hx in (-0.072, 0.072):
        create_tapered_cylinder(f"{name}_Hinge_{hx:.2f}", col, m_brass, 0.011, 0.011, 0.042,
                                loc=(hx, d * 0.5 + 0.004, h), rot=(0, math.radians(90), 0), parent=root, segs=14)
    # Hinged purple lid pivoting around back hinge axis
    lid_piv = make_empty(f"{name}_LidPivot", col, parent=root, loc=(0, d * 0.5, h))
    create_bevel_box(f"{name}_Lid", col, m_lid, size=(w + 0.012, d + 0.012, 0.026), bevel=0.006,
                     loc=(0, -d * 0.5, 0.013), parent=lid_piv)
    return {"root": root, "lid": lid_piv}


def _resample_catmull(points: list[Vector], total_steps: int) -> list[Vector]:
    pts = [Vector(p) for p in points]
    if len(pts) < 2:
        return pts
    ext = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    segs = len(ext) - 3
    out = []
    for si in range(total_steps):
        u = si / max(1, total_steps - 1)
        f = min(segs - 1e-6, u * segs)
        i = int(f)
        t = f - i
        t2, t3 = t * t, t * t * t
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        pos = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                     + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
        out.append(pos)
    return out


def _build_twisted_wool_bmesh(ctrl_pts: list, steps: int = 76, strand_r: float = 0.0040,
                              twist_r: float = 0.0038, twists: float = 16.0, ring_segs: int = 7) -> bmesh.types.BMesh:
    spine = _resample_catmull([Vector(p) for p in ctrl_pts], steps)
    bm = bmesh.new()
    # Parallel-transport Bishop frame along spine (zero flip!)
    t0 = (spine[1] - spine[0]).normalized()
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    n_prev = t0.cross(ref).normalized()
    frames = []
    for i in range(len(spine)):
        if i == 0:
            tang = (spine[1] - spine[0]).normalized()
        elif i == len(spine) - 1:
            tang = (spine[-1] - spine[-2]).normalized()
        else:
            tang = (spine[i + 1] - spine[i - 1]).normalized()
        n = n_prev - tang * n_prev.dot(tang)
        if n.length < 1e-5:
            n = tang.cross(Vector((0, 1, 0))).normalized()
        else:
            n.normalize()
        b = tang.cross(n).normalized()
        n_prev = n
        frames.append((spine[i], tang, n, b))

    for strand_idx in (0, 1):
        phase = strand_idx * math.pi
        loops = []
        for i, (pos, tang, n, b) in enumerate(frames):
            u = i / max(1, len(frames) - 1)
            ang_h = u * twists * 2.0 * math.pi + phase
            center = pos + (n * math.cos(ang_h) + b * math.sin(ang_h)) * twist_r
            ring = []
            for j in range(ring_segs):
                aj = 2.0 * math.pi * j / ring_segs
                ring.append(bm.verts.new(center + (n * math.cos(aj) + b * math.sin(aj)) * strand_r))
            loops.append(ring)
        for i in range(len(loops) - 1):
            a, b_lp = loops[i], loops[i + 1]
            for j in range(ring_segs):
                jn = (j + 1) % ring_segs
                bm.faces.new((a[j], a[jn], b_lp[jn], b_lp[j]))
        bm.faces.new(loops[0][::-1])
        bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def build_twisted_wool_thread(name: str = "MainRedThread", col=None,
                              ctrl_pts: list | None = None,
                              strand_r: float = 0.0036, twist_r: float = 0.0040, twists: float = 18.0):
    """Build a thin two-strand twisted glowing red wool thread (about 1/3 hose width, casts shadow)."""
    col = col or get_or_create_collection("SceneProps")
    m_wool = make_mat(
        "OURS_RedThread", (0.64, 0.008, 0.008),
        roughness=0.92, sheen=0.45, bump_scale=75.0, bump_strength=0.28,
        emission=(0.82, 0.010, 0.010), emission_strength=0.40,
    )
    pts = ctrl_pts or [(0, 0, 0), (0.2, 0, 0.2), (0.4, 0, 0.6)]
    bm = _build_twisted_wool_bmesh(pts, steps=88, strand_r=strand_r, twist_r=twist_r, twists=twists, ring_segs=9)
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(m_wool)
    obj.visible_shadow = True
    link_obj(obj, col)
    return {"obj": obj, "strand_r": strand_r, "twist_r": twist_r, "twists": twists}


def update_twisted_wool_thread(thread_info: dict, ctrl_pts: list):
    """Rebuild the two-strand twisted wool geometry cleanly along new control points."""
    obj = thread_info["obj"]
    bm = _build_twisted_wool_bmesh(
        ctrl_pts,
        steps=88,
        strand_r=thread_info["strand_r"],
        twist_r=thread_info["twist_r"],
        twists=thread_info["twists"],
        ring_segs=9,
    )
    bm.to_mesh(obj.data)
    bm.free()
    set_smooth(obj.data)
    obj.data.update()


def _get_cycles_ink_mat():
    """Cycles-compatible thin backface-culled ink outline (invisible to shadows & bounce rays)."""
    name = "Mix_CyclesInk"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    lp = nt.nodes.new("ShaderNodeLightPath")
    sub = nt.nodes.new("ShaderNodeMath")
    sub.operation = "SUBTRACT"
    sub.inputs[0].default_value = 1.0
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    ink = nt.nodes.new("ShaderNodeEmission")
    ink.inputs["Color"].default_value = (0.015, 0.010, 0.009, 1.0)
    ink.inputs["Strength"].default_value = 1.0
    mix_sh = nt.nodes.new("ShaderNodeMixShader")

    nt.links.new(geom.outputs["Backfacing"], sub.inputs[1])
    nt.links.new(sub.outputs["Value"], mul.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], mul.inputs[1])
    nt.links.new(mul.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(ink.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def apply_mix_style(sc, walter: dict, slick: dict, table_root, gift_card: dict, tiny_house=None):
    """Apply the user-chosen 'MIX' style:
      - A (Felt & Needle): visible wool/felt weave bump, fuzzy sheen, chunky seam stitches on clothes/rug/walls/tiny house
      - C (Matte Toys & Real Metal): deep rich colours, warm lamp light; smooth matte skin/card/cup/brush/lockbox;
        gleaming metallic gold coins, key, scissors, hinges
      - B (A hit of ink): ONE thin dark outline ONLY around people, their hands, the $500 gift card, and the red thread;
        drawn faces stay; zero ink lines on coins, walls, window, rug, table, cup, lockbox, tiny house.
    """
    sc.cycles.transparent_max_bounces = max(8, getattr(sc.cycles, "transparent_max_bounces", 8))

    felt_tokens = (
        "W_Puffer", "W_Scarf", "W_Beanie", "W_Pants", "S_Coat", "S_Lapel",
        "S_Pants", "S_Tie", "S_Shirt", "Room_Rug", "Room_BackWall", "Room_LeftWall",
        "Room_BackWainscot", "Room_LeftWainscot", "Room_Tea", "Room_Cream", "Room_Teal",
        "Room_ArtBacking", "Room_ArtInset", "FG_TableCloth", "FG_Satchel",
        "TinyHouse_Wall", "TinyHouse_Roof", "TinyHouse_Door", "Lockbox_DarkFelt",
        "OURS_BlueButton", "Felt_Stitch",
    )
    metal_tokens = (
        "Coin_", "Brass", "Scissors", "Windup", "Buckle", "Hinge", "Clasp",
        "DoorKnob", "Room_ArtGold", "Room_LampShade", "S_Gold",
    )
    matte_tokens = (
        "Skin", "Blush", "Hair", "S_Glove", "W_Shoe", "S_Boot", "W_Zip",
        "Prop_Gift", "FG_Cup", "FG_Coffee", "FG_TableWood", "FG_BagStrap",
        "Prop_Brush", "Lockbox_Teal", "Lockbox_Plum", "Parcels_", "Room_PlumTimber",
    )

    for mat in list(bpy.data.materials):
        if not mat or not mat.use_nodes:
            continue
        if any(k in mat.name for k in ("EyeOpenMat", "EyeClosedMat", "EyeBlinkMat", "BrowMat", "DF_", "Mix_CyclesInk", "Room_WarmGlow", "OURS_RedThread")):
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        if "Alpha" in bsdf.inputs and bsdf.inputs["Alpha"].default_value < 0.99:
            continue
        if "Emission Strength" in bsdf.inputs and bsdf.inputs["Emission Strength"].default_value > 1.0:
            continue

        if any(tok in mat.name for tok in metal_tokens):
            bsdf.inputs["Metallic"].default_value = 1.0
            bsdf.inputs["Roughness"].default_value = 0.24 if "Coin" in mat.name else 0.22
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.22
            if "Sheen Weight" in bsdf.inputs:
                bsdf.inputs["Sheen Weight"].default_value = 0.0
        elif any(tok in mat.name for tok in felt_tokens):
            base_c = tuple(bsdf.inputs["Base Color"].default_value)
            bsdf.inputs["Metallic"].default_value = 0.0
            bsdf.inputs["Roughness"].default_value = 0.90
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.0
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.10
            # CRITICAL: tint sheen with cloth's own warm/saturated hue instead of white so deep colors never wash out milky!
            if "Sheen Weight" in bsdf.inputs:
                bsdf.inputs["Sheen Weight"].default_value = 0.42
            if "Sheen Roughness" in bsdf.inputs:
                bsdf.inputs["Sheen Roughness"].default_value = 0.45
            if "Sheen Tint" in bsdf.inputs:
                bsdf.inputs["Sheen Tint"].default_value = (min(1.0, base_c[0] * 1.45 + 0.06), min(1.0, base_c[1] * 1.45 + 0.06), min(1.0, base_c[2] * 1.45 + 0.06), 1.0)
            if "Subsurface Weight" in bsdf.inputs:
                bsdf.inputs["Subsurface Weight"].default_value = 0.0
            # Rich visible wool/felt weave bump at phone size
            if not any(n.type == "BUMP" for n in nt.nodes):
                tc = nt.nodes.new("ShaderNodeTexCoord")
                n1 = nt.nodes.new("ShaderNodeTexNoise")
                n1.inputs["Scale"].default_value = 42.0
                n1.inputs["Detail"].default_value = 7.0
                n1.inputs["Roughness"].default_value = 0.78
                bump = nt.nodes.new("ShaderNodeBump")
                bump.inputs["Strength"].default_value = 0.55
                bump.inputs["Distance"].default_value = 0.022
                nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
                nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
                nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        elif any(tok in mat.name for tok in matte_tokens):
            bsdf.inputs["Metallic"].default_value = 0.0
            bsdf.inputs["Roughness"].default_value = 0.72 if "Skin" not in mat.name else 0.64
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.0
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.16
            if "Sheen Weight" in bsdf.inputs:
                bsdf.inputs["Sheen Weight"].default_value = 0.04

    # Subtle thread-matched seam stitches on clothes hems/lapels/beanie ONLY (no bright white painted dashes!)
    col_s = get_or_create_collection("FeltSeams")
    m_st_teal = make_mat("Felt_StitchTeal", (0.86, 0.62, 0.18), roughness=0.88, sheen=0.35)
    m_st_plum = make_mat("Felt_StitchPlum", (0.86, 0.62, 0.18), roughness=0.88, sheen=0.35)
    m_st_beanie = make_mat("Felt_StitchBeanie", (0.64, 0.40, 0.06), roughness=0.88, sheen=0.35)
    for i in range(14):
        ang = math.radians(-85 + i * 13)
        create_capsule(f"W_BeanieStitch_{i}", col_s, m_st_beanie, radius=0.006, depth=0.026,
                       loc=(math.sin(ang) * 0.398, 0.01 - math.cos(ang) * 0.398, 0.232 + math.cos(ang) * 0.070),
                       rot=(0, math.radians(90), ang), parent=walter["head"], segs=8, rings=4)
    for i in range(5):
        create_capsule(f"S_LapelStitchL_{i}", col_s, m_st_plum, radius=0.0055, depth=0.026,
                       loc=(-0.095, -0.280, 0.38 + i * 0.045), rot=(math.radians(10), 0, math.radians(14)), parent=slick["torso"], segs=8, rings=4)
        create_capsule(f"S_LapelStitchR_{i}", col_s, m_st_plum, radius=0.0055, depth=0.026,
                       loc=(0.095, -0.280, 0.38 + i * 0.045), rot=(math.radians(10), 0, math.radians(-14)), parent=slick["torso"], segs=8, rings=4)
    for i in range(12):
        ang = math.radians(-70 + i * 13)
        create_capsule(f"S_HemStitch_{i}", col_s, m_st_plum, radius=0.0065, depth=0.032,
                       loc=(math.sin(ang) * 0.316, -math.cos(ang) * 0.316, -0.22),
                       rot=(0, math.radians(90), ang), parent=slick["torso"], segs=8, rings=4)

    # ONE thin dark ink line ONLY around people, hands, $500 gift card, and red thread (from B)
    ink_mat = _get_cycles_ink_mat()
    outline_skip = (
        "DEye", "DBrow", "DMouth", "DBlush", "EyeL_", "EyeR_", "Mouth", "Brow_",
        "Cheek_", "Glasses", "LensRim", "Bridge", "Temple", "Shade", "ScarfTail",
        "Zipper", "ZipPull", "Windup", "Key", "Btn_", "Buckle", "Stitch", "CrownMarker",
    )
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or obj.hide_render:
            continue
        is_person = obj.name.startswith("Walter_") or obj.name.startswith("Slick_")
        is_card = obj.name == "GiftCard_Body"
        is_thread = obj.name == "MainRedThread"
        if not (is_person or is_card or is_thread):
            continue
        if any(tok in obj.name for tok in outline_skip):
            continue
        if any(m.type == "SOLIDIFY" for m in obj.modifiers):
            continue
        if len(obj.data.materials) == 0:
            continue
        ink_idx = len(obj.data.materials)
        obj.data.materials.append(ink_mat)
        mod = obj.modifiers.new("MixInkHull", "SOLIDIFY")
        mod.use_even_offset = True
        dim = max(obj.dimensions) if max(obj.dimensions) > 0.01 else 0.2
        if is_thread:
            mod.thickness = -0.0011
        elif is_card:
            mod.thickness = -0.0026
        elif "_palm" in obj.name or "_f0" in obj.name or "_f1" in obj.name or "_f2" in obj.name or "_f3" in obj.name or "_thumb" in obj.name:
            mod.thickness = -0.0022
        else:
            mod.thickness = -min(0.0046, max(0.0022, dim * 0.0062))
        mod.offset = -1.0
        mod.use_flip_normals = True
        mod.use_rim = False
        mod.material_offset = ink_idx
        mod.material_offset_rim = ink_idx

