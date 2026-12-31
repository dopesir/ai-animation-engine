"""blender -b --factory-startup --python-exit-code 1 -P contact_test.py      good and wrong hands, feet and things; numbers only, about 10 s"""
import math, os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy
from mathutils import Vector
import contact as C, shots as S
from acting import reach
from shorts_characters import build_scammer, build_walter, create_bevel_box, create_uv_sphere, get_or_create_collection, make_mat, set_hand_grip

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col, m = get_or_create_collection("Set"), make_mat("M", (.5, .5, .5))
create_bevel_box("Floor", col, m, size=(8, 8, .2), loc=(0, 0, -.1))
w = build_walter()
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
S.frame_on(cam, [w], "full")
who, bad = {"walter": w}, []


def ask(what, want, *a, **k):
    r = C.loose(who, *a, **k)
    ok = (not r) if want is None else any(want in x for x in r)
    print("  ok  " if ok else "WRONG ", what, r)
    bad.extend([] if ok else [what])


def lift(dz):
    w["root"].location.z += dz
    bpy.context.view_layer.update()


low = min(p.z for p in S.body(w)); lift(-low)
ask("he stands on the floor", None)
lift(.12); ask("he stands 12 cm above it", "hovers"); ask("he jumps on purpose", None, air=["walter"])
create_uv_sphere("Dust_puff", col, m, radius=.1, loc=(0, 0, .05)); ask("a puff of dust does not carry him", "hovers"); lift(-.12)
lift(-.25); ask("he is 25 cm in the floor", "sunk"); lift(.25)
ball = create_uv_sphere("Ball", col, m, radius=.10, loc=(0, 0, 0))
at = Vector((.42, -.55, 1.0))
reach(w, "R", at); set_hand_grip(w["arms"]["R"]["hand"], 0, 0); bpy.context.view_layer.update()
h = w["arms"]["R"]["hand"].matrix_world
ball.location = h @ Vector((0, -.17, -.12)); bpy.context.view_layer.update()
ask("a ball in front of a flat open hand", "only seems", held=[("walter", "R", ball)]); print("       distance", C.touching(w, "R", ball)); ask("the same, nobody told us", "hangs in the air")
r = C.grip(w, "R", ball); ask(f"after grip() {r}", None, held=[("walter", "R", ball)])
card = create_bevel_box("ThinCard", col, m, size=(0.30, 0.015, 0.20), bevel=0.002, loc=(0, 0, 0))
reach(w, "R", Vector((0.35, -0.52, 1.05))); bpy.context.view_layer.update()
h = w["arms"]["R"]["hand"].matrix_world
card.location = h @ Vector((0.15, -0.028, -0.115))
card.rotation_euler = w["arms"]["R"]["hand"].rotation_euler
set_hand_grip(w["arms"]["R"]["hand"], curl_deg=12, thumb_deg=0)
bpy.data.objects[w["arms"]["R"]["hand"]["thumb_piv"]].rotation_euler = (math.radians(-45), math.radians(65), 0)
bpy.context.view_layer.update()
tc = C.touching(w, "R", card)
if "thumb" not in tc:
    print("WRONG  touching() missing opposing thumb check")
    bad.append("touching missing thumb")
else:
    print("       card touching:", tc)
    assert tc["parts"] >= 3 and not tc["thumb"], f"expected >=3 fingers & thumb off, got {tc}"
    ask("flat fingers on card with thumb away", "thumb", held=[("walter", "R", card)])
card.hide_render = True
ball.location = (1.2, 0, .10); ask("the ball lies on the floor", None, lies=[ball])
ball.location.z = .05; ask("the ball is half in the floor", "sunk", lies=[ball])
ball.location.z = .3; ask("the ball floats", "hovers", lies=[ball])
ball.hide_render = True
slick, slick2 = build_scammer("A"), build_scammer("B", loc=(.9, 0, 0))
who = {"walter": w, "slick": slick}; slick["root"].location.x = -.9; bpy.context.view_layer.update()
S.frame_on(cam, [w, slick, slick2], "wide"); ask("two different people", None)
who = {"slick": slick, "slick2": slick2}; ask("the same figure twice", "same figure"); ask("twins on purpose", None, twins=True)
print("ALL GOOD" if not bad else f"FAULTS: {bad}")
sys.exit(bool(bad))
