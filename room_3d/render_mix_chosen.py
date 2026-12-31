"""The room and the light of the doll's house look (style 2)."""
from __future__ import annotations

import math
import os
import sys
import time
import bpy
from mathutils import Vector

LIB = os.path.dirname(os.path.abspath(__file__))
if LIB not in sys.path:
    sys.path.insert(0, LIB)

from shorts_characters import (
    build_walter, build_scammer, set_pose, set_hand_grip,
    get_or_create_collection, make_empty, make_mat,
    create_bevel_box, create_uv_sphere, create_capsule, create_tapered_cylinder,
)
from shorts_sets import make_camera, aim_camera
from dolls_house_set import configure_cycles_optix, add_area_light, add_point_light
from dolls_house_rig import (
    attach_tracking_armature, eval_character_telemetry,
    build_golden_scissors, build_blue_button,
)
from drawn_face import attach_drawn_face, drive_drawn_face, set_hand_pinch
from mix_styles import (
    PALETTE, build_coin_mountain_whole, build_tiny_felt_house,
    build_room_story_dressing, build_lockbox, build_gift_card, build_hairbrush,
    build_foreground_cafe_props, build_twisted_wool_thread, update_twisted_wool_thread,
    apply_mix_style,
)

PROJ = os.path.dirname(os.path.abspath(__file__))
SCRATCH = (__import__("os").environ.get("ENGINE_WORK", "C:/engine_work") + "/mix_stills")
os.makedirs(SCRATCH, exist_ok=True)
W, H = 1080, 1920


def _recolor_five_palette():
    overrides = {
        "W_PufferCoral":   PALETTE["teal"],
        "W_ScarfCobalt":   PALETTE["cream"],
        "W_BeanieMustard": PALETTE["gold"],
        "W_ZipCream":      PALETTE["cream"],
        "W_Pants":         PALETTE["teal_dark"],
        "W_Shoe":          (0.10, 0.07, 0.06),
        "W_Hair":          (0.92, 0.90, 0.86),
        "S_CoatPlum":      PALETTE["plum"],
        "S_LapelDeep":     PALETTE["plum_dark"],
        "S_PantsTeal":     PALETTE["teal"],
        "S_TieCrimson":    PALETTE["gold"],
        "S_GloveLav":      PALETTE["cream"],
        "S_Boot":          (0.08, 0.06, 0.06),
        "S_HairIndigo":    (0.08, 0.06, 0.08),
        "OURS_BlueButton": PALETTE["teal"],
    }
    for mname, rgb in overrides.items():
        mat = bpy.data.materials.get(mname)
        if mat and mat.use_nodes:
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)


