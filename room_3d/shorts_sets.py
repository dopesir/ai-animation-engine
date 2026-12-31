"""Reusable full-depth saturated miniature sets ("Sunny Vinyl Diorama").

Tuned for rich, punchy AgX color contrast (NOT chalky pastel!).
"""
from __future__ import annotations

import math
import bpy
import bmesh
from mathutils import Vector
from shorts_characters import (
    get_or_create_collection, link_obj, make_empty, make_mat,
    create_bevel_box, create_uv_sphere, create_capsule, create_torus,
    create_tapered_cylinder, set_smooth,
)


def setup_eevee(sc, width=1080, height=1920, fps=30, samples=16, raytrace=False):
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.eevee.taa_render_samples = samples
    sc.eevee.use_shadows = True
    if hasattr(sc.eevee, "use_raytracing"):
        sc.eevee.use_raytracing = raytrace
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = -0.52
    sc.view_settings.gamma = 1.0


def setup_sunny_world(sc, sky_rgb=(0.24, 0.68, 0.98), horizon_rgb=(1.0, 0.86, 0.56), strength=0.34):
    world = sc.world or bpy.data.worlds.new("SunnyWorld")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*horizon_rgb, 1.0)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (*sky_rgb, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_light(name, col, ltype="AREA", loc=(0, 0, 3), rot_deg=(0, 0, 0),
              energy=160.0, color=(1.0, 0.88, 0.66), size=2.4, shadow=True, angle_deg=4.5):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    ld.use_shadow = shadow
    if ltype == "AREA":
        ld.size = size
    elif ltype == "SUN":
        ld.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    link_obj(obj, col)
    return obj


def setup_sunny_lighting(col_name="Lights", key_energy=185.0, fill_energy=78.0, rim_energy=135.0,
                         sun_energy=1.9, key_loc=(-2.6, -3.5, 3.6), key_rot=(50, 0, -34)):
    col = get_or_create_collection(col_name)
    key = add_light("Key_Warm", col, "AREA", loc=key_loc, rot_deg=key_rot,
                    energy=key_energy, color=(1.0, 0.90, 0.72), size=2.8, shadow=True)
    fill = add_light("Fill_Sky", col, "AREA", loc=(3.4, -2.6, 2.3), rot_deg=(65, 0, 52),
                     energy=fill_energy, color=(0.72, 0.88, 1.0), size=3.6, shadow=False)
    rim = add_light("Rim_Gold", col, "AREA", loc=(1.6, 2.9, 3.1), rot_deg=(54, 0, 150),
                    energy=rim_energy, color=(1.0, 0.86, 0.58), size=2.2, shadow=False)
    sun = add_light("Sun_Window", col, "SUN", loc=(-4, -2, 6), rot_deg=(52, 6, -38),
                    energy=sun_energy, color=(1.0, 0.90, 0.68), shadow=True, angle_deg=6.0)
    # Warm sunlit window bounce shining straight through the living room window!
    win_sun = add_light("Window_SunBounce", col, "AREA", loc=(-1.25, 2.02, 2.35), rot_deg=(68, 0, -18),
                        energy=72.0, color=(1.0, 0.92, 0.68), size=1.8, shadow=False)
    return {"key": key, "fill": fill, "rim": rim, "sun": sun, "win_sun": win_sun}


def make_camera(name, col, loc, target, lens=42.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 100.0
    cam = bpy.data.objects.new(name, cd)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - cam.location).normalized().to_track_quat("-Z", "Y").to_euler()
    link_obj(cam, col)
    return cam


def aim_camera(cam, loc, target, lens=None, frame=None):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler()
    if lens is not None:
        cam.data.lens = lens
    if frame is not None:
        cam.keyframe_insert("location", frame=frame)
        cam.keyframe_insert("rotation_euler", frame=frame)
        if lens is not None:
            cam.data.keyframe_insert("lens", frame=frame)


# ---------------------------------------------------------------------------
# Set 1: Walter's Cozy Sunlit Living Room (Rich Saturated Palette!)
# ---------------------------------------------------------------------------

def build_rotary_phone(name="RotaryPhone", col=None, loc=(-1.05, 0.42, 0.76), rot_z=0.35):
    col = col or get_or_create_collection("LivingRoom")
    m_blue = make_mat("LR_PhoneBlue", (0.04, 0.34, 0.84), roughness=0.20, coat=0.70)
    m_cream = make_mat("LR_PhoneCream", (0.96, 0.88, 0.70), roughness=0.35)
    m_brass = make_mat("LR_PhoneBrass", (0.92, 0.62, 0.12), roughness=0.18, metallic=0.94)

    root = make_empty(name, col, loc=loc, rot=(0, 0, rot_z))
    create_tapered_cylinder(f"{name}_Base", col, m_blue, r_bottom=0.17, r_top=0.125, height=0.16,
                            loc=(0, 0, 0.08), parent=root, segs=28)
    dial = create_tapered_cylinder(f"{name}_Dial", col, m_cream, r_bottom=0.075, r_top=0.075, height=0.018,
                                   loc=(0, -0.105, 0.085), rot=(math.radians(60), 0, 0), parent=root, segs=24)
    create_uv_sphere(f"{name}_Center", col, m_brass, radius=0.024, scale=(1, 1, 0.5),
                     loc=(0, -0.114, 0.090), rot=(math.radians(60), 0, 0), parent=root, segs=14, rings=8)
    for sx in [-1, 1]:
        create_uv_sphere(f"{name}_Bell_{sx}", col, m_brass, radius=0.056, scale=(1, 1, 0.75),
                         loc=(sx * 0.078, 0.03, 0.168), parent=root, segs=18, rings=10)
        create_bevel_box(f"{name}_Post_{sx}", col, m_blue, size=(0.032, 0.04, 0.07), bevel=0.008,
                         loc=(sx * 0.068, 0.0, 0.185), parent=root)
    handset = make_empty(f"{name}_Handset", col, root, loc=(0, 0.0, 0.225))
    create_capsule(f"{name}_Bar", col, m_blue, radius=0.028, depth=0.30,
                   loc=(0, 0, 0.02), rot=(0, math.radians(90), 0), parent=handset, segs=18, rings=8)
    for sx in [-1, 1]:
        create_tapered_cylinder(f"{name}_Cup_{sx}", col, m_blue, r_bottom=0.052, r_top=0.032, height=0.075,
                                loc=(sx * 0.145, 0, -0.012), parent=handset, segs=20)
    return {"root": root, "handset": handset, "dial": dial}


def build_monstera_plant(name, col, loc=(2.05, 1.55, 0.0), scale=1.0):
    m_pot = make_mat("LR_Terracotta", (0.72, 0.22, 0.08), roughness=0.68, bump_scale=24.0, bump_strength=0.06)
    m_soil = make_mat("LR_Soil", (0.14, 0.08, 0.04), roughness=0.92)
    m_leaf1 = make_mat("LR_LeafRich", (0.04, 0.42, 0.12), roughness=0.34, subsurface=0.22, coat=0.22)
    m_leaf2 = make_mat("LR_LeafBright", (0.09, 0.56, 0.15), roughness=0.32, subsurface=0.25, coat=0.22)

    root = make_empty(name, col, loc=loc)
    create_tapered_cylinder(f"{name}_Pot", col, m_pot, r_bottom=0.17 * scale, r_top=0.24 * scale,
                            height=0.38 * scale, loc=(0, 0, 0.19 * scale), parent=root, segs=24)
    create_torus(f"{name}_PotRim", col, m_pot, major_r=0.235 * scale, minor_r=0.030 * scale,
                 loc=(0, 0, 0.37 * scale), parent=root, major_seg=24, minor_seg=10)
    create_uv_sphere(f"{name}_Soil", col, m_soil, radius=0.21 * scale, scale=(1, 1, 0.22),
                     loc=(0, 0, 0.35 * scale), parent=root, segs=18, rings=8)
    for i in range(8):
        ang = math.radians(i * 45 + 15)
        tilt = math.radians(28 + (i % 3) * 14)
        stem_h = (0.42 + (i % 3) * 0.16) * scale
        sx, sy = math.cos(ang) * 0.16 * scale, math.sin(ang) * 0.16 * scale
        create_capsule(f"{name}_Stem_{i}", col, m_leaf1, radius=0.016 * scale, depth=stem_h,
                       loc=(sx * 0.5, sy * 0.5, (0.36 + stem_h * 0.42) * scale),
                       rot=(math.sin(ang) * tilt, -math.cos(ang) * tilt, 0), parent=root, segs=10, rings=4)
        lm = m_leaf1 if i % 2 == 0 else m_leaf2
        create_uv_sphere(f"{name}_Leaf_{i}", col, lm, radius=0.19 * scale,
                         scale=(0.78, 1.32, 0.10),
                         loc=(sx * 1.65, sy * 1.65, (0.36 + stem_h * 0.85) * scale),
                         rot=(tilt * 0.9, 0, ang - math.pi * 0.5), parent=root, segs=16, rings=10)
    return root


def build_living_room():
    col = get_or_create_collection("LivingRoom")

    m_floor = make_mat("LR_FloorOak", (0.44, 0.22, 0.08), roughness=0.45, coat=0.20, bump_scale=18.0, bump_strength=0.06)
    m_plank_dark = make_mat("LR_FloorGroove", (0.30, 0.14, 0.04), roughness=0.58)
    m_wall_teal = make_mat("LR_WallTeal", (0.04, 0.34, 0.38), roughness=0.80, bump_scale=12.0, bump_strength=0.04)
    m_wall_side = make_mat("LR_WallApricot", (0.76, 0.44, 0.22), roughness=0.78)
    m_wainscot = make_mat("LR_WainscotCream", (0.90, 0.78, 0.58), roughness=0.68)
    m_trim = make_mat("LR_TrimWhite", (0.96, 0.90, 0.78), roughness=0.42)
    m_rug_main = make_mat("LR_RugTerra", (0.72, 0.14, 0.07), roughness=0.92, sheen=0.45, bump_scale=44.0, bump_strength=0.14)
    m_rug_band = make_mat("LR_RugGold", (0.94, 0.58, 0.06), roughness=0.90, sheen=0.40)
    m_rug_in = make_mat("LR_RugCream", (0.94, 0.82, 0.58), roughness=0.90, sheen=0.40)
    m_chair = make_mat("LR_ChairMustard", (0.88, 0.46, 0.03), roughness=0.74, sheen=0.55, bump_scale=30.0, bump_strength=0.09)
    m_chair_btn = make_mat("LR_ChairBtn", (0.60, 0.26, 0.02), roughness=0.65)
    m_pillow = make_mat("LR_PillowCoral", (0.88, 0.16, 0.12), roughness=0.78, sheen=0.50)
    m_walnut = make_mat("LR_Walnut", (0.20, 0.09, 0.04), roughness=0.36, coat=0.26)
    m_oak_tbl = make_mat("LR_OakLight", (0.42, 0.20, 0.07), roughness=0.34, coat=0.28)
    m_curtain = make_mat("LR_CurtainPeach", (0.94, 0.48, 0.30), roughness=0.80, subsurface=0.25, sheen=0.45)
    m_sky = make_mat("LR_WindowSky", (0.16, 0.60, 0.96), roughness=0.5, emission=(0.20, 0.64, 1.0), emission_strength=0.95)
    m_cloud = make_mat("LR_Cloud", (0.98, 0.96, 0.90), roughness=0.7, emission=(0.98, 0.95, 0.88), emission_strength=0.55)
    m_lamp_shade = make_mat("LR_LampShade", (1.0, 0.78, 0.28), roughness=0.52, subsurface=0.42,
                            emission=(1.0, 0.72, 0.22), emission_strength=0.85)
    m_brass = make_mat("LR_Brass", (0.90, 0.58, 0.10), roughness=0.20, metallic=0.94)
    m_mug = make_mat("LR_MugCream", (0.96, 0.90, 0.76), roughness=0.18, coat=0.72)
    m_door = make_mat("LR_DoorTeal", (0.04, 0.24, 0.34), roughness=0.50, coat=0.15)
    m_book_colors = [
        make_mat("LR_Book0", (0.82, 0.12, 0.08), roughness=0.58),
        make_mat("LR_Book1", (0.94, 0.60, 0.06), roughness=0.58),
        make_mat("LR_Book2", (0.06, 0.48, 0.36), roughness=0.58),
        make_mat("LR_Book3", (0.08, 0.26, 0.70), roughness=0.58),
        make_mat("LR_Book4", (0.94, 0.80, 0.56), roughness=0.58),
    ]

    create_bevel_box("LR_FloorBase", col, m_floor, size=(9.5, 8.5, 0.12), bevel=0.01, loc=(0, 0.5, -0.06))
    for px in range(-8, 9):
        create_bevel_box(f"LR_Plank_{px}", col, m_plank_dark if px % 2 == 0 else m_floor,
                         size=(0.48, 8.4, 0.012), bevel=0.004, loc=(px * 0.50, 0.5, -0.004))
    create_uv_sphere("LR_RugOuter", col, m_rug_main, radius=1.0, scale=(2.05, 1.48, 0.024), loc=(0.0, 0.25, 0.008), segs=40, rings=10)
    create_uv_sphere("LR_RugMid", col, m_rug_band, radius=1.0, scale=(1.68, 1.18, 0.028), loc=(0.0, 0.25, 0.010), segs=40, rings=10)
    create_uv_sphere("LR_RugInner", col, m_rug_in, radius=1.0, scale=(1.32, 0.88, 0.032), loc=(0.0, 0.25, 0.012), segs=40, rings=10)

    create_bevel_box("LR_BackWall", col, m_wall_teal, size=(9.6, 0.22, 5.2), bevel=0.02, loc=(0, 2.38, 2.60))
    create_bevel_box("LR_BackWainscot", col, m_wainscot, size=(9.6, 0.26, 1.15), bevel=0.02, loc=(0, 2.34, 0.575))
    create_bevel_box("LR_ChairRail", col, m_trim, size=(9.6, 0.30, 0.09), bevel=0.02, loc=(0, 2.32, 1.16))
    create_bevel_box("LR_Baseboard", col, m_trim, size=(9.6, 0.32, 0.14), bevel=0.02, loc=(0, 2.31, 0.07))

    create_bevel_box("LR_LeftWall", col, m_wall_side, size=(0.24, 8.6, 5.2), bevel=0.02, loc=(-3.65, 0.5, 2.60))
    create_bevel_box("LR_LeftWainscot", col, m_wainscot, size=(0.28, 8.6, 1.15), bevel=0.02, loc=(-3.61, 0.5, 0.575))
    create_bevel_box("LR_RightWall", col, m_wall_side, size=(0.24, 8.6, 5.2), bevel=0.02, loc=(3.65, 0.5, 2.60))
    create_bevel_box("LR_RightWainscot", col, m_wainscot, size=(0.28, 8.6, 1.15), bevel=0.02, loc=(3.61, 0.5, 0.575))

    win_x = -1.25
    create_bevel_box("LR_WinSky", col, m_sky, size=(1.92, 0.08, 1.98), bevel=0.02, loc=(win_x, 2.26, 2.32))
    for cx, cz, cr in [(-1.68, 2.55, 0.24), (-1.40, 2.62, 0.28), (-1.12, 2.52, 0.22), (-0.75, 2.12, 0.20)]:
        create_uv_sphere(f"LR_Cloud_{cx:.1f}", col, m_cloud, radius=cr, scale=(1.2, 0.35, 0.72),
                         loc=(cx, 2.22, cz), segs=18, rings=10)
    for fx, fy, fz, fs in [
        (win_x, 2.20, 3.32, (2.10, 0.14, 0.12)),
        (win_x, 2.20, 1.32, (2.14, 0.18, 0.12)),
        (win_x - 0.98, 2.20, 2.32, (0.14, 0.14, 2.08)),
        (win_x + 0.98, 2.20, 2.32, (0.14, 0.14, 2.08)),
        (win_x, 2.21, 2.32, (0.07, 0.10, 1.98)),
        (win_x, 2.21, 2.32, (1.96, 0.10, 0.07)),
    ]:
        create_bevel_box(f"LR_WinF_{fx:.2f}_{fz:.2f}", col, m_trim, size=fs, bevel=0.02, loc=(fx, fy, fz))
    for sx in [-1, 1]:
        for fold in range(3):
            create_capsule(f"LR_Curt_{sx}_{fold}", col, m_curtain, radius=0.09, depth=2.35,
                           loc=(win_x + sx * (0.98 + fold * 0.10), 2.09 - (fold % 2) * 0.03, 2.28),
                           rot=(0, math.radians(sx * -2.5), 0), segs=14, rings=6)
        # Brass wall mounting brackets attaching curtain rod firmly into the back teal wall!
        bx = win_x + sx * 1.18
        create_capsule(f"LR_RodBrkt_{sx}", col, m_brass, radius=0.022, depth=0.26,
                       loc=(bx, 2.17, 3.52), rot=(math.radians(90), 0, 0), segs=12, rings=4)
        create_tapered_cylinder(f"LR_RodPlate_{sx}", col, m_brass, r_bottom=0.068, r_top=0.058, height=0.035,
                                loc=(bx, 2.27, 3.52), rot=(math.radians(90), 0, 0), segs=18)
        create_uv_sphere(f"LR_RodFinial_{sx}", col, m_brass, radius=0.068,
                         loc=(win_x + sx * 1.44, 2.06, 3.52), segs=18, rings=12)
        # Cream tie-back straps around lower curtain folds!
        create_torus(f"LR_CurtTie_{sx}", col, m_brass, major_r=0.14, minor_r=0.022,
                     loc=(win_x + sx * 1.09, 2.08, 1.85), major_seg=22, minor_seg=8)
    create_capsule("LR_CurtRod", col, m_brass, radius=0.028, depth=2.88,
                   loc=(win_x, 2.06, 3.52), rot=(0, math.radians(90), 0), segs=16, rings=4)

    art_x, art_z = 1.40, 2.48
    create_bevel_box("LR_ArtFrame", col, m_walnut, size=(1.18, 0.09, 0.92), bevel=0.025, loc=(art_x, 2.24, art_z))
    m_canvas = make_mat("LR_ArtSky", (0.16, 0.56, 0.90), roughness=0.55)
    m_sea = make_mat("LR_ArtSea", (0.04, 0.24, 0.52), roughness=0.45)
    m_sun_art = make_mat("LR_ArtSun", (1.0, 0.68, 0.06), roughness=0.40)
    m_sail = make_mat("LR_ArtSail", (0.99, 0.94, 0.82), roughness=0.45)
    create_bevel_box("LR_ArtCanvas", col, m_canvas, size=(0.98, 0.06, 0.72), bevel=0.01, loc=(art_x, 2.21, art_z))
    create_bevel_box("LR_ArtWater", col, m_sea, size=(0.98, 0.065, 0.26), bevel=0.008, loc=(art_x, 2.205, art_z - 0.22))
    create_uv_sphere("LR_ArtSunBall", col, m_sun_art, radius=0.14, scale=(1, 0.2, 1), loc=(art_x + 0.24, 2.18, art_z + 0.14))
    create_tapered_cylinder("LR_ArtSailTri", col, m_sail, r_bottom=0.14, r_top=0.01, height=0.30,
                            loc=(art_x - 0.14, 2.18, art_z - 0.02), segs=4)

    clk_x, clk_z = 0.22, 2.95
    create_tapered_cylinder("LR_ClockBody", col, m_walnut, r_bottom=0.29, r_top=0.29, height=0.09,
                            loc=(clk_x, 2.24, clk_z), rot=(math.radians(90), 0, 0), segs=32)
    create_tapered_cylinder("LR_ClockFace", col, m_trim, r_bottom=0.23, r_top=0.23, height=0.04,
                            loc=(clk_x, 2.20, clk_z), rot=(math.radians(90), 0, 0), segs=32)
    create_bevel_box("LR_ClockHr", col, m_walnut, size=(0.026, 0.02, 0.13), bevel=0.006,
                     loc=(clk_x - 0.03, 2.175, clk_z + 0.04), rot=(0, math.radians(-38), 0))
    create_bevel_box("LR_ClockMin", col, m_rug_main, size=(0.020, 0.02, 0.18), bevel=0.005,
                     loc=(clk_x + 0.05, 2.170, clk_z + 0.05), rot=(0, math.radians(48), 0))
    for hi in range(12):
        ha = math.radians(hi * 30)
        create_uv_sphere(f"LR_ClkDot_{hi}", col, m_brass, radius=0.016, scale=(1, 0.5, 1),
                         loc=(clk_x + math.cos(ha) * 0.19, 2.178, clk_z + math.sin(ha) * 0.19), segs=10, rings=6)

    bs_x, bs_y = 2.05, 1.98
    create_bevel_box("LR_ShelfBody", col, m_walnut, size=(1.18, 0.42, 1.18), bevel=0.024, loc=(bs_x, bs_y, 0.59))
    for sz in [0.32, 0.72, 1.16]:
        create_bevel_box(f"LR_ShelfPlk_{sz:.2f}", col, m_oak_tbl, size=(1.22, 0.46, 0.055), bevel=0.012, loc=(bs_x, bs_y - 0.02, sz))
    for row_z in [0.46, 0.88]:
        for bi in range(9):
            bx = bs_x - 0.46 + bi * 0.115
            bh = 0.24 + (bi % 3) * 0.05
            bm = m_book_colors[(bi + int(row_z * 10)) % len(m_book_colors)]
            create_bevel_box(f"LR_Book_{row_z:.1f}_{bi}", col, bm, size=(0.088, 0.28, bh),
                             bevel=0.012, loc=(bx, bs_y - 0.08, row_z + (bh - 0.24) * 0.5),
                             rot=(0, math.radians(-8 if bi == 8 else 0), 0))

    # Soft, plush, rounded tub/wingback armchair (ZERO stacked blocks!)
    ch = make_empty("LR_Armchair", col, loc=(0.45, 1.18, 0.0), rot=(0, 0, math.radians(16)))
    for lx, ly in [(-0.38, -0.30), (0.38, -0.30), (-0.38, 0.30), (0.38, 0.30)]:
        create_tapered_cylinder(f"LR_ChairLeg_{lx}_{ly}", col, m_walnut, r_bottom=0.038, r_top=0.062, height=0.22,
                                loc=(lx, ly, 0.11), parent=ch, segs=18)
    # Rounded plush body apron
    create_uv_sphere("LR_ChairBaseSoft", col, m_chair, radius=0.58,
                     scale=(1.08, 0.88, 0.42), loc=(0, 0.02, 0.38), parent=ch, segs=36, rings=20)
    # Plump dome seat cushion
    create_uv_sphere("LR_ChairSeatCush", col, m_chair, radius=0.46,
                     scale=(1.04, 0.96, 0.34), loc=(0, -0.06, 0.56), parent=ch, segs=36, rings=18)
    # Curved wrap-around plush backrest & rounded wings (radial shell of smooth overlapping cushions!)
    create_uv_sphere("LR_ChairBackPlush", col, m_chair, radius=0.56,
                     scale=(1.06, 0.46, 0.92), loc=(0, 0.32, 0.98), rot=(math.radians(-10), 0, 0),
                     parent=ch, segs=40, rings=24)
    create_torus("LR_ChairBackRoll", col, m_chair, major_r=0.48, minor_r=0.145,
                 loc=(0, 0.25, 0.98), rot=(math.radians(82), 0, 0), parent=ch,
                 major_seg=36, minor_seg=16, arc_deg=205.0)
    for sx in [-1, 1]:
        # Fat plush rolled armrests!
        create_capsule(f"LR_ChairArmRoll_{sx}", col, m_chair, radius=0.155, depth=0.76,
                       loc=(sx * 0.48, -0.02, 0.72), rot=(math.radians(86), 0, 0), parent=ch, segs=22, rings=10)
        create_uv_sphere(f"LR_ChairArmFront_{sx}", col, m_chair, radius=0.165,
                         scale=(1.0, 0.85, 1.0), loc=(sx * 0.48, -0.36, 0.72), parent=ch, segs=22, rings=14)
        create_uv_sphere(f"LR_ChairWingSoft_{sx}", col, m_chair, radius=0.22,
                         scale=(0.68, 0.98, 1.28), loc=(sx * 0.47, 0.24, 1.15),
                         rot=(0, math.radians(-sx * 8), math.radians(-sx * 18)), parent=ch, segs=24, rings=16)
    for bx, bz in [(-0.20, 0.94), (0.20, 0.94), (0.0, 1.14)]:
        create_uv_sphere(f"LR_ChairBtn_{bx}_{bz}", col, m_chair_btn, radius=0.036,
                         loc=(bx, 0.08, bz), parent=ch, segs=12, rings=8)
    create_uv_sphere("LR_PillowSoft", col, m_pillow, radius=0.24,
                     scale=(1.08, 0.48, 0.98), loc=(-0.18, 0.08, 0.76),
                     rot=(math.radians(-18), math.radians(14), math.radians(12)), parent=ch, segs=24, rings=16)

    st_x, st_y = -0.96, 0.62
    create_tapered_cylinder("LR_SideTblTop", col, m_walnut, r_bottom=0.38, r_top=0.40, height=0.07,
                            loc=(st_x, st_y, 0.72), segs=32)
    create_tapered_cylinder("LR_SideTblPost", col, m_walnut, r_bottom=0.07, r_top=0.055, height=0.68,
                            loc=(st_x, st_y, 0.36), segs=20)
    create_tapered_cylinder("LR_SideTblFoot", col, m_walnut, r_bottom=0.26, r_top=0.20, height=0.06,
                            loc=(st_x, st_y, 0.03), segs=24)

    phone = build_rotary_phone("LR_Phone", col, loc=(st_x + 0.06, st_y - 0.10, 0.755), rot_z=-0.25)

    lamp_x, lamp_y = st_x - 0.16, st_y + 0.14
    create_tapered_cylinder("LR_LampBase", col, m_brass, r_bottom=0.11, r_top=0.055, height=0.18,
                            loc=(lamp_x, lamp_y, 0.84), segs=24)
    create_capsule("LR_LampStem", col, m_brass, radius=0.022, depth=0.32, loc=(lamp_x, lamp_y, 1.04))
    create_tapered_cylinder("LR_LampShade", col, m_lamp_shade, r_bottom=0.24, r_top=0.14, height=0.26,
                            loc=(lamp_x, lamp_y, 1.24), segs=28)

    ct_x, ct_y = 0.05, -0.58
    create_bevel_box("LR_CoffeeTop", col, m_oak_tbl, size=(1.18, 0.64, 0.075), bevel=0.028, loc=(ct_x, ct_y, 0.42))
    for lx, ly in [(-0.48, -0.22), (0.48, -0.22), (-0.48, 0.22), (0.48, 0.22)]:
        create_tapered_cylinder(f"LR_CTLeg_{lx}_{ly}", col, m_walnut, r_bottom=0.035, r_top=0.052, height=0.40,
                                loc=(ct_x + lx, ct_y + ly, 0.20), segs=14)
    create_tapered_cylinder("LR_Mug", col, m_mug, r_bottom=0.058, r_top=0.062, height=0.12,
                            loc=(ct_x - 0.40, ct_y + 0.12, 0.515), segs=20)
    create_torus("LR_MugHandle", col, m_mug, major_r=0.038, minor_r=0.011,
                 loc=(ct_x - 0.46, ct_y + 0.12, 0.518), rot=(math.radians(90), 0, 0), major_seg=18, minor_seg=8)

    build_monstera_plant("LR_PlantR", col, loc=(2.55, 1.32, 0.0), scale=1.08)
    build_monstera_plant("LR_PlantL", col, loc=(-2.35, 1.50, 0.0), scale=0.92)

    create_bevel_box("LR_DoorFrame", col, m_trim, size=(0.14, 1.25, 2.55), bevel=0.02, loc=(3.50, 0.45, 1.275))
    create_bevel_box("LR_DoorLeaf", col, m_door, size=(0.10, 1.06, 2.40), bevel=0.02, loc=(3.48, 0.45, 1.20))
    create_uv_sphere("LR_DoorKnob", col, m_brass, radius=0.048, loc=(3.40, 0.08, 1.12), segs=16, rings=10)

    return {
        "collection": col,
        "phone": phone,
        "coffee_table_top_z": 0.458,
        "coffee_table_center": (ct_x, ct_y, 0.458),
    }


# ---------------------------------------------------------------------------
# Set 2: Sunny Bakery Street & Bus-Stop Sidewalk (Rich Saturated!)
# ---------------------------------------------------------------------------

def build_street_cafe():
    col = get_or_create_collection("StreetCafe")

    m_sidewalk = make_mat("SC_Sidewalk", (0.64, 0.48, 0.34), roughness=0.72, bump_scale=20.0, bump_strength=0.06)
    m_curb = make_mat("SC_Curb", (0.48, 0.38, 0.30), roughness=0.75)
    m_road = make_mat("SC_RoadBlueGrey", (0.14, 0.18, 0.26), roughness=0.80)
    m_stripe = make_mat("SC_RoadStripe", (0.98, 0.72, 0.08), roughness=0.58)
    m_facade = make_mat("SC_BakeryApricot", (0.92, 0.46, 0.18), roughness=0.70)
    m_facade2 = make_mat("SC_CafeButter", (0.94, 0.68, 0.16), roughness=0.70)
    m_trim = make_mat("SC_CreamTrim", (0.96, 0.90, 0.76), roughness=0.45)
    m_awn_red = make_mat("SC_AwnCoral", (0.86, 0.10, 0.08), roughness=0.60, sheen=0.35)
    m_awn_cream = make_mat("SC_AwnCream", (0.98, 0.92, 0.76), roughness=0.60, sheen=0.35)
    m_glass = make_mat("SC_WindowGlass", (0.14, 0.46, 0.68), roughness=0.08, coat=1.0,
                       emission=(0.98, 0.74, 0.36), emission_strength=0.22)
    m_bench = make_mat("SC_BenchSage", (0.04, 0.38, 0.28), roughness=0.42, coat=0.28)
    m_iron = make_mat("SC_IronDark", (0.08, 0.11, 0.16), roughness=0.38, metallic=0.6)
    m_hedge = make_mat("SC_HedgeGreen", (0.06, 0.46, 0.12), roughness=0.66, subsurface=0.20)
    m_cake1 = make_mat("SC_CakePink", (0.94, 0.22, 0.44), roughness=0.26, coat=0.65)
    m_cake2 = make_mat("SC_CakeMint", (0.12, 0.74, 0.50), roughness=0.26, coat=0.65)
    m_sky = make_mat("SC_SkyDome", (0.12, 0.56, 0.96), roughness=0.5, emission=(0.18, 0.64, 1.0), emission_strength=1.05)
    m_cloud = make_mat("SC_Cloud", (1.0, 0.98, 0.94), roughness=0.8, emission=(1.0, 0.98, 0.94), emission_strength=0.92)
    m_pot = make_mat("SC_PotTerra", (0.68, 0.22, 0.08), roughness=0.68)

    create_bevel_box("SC_Sidewalk", col, m_sidewalk, size=(14.0, 4.6, 0.24), bevel=0.03, loc=(0, 1.1, -0.12))
    create_bevel_box("SC_Curb", col, m_curb, size=(14.0, 0.22, 0.26), bevel=0.03, loc=(0, -1.22, -0.12))
    create_bevel_box("SC_Road", col, m_road, size=(14.0, 5.2, 0.24), bevel=0.02, loc=(0, -3.9, -0.24))
    for rx in range(-5, 6, 2):
        create_bevel_box(f"SC_Stripe_{rx}", col, m_stripe, size=(0.9, 0.18, 0.02), bevel=0.005, loc=(rx, -2.5, -0.115))

    create_bevel_box("SC_Bakery", col, m_facade, size=(5.2, 1.4, 5.4), bevel=0.05, loc=(-0.6, 3.8, 2.70))
    create_bevel_box("SC_ShopR", col, m_facade2, size=(4.2, 1.4, 4.8), bevel=0.05, loc=(4.1, 3.9, 2.40))
    create_bevel_box("SC_ShopL", col, m_facade2, size=(4.2, 1.4, 4.9), bevel=0.05, loc=(-5.3, 3.9, 2.45))

    create_bevel_box("SC_WinBack", col, m_glass, size=(3.0, 0.12, 1.85), bevel=0.02, loc=(-0.7, 3.08, 1.68))
    for fx, fz, fs in [
        (-0.7, 2.66, (3.22, 0.18, 0.14)), (-0.7, 0.72, (3.28, 0.24, 0.16)),
        (-2.22, 1.68, (0.16, 0.18, 1.98)), (0.82, 1.68, (0.16, 0.18, 1.98)),
        (-0.7, 1.68, (0.10, 0.16, 1.88)),
    ]:
        create_bevel_box(f"SC_WinTrim_{fx}_{fz}", col, m_trim, size=fs, bevel=0.02, loc=(fx, 3.04, fz))
    for ci, cx in enumerate([-1.55, -1.05, -0.25, 0.25]):
        cm = m_cake1 if ci % 2 == 0 else m_cake2
        create_tapered_cylinder(f"SC_Cake_{ci}", col, cm, r_bottom=0.18, r_top=0.16, height=0.18,
                                loc=(cx, 2.94, 0.90), segs=20)
        create_uv_sphere(f"SC_Cherry_{ci}", col, m_awn_red, radius=0.048, loc=(cx, 2.94, 1.03), segs=12, rings=8)

    for si in range(11):
        ax = -2.65 + si * 0.42
        am = m_awn_red if si % 2 == 0 else m_awn_cream
        create_bevel_box(f"SC_Awn_{si}", col, am, size=(0.42, 1.38, 0.12), bevel=0.04,
                         loc=(ax, 2.52, 2.92), rot=(math.radians(24), 0, 0))
        create_uv_sphere(f"SC_Scallop_{si}", col, am, radius=0.205, scale=(1.0, 0.35, 0.85),
                         loc=(ax, 1.90, 2.60), segs=16, rings=10)

    create_bevel_box("SC_BenchSeat", col, m_bench, size=(1.65, 0.56, 0.08), bevel=0.025, loc=(1.65, 1.78, 0.48))
    create_bevel_box("SC_BenchBack", col, m_bench, size=(1.65, 0.08, 0.52), bevel=0.025,
                     loc=(1.65, 2.04, 0.82), rot=(math.radians(-12), 0, 0))
    for bx in [0.98, 2.32]:
        create_bevel_box(f"SC_BenchLeg_{bx}", col, m_iron, size=(0.08, 0.52, 0.48), bevel=0.018, loc=(bx, 1.80, 0.24))

    create_tapered_cylinder("SC_LampPost", col, m_iron, r_bottom=0.11, r_top=0.055, height=3.8, loc=(-2.75, 1.68, 1.90), segs=18)
    create_uv_sphere("SC_LampGlobe", col, m_cloud, radius=0.24, loc=(-2.75, 1.68, 3.92), segs=20, rings=14)

    for px in [-2.35, 0.95, 2.65]:
        create_tapered_cylinder(f"SC_Planter_{px}", col, m_pot, r_bottom=0.22, r_top=0.28, height=0.40,
                                loc=(px, 2.65, 0.20), segs=18)
        create_uv_sphere(f"SC_Shrub_{px}", col, m_hedge, radius=0.36, scale=(1.05, 0.95, 1.05),
                         loc=(px, 2.65, 0.62), segs=18, rings=12)

    create_bevel_box("SC_SkyWall", col, m_sky, size=(24.0, 0.2, 16.0), bevel=0.0, loc=(0, 8.2, 6.2))
    for cx, cz, cr in [(-3.2, 5.8, 0.95), (-1.9, 6.2, 1.15), (-0.6, 5.7, 0.85), (2.4, 6.0, 1.05), (3.6, 5.6, 0.80)]:
        create_uv_sphere(f"SC_SkyCloud_{cx}", col, m_cloud, radius=cr, scale=(1.35, 0.35, 0.72),
                         loc=(cx, 7.6, cz), segs=20, rings=12)
    return {"collection": col}


# ---------------------------------------------------------------------------
# Set 3: Bright Saturated Cyan-Cream X-Ray Cutaway Stage (Zero grey!)
# ---------------------------------------------------------------------------

def build_xray_stage():
    col = get_or_create_collection("XRayStage")

    m_floor = make_mat("XR_FloorCream", (0.95, 0.86, 0.66), roughness=0.56, coat=0.06,
                       emission=(0.95, 0.86, 0.64), emission_strength=0.22)
    m_ring = make_mat("XR_FloorRing", (0.04, 0.56, 0.78), roughness=0.40)
    m_cyc = make_mat("XR_SkyAqua", (0.04, 0.44, 0.72), roughness=0.65, emission=(0.08, 0.56, 0.86), emission_strength=0.62)

    bm = bmesh.new()
    segs, r, h = 36, 7.2, 16.0
    for i in range(segs + 1):
        a = math.radians(-125 + 250 * i / segs)
        bm.verts.new((r * math.sin(a), 1.6 + r * math.cos(a), -1.0))
        bm.verts.new((r * math.sin(a), 1.6 + r * math.cos(a), h))
    bm.verts.ensure_lookup_table()
    for i in range(segs):
        bm.faces.new((bm.verts[2 * i], bm.verts[2 * i + 2], bm.verts[2 * i + 3], bm.verts[2 * i + 1]))
    mesh = bpy.data.meshes.new("XR_Backdrop")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)
    wall = bpy.data.objects.new("XR_Backdrop", mesh)
    wall.data.materials.append(m_cyc)
    link_obj(wall, col)

    create_tapered_cylinder("XR_Floor", col, m_floor, r_bottom=7.5, r_top=7.5, height=0.2, loc=(0, 1.0, -0.10), segs=48)
    create_torus("XR_AccentRing1", col, m_ring, major_r=1.35, minor_r=0.025, loc=(0, 0.0, 0.008), major_seg=48, minor_seg=10)
    create_torus("XR_AccentRing2", col, m_ring, major_r=2.15, minor_r=0.018, loc=(0, 0.0, 0.006), major_seg=48, minor_seg=10)
    return {"collection": col}
