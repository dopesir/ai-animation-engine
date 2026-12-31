"""Six reusable 'MIX' 3D sets with lighting and preset cameras already configured (Brief 15).

Sets:
  1. cafe_room   - Cutaway 5-colour doll's house cafe room
  2. living_room - Walter's cozy felt & walnut living room
  3. street_cafe - Cutaway bakery street & cobblestone sidewalk
  4. vault_alley - Bank vault facade & brick alley (Antwerp / Hatton Garden)
  5. office_desk - Cutaway studio/office desk room (invoices / deepfake call)
  6. xray_stage  - Clean cutaway reveal stage (inside-the-object doll's-house hinge shots)

Usage:
  from mix_sets import build_set, SET_NAMES
  ctx = build_set("cafe_room")
  sc.camera = ctx["cameras"]["wide"]
"""
from __future__ import annotations

import math
import bpy

from shorts_characters import (
    get_or_create_collection, make_mat, create_bevel_box,
    create_uv_sphere, create_capsule, create_tapered_cylinder,
)
from shorts_sets import (
    make_camera, build_living_room, build_xray_stage,
)
from dolls_house_set import (
    setup_thriller_world, setup_thriller_lighting, build_dolls_house_cafe_street,
    add_area_light, add_point_light,
)
from mix_styles import PALETTE

SET_NAMES = ("cafe_room", "living_room", "street_cafe", "vault_alley", "office_desk", "xray_stage")


def _setup_interior_world_and_lights(sc):
    world = sc.world or bpy.data.worlds.new("MixSetWorld")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.24, 0.30, 0.38, 1.0)
    bg.inputs["Strength"].default_value = 0.48
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    lcol = get_or_create_collection("MixSetLights")
    key = add_area_light("Key_Warm", lcol, loc=(-2.8, -3.2, 4.0), rot_deg=(48, 0, -34),
                         energy=235.0, color=(1.0, 0.87, 0.64), size=1.4, shadow=True)
    fill = add_area_light("Fill_Cool", lcol, loc=(3.2, -2.2, 2.8), rot_deg=(62, 0, 56),
                          energy=92.0, color=(0.68, 0.86, 1.0), size=2.4, shadow=False)
    rim = add_area_light("Rim_Back", lcol, loc=(0.6, 2.6, 4.2), rot_deg=(56, 0, 168),
                         energy=120.0, color=(1.0, 0.88, 0.64), size=2.2, shadow=False)
    bounce = add_area_light("Fill_Bounce", lcol, loc=(-0.2, -4.2, 1.2), rot_deg=(82, 0, 0),
                            energy=40.0, color=(0.94, 0.94, 0.98), size=3.8, shadow=False)
    return {"key": key, "fill": fill, "rim": rim, "bounce": bounce}


def _build_cafe_room_set(sc):
    lights = _setup_interior_world_and_lights(sc)
    col = get_or_create_collection("FiveColorCafe")
    m_cream = make_mat("Room_Cream", PALETTE["cream"], roughness=0.88, sheen=0.45)
    m_teal = make_mat("Room_Teal", PALETTE["teal"], roughness=0.86, sheen=0.45)
    m_teal_dk = make_mat("Room_TealDark", PALETTE["teal_dark"], roughness=0.88, sheen=0.45)
    m_plum_dk = make_mat("Room_PlumTimber", PALETTE["plum_dark"], roughness=0.66)
    m_plum = make_mat("Room_Plum", PALETTE["plum"], roughness=0.86, sheen=0.45)
    m_gold = make_mat("Room_LampShade", PALETTE["gold"], roughness=0.25, metallic=0.95)
    m_glow = make_mat("Room_WarmGlow", (1.0, 0.84, 0.46), roughness=0.2,
                      emission=(1.0, 0.80, 0.40), emission_strength=2.6)

    create_bevel_box("Room_FloorBase", col, m_teal_dk, size=(12.0, 10.0, 0.24), bevel=0.02, loc=(0, 0.2, -0.12))
    create_uv_sphere("Room_RugOuter", col, m_plum, radius=1.0, scale=(1.75, 1.45, 0.016), loc=(0.05, 0.15, 0.010), segs=36, rings=10)
    create_uv_sphere("Room_RugInner", col, m_cream, radius=1.0, scale=(1.46, 1.18, 0.020), loc=(0.05, 0.15, 0.012), segs=36, rings=10)
    create_bevel_box("Room_BackWall", col, m_teal_dk, size=(9.4, 0.22, 5.8), bevel=0.02, loc=(0.0, 2.35, 2.90))
    create_bevel_box("Room_BackWainscot", col, m_cream, size=(9.4, 0.25, 1.15), bevel=0.02, loc=(0.0, 2.32, 0.575))
    create_bevel_box("Room_ChairRail", col, m_plum_dk, size=(9.4, 0.28, 0.09), bevel=0.015, loc=(0.0, 2.30, 1.16))
    create_bevel_box("Room_LeftWall", col, m_teal_dk, size=(0.24, 5.8, 5.8), bevel=0.02, loc=(-2.65, 0.4, 2.90))
    create_bevel_box("Room_WinGlow", col, m_glow, size=(1.15, 0.06, 1.25), bevel=0.01, loc=(-1.12, 2.22, 2.45))
    create_tapered_cylinder("Room_LampShade", col, m_gold, 0.24, 0.09, 0.18, loc=(-0.10, 1.75, 3.22), segs=22)
    create_uv_sphere("Room_LampBulb", col, m_glow, 0.08, loc=(-0.10, 1.75, 3.12), segs=14, rings=10)
    lights["lamp"] = add_point_light("Prac_Lamp", get_or_create_collection("MixSetLights"), loc=(-0.10, 1.75, 3.02),
                                     energy=80.0, color=(1.0, 0.80, 0.46), radius=0.18)

    cam_col = get_or_create_collection("SetCameras")
    cams = {
        "wide": make_camera("Cam_CafeWide", cam_col, (-0.02, -4.35, 1.62), (0.06, 0.25, 1.48), lens=37.0),
        "closeup": make_camera("Cam_CafeClose", cam_col, (-0.36, -2.85, 1.06), (-0.36, -0.52, 0.96), lens=38.0),
        "table": make_camera("Cam_CafeTable", cam_col, (0.42, -2.68, 0.88), (0.72, -1.68, 0.46), lens=48.0),
    }
    return {"collection": col, "lights": lights, "cameras": cams}