def build_mix_room():
    col = get_or_create_collection("FiveColorCafe")
    m_cream = make_mat("Room_Cream", PALETTE["cream"], roughness=0.88, sheen=0.70)
    m_teal = make_mat("Room_Teal", PALETTE["teal"], roughness=0.86, sheen=0.75)
    m_teal_dk = make_mat("Room_TealDark", PALETTE["teal_dark"], roughness=0.88, sheen=0.75)
    m_plum_dk = make_mat("Room_PlumTimber", PALETTE["plum_dark"], roughness=0.66)
    m_plum = make_mat("Room_Plum", PALETTE["plum"], roughness=0.86, sheen=0.75)
    m_gold = make_mat("Room_LampShade", PALETTE["gold"], roughness=0.25, metallic=0.95)
    m_glow = make_mat("Room_WarmGlow", (1.0, 0.84, 0.46), roughness=0.2,
                      emission=(1.0, 0.80, 0.40), emission_strength=2.6)

    create_bevel_box("Room_FloorBase", col, m_teal_dk, size=(12.0, 10.0, 0.24), bevel=0.02, loc=(0, 0.2, -0.12))
    for ix in range(-4, 5):
        for iy in range(-3, 3):
            if (ix + iy) % 2 == 0:
                create_bevel_box(f"Room_Tile_{ix}_{iy}", col, m_teal, size=(0.86, 0.86, 0.014),
                                 bevel=0.008, loc=(ix * 0.90, iy * 0.90, 0.004))
    create_uv_sphere("Room_RugOuter", col, m_plum, radius=1.0, scale=(1.75, 1.45, 0.016), loc=(0.05, 0.15, 0.010), segs=36, rings=10)
    create_uv_sphere("Room_RugInner", col, m_cream, radius=1.0, scale=(1.46, 1.18, 0.020), loc=(0.05, 0.15, 0.012), segs=36, rings=10)

    create_bevel_box("Room_BackWall", col, m_teal_dk, size=(9.4, 0.22, 5.8), bevel=0.02, loc=(0.0, 2.35, 2.90))
    create_bevel_box("Room_BackWainscot", col, m_cream, size=(9.4, 0.25, 1.15), bevel=0.02, loc=(0.0, 2.32, 0.575))
    create_bevel_box("Room_ChairRail", col, m_plum_dk, size=(9.4, 0.28, 0.09), bevel=0.015, loc=(0.0, 2.30, 1.16))
    create_bevel_box("Room_LeftWall", col, m_teal_dk, size=(0.24, 5.8, 5.8), bevel=0.02, loc=(-2.65, 0.4, 2.90))
    create_bevel_box("Room_LeftWainscot", col, m_cream, size=(0.27, 5.8, 1.15), bevel=0.02, loc=(-2.62, 0.4, 0.575))

    create_bevel_box("Room_TopBeam", col, m_plum_dk, size=(8.6, 0.30, 0.22), bevel=0.02, loc=(0.0, 2.08, 3.85))
    create_bevel_box("Room_PillarL", col, m_plum_dk, size=(0.24, 0.24, 3.85), bevel=0.02, loc=(-2.15, 2.08, 1.925))
    create_bevel_box("Room_PillarR", col, m_plum_dk, size=(0.24, 0.24, 3.85), bevel=0.02, loc=(2.15, 2.08, 1.925))

    wx, wz = -1.12, 2.45
    create_bevel_box("Room_WinGlow", col, m_glow, size=(1.15, 0.06, 1.25), bevel=0.01, loc=(wx, 2.22, wz))
    for fs, fl in [
        ((1.28, 0.10, 0.09), (wx, 2.18, wz + 0.65)),
        ((1.28, 0.10, 0.09), (wx, 2.18, wz - 0.65)),
        ((0.09, 0.10, 1.38), (wx - 0.60, 2.18, wz)),
        ((0.09, 0.10, 1.38), (wx + 0.60, 2.18, wz)),
        ((0.06, 0.08, 1.26), (wx, 2.18, wz)),
        ((1.16, 0.08, 0.06), (wx, 2.18, wz)),
    ]:
        create_bevel_box(f"Room_WinFrame_{fl[0]:.2f}_{fl[2]:.2f}", col, m_plum_dk, size=fs, bevel=0.01, loc=fl)

    # Framed wall picture (higher so mountain doesn't block it) + brass pendant lamp
    create_bevel_box("Room_ArtFrame", col, m_plum_dk, size=(0.82, 0.07, 0.64), bevel=0.015, loc=(1.18, 2.22, 2.48))
    create_bevel_box("Room_ArtIn", col, m_gold, size=(0.66, 0.08, 0.48), bevel=0.008, loc=(1.18, 2.20, 2.48))
    create_capsule("Room_LampCord", col, m_plum_dk, 0.014, 0.56, loc=(-0.10, 1.75, 3.55))
    create_tapered_cylinder("Room_LampShade", col, m_gold, 0.24, 0.09, 0.18, loc=(-0.10, 1.75, 3.22), segs=22)
    create_uv_sphere("Room_LampBulb", col, m_glow, 0.08, loc=(-0.10, 1.75, 3.12), segs=14, rings=10)

    dressing = build_room_story_dressing(col)
    # Align collage inside updated Room_ArtFrame Z=2.48
    dressing["art"].location = (1.18, 2.18, 2.48)
    return dressing


