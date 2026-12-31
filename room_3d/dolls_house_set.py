"""Reusable Doll's House Thriller cutaway street & cafe set + film-thriller lighting
 (Blender 5.1 Cycles OptiX / EEVEE, AgX).

Design rules (dolls_house_3d.md):
- Cutaway doll's house corner bakery/cafe + cobblestone sidewalk + crosswalk street
- >= 15 real, grounded props with zero filler or tiny unreadable text
- No grey strip under the floor in any wide shot (full-depth street + background town facades)
- Thriller lighting: warm directional key with soft shadows + cool blue side light + practicals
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


def configure_cycles_optix(sc, width=1080, height=1920, fps=30, samples=28):
    """Configure Blender 5.1 Cycles on NVIDIA RTX GPU (OPTIX) + AgX color management."""
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL" if __import__("sys").platform == "darwin" else "OPTIX"
    prefs.get_devices()
    for dev in prefs.devices:
        dev.use = (dev.type in ("OPTIX", "CUDA", "METAL"))
    sc.cycles.device = __import__("os").environ.get("ENGINE_GPU", "GPU")
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.025
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE" if __import__("sys").platform == "darwin" else "OPTIX"
    sc.render.use_persistent_data = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 4

    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        sc.view_settings.look = "None"
    sc.view_settings.exposure = -0.05
    sc.view_settings.gamma = 1.0


def setup_thriller_world(sc, strength=0.45):
    world = sc.world or bpy.data.worlds.new("DollsHouseThrillerWorld")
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
    ramp.color_ramp.elements[0].color = (0.14, 0.22, 0.36, 1.0)  # dusk horizon blue-slate
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (0.06, 0.14, 0.30, 1.0)  # twilight sky blue
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_area_light(name, col, loc, rot_deg, energy, color, size=1.6, shadow=True):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.color = color
    ld.size = size
    ld.use_shadow = shadow
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    link_obj(obj, col)
    return obj


def add_point_light(name, col, loc, energy, color, radius=0.14, shadow=True):
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    ld.use_shadow = shadow
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    link_obj(obj, col)
    return obj


def setup_thriller_lighting(col_name="ThrillerLights"):
    """Film-thriller lighting bright enough for a phone:
    1) Warm directional main key with soft shadows
    2) Cooler blue-cyan side light from the alley
    3) Soft dusk rim light
    4) Practicals inside the cutaway cafe, streetlamp, and scanner
    """
    col = get_or_create_collection(col_name)
    key = add_area_light(
        "Key_WarmMain", col, loc=(-2.8, -3.4, 3.6), rot_deg=(52, 0, -34),
        energy=225.0, color=(1.0, 0.82, 0.54), size=1.65, shadow=True,
    )
    cool_side = add_area_light(
        "Cool_SideAlley", col, loc=(4.2, -1.4, 2.5), rot_deg=(68, 0, 74),
        energy=185.0, color=(0.28, 0.64, 1.0), size=2.2, shadow=True,
    )
    rim = add_area_light(
        "Rim_Twilight", col, loc=(1.4, 3.4, 4.0), rot_deg=(54, 0, 156),
        energy=135.0, color=(0.52, 0.76, 1.0), size=2.4, shadow=False,
    )
    # Soft front bounce so shadow side never crushes to black (<35) on phones
    bounce = add_area_light(
        "Fill_WarmBounce", col, loc=(-0.4, -4.6, 1.5), rot_deg=(80, 0, 0),
        energy=44.0, color=(0.86, 0.88, 0.96), size=4.2, shadow=False,
    )
    # Practicals: cutaway cafe pendant lights, pastry display glow, streetlamp, scanner practical
    pendant1 = add_point_light("Prac_CafeLamp1", col, (-1.15, 2.75, 2.42), energy=95.0, color=(1.0, 0.74, 0.34), radius=0.18)
    pendant2 = add_point_light("Prac_CafeLamp2", col, (0.45, 2.75, 2.42), energy=85.0, color=(1.0, 0.74, 0.34), radius=0.18)
    pastry = add_point_light("Prac_PastryCase", col, (-0.80, 2.55, 1.15), energy=48.0, color=(1.0, 0.82, 0.46), radius=0.14)
    streetlamp = add_point_light("Prac_StreetLamp", col, (-2.05, 1.05, 3.35), energy=125.0, color=(1.0, 0.76, 0.36), radius=0.22)
    scanner_prac = add_point_light("Prac_Scanner", col, (0.0, 0.0, 1.0), energy=18.0, color=(1.0, 0.24, 0.06), radius=0.08, shadow=False)

    return {
        "collection": col,
        "key": key,
        "cool_side": cool_side,
        "rim": rim,
        "bounce": bounce,
        "scanner_prac": scanner_prac,
        "streetlamp": streetlamp,
    }


def _build_potted_plant(name, col, loc, scale=1.0):
    m_pot = make_mat("DH_Terracotta", (0.70, 0.24, 0.10), roughness=0.68, bump_scale=24.0, bump_strength=0.06)
    m_soil = make_mat("DH_Soil", (0.14, 0.09, 0.05), roughness=0.92)
    m_leaf1 = make_mat("DH_Leaf1", (0.08, 0.44, 0.16), roughness=0.38, subsurface=0.18)
    m_leaf2 = make_mat("DH_Leaf2", (0.14, 0.56, 0.20), roughness=0.36, subsurface=0.20)
    root = make_empty(name, col, loc=loc)
    create_tapered_cylinder(f"{name}_Pot", col, m_pot, 0.15 * scale, 0.21 * scale, 0.34 * scale,
                            loc=(0, 0, 0.17 * scale), parent=root, segs=20)
    create_torus(f"{name}_Rim", col, m_pot, 0.205 * scale, 0.025 * scale, loc=(0, 0, 0.33 * scale), parent=root)
    create_uv_sphere(f"{name}_Soil", col, m_soil, 0.18 * scale, scale=(1, 1, 0.22), loc=(0, 0, 0.31 * scale), parent=root)
    for i in range(6):
        ang = math.radians(i * 60 + 10)
        tilt = math.radians(30 + (i % 2) * 14)
        create_uv_sphere(f"{name}_Leaf_{i}", col, m_leaf1 if i % 2 == 0 else m_leaf2,
                         radius=0.15 * scale, scale=(0.75, 1.25, 0.12),
                         loc=(math.cos(ang) * 0.18 * scale, math.sin(ang) * 0.18 * scale, 0.54 * scale),
                         rot=(tilt, 0, ang - math.pi * 0.5), parent=root, segs=14, rings=8)
    return root


def build_dolls_house_cafe_street():
    """Build a full cutaway doll's-house bakery/cafe & cobblestone dusk street (>16 real props).

    No grey strip under the floor: sidewalk & street extend far beyond every wide camera frustum,
    framed by distant glowing town row-houses and twilight gradient.
    """
    col = get_or_create_collection("DollsHouseSet")

    # Unified Doll's House Thriller Palette (rich cobblestone + warm interior + dusk slate road)
    m_pave_a   = make_mat("DH_PaveWarm", (0.30, 0.23, 0.20), roughness=0.72, bump_scale=22.0, bump_strength=0.06)
    m_pave_b   = make_mat("DH_PaveStone", (0.24, 0.19, 0.17), roughness=0.76, bump_scale=18.0, bump_strength=0.06)
    m_curb     = make_mat("DH_GraniteCurb", (0.22, 0.22, 0.26), roughness=0.70)
    m_road     = make_mat("DH_RoadAsphalt", (0.09, 0.12, 0.18), roughness=0.50, coat=0.18, bump_scale=30.0, bump_strength=0.04)
    m_stripe   = make_mat("DH_RoadStripe", (0.94, 0.72, 0.16), roughness=0.48)

    m_brick    = make_mat("DH_BrickTerra", (0.64, 0.26, 0.16), roughness=0.72, bump_scale=24.0, bump_strength=0.07)
    m_wall_in  = make_mat("DH_CafeTeal", (0.10, 0.36, 0.38), roughness=0.62)
    m_wainscot = make_mat("DH_WainscotCream", (0.90, 0.82, 0.68), roughness=0.55)
    m_timber   = make_mat("DH_CutTimber", (0.28, 0.15, 0.08), roughness=0.52)
    m_tile_a   = make_mat("DH_TileCream", (0.92, 0.86, 0.74), roughness=0.38, coat=0.15)
    m_tile_b   = make_mat("DH_TileForest", (0.12, 0.34, 0.26), roughness=0.38, coat=0.15)
    m_wood_cnt = make_mat("DH_CounterOak", (0.44, 0.24, 0.10), roughness=0.40, coat=0.25)
    m_brass    = make_mat("DH_Brass", (0.90, 0.62, 0.14), roughness=0.22, metallic=0.92)
    m_iron     = make_mat("DH_Iron", (0.10, 0.12, 0.16), roughness=0.38, metallic=0.65)
    m_glass    = make_mat("DH_Glass", (0.72, 0.88, 0.96, 0.28), roughness=0.06, coat=1.0, alpha=0.28)
    m_awn_red  = make_mat("DH_AwnCoral", (0.82, 0.16, 0.12), roughness=0.58, sheen=0.30)
    m_awn_crm  = make_mat("DH_AwnCream", (0.95, 0.89, 0.76), roughness=0.58, sheen=0.30)
    m_bench    = make_mat("DH_BenchSage", (0.10, 0.38, 0.30), roughness=0.44, coat=0.20)
    m_postbox  = make_mat("DH_PostBlue", (0.10, 0.32, 0.68), roughness=0.32, coat=0.45)
    m_glow_wrm = make_mat("DH_WarmBulb", (1.0, 0.86, 0.52), roughness=0.15, emission=(1.0, 0.82, 0.44), emission_strength=4.5)
    m_neon     = make_mat("DH_NeonCup", (1.0, 0.64, 0.20), roughness=0.20, emission=(1.0, 0.56, 0.14), emission_strength=3.6)
    m_cake1    = make_mat("DH_CakePink", (0.92, 0.28, 0.46), roughness=0.28, coat=0.5)
    m_cake2    = make_mat("DH_CakeGold", (0.94, 0.70, 0.22), roughness=0.35)
    m_mug      = make_mat("DH_MugWhite", (0.96, 0.94, 0.88), roughness=0.24, coat=0.4)
    m_town_win = make_mat("DH_TownWin", (1.0, 0.80, 0.42), roughness=0.3, emission=(1.0, 0.78, 0.40), emission_strength=1.8)
    m_town_b1  = make_mat("DH_TownSlate", (0.22, 0.28, 0.38), roughness=0.72)
    m_town_b2  = make_mat("DH_TownOchre", (0.48, 0.36, 0.26), roughness=0.74)

    # 1. Full-depth sidewalk & street (ZERO grey strip under the floor in wide shots!)
    create_bevel_box("DH_SidewalkBase", col, m_pave_a, size=(24.0, 7.4, 0.24), bevel=0.02, loc=(0.0, 0.4, -0.12))
    # Subtle stone paving grid on sidewalk extending past bottom of every camera frustum
    for ix in range(-9, 10):
        for iy in range(-3, 4):
            if (ix + iy) % 2 == 0:
                create_bevel_box(f"DH_Tile_{ix}_{iy}", col, m_pave_b, size=(0.94, 0.94, 0.016),
                                 bevel=0.01, loc=(ix * 1.0, -0.6 + iy * 1.0, 0.002))
    create_bevel_box("DH_Curb", col, m_curb, size=(24.0, 0.26, 0.22), bevel=0.03, loc=(0.0, -3.35, -0.06))
    create_bevel_box("DH_Road", col, m_road, size=(28.0, 12.0, 0.24), bevel=0.02, loc=(0.0, -9.3, -0.22))
    for rx in range(-8, 9, 2):
        create_bevel_box(f"DH_Crosswalk_{rx}", col, m_stripe, size=(1.0, 0.24, 0.018), bevel=0.004, loc=(rx, -4.65, -0.095))

    # 2. Cutaway Doll's House Bakery / Cafe Room (y = 1.95 to 4.4, cut open on front & right!)
    # Checkered interior cafe floor
    for ix in range(-3, 4):
        for iy in range(0, 3):
            tm = m_tile_a if (ix + iy) % 2 == 0 else m_tile_b
            create_bevel_box(f"DH_InTile_{ix}_{iy}", col, tm, size=(0.74, 0.74, 0.03),
                             bevel=0.006, loc=(ix * 0.75, 2.35 + iy * 0.75, 0.015))
    # Back wall & left wall (cutaway open on the front-right so camera looks straight inside!)
    create_bevel_box("DH_BackWall", col, m_wall_in, size=(5.6, 0.18, 3.4), bevel=0.02, loc=(-0.2, 4.35, 1.70))
    create_bevel_box("DH_BackWainscot", col, m_wainscot, size=(5.5, 0.20, 1.05), bevel=0.02, loc=(-0.2, 4.32, 0.525))
    create_bevel_box("DH_LeftWall", col, m_wall_in, size=(0.22, 2.5, 3.4), bevel=0.02, loc=(-3.0, 3.15, 1.70))
    # Cutaway timber framing beams (cleanly offset from upper facade & awning so zero overlap/z-fighting!)
    create_bevel_box("DH_CutBeamTop", col, m_timber, size=(5.9, 0.28, 0.22), bevel=0.02, loc=(-0.2, 1.90, 3.28))
    create_bevel_box("DH_CutPillarL", col, m_timber, size=(0.26, 0.26, 3.24), bevel=0.02, loc=(-3.0, 1.90, 1.62))
    create_bevel_box("DH_CutPillarM", col, m_timber, size=(0.22, 0.22, 3.24), bevel=0.02, loc=(-0.35, 1.90, 1.62))
    create_bevel_box("DH_CutPillarR", col, m_timber, size=(0.24, 0.24, 3.24), bevel=0.02, loc=(2.55, 1.90, 1.62))
    # Low brick storefront parapet under left window (open above so interior shines through!)
    create_bevel_box("DH_FrontBrickL", col, m_brick, size=(2.6, 0.24, 0.88), bevel=0.02, loc=(-1.65, 1.90, 0.44))
    create_bevel_box("DH_FrontSillL", col, m_wainscot, size=(2.7, 0.30, 0.10), bevel=0.02, loc=(-1.65, 1.90, 0.90))
    # Second-story brick facade cap cleanly above and behind beam (z >= 3.40, y >= 2.06)
    create_bevel_box("DH_UpperFacade", col, m_brick, size=(5.8, 2.4, 1.8), bevel=0.04, loc=(-0.2, 3.26, 4.32))

    # 3. Striped Doll's House Awning (positioned cleanly under timber beam, zero z-fighting!) + Neon Cup
    for si in range(13):
        ax = -2.75 + si * 0.43
        am = m_awn_red if si % 2 == 0 else m_awn_crm
        create_bevel_box(f"DH_Awn_{si}", col, am, size=(0.41, 1.12, 0.10), bevel=0.03,
                         loc=(ax, 1.24, 2.92), rot=(math.radians(22), 0, 0))
        create_uv_sphere(f"DH_Scallop_{si}", col, am, radius=0.195, scale=(1.0, 0.35, 0.80),
                         loc=(ax, 0.72, 2.66), segs=14, rings=8)
    # Glowing neon coffee-cup window sign centered in left window (never cut off at frame edge!)
    create_tapered_cylinder("DH_NeonCupBody", col, m_neon, 0.13, 0.17, 0.22, loc=(-0.95, 1.92, 2.22), segs=20)
    create_torus("DH_NeonCupHdl", col, m_neon, 0.075, 0.022, loc=(-0.78, 1.92, 2.23), rot=(math.radians(90), 0, 0))

    # 4. Cafe Interior Props (counter, pastry display, espresso machine, hanging lamps, bistro table, painting, plant)
    create_bevel_box("DH_Counter", col, m_wood_cnt, size=(2.2, 0.72, 0.96), bevel=0.025, loc=(-0.75, 2.85, 0.48))
    create_bevel_box("DH_CounterTop", col, m_wainscot, size=(2.3, 0.80, 0.08), bevel=0.02, loc=(-0.75, 2.85, 0.98))
    # Glass pastry display case + colorful cakes
    create_bevel_box("DH_PastryGlass", col, m_glass, size=(1.05, 0.56, 0.52), bevel=0.02, loc=(-1.15, 2.82, 1.28))
    for ci, cx in enumerate([-1.45, -1.15, -0.85]):
        cm = m_cake1 if ci % 2 == 0 else m_cake2
        create_tapered_cylinder(f"DH_Pastry_{ci}", col, cm, 0.11, 0.09, 0.13, loc=(cx, 2.82, 1.12), segs=16)
    # Brass espresso machine on counter
    create_bevel_box("DH_Espresso", col, m_brass, size=(0.46, 0.38, 0.44), bevel=0.03, loc=(-0.15, 2.86, 1.24))
    create_tapered_cylinder("DH_EspMug", col, m_mug, 0.045, 0.05, 0.09, loc=(-0.15, 2.66, 1.07), segs=14)
    # Two hanging brass Edison pendant lamps
    for lx in (-1.15, 0.45):
        create_capsule(f"DH_LampCord_{lx}", col, m_iron, 0.014, 0.65, loc=(lx, 2.75, 2.95))
        create_tapered_cylinder(f"DH_LampShade_{lx}", col, m_brass, 0.22, 0.08, 0.16, loc=(lx, 2.75, 2.58), segs=20)
        create_uv_sphere(f"DH_LampBulb_{lx}", col, m_glow_wrm, 0.08, loc=(lx, 2.75, 2.48), segs=14, rings=10)
    # Interior round bistro table + ceramic mug
    create_tapered_cylinder("DH_BistroTop", col, m_wood_cnt, 0.42, 0.42, 0.06, loc=(1.45, 2.95, 0.78), segs=24)
    create_tapered_cylinder("DH_BistroLeg", col, m_iron, 0.05, 0.05, 0.74, loc=(1.45, 2.95, 0.38), segs=14)
    create_tapered_cylinder("DH_BistroFoot", col, m_iron, 0.24, 0.18, 0.05, loc=(1.45, 2.95, 0.03), segs=18)
    create_tapered_cylinder("DH_BistroMug", col, m_mug, 0.05, 0.055, 0.10, loc=(1.36, 2.86, 0.86), segs=16)
    # Framed sailboat painting on interior back wall
    create_bevel_box("DH_FrameOut", col, m_timber, size=(0.92, 0.06, 0.68), bevel=0.015, loc=(1.25, 4.22, 2.05))
    create_bevel_box("DH_FrameCanvas", col, m_awn_crm, size=(0.76, 0.07, 0.52), bevel=0.005, loc=(1.25, 4.21, 2.05))
    create_bevel_box("DH_FrameSail", col, m_postbox, size=(0.24, 0.08, 0.26), bevel=0.01, loc=(1.25, 4.20, 2.08))
    _build_potted_plant("DH_InPlant", col, loc=(2.15, 3.85, 0.02), scale=0.95)

    # 5. Sidewalk & Street Props (streetlamp, bench, planters, postbox, bollards)
    # Vintage streetlamp on left curb
    create_tapered_cylinder("DH_LampPostBase", col, m_iron, 0.16, 0.10, 0.55, loc=(-2.05, 1.05, 0.275), segs=18)
    create_tapered_cylinder("DH_LampPostShaft", col, m_iron, 0.07, 0.045, 2.65, loc=(-2.05, 1.05, 1.85), segs=16)
    create_uv_sphere("DH_LampPostGlobe", col, m_glow_wrm, 0.22, loc=(-2.05, 1.05, 3.35), segs=20, rings=14)
    # Wooden park bench on sidewalk right
    create_bevel_box("DH_BenchSeat", col, m_bench, size=(1.55, 0.52, 0.08), bevel=0.02, loc=(1.65, 1.42, 0.46))
    create_bevel_box("DH_BenchBack", col, m_bench, size=(1.55, 0.08, 0.48), bevel=0.02,
                     loc=(1.65, 1.66, 0.78), rot=(math.radians(-12), 0, 0))
    for bx in (1.02, 2.28):
        create_bevel_box(f"DH_BenchLeg_{bx}", col, m_iron, size=(0.08, 0.48, 0.46), bevel=0.015, loc=(bx, 1.44, 0.23))
    # Corner street postbox on right sidewalk
    create_tapered_cylinder("DH_PostboxBody", col, m_postbox, 0.22, 0.22, 0.92, loc=(2.25, 0.45, 0.46), segs=20)
    create_uv_sphere("DH_PostboxCap", col, m_postbox, 0.23, scale=(1, 1, 0.55), loc=(2.25, 0.45, 0.94), segs=20, rings=12)
    create_bevel_box("DH_PostboxSlot", col, m_brass, size=(0.24, 0.06, 0.06), bevel=0.01, loc=(2.25, 0.25, 0.76))
    # Potted street planters
    _build_potted_plant("DH_StreetPlantL", col, loc=(-2.55, 0.55, 0.0), scale=0.88)
    _build_potted_plant("DH_StreetPlantR", col, loc=(2.95, 1.55, 0.0), scale=0.92)
    # Cast-iron street bollards along outer sidewalk edge (out of main characters' sightlines)
    for bx in (-1.65, 1.15, 3.65):
        create_tapered_cylinder(f"DH_Bollard_{bx}", col, m_iron, 0.075, 0.06, 0.72, loc=(bx, -1.65, 0.36), segs=16)
        create_uv_sphere(f"DH_BollardCap_{bx}", col, m_brass, 0.065, loc=(bx, -1.65, 0.73), segs=14, rings=10)

    # 6. Neighboring Doll's House Town Facades (left, right, and across/behind so zero empty horizon!)
    for idx, (tx, ty, tw, td, th, tm) in enumerate([
        (-5.6, 3.2, 4.4, 2.6, 5.2, m_town_b2),
        (5.4, 3.2, 4.4, 2.6, 5.0, m_town_b1),
        (-9.5, 4.5, 4.2, 2.8, 5.8, m_town_b1),
        (9.5, 4.5, 4.2, 2.8, 5.4, m_town_b2),
    ]):
        create_bevel_box(f"DH_TownBldg_{idx}", col, tm, size=(tw, td, th), bevel=0.05, loc=(tx, ty, th * 0.5))
        for wx in (-0.9, 0.9):
            for wz in (1.5, 3.2):
                create_bevel_box(f"DH_TownWin_{idx}_{wx}_{wz}", col, m_town_win, size=(0.85, 0.10, 1.05),
                                 bevel=0.01, loc=(tx + wx, ty - td * 0.5 - 0.02, wz))

    return {"collection": col}
