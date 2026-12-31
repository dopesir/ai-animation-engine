"""Makes pencil_hand.png + .json (where the tip is): blender -b --factory-startup -P pencil_hand.py. Needed again only if the hand should look different."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
bpy.ops.wm.read_factory_settings(use_empty=True)
import bodies as B, people as P, place as L, stuff as S
p = B.person("Drawer", P.LANKY, B.JACKET); p["root"].location, p["root"].rotation_euler.z = (.30, -.42, -.62), math.pi
B.reach(p, "L", (.05, -.03, .045), palm=(-.62, -.20, -.75), point=(-.62, .74, -.20)); B.fingers(p, "L", [.30, .42, .58, .72, .85], 0)
bpy.context.view_layer.update(); a = p["arms"]["L"]; e = lambda n, end=True: a.matrix_world @ (a.pose.bones[n].tail if end else a.pose.bones[n].head)
names = [b.name for b in a.pose.bones]; f1 = next(n[:-1] for n in names if n.startswith(("index", "point", "fore0", "first"))) if any(n.startswith(("index", "point", "first")) for n in names) else "index"
last = lambda f: sorted(n for n in names if n[:-1] == f)[-1]; grip = (e(last(f1)) + e(last("thumb"))) / 2; web = (e(f1 + "0", False) + e("thumb0", True)) / 2 + Vector((.012, -.004, .022))
d = (grip - web).normalized(); d.z = min(d.z, -.45); d.normalize(); tip = grip + d * .046; print("PENCIL", tuple(round(v, 3) for v in (*tip, *grip, *web)))
q = lambda s: tip - d * s
L.tube("wood", [q(.014), q(.09), q(.165)], [.0052, .0052, .0052], S.painted_wood("Pencil", "#2b2d33", worn=.12), 6, 2); L.tube("cone", [q(.003), q(.008), q(.0145)], [.0012, .0030, .0052], S.plain("Raw", "#cfa06a", .8), 12, 2); L.tube("lead", [q(0), q(.0015), q(.0035)], [.0003, .0007, .0014], S.plain("Lead", "#26262a", .4), 10, 2)
L.area("sun", (-.5, .5, 1.0), (.05, 0, 0), 26, .35, (1, .95, .88)); L.area("fill", (.6, -.2, .9), (.05, 0, 0), 10, .8, (.85, .9, 1))
c = L.camera((.085, -.085, 1.4), (.085, -.0849, 0), 50, size=(900, 900), samples=128, out=os.path.join(HERE, "pencil_hand.png")); c.data.type = "ORTHO"; c.data.ortho_scale = .30; c.rotation_euler = (0, 0, 0)
sc = bpy.context.scene; sc.render.film_transparent = True; sc.render.image_settings.color_mode = "RGBA"; bpy.context.view_layer.update(); v = world_to_camera_view(sc, c, tip)
json.dump({"tip": [round(v.x * 900), round((1 - v.y) * 900)]}, open(os.path.join(HERE, "pencil_hand.json"), "w")); bpy.ops.render.render(write_still=True)
