"""Do hands really hold, do feet really stand? Numbers from the room itself, before a picture is drawn.

    grip(walter, "R", phone)                    closes every finger and the thumb by itself until they lie on the thing. Call it after reach()
    touching(walter, "R", phone)                {"parts": 3, "gap": 0.4, "deep": 0.0}: how many of the 6 parts lie on it, cm away, cm inside it
    loose({"walter": walter}, held=[("walter", "R", phone)], lies=[coin])      [] = good, otherwise words
Ask loose() for every 10th picture BEFORE rendering, like shots.faults(). held = who holds what in this picture, lies = things that lie
somewhere, air = who or what jumps, falls or flies on purpose (the beginning of the name is enough: "Rain"). By itself it asks for everybody you see: does he stand or sit on something,
and is there a thing in the air beside a hand that nobody really holds?
"""
import math
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SOFT = ("puff", "dust", "smoke", "cloud", "steam", "spark", "glow", "thread")      # nobody can sit on these
NEAR, DEEP, PARTS = 1.5, 3.5, 3            # cm a part may be away and still lies on it; cm it may be inside; parts (of palm, 4 fingers, thumb) that must lie on it


def _all(o):
    return [c for c in [o, *o.children_recursive] if c.type == "MESH" and not c.hide_render]


def _pts(o, most=160):
    v = o.data.vertices
    return [o.matrix_world @ v[i].co for i in range(0, len(v), max(1, len(v) // most))]


def _tree(objs):
    pts, faces = [], []
    for o in objs:
        n = len(pts)
        pts += [o.matrix_world @ v.co for v in o.data.vertices]
        faces += [[n + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(pts, faces) if faces else None


def _far(tree, pts):
    """cm from these points to the surface; below 0 = inside."""
    best = 1e9
    for p in pts:
        q, n, _, d = tree.find_nearest(p)
        if q is not None:
            best = min(best, (-d if (p - q).dot(n) < 0 else d) * 100)
    return best


def _parts(hand):
    """The six parts of a toy hand: palm, four fingers, thumb."""
    get = bpy.data.objects.get
    out = [[c for c in hand.children if c.type == "MESH"]]
    out += [_all(get(k)) for k in hand.get("finger_knuckles", [])]
    return [p for p in out + [_all(get(hand["thumb_piv"]))] if p]


def touching(char, side, thing):
    bpy.context.view_layer.update()
    tree = _tree(_all(thing))
    parts = _parts(char["arms"][side]["hand"])
    d = [_far(tree, [p for o in part for p in _pts(o)]) for part in parts]
    thumb_on = bool(d) and d[-1] <= NEAR + 0.5
    return {"parts": sum(x <= NEAR for x in d), "thumb": thumb_on, "gap": round(max(0.0, min(d)), 1), "deep": round(max(0.0, -min(d)), 1), "each": [round(x, 1) for x in d]}


def grip(char, side, thing, most=115):
    """Every finger and the opposing thumb close on their own until they lie on the thing (idea: autogrip and GripKit). Returns touching()."""
    hand, get = char["arms"][side]["hand"], bpy.data.objects.get
    bpy.context.view_layer.update()
    tree = _tree(_all(thing))
    for kn in hand.get("finger_knuckles", []):
        piv = get(kn)
        best = (1e9, 0.0)
        for k in range(0, most + 1, 5):
            piv.rotation_euler[0] = -math.radians(k)
            bpy.context.view_layer.update()
            d = _far(tree, [p for o in _all(piv) for p in _pts(o, 60)])
            if abs(d) < best[0]:
                best = (abs(d), piv.rotation_euler[0])
            if d <= 0.2:
                break
        piv.rotation_euler[0] = best[1]
    tp = get(hand["thumb_piv"])
    sd = float(hand.get("side", 1))
    best_t = (1e9, tp.rotation_euler.x, tp.rotation_euler.y)
    # Sweep both forward curl (x) and across-palm swing (y) so the thumb opposes fingers on cards, phones, coins, and handles
    for kx in (16, -5, -24, -44):
        for ky in range(0, most + 1, 10):
            tp.rotation_euler.x = math.radians(kx)
            tp.rotation_euler.y = math.radians(sd * (38.0 - ky))
            bpy.context.view_layer.update()
            d = _far(tree, [p for o in _all(tp) for p in _pts(o, 60)])
            if abs(d) < best_t[0]:
                best_t = (abs(d), tp.rotation_euler.x, tp.rotation_euler.y)
            if d <= 0.2:
                break
        if best_t[0] <= 0.2:
            break
    tp.rotation_euler.x, tp.rotation_euler.y = best_t[1], best_t[2]
    return touching(char, side, thing)


def _under(objs, rest):
    """cm between the lowest points of these meshes and what is under them (below 0 = sunk in)."""
    pts = [p for o in objs for p in _pts(o)]
    low, out = min(p.z for p in pts), []
    up = Vector((0, 0, min(0.35, (max(p.z for p in pts) - low) / 2)))      # start inside the thing itself, not above the hand over it
    for p in sorted(pts, key=lambda p: p.z)[:40]:
        hit = rest.ray_cast(p + up, Vector((0, 0, -1)), 6.0)[0] if p.z < low + 0.03 else None
        if hit is not None:
            out.append((p.z - hit.z) * 100)
    return min(out, key=abs) if out else None


def _carried(char, rest):
    """The same for a figure: seat, left leg and right leg one by one. One of them has to rest on something, the others may hang."""
    parts = [[c for c in char["pelvis"].children if c.type == "MESH" and not c.hide_render]] + [_all(char["legs"][s]["hip"]) for s in "LR"]
    gaps = [g for g in (_under(p, rest) for p in parts if p) if g is not None]
    return min(gaps, key=abs) if gaps else None


def _things(chars):
    """Whole small things in the room that belong to nobody: [(top object, its meshes)]."""
    own = {o.name for c in chars.values() for o in [c["root"], *c["root"].children_recursive]}
    tops = {}
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.hide_render or o.name in own or any(w in o.name.lower() for w in SOFT):
            continue
        top = o
        while top.parent:
            top = top.parent
        if top.name not in own:
            tops.setdefault(top.name, (top, []))[1].append(o)
    out = []
    for top, objs in tops.values():
        c = [o.matrix_world @ Vector(b) for o in objs for b in o.bound_box]
        if max(max(p[i] for p in c) - min(p[i] for p in c) for i in range(3)) < 0.9:
            out.append((top, objs))
    return out


def _looks(char):
    """What he is made of: every visible part with its size and colour."""
    out = set()
    for o in _all(char["root"]):
        m = o.active_material
        n = m.node_tree.nodes.get("Principled BSDF") if m and m.node_tree else None
        c = n.inputs["Base Color"].default_value if n else (m.diffuse_color if m else (0, 0, 0))
        d = sorted(round(x, 2) for x in o.dimensions)
        out.add((len(o.data.vertices), *d, *(round(x, 1) for x in list(c)[:3])))
    return out


def loose(chars, held=(), lies=(), air=(), twins=False):
    """twins=True: they are meant to look the same."""
    bpy.context.view_layer.update()
    sc = bpy.context.scene

    def there(c):
        v = [world_to_camera_view(sc, sc.camera, p) for o in _all(c["root"])[::3] for p in _pts(o, 6)]
        return any(0 < p.x < 1 and 0 < p.y < 1 and 0 < p.z < 15 for p in v)

    seen = {n: c for n, c in chars.items() if not c["root"].hide_render and there(c)}
    air = tuple(air)
    room = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.hide_render and not any(w in o.name.lower() for w in SOFT)]
    out, asked = [], {(n, s) for n, s, _ in held}

    def height(mine, char=None):
        names = {o.name for o in mine}
        tree = _tree([o for o in room if o.name not in names])
        return None if tree is None else _carried(char, tree) if char else _under(mine, tree)

    for name, side, thing in held:
        r = touching(chars[name], side, thing)
        if r["parts"] < PARTS or not r.get("thumb", False):
            why = "thumb is not gripping" if r["parts"] >= PARTS else f"{r['parts']} of 6 parts lie on it"
            out.append(f"{name}: hand {side} only seems to hold {thing.name} ({why}): reach closer, then contact.grip()")
        elif r["deep"] > DEEP:
            out.append(f"{name}: hand {side} is {r['deep']} cm inside {thing.name}")
    small = _things(chars)
    for name, c in seen.items():
        for side in "LR":
            palm = c["arms"][side]["hand"].matrix_world @ Vector((0, 0, -0.08))
            for top, objs in small:
                if (name, side) in asked or min((o.matrix_world.translation - palm).length for o in objs) > 0.45:
                    continue
                r = touching(c, side, top)
                if r["gap"] < 6 and r["parts"] < PARTS and not top.name.startswith(air or ("\0",)) and (height(objs) or 99) > 2:
                    out.append(f"{top.name} hangs in the air beside {name}'s hand {side} ({r['parts']} of 6 parts lie on it): reach closer, then contact.grip()")
    names = list(seen)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            A, B = _looks(seen[a]), _looks(seen[b])
            if not twins and len(A & B) > 0.7 * min(len(A), len(B)):
                out.append(f"{a} and {b} are the same figure ({len(A & B) / min(len(A), len(B)):.0%} equal parts): give one other hair, another face and other clothes")
    for name, mine, low, char in [(n, _all(c["root"]), -10, c) for n, c in seen.items() if n not in air] + [(o.name, _all(o), -2, None) for o in lies]:
        gap = height(mine, char)
        if gap is None:
            out.append(f"{name}: nothing at all is under it")
        elif gap > 3:
            out.append(f"{name} hovers {gap:.0f} cm above what is under it")
        elif gap < low and name not in air:
            out.append(f"{name} is sunk {-gap:.0f} cm into what is under it")
    return out
