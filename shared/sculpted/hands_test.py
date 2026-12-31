"""Do the checks for hands see what a person sees? python shared/sculpted/hands_test.py (about 10 s, nothing is drawn)"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def inside():
    import bpy
    from mathutils import Vector
    import bodies as B, people as P, place as L, stuff as S, stage
    bpy.ops.wm.read_factory_settings(use_empty=True); L.block("table", (0, -.20, .55), (1.4, .50, .03), S.plain("T", "#7a4a2a"), wonky=0, soft=0); top = .565
    cup = L.lathe("mug", [(0, 0), (.05, 0), (.05, .10), (0, .10)], S.plain("M", "#ffffff"), (0, -.5, 2)); L.camera((0, -2.6, .95), (0, 0, .85), 50); cam = bpy.context.scene.camera
    p = B.person("Test", {**P.BASE, "hair": "bald"}, B.JACKET); who = {"test": p}; bad = 0

    def look(name, want):
        nonlocal bad
        bpy.context.view_layer.update(); _, F = stage.seen(who); F = [f for f in F if "hand" in f or "mouth" in f]; ok = (not F) if want is None else len(F) == 1 and want in F[0]; bad += not ok
        print("RESULT", "PASS" if ok else "FAIL", name, F or "")
    for s, x in (("L", -.14), ("R", .14)):
        B.rest(p, s, x, -.20, top)
    look("two hands that lie on the table: nothing to say", None)
    low = [B._low(p["arms"][s]) - top for s in "LR"]; ok = all(-.001 < v < .004 for v in low); bad += not ok; print("RESULT", "PASS" if ok else "FAIL", "they touch it and do not float", [round(v * 1000, 1) for v in low], "mm")
    B.reach(p, "R", (.14, -.20, top + .044), palm="down", point=(0, -.78, -.60)); look("fingers slanting through the table", "hand R is stuck"); B.rest(p, "R", .14, -.20, top)
    m = p["head"]["root"].matrix_world @ Vector((0, 0, p["head"]["mouth_z"])); cup.location = (0, -.50, m.z - .07); look("a mug before the mouth", "in front of the mouth")
    p["drinks"] = 1; look("he drinks: that is meant", None); cup.location.z = 2
    for c in (.45, .62, .9):                                                    # gripping: the tip of the thumb lies in front of the palm, not out at the side
        B.fingers(p, "R", c); bpy.context.view_layer.update(); a = p["arms"]["R"].pose.bones; tip, root, hand = a["thumb1"].tail, a["index0"].head, a["hand"]
        v = hand.matrix.to_3x3() @ hand.bone.matrix_local.to_3x3().inverted(); q = v.inverted() @ (tip - root); ok = q.y < -.02 and abs(q.x) < .035; bad += not ok
        print("RESULT", "PASS" if ok else "FAIL", f"thumb at curl {c}: {abs(q.x) * 100:.1f} cm beside the index finger, {-q.y * 100:.1f} cm in front of the palm")
    print("RESULT", "ALL PASS" if not bad else f"{bad} FAILED")


if __name__ == "__main__":
    if "--" in sys.argv:
        inside()
    else:
        import make
        r = subprocess.run([make.blender(), "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.abspath(__file__), "--"], capture_output=True, text=True, encoding="utf-8", errors="replace"); L = [x[7:] for x in r.stdout.splitlines() if x.startswith("RESULT")]
        print("\n".join(L) or (r.stdout + r.stderr)[-1500:]); sys.exit(0 if L and L[-1] == "ALL PASS" else 1)
