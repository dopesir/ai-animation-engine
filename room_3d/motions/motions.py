"""Finished body movements for our 3D figures (made from real movement, CC0). Inside Blender:

    from motions.motions import play, NAMES
    play(walter, "Idle_Talking_Loop", t)                 whole body at second t of the movement
    play(slick, "Dance_Loop", t, speed=1.2, loc=(0, 0, 0), rot_z=30)
    play(walter, "Idle_Talking_Loop", t, over={"arm_R": (-68, -10, 14), "elbow_R": (-44, 0, -8)})     this arm keeps holding the card
    play(walter, "Hit_Chest", t, mix=("Idle_Loop", 0.4))      40 % of another movement, for soft changes: slide the number over 0.3 s

Sitting on a chair or swimming: floor=False and set the height with loc. Pictures of eight movements: examples.jpg.
Hands, face and mouth stay yours (set_hand_grip, drive_drawn_face, shared/face_motion.py). Render on twos as before.
"""
import json
import math
from pathlib import Path

import bpy

_ALL = json.loads(Path(__file__).with_name("motions.json").read_text(encoding="utf-8"))
# Seen on our figures on 25 Dec 2026. All others: look at four pictures before you use them.
GOOD = ("Idle_Talking_Loop", "Sitting_Talking_Loop", "Push_Loop", "Dance_Loop", "Hit_Chest", "Death01", "PickUp_Table", "Walk_Loop")
SILLY = ("Fixing_Kneeling", "Crouch_Fwd_Loop", "Crouch_Idle_Loop", "Roll", "Swim_Fwd_Loop", "Swim_Idle_Loop")   # big head, short legs
NAMES = {n: round((len(m["frames"]) - 1) / m["fps"], 2) for n, m in _ALL.items() if not n.startswith("_")}


def pose_at(name: str, t: float, speed: float = 1.0) -> dict:
    m = _ALL[name]
    F, last = m["frames"], len(m["frames"]) - 1
    p = t * speed * m["fps"]
    p = p % last if m["loop"] and last else max(0.0, min(p, last))
    a, b, u = F[int(p)], F[min(int(p) + 1, last)], p - int(p)
    return {k: [x + (y - x) * u for x, y in zip(a[k], b[k])] if isinstance(a[k], list) else a[k] + (b[k] - a[k]) * u for k in a}


def _between(a, b, u):
    if isinstance(a, list):
        return [x + ((y - x + 180) % 360 - 180) * u for x, y in zip(a, b)]
    return a + (b - a) * u


def play(char, name: str, t: float, speed: float = 1.0, loc=None, rot_z=None, over=None, mix=None, frame=None, floor=True):
    p = pose_at(name, t, speed)
    if mix:
        q = pose_at(mix[0], t)
        p = {k: _between(p[k], q[k], mix[1]) for k in p}
    p.update(over or {})
    rig, stand = char, _ALL["_stand"]
    if "pelvis_rest_z" not in rig:
        rig["pelvis_rest_z"] = 0.50                                    # our figures stand with the pelvis at 0.50

    def turn(obj, deg):
        obj.rotation_euler = tuple(math.radians(v) for v in deg)
        if frame is not None:
            obj.keyframe_insert("rotation_euler", frame=frame)
    if loc is not None:
        rig["root"].location = loc
    if rot_z is not None:
        rig["root"].rotation_euler.z = math.radians(rot_z)
    pel = rig["pelvis"]
    pel.location.z = rig["pelvis_rest_z"] * p["up"] / stand
    if frame is not None:
        for path in ("location", "rotation_euler"):
            rig["root"].keyframe_insert(path, frame=frame)
    turn(pel, p["pelvis"])
    turn(rig["torso"], p["torso"])
    turn(rig["head"], p["head"])
    for s in "LR":
        el, kn = p["elbow_" + s], p["knee_" + s]
        turn(rig["arms"][s]["shoulder"], p["arm_" + s])
        turn(rig["arms"][s]["elbow"], el if isinstance(el, (list, tuple)) else (el, 0, 0))
        turn(rig["legs"][s]["hip"], p["leg_" + s])
        turn(rig["legs"][s]["knee"], kn if isinstance(kn, (list, tuple)) else (kn, 0, 0))
        turn(rig["legs"][s]["ankle"], p["ankle_" + s])
    # Our legs are short and our bellies round: whatever would go through the floor lifts the whole figure.
    bpy.context.view_layer.update()
    root = rig["root"].matrix_world
    size, ground = root.to_scale().z or 1.0, root.translation.z
    solid = [(pel, 0.24), (rig["torso"], 0.27), (rig["head"], 0.36)]
    for s in "LR":
        solid += [(rig["legs"][s]["knee"], 0.10), (rig["legs"][s]["ankle"], 0.055), (rig["arms"][s]["hand"], 0.05)]
    deep = min((o.matrix_world.translation.z - ground) / size - r for o, r in solid)
    if floor and deep < 0:
        pel.location.z -= deep
    if frame is not None:
        pel.keyframe_insert("location", frame=frame)