def setup_mix_lighting(sc):
    world = sc.world or bpy.data.worlds.new("MixWorld")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.24, 0.30, 0.38, 1.0)
    bg.inputs["Strength"].default_value = 0.48
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    lcol = get_or_create_collection("MixLights")
    add_area_light("Key_Warm", lcol, loc=(-2.8, -3.2, 4.0), rot_deg=(48, 0, -34),
                   energy=240.0, color=(1.0, 0.87, 0.64), size=1.4, shadow=True)
    add_area_light("Fill_Cool", lcol, loc=(3.2, -2.2, 2.8), rot_deg=(62, 0, 56),
                   energy=95.0, color=(0.68, 0.86, 1.0), size=2.4, shadow=False)
    add_area_light("Rim_Back", lcol, loc=(0.6, 2.6, 4.2), rot_deg=(56, 0, 168),
                   energy=125.0, color=(1.0, 0.88, 0.64), size=2.2, shadow=False)
    add_area_light("Fill_FrontBounce", lcol, loc=(-0.2, -4.2, 1.2), rot_deg=(82, 0, 0),
                   energy=42.0, color=(0.94, 0.94, 0.98), size=3.8, shadow=False)
    # Warm gold bounce off coin mountain onto Slick's jaw/coat
    add_area_light("Gold_CoinBounce", lcol, loc=(0.34, -0.4, 1.55), rot_deg=(125, 0, 0),
                   energy=40.0, color=(1.0, 0.78, 0.32), size=1.0, shadow=False)
    add_point_light("Prac_Lamp", lcol, loc=(-0.10, 1.75, 3.02), energy=80.0, color=(1.0, 0.80, 0.46), radius=0.18)


def attach_held_props_clean(walter: dict, slick: dict, props_col):
    """Attach Walter's $500 gift card (genuine thumb+index pinch on blank left margin)
    and Slick's hairbrush (fingers curled tightly around handle, bristles aimed at mouth).
    """
    # 1. Gift card: Walter's R hand is oriented so thumb presses front (-Y world) blank left strip,
    #    3 fingers curl behind (+Y world) the card, and GiftCard_Front faces -Y world upright!
    #    In that hand frame (hand_X=-Z_w, hand_Y=-Y_w, hand_Z=-X_w), card local +X (right) = hand -Z,
    #    card local +Z (up) = hand -X, card local -Y (front) = hand +Y.
    #    That is Euler (0, +90 deg, 180 deg) -> check: Rx(0)*Ry(90)*Rz(180):
    #      card_X (1,0,0) -> Rz(180)=(-1,0,0) -> Ry(90)=(0,0,1)? Wait: Rz(180)*(0,0,1)=(0,0,1), Ry(90)*(0,0,1)=(1,0,0).
    #    Instead set world orientation cleanly via Matrix right after pose!
    gift_card = build_gift_card(
        "GiftCard", props_col,
        loc=(0.0, 0.0, 0.0),
        rot=(0.0, 0.0, 0.0),
        parent=walter["arms"]["R"]["hand"],
    )
    gift_card["root"].scale = (1.62, 1.62, 1.62)

    # 2. Golden scissors tucked cleanly in Walter's front jacket pocket
    scissors = build_golden_scissors(
        "WalterScissors", props_col,
        loc=(-0.18, -0.315, 0.22),
        rot=(math.radians(65), math.radians(-15), math.radians(105)),
        parent=walter["torso"],
    )
    scissors["root"].scale = (1.15, 1.15, 1.15)

    # 3. Hairbrush: handle aligned along X axis right inside Slick's curled palm/fingers!
    hairbrush = build_hairbrush(
        "SlickHairbrush", props_col,
        loc=(0.0, -0.048, -0.096),
        rot=(0.0, math.radians(90), math.radians(-20)),
        parent=slick["arms"]["R"]["hand"],
    )
    hairbrush.scale = (1.02, 1.02, 1.02)
    return gift_card, scissors, hairbrush


