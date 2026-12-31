"""Casting: every person of a scene big, from three sides, with feelings, before anything else is made. make.py cast FOLDER starts it.
The scene.py needs CAST = {"customer": ("Customer", P.LANKY, B.JACKET), ...}. Change numbers, cast again (about 10 s a person), until you would know the person by the shadow alone."""
import importlib.util
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import bodies as B  # noqa: E402
import people as P  # noqa: E402
import place as L  # noqa: E402
from stage import FEEL, aim  # noqa: E402

VIEWS = (("front", "calm", 0, 0, 0), ("three", "angry", 34, 0, .10), ("talk", "happy", -30, 0, .85), ("side", "doubt", 84, 0, 0), ("body", "smug", 24, 1, 0))


def feel(p, f, o):
    b, tn, up, dn, lid, _ = FEEL[f]
    P.talk(p["head"], open=o, wide=up, down=dn, blink=max(0, lid), brows=b, brow_turn=tn)


def main():
    folder, out, spp = sys.argv[sys.argv.index("--") + 1:][:3]; views = VIEWS if len(sys.argv) - sys.argv.index("--") < 5 else [v for v in VIEWS if v[0] in sys.argv[-1].split(",")]; os.makedirs(out, exist_ok=True); t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    spec = importlib.util.spec_from_file_location("scene", os.path.join(folder, "scene.py")); S_ = importlib.util.module_from_spec(spec); S_.STYLE = 2; spec.loader.exec_module(S_)
    L.camera((0, -2, 1), (0, 0, 1), 85, size=(540, 700)); L.quality(int(spp), 100); cam = bpy.context.scene.camera
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.030, .035, .060, 1)
    L.area("key", (-.9, -1.5, 1.9), (0, 0, 1), 48, .6, (1, .84, .64)); L.area("fill", (1.4, -1.6, 1.1), (0, 0, .9), 16, 1.4, (.78, .84, 1)); L.area("rim", (.9, 1.1, 1.8), (0, 0, 1), 42, .4, (.70, .78, 1)); L.area("rim2", (-1.0, 1.0, 1.4), (0, 0, 1), 18, .4, (1, .7, .4))
    for who, (name, face, body) in S_.CAST.items():
        p = B.person(name, face, body); root = p["root"]
        for s, t in ((-1, "L"), (1, "R")):
            B.reach(p, t, (s * .20, -.10, .47), palm="in", out=.4); B.fingers(p, t, .28, .3)
        for n, f, turn, whole, o in views:
            feel(p, f, o); root.rotation_euler.z = math.radians(turn); bpy.context.view_layer.update(); z = p["head"]["root"].matrix_world.translation.z
            aim(cam, *(((0, -3.2, z - .30), (0, 0, z - .48), 78) if whole else ((0, -1.9, z + .02), (0, 0, z), 118)))
            bpy.context.scene.render.filepath = os.path.join(out, f"{who}_{n}.png"); bpy.ops.render.render(write_still=True)
        for x in [root, *root.children_recursive]:
            x.hide_render = True
        print("CAST", who, round(time.time() - t0, 1), "s", flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
