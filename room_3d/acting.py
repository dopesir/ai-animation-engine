"""Hands that really reach things and people (3D figures: Walter, Slick).

    reach(slick, "R", (0.3, 0.1, 1.9))                    the hand goes to this place in the room, the elbow bends by itself
    reach(walter, "L", spot(walter, "head", (0.36, -0.1, 0)))     his own cheek; same with another figure = they touch
    hold_flat(walter, "R", card, (-.17, 0, -.1), (1, 0, 0), (0, -1, 0))   he really holds a card, phone or paper: fingers behind, thumb in front.
                                                          It returns the cm his arm is too short: must be 0, else he only SEEMS to hold it
    pierces(card, (.175, .28), head_parts)                does the card cut through his nose or hat? Ask for every picture BEFORE rendering: must be 0
    throw(coin, t, 1.7, (0, 0, 1.8), (0.5, -0.4, 2.2))      a coin flies and lies down
Example scene, the standard: examples/first_room
Call reach() after play(), it overwrites only that arm.
"""
import math
import bpy
from mathutils import Matrix, Vector


def spot(char, part, off=(0, 0, 0)):
    """A place on a figure (head, torso, pelvis) in the room."""
    bpy.context.view_layer.update()
    return char[part].matrix_world @ Vector(off)


def reach(char, side, target, out=0.5, palm=None):
    """side L or R (L = left in the picture when he looks at us). out = how far the elbow stands off the body. Returns how many cm are missing."""
    bpy.context.view_layer.update()
    arm = char["arms"][side]
    sh, el, hd = arm["shoulder"], arm["elbow"], arm["hand"]
    sg = -1 if side == "L" else 1
    sh.rotation_euler = el.rotation_euler = (0, 0, 0)
    u, v = Vector(el.location), Vector(hd.location) + Vector((0, 0, -0.07))      # to the middle of the hand
    p = (sh.parent.matrix_world @ Matrix.Translation(sh.location)).inverted() @ Vector(target)
    a, b, d = u.length, v.length, p.length
    k = max(abs(a - b) + 1e-3, min(a + b - 1e-3, d))
    n = p.normalized()
    c = (a * a + k * k - b * b) / (2 * k)
    pole = Vector((sg * out, 0.25, -1.0))
    pole = (pole - n * pole.dot(n)).normalized()
    e = n * c + pole * math.sqrt(max(0.0, a * a - c * c))
    qs = u.rotation_difference(e)
    sh.rotation_euler = qs.to_euler("XYZ")
    f = qs.inverted() @ (n * k - e)
    el.rotation_euler = v.rotation_difference(f).to_euler("XYZ")
    hd.rotation_euler = tuple(math.radians(x) for x in (palm or (0, 0, 0)))
    return max(0.0, d - k) * 100 * (sh.parent.matrix_world.to_scale().x)


