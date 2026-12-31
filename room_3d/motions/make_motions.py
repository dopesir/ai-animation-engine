"""Turns a movement pack (GLB, Quaternius Universal Animation Library, CC0) into angles for OUR figures: motions.json.
    blender -b --python make_motions.py -- PACK.glb
Our arms and legs are two parts that hang down and bend at one hinge, so every pose can be converted exactly.
Our side L is the picture's left, which is the actor's RIGHT."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = 30
bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index("--") + 1])
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
arm.animation_data_create()
for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)
W = arm.matrix_world.to_3x3().normalized()
REST = {b.name: (W @ b.matrix_local.to_3x3()).normalized() for b in arm.data.bones}


def limb(parent, a, b, c, hinge_back):
    """Two-part limb a-b-c as Euler angles in the parent's frame. hinge_back: knees bend backwards, elbows forwards."""
    inv = parent.transposed()
    up, lo = (inv @ (b - a)).normalized(), (inv @ (c - b)).normalized()
    bend = up.angle(lo)
    z = -up
    side = lo - up * lo.dot(up)
    base = Vector((0, 1, 0)) - z * z.y
    y = side.normalized() * (1 if hinge_back else -1) if side.length > 1e-4 else base.normalized()
    k = min(1.0, bend / math.radians(18))              # nearly straight: the hinge has no direction of its own
    if base.length > 1e-3:
        y = (y * k + base.normalized() * (1 - k)).normalized()
        y = (y - z * y.dot(z)).normalized()
    R = Matrix((y.cross(z), y, z)).transposed()
    return R, (bend if hinge_back else -bend)


def euler(R, prev):
    e = R.to_euler("XYZ", prev) if prev else R.to_euler("XYZ")
    return e


out = {}
print("ACTIONS", [a.name for a in bpy.data.actions][:6])
for act in sorted(bpy.data.actions, key=lambda a: a.name):
    arm.animation_data.action = act
    if hasattr(arm.animation_data, "action_slot") and getattr(act, "slots", None):
        arm.animation_data.action_slot = act.slots[0]
    f0, f1 = act.frame_range
    rows, prev = [], {}
    for f in range(int(round(f0)), int(round(f1)) + 1):
        bpy.context.scene.frame_set(f)
        pb = arm.pose.bones
        P = {n: arm.matrix_world @ pb[n].head for n in ("pelvis", "upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r",
                                                       "thigh_l", "calf_l", "foot_l", "thigh_r", "calf_r", "foot_r")}
        D = {n: (W @ pb[n].matrix.to_3x3()).normalized() @ REST[n].transposed() for n in ("pelvis", "spine_03", "Head", "foot_l", "foot_r")}
        leg = sum((P["thigh_" + s] - P["calf_" + s]).length + (P["calf_" + s] - P["foot_" + s]).length for s in "lr") / 2
        mats = {"pelvis": D["pelvis"], "torso": D["pelvis"].transposed() @ D["spine_03"], "head": D["spine_03"].transposed() @ D["Head"]}
        row = {"up": round((P["pelvis"].z) / leg, 4), "x": round(P["pelvis"].x / leg, 4), "y": round(P["pelvis"].y / leg, 4)}
        for ours, s in (("L", "r"), ("R", "l")):
            Ra, el = limb(D["spine_03"], P["upperarm_" + s], P["lowerarm_" + s], P["hand_" + s], False)
            Rl, kn = limb(D["pelvis"], P["thigh_" + s], P["calf_" + s], P["foot_" + s], True)
            mats["arm_" + ours], mats["leg_" + ours] = Ra, Rl
            mats["ankle_" + ours] = (D["pelvis"] @ Rl @ Matrix.Rotation(kn, 3, "X")).transposed() @ D["foot_" + s]
            row["elbow_" + ours], row["knee_" + ours] = round(math.degrees(el), 1), round(math.degrees(kn), 1)
        for k, R in mats.items():
            prev[k] = euler(R, prev.get(k))
            row[k] = [round(math.degrees(v), 1) for v in prev[k]]
        rows.append(row)
    name = act.name.replace("_" + arm.name, "").split(".")[0]
    out[name] = {"fps": 30, "loop": name.endswith("_Loop"), "frames": rows}
stand = out["Idle_Loop"]["frames"][0]["up"]
out = {"_about": "Quaternius Universal Animation Library 1 (CC0), angles for our figures, made by make_motions.py", "_stand": stand, **out}
Path(__file__).with_name("motions.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
print("MOTIONS", len(out) - 2, "stand", stand)
for n in ("Idle_Loop", "Push_Loop", "Idle_Talking_Loop"):
    print(n, out[n]["frames"][10])
