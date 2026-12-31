"""blender -b --factory-startup --python-exit-code 1 -P head_test.py
Tests Slick & Walter head construction: seated glasses, temples reaching ears, inner ear detail."""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy
import drawn_face as df
from shorts_characters import build_scammer, build_walter

bpy.ops.wm.read_factory_settings(use_empty=True)
s = build_scammer("Slick")
sb = build_scammer("Slick_B", loc=(1.2, 0, 0), variant="partner")
w = build_walter("Walter", outfit="jacket", loc=(-1.2, 0, 0))
bpy.context.view_layer.update()

bad = []
for name, ch in (("Slick", s), ("Slick_B", sb), ("Walter", w)):
    # 1. Check raw head BEFORE attach_drawn_face hides Slick's shades!
    f_raw = df.head_faults(ch)
    if f_raw:
        bad.append(f"{name} raw head_faults: {f_raw}")
    # 2. Verify inner ear & temples exist directly on head (works even against older head_faults)
    col_names = {o.name for o in ch["collection"].all_objects if o.type == "MESH"}
    for req in (f"{name}_Ear_L", f"{name}_Ear_R", f"{name}_EarIn_L", f"{name}_EarIn_R", f"{name}_Temple_L", f"{name}_Temple_R"):
        if req not in col_names:
            bad.append(f"{name} missing {req}")
    # 3. Verify shades/glasses sit close to skull/nose (<= 3.5 cm)
    head = ch["head"]
    kind = ch["kind"]
    for prefix in (f"{name}_ShadeFrame_L", f"{name}_LensRim_L"):
        o = bpy.data.objects.get(prefix)
        if o:
            m = df._in_head(o, head)
            pts = [m @ v.co for v in o.data.vertices]
            back_y = max(p.y for p in pts)
            skull_y = df.head_front_y(kind, 0.0, 0.062)
            gap_cm = (skull_y - back_y) * 100.0
            if gap_cm > 3.5:
                bad.append(f"{name} {prefix} floats {gap_cm:.1f} cm forward of skull front")
    # 4. Verify drawn_face attaches cleanly
    df.attach_drawn_face(ch)
    f_df = df.head_faults(ch)
    if f_df:
        bad.append(f"{name} drawn_face head_faults: {f_df}")

print("ALL GOOD" if not bad else "FAULTS: " + "; ".join(bad))
sys.exit(bool(bad))
