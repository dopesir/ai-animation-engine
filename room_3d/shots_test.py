"""blender -b --factory-startup --python-exit-code 1 -P shots_test.py
Tests shots.faults() for sign edge clipping, sign occlusion, and hero prop caption-band overlap."""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy
import shots as S
from shorts_characters import build_walter, create_bevel_box, get_or_create_collection, make_mat

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
col, m = get_or_create_collection("Set"), make_mat("M", (0.5, 0.5, 0.5))
create_bevel_box("Floor", col, m, size=(8, 8, 0.2), loc=(0, 0, -0.1))
create_bevel_box("BackWall", col, m, size=(8, 0.2, 6), loc=(0, 2.0, 3.0))
w = build_walter("Walter", outfit="jacket")
w["root"].location.z -= min(p.z for p in S.body(w))
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
sc.collection.objects.link(cam)
sc.camera = cam
S.frame_on(cam, [w], "full", up=2.0)

bad = []
sign = create_bevel_box("Sign2016", col, m, size=(0.8, 0.04, 0.4), loc=(0.0, 0.8, 2.55))
r_ok = S.faults(cam, {"walter": w}, speaker="walter", signs=[sign])
if any("Sign2016" in x for x in r_ok):
    bad.append(f"clear sign falsely flagged: {r_ok}")

# 1. Sign clipped off top edge
sign.location = (0.0, 0.8, 3.9)
r_clip = S.faults(cam, {"walter": w}, speaker="walter", signs=[sign])
if not any("clipped" in x for x in r_clip):
    bad.append(f"clipped sign missed: {r_clip}")

# 2. Sign covered by flap in front
sign.location = (0.0, 0.8, 2.55)
flap = create_bevel_box("CalFlap", col, m, size=(0.9, 0.04, 0.35), loc=(0.0, 0.65, 2.60))
r_cov = S.faults(cam, {"walter": w}, speaker="walter", signs=[sign])
if not any("covered" in x for x in r_cov):
    bad.append(f"covered sign missed: {r_cov}")
flap.hide_render = True

# 3. Hero prop sitting inside lower caption band
prop_low = create_bevel_box("CardLow", col, m, size=(0.3, 0.02, 0.2), loc=(0.0, -0.5, 0.08))
r_cap = S.faults(cam, {"walter": w}, speaker="walter", hero_props=[prop_low], caption_y=0.22)
if not any("caption band" in x for x in r_cap):
    bad.append(f"caption-band prop missed: {r_cap}")

# 4. Hero prop cleanly above caption band
prop_low.location = (0.0, -0.5, 1.05)
r_cap_ok = S.faults(cam, {"walter": w}, speaker="walter", hero_props=[prop_low], caption_y=0.22)
if any("caption band" in x for x in r_cap_ok):
    bad.append(f"high prop falsely flagged: {r_cap_ok}")

print("ALL GOOD" if not bad else "FAULTS: " + "; ".join(bad))
sys.exit(bool(bad))