def _build_vault_alley_set(sc):
    lights = _setup_interior_world_and_lights(sc)
    col = get_or_create_collection("VaultAlley")
    m_stone = make_mat("VA_Stone", PALETTE["teal_dark"], roughness=0.86, sheen=0.25)
    m_brick = make_mat("VA_Brick", PALETTE["plum_dark"], roughness=0.88, sheen=0.30)
    m_cream = make_mat("VA_Trim", PALETTE["cream"], roughness=0.78)
    m_steel = make_mat("VA_VaultSteel", (0.42, 0.46, 0.50), roughness=0.28, metallic=0.92)
    m_brass = make_mat("VA_Brass", PALETTE["gold"], roughness=0.22, metallic=1.0)
    m_glow = make_mat("VA_LampGlow", (1.0, 0.84, 0.46), roughness=0.2,
                      emission=(1.0, 0.80, 0.40), emission_strength=2.8)

    create_bevel_box("VA_Floor", col, m_stone, size=(12.0, 10.0, 0.24), bevel=0.02, loc=(0, 0.2, -0.12))
    create_bevel_box("VA_BackWall", col, m_brick, size=(10.0, 0.30, 5.2), bevel=0.02, loc=(0, 2.2, 2.6))
    create_bevel_box("VA_LeftWall", col, m_brick, size=(0.30, 6.0, 5.2), bevel=0.02, loc=(-2.8, 0.4, 2.6))
    create_bevel_box("VA_VaultFrame", col, m_cream, size=(2.2, 0.28, 2.2), bevel=0.03, loc=(0.2, 1.95, 1.25))
    create_tapered_cylinder("VA_VaultDoor", col, m_steel, 0.88, 0.88, 0.22, loc=(0.2, 1.82, 1.25),
                            rot=(math.radians(90), 0, 0), segs=32)
    create_tapered_cylinder("VA_VaultWheel", col, m_brass, 0.32, 0.32, 0.08, loc=(0.2, 1.68, 1.25),
                            rot=(math.radians(90), 0, 0), segs=24)
    create_uv_sphere("VA_WallLamp", col, m_glow, radius=0.14, loc=(-1.35, 1.98, 2.45), segs=16, rings=10)
    lights["sconce"] = add_point_light("VA_SconceLight", get_or_create_collection("MixSetLights"),
                                       loc=(-1.35, 1.82, 2.45), energy=95.0, color=(1.0, 0.82, 0.48), radius=0.18)

    cam_col = get_or_create_collection("SetCameras")
    cams = {
        "wide": make_camera("Cam_VaultWide", cam_col, (-0.15, -4.40, 1.55), (0.10, 1.20, 1.25), lens=36.0),
        "door": make_camera("Cam_VaultDoor", cam_col, (0.20, -2.20, 1.25), (0.20, 1.80, 1.25), lens=44.0),
        "closeup": make_camera("Cam_VaultClose", cam_col, (-0.45, -2.40, 1.05), (0.0, 0.0, 1.05), lens=45.0),
    }
    return {"collection": col, "lights": lights, "cameras": cams}