def build_chosen_mix_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    configure_cycles_optix(sc, width=W, height=H, fps=30, samples=22)
    sc.view_settings.exposure = -0.12
    setup_mix_lighting(sc)

    build_mix_room()
    props = get_or_create_collection("SceneProps")

    # 1. House-high mountain of WHOLE non-intersecting gleaming metallic gold coins
    mountain = build_coin_mountain_whole(
        "CoinMountain", props, loc=(0.34, 0.65, 0.0), height=1.70, base_r=1.14, seed=42,
    )

    # 2. Tiny toy felt house at the right-front foot of the coin mountain (~0.43m tall -> ~4x shorter!)
    tiny_house = build_tiny_felt_house("TinyHouse", props, loc=(0.94, -0.52, 0.015), rot_z=math.radians(-24))

    # 3. Foreground table + teacup + satchel + brass-hinged lockbox + loose blue button
    fg_table = build_foreground_cafe_props(props, loc=(0.72, -1.72, 0.0))
    lockbox = build_lockbox("TableLockbox", props, parent=fg_table, loc=(0.04, 0.02, 0.392), rot_z=math.radians(-14))
    blue_button = build_blue_button("BlueButton", props, loc=(-0.68, -1.32, 0.020), rot=(0, 0, 0.45))
    blue_button.scale = (1.25, 1.25, 1.25)

    # 4. Hero characters:
    # Walter stands front-left; Slick stands ON TOP of the pressed coin plateau (both legs & boots visible!)
    walter = build_walter("Walter", outfit="jacket", loc=(-0.58, -0.54, 0.0), rot_z=0.0)
    walter["root"].scale = (0.82, 0.82, 0.82)
    slick = build_scammer("Slick", loc=(0.34, 0.60, mountain["top_z"] - 0.025), rot_z=0.0)
    slick["root"].scale = (0.84, 0.84, 0.84)

    _recolor_five_palette()

    attach_tracking_armature(walter)
    attach_tracking_armature(slick)
    attach_drawn_face(walter, roughness=0.80, emit_boost=0.14)
    attach_drawn_face(slick, roughness=0.80, emit_boost=0.14)

    gift_card, scissors, hairbrush = attach_held_props_clean(walter, slick, props)

    # 5. Poses:
    drive_drawn_face(walter, talk=0.18, expr="determined", blink=0.0, eyes_closed=False)
    set_pose(
        walter, loc=(-0.58, -0.54, 0.0), rot_z=-18.0, pelvis_z=0.50,
        torso_rot=(4, 4, 8), head_rot=(-16, 0, -16),
        arm_L=(-18, 16, 4), elbow_L=(-36, 0, 0),
        arm_R=(-58, -12, 10), elbow_R=(-48, 0, -10),
        leg_L=(0, 0, 0), leg_R=(0, 0, 0),
    )
    # Orient Walter's R hand cleanly in world space:
    #   hand_X -> (0, 0, -1)  (thumb on -X side is UP/front)
    #   hand_Y -> (0, -1, 0)  (palm/curl -Y faces +Y behind card!)
    #   hand_Z -> (-1, 0, 0)  (fingers -Z point RIGHT +X toward card!)
    from mathutils import Matrix
    bpy.context.view_layer.update()
    w_hand = walter["arms"]["R"]["hand"]
    el_inv = w_hand.parent.matrix_world.to_3x3().inverted()
    target_w = Matrix(((0, 0, -1), (0, -1, 0), (-1, 0, 0))).transposed()  # columns = axes
    target_w = Matrix((
        (0.0, 0.0, -1.0),
        (0.0, -1.0, 0.0),
        (-1.0, 0.0, 0.0),
    ))
    w_hand.rotation_euler = (el_inv @ target_w).to_euler("XYZ")
    # Thumb sits on front (-Y world = +Y hand) margin; fingers curl behind (+Y world = -Y hand) margin
    set_hand_pinch(w_hand, pinch_deg=48.0)
    tp = bpy.data.objects.get(w_hand["thumb_piv"])
    if tp:
        tp.rotation_euler = (math.radians(-18), math.radians(-14), 0.0)
    bpy.context.view_layer.update()
    # Place GiftCard relative to Walter's hand so its front faces -Y world upright & blank left strip sits between thumb and index!
    # In target_w (columns X=(0,0,-1), Y=(0,-1,0), Z=(-1,0,0)):
    #   card_front (-Y) = -Y_w = hand +Y -> card local +X = +X_w (hand -Z), card local +Z = +Z_w (hand -X), card local +Y = +Y_w (hand -Y)
    #   Wait: card_X=(0,0,-1) in hand, card_Y=(0,-1,0) in hand, card_Z=(-1,0,0) in hand!
    card_rot_in_hand = Matrix((
        (0.0, 0.0, -1.0),
        (0.0, -1.0, 0.0),
        (-1.0, 0.0, 0.0),
    ))
    # Wait: let's compute exact local rotation from world desired orientation (upright facing -Y world, tilted slightly 12 deg toward Walter)!
    card_world = Matrix.Rotation(math.radians(-10), 3, "Z") @ Matrix.Rotation(math.radians(6), 3, "X")
    gift_card["root"].rotation_euler = (w_hand.matrix_world.to_3x3().inverted() @ card_world).to_euler("XYZ")
    gift_card["root"].location = (-0.068, -0.052, -0.345)      # far enough out that the thumb stays off the "$"
    set_hand_grip(walter["arms"]["L"]["hand"], curl_deg=18.0, thumb_deg=12.0)

    # Slick stands on top of the pressed coin plateau (knees slightly bent in bounce, BOTH legs & boots visible!)
    drive_drawn_face(slick, talk=0.40, expr="smug", blink=0.0, eyes_closed=True)
    set_pose(
        slick, loc=(0.34, 0.60, mountain["top_z"] - 0.025), rot_z=16.0, pelvis_z=0.58,
        torso_rot=(-8, -4, -6), head_rot=(-10, 4, -14),
        arm_L=(-38, 26, -18), elbow_L=(-24, 0, 0),
        arm_R=(-58, -16, 10), elbow_R=(-84, 0, -24),
        leg_L=(-14, 6, 0), knee_L=(22, 0, 0),
        leg_R=(-14, -6, 0), knee_R=(22, 0, 0),
    )
    # Orient Slick's R hand so his fingers wrap around the hairbrush handle facing camera-left,
    # and the hairbrush head sits cleanly below/in front of his mouth with bristles facing his mouth!
    bpy.context.view_layer.update()
    s_hand = slick["arms"]["R"]["hand"]
    s_el_inv = s_hand.parent.matrix_world.to_3x3().inverted()
    hx = Vector((-0.38, -0.12, 0.92)).normalized()
    hy = Vector((-0.25, 0.95, 0.05)).normalized()
    hz = hx.cross(hy).normalized()
    hy = hz.cross(hx).normalized()
    s_target = Matrix((hx, hy, hz)).transposed()
    s_hand.rotation_euler = (s_el_inv @ s_target).to_euler("XYZ")
    set_hand_grip(s_hand, curl_deg=116.0, thumb_deg=66.0)
    # Aim Hairbrush pins (-Y local in brush) directly toward Slick's mouth around the handle axis (X in hand = Z in brush)
    bpy.context.view_layer.update()
    mouth_w = slick["mouth"]["pivot"].matrix_world.translation
    brush_head_w = hairbrush.matrix_world @ Vector((0, 0, 0.24))
    to_mouth = (mouth_w - brush_head_w).normalized()
    bz = hx
    by_target = (-to_mouth + bz * to_mouth.dot(bz)).normalized()
    bx_target = by_target.cross(bz).normalized()
    brush_world = Matrix((bx_target, by_target, bz)).transposed()
    hairbrush.rotation_euler = (s_hand.matrix_world.to_3x3().inverted() @ brush_world).to_euler("XYZ")
    hairbrush.location = (-0.06, -0.056, -0.100)

    set_hand_grip(slick["arms"]["L"]["hand"], curl_deg=18.0, thumb_deg=12.0)
    slick["windup_key"].rotation_euler = (0.0, 0.45, 0.0)

    # 6. Two-strand twisted glowing red wool thread (about 1/3 hose thickness, casting thin shadow!)
    bpy.context.view_layer.update()
    p_card = gift_card["port"].matrix_world.translation.copy()
    p_sleeve = (slick["arms"]["L"]["elbow"].matrix_world @ Vector((0.0, 0.0, -0.18)))
    thread_pts = [
        (p_card.x, p_card.y, p_card.z),
        (p_card.x + 0.03, p_card.y - 0.02, p_card.z - 0.08),
        (0.02, -0.58, 0.46),
        (0.24, -0.60, 0.45),
        (0.40, -0.54, 0.66),
        (0.38, -0.36, 1.12),
        (0.22, -0.10, 1.58),
        (0.08, 0.14, 1.92),
        (p_sleeve.x, p_sleeve.y, p_sleeve.z),
    ]
    main_thread = build_twisted_wool_thread(
        "MainRedThread", props, ctrl_pts=thread_pts,
        strand_r=0.0038, twist_r=0.0036, twists=18.0,
    )

    # 7. Apply the chosen "MIX" style last!
    apply_mix_style(sc, walter, slick, fg_table, gift_card, tiny_house)

    # Cameras
    cam_col = get_or_create_collection("Cameras")
    cam_wide = make_camera("Cam_Wide", cam_col, (-0.02, -4.35, 1.62), (0.06, 0.25, 1.48), lens=37.0)
    # Close-up of Walter with $500 card and red wool thread (whole face, hand, cloth, full $500 card!)
    cam_close = make_camera("Cam_Close", cam_col, (-0.36, -2.85, 1.06), (-0.36, -0.52, 0.96), lens=38.0)
    # Enlarged hand/boot QA inspection cameras (for verifying repairs before Ep1 scene)
    p_card_mid = gift_card["root"].matrix_world.translation.copy()
    cam_w_hand = make_camera("Cam_WalterHand", cam_col, (p_card_mid.x - 0.05, p_card_mid.y - 0.62, p_card_mid.z + 0.02), tuple(p_card_mid), lens=50.0)
    p_brush_mid = hairbrush.matrix_world.translation.copy()
    cam_s_hand = make_camera("Cam_SlickHand", cam_col, (p_brush_mid.x + 0.10, p_brush_mid.y - 0.72, p_brush_mid.z + 0.08), (p_brush_mid.x - 0.06, p_brush_mid.y, p_brush_mid.z + 0.06), lens=50.0)

    return {
        "sc": sc, "walter": walter, "slick": slick,
        "gift_card": gift_card, "hairbrush": hairbrush, "main_thread": main_thread,
        "cam_wide": cam_wide, "cam_close": cam_close,
        "cam_w_hand": cam_w_hand, "cam_s_hand": cam_s_hand,
    }


def render_stills():
    ctx = build_chosen_mix_scene()
    sc = ctx["sc"]
    jobs = [
        ("cam_wide",   os.path.join(PROJ, "mix_still_1_mountain.png"), 1080, 1920, 22),
        ("cam_close",  os.path.join(PROJ, "mix_still_2_closeup.png"),  1080, 1920, 22),
        ("cam_w_hand", os.path.join(SCRATCH, "qa_walter_hand.png"),    720,  720,  16),
        ("cam_s_hand", os.path.join(SCRATCH, "qa_slick_hand.png"),     720,  720,  16),
    ]
    for cam_key, out_p, rw, rh, spp in jobs:
        sc.camera = ctx[cam_key]
        sc.render.resolution_x = rw
        sc.render.resolution_y = rh
        sc.cycles.samples = spp
        sc.render.filepath = out_p
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[STILL] {out_p} rendered in {time.time() - t0:.2f}s")


if __name__ == "__main__":
    render_stills()