def hold_flat(char, side, thing, edge, into, front, thick=0.02, thumb_front=True, out=0.6):
    """A hand that really holds a card, phone or paper by its edge: four fingers flat on one side, the thumb on the other.
    edge, into, front in the thing's own axes: a point on the edge (middle of the thickness), the direction from there into the
    thing, and the side the viewer sees. thumb_front=False: the fingers are on the viewer's side. thick = its thickness, unscaled.
    Move the thing first, then call this. Do NOT call set_hand_grip for this hand afterwards. Returns how many cm the arm is too short."""
    bpy.context.view_layer.update()
    arm = char["arms"][side]
    sh, el, hd = arm["shoulder"], arm["elbow"], arm["hand"]
    tp = bpy.data.objects[hd["thumb_piv"]]
    sd = hd.get("side", 1)
    s = abs(tp.location.x) / 0.054                                 # size of this hand
    m3 = thing.matrix_world.to_3x3()
    I, N = (m3 @ Vector(into)).normalized(), (m3 @ Vector(front)).normalized()
    if not thumb_front:
        N = -N
    R = Matrix((N.cross(I), -N, -I)).transposed()                  # hand axes in the world: fingers along I, palm towards N
    ws = sh.parent.matrix_world.to_scale().x
    h = thick * m3.col[0].length / ws / s / 2
    g = Vector((0, -(0.023 + h), -0.076)) * s                      # where the edge lies in the hand
    wrist = thing.matrix_world @ Vector(edge) - R @ g * ws
    # arm: shoulder and elbow bring the wrist there
    sg = -1 if side == "L" else 1
    sh.rotation_euler = el.rotation_euler = (0, 0, 0)
    u, v = Vector(el.location), Vector(hd.location)
    p = (sh.parent.matrix_world @ Matrix.Translation(sh.location)).inverted() @ wrist
    a, b, d = u.length, v.length, p.length
    k = max(abs(a - b) + 1e-3, min(a + b - 1e-3, d))
    n = p.normalized()
    c = (a * a + k * k - b * b) / (2 * k)
    pole = Vector((sg * out, 0.25, -1.0))
    pole = (pole - n * pole.dot(n)).normalized()
    e = n * c + pole * math.sqrt(max(0.0, a * a - c * c))
    qs = u.rotation_difference(e)
    qe = v.rotation_difference(qs.inverted() @ (n * k - e))
    sh.rotation_euler, el.rotation_euler = qs.to_euler("XYZ"), qe.to_euler("XYZ")
    hd.scale.x = -abs(hd.scale.x)                                  # the toy hand is built the other way round: turned over, the thumb is on top
    base = sh.parent.matrix_world.to_quaternion() @ qs @ qe
    hd.rotation_euler = (base.inverted() @ R.to_quaternion()).to_euler("XYZ")
    # fingers flat on the one side, thumb on the other
    for i, kn in enumerate(hd["finger_knuckles"]):
        bpy.data.objects[kn].rotation_euler.x = math.radians(-11)
    tp.scale.z = 1.75                                              # long enough to lie over the edge
    tp.location.y = -0.036 * s                                     # and its root in front, so that the edge lies between thumb and fingers
    x, y = 0.036 * sd, -(0.036 + 2 * h)
    tp.rotation_euler = Vector((0, 0, -1)).rotation_difference(Vector((x, y, -math.sqrt(0.125 ** 2 - x * x - y * y)))).to_euler("XYZ")
    return max(0.0, d - k) * 100 * ws


def pierces(thing, half, objs):
    """Does a flat thing cut through somebody? half = (half width, half height) in the thing's own x and z. objs = meshes that must stay on one side,
    for example everything on his head. Returns (centimetres it is in, name of the part), (0, "") when it is free. Call it for every picture BEFORE rendering."""
    import numpy as np
    bpy.context.view_layer.update()
    inv = np.array(thing.matrix_world.inverted())
    k = thing.matrix_world.to_scale().x
    worst = (0.0, "")
    for o in objs:
        if o.hide_render or o.type != "MESH":
            continue
        v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v)
        w = np.c_[v.reshape(-1, 3), np.ones(len(v) // 3)] @ np.array(o.matrix_world).T @ inv.T
        i = (abs(w[:, 0]) < half[0]) & (abs(w[:, 2]) < half[1])
        if i.any() and w[i, 1].min() < 0 < w[i, 1].max():            # points on both sides of it
            d = min(-w[i, 1].min(), w[i, 1].max()) * k * 100
            if d > worst[0]:
                worst = (round(float(d), 1), o.name)
    return worst


def throw(coin, t, t0, start, speed, spin=9.0, ground=0.03, g=7.0):
    """One coin in the air: starts at t0, flies, lies down."""
    dt = t - t0
    coin.hide_render = coin.hide_viewport = dt < 0
    if dt < 0:
        return
    x, y, z = start
    vx, vy, vz = speed
    fall = (vz + math.sqrt(vz * vz + 2 * g * max(0.0, z - ground))) / g
    s = min(dt, fall)
    coin.location = (x + vx * s, y + vy * s, z + vz * s - 0.5 * g * s * s)
    coin.rotation_euler = (s * spin, s * spin * 0.6, s * 3) if dt < fall else (0, 0, s * 3)