def _build_office_desk_set(sc):
    lights = _setup_interior_world_and_lights(sc)
    col = get_or_create_collection("OfficeDesk")
    m_floor = make_mat("OD_Floor", PALETTE["teal_dark"], roughness=0.82)
    m_wall = make_mat("OD_Wall", PALETTE["teal"], roughness=0.88, sheen=0.40)
    m_wainscot = make_mat("OD_Wainscot", PALETTE["cream"], roughness=0.86, sheen=0.40)
    m_wood = make_mat("OD_DeskWood", PALETTE["terra"], roughness=0.62)
    m_plum = make_mat("OD_ChairPlum", PALETTE["plum"], roughness=0.88, sheen=0.45)
    m_brass = make_mat("OD_Brass", PALETTE["gold"], roughness=0.22, metallic=1.0)
    m_glow = make_mat("OD_LampGlow", (1.0, 0.84, 0.46), roughness=0.2,
                      emission=(1.0, 0.80, 0.40), emission_strength=2.6)

    create_bevel_box("OD_Floor", col, m_floor, size=(10.0, 9.0, 0.24), bevel=0.02, loc=(0, 0.2, -0.12))
    create_bevel_box("OD_BackWall", col, m_wall, size=(9.4, 0.22, 5.2), bevel=0.02, loc=(0, 2.3, 2.6))
    create_bevel_box("OD_Wainscot", col, m_wainscot, size=(9.4, 0.25, 1.1), bevel=0.02, loc=(0, 2.27, 0.55))
    create_bevel_box("OD_DeskTop", col, m_wood, size=(1.95, 0.95, 0.08), bevel=0.02, loc=(0, 0.35, 0.74))
    for lx in (-0.84, 0.84):
        create_bevel_box(f"OD_DeskPed_{lx:.2f}", col, m_wood, size=(0.24, 0.82, 0.72), bevel=0.015, loc=(lx, 0.35, 0.36))
    create_tapered_cylinder("OD_DeskLampShade", col, m_brass, 0.16, 0.08, 0.12, loc=(0.68, 0.32, 1.12), segs=18)
    create_uv_sphere("OD_DeskLampBulb", col, m_glow, 0.055, loc=(0.68, 0.32, 1.05), segs=12, rings=8)
    create_bevel_box("OD_ChairBack", col, m_plum, size=(0.56, 0.12, 0.64), bevel=0.03, loc=(0, 0.92, 0.92))
    lights["desk_lamp"] = add_point_light("OD_LampLight", get_or_create_collection("MixSetLights"),
                                          loc=(0.68, 0.32, 1.00), energy=65.0, color=(1.0, 0.82, 0.48), radius=0.14)

    cam_col = get_or_create_collection("SetCameras")
    cams = {
        "wide": make_camera("Cam_OfficeWide", cam_col, (0.0, -4.15, 1.55), (0.0, 0.35, 1.15), lens=36.0),
        "desk": make_camera("Cam_OfficeDesk", cam_col, (0.15, -2.05, 1.25), (0.0, 0.35, 0.82), lens=44.0),
        "closeup": make_camera("Cam_OfficeClose", cam_col, (-0.25, -2.20, 1.22), (0.0, 0.45, 1.15), lens=48.0),
    }
    return {"collection": col, "lights": lights, "cameras": cams}


def build_set(name: str, sc=None) -> dict:
    """Build one of the 6 named reusable MIX sets with lights and cameras ready."""
    sc = sc or bpy.context.scene
    if name == "cafe_room":
        return _build_cafe_room_set(sc)
    if name == "living_room":
        lights = _setup_interior_world_and_lights(sc)
        res = build_living_room()
        cam_col = get_or_create_collection("SetCameras")
        res["lights"] = lights
        res["cameras"] = {
            "wide": make_camera("Cam_LRWide", cam_col, (-0.10, -4.35, 1.52), (0.15, 0.65, 1.15), lens=36.0),
            "chair": make_camera("Cam_LRChair", cam_col, (0.25, -2.35, 1.35), (0.45, 1.18, 0.92), lens=42.0),
            "phone": make_camera("Cam_LRPhone", cam_col, (-0.85, -1.35, 1.10), (-0.90, 0.52, 0.86), lens=48.0),
        }
        return res
    if name == "street_cafe":
        setup_thriller_world(sc, strength=0.45)
        lights = setup_thriller_lighting()
        res = build_dolls_house_cafe_street()
        cam_col = get_or_create_collection("SetCameras")
        res["lights"] = lights
        res["cameras"] = {
            "wide": make_camera("Cam_SCWide", cam_col, (-0.10, -4.55, 1.48), (0.10, 0.35, 1.15), lens=35.0),
            "sidewalk": make_camera("Cam_SCSidewalk", cam_col, (-0.30, -3.10, 1.32), (0.05, 0.25, 0.95), lens=40.0),
            "closeup": make_camera("Cam_SCClose", cam_col, (-0.25, -2.15, 1.25), (-0.10, 0.25, 1.12), lens=46.0),
        }
        return res
    if name == "vault_alley":
        return _build_vault_alley_set(sc)
    if name == "office_desk":
        return _build_office_desk_set(sc)
    if name == "xray_stage":
        lights = _setup_interior_world_and_lights(sc)
        res = build_xray_stage()
        cam_col = get_or_create_collection("SetCameras")
        res["lights"] = lights
        res["cameras"] = {
            "wide": make_camera("Cam_XRWide", cam_col, (0.0, -3.60, 1.25), (0.0, 0.0, 0.95), lens=38.0),
            "closeup": make_camera("Cam_XRClose", cam_col, (0.0, -1.85, 1.05), (0.0, 0.0, 0.95), lens=46.0),
        }
        return res
    raise ValueError(f"Unknown set '{name}'. Valid: {SET_NAMES}")
