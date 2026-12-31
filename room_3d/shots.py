"""The camera that never cuts a head off (3D). Works with every figure from shorts_characters.py.

    frame_on(cam, [walter], "close")                          the camera finds its own place: wide, full, medium, close
    frame_on(cam, [he, she], "medium", turn=25, up=10)        two people, 25 degrees from the side, 10 degrees from above
    frame_on(cam, [slick], "close", over=walter)              over Walter's shoulder at Slick
    faults(cam, {"walter": walter, "slick": slick}, speaker="walter")      [] = good, otherwise words: cut off, covered, too small
Call both AFTER the figures are posed (play, reach). In the loop: faults() for every 10th picture BEFORE rendering costs almost nothing.
Push in or drift: frame_on(..., tight=1.0 to 1.15) over the time of the shot.
"""
import contact
import math
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

# how much of the picture height the head (close, medium) or the whole body (full, wide) fills; the width is always kept too
FILL = {"close": 0.47, "medium": 0.36, "full": 0.60, "wide": 0.40}
FACE_Y = {"close": 0.58, "medium": 0.66, "full": 0.52, "wide": 0.50}      # where the middle of the heads or bodies is, 0 = bottom: captions stay free below


def _meshes(o):
    return [c for c in [o, *o.children_recursive] if c.type == "MESH" and not c.hide_render]


def _corners(objs):
    """Real points of the shape (boxes around turned things are far too big)."""
    out = []
    for o in objs:
        v = o.data.vertices
        out += [o.matrix_world @ v[i].co for i in range(0, len(v), max(1, len(v) // 60))]
    return out


def body(char, part="all"):
    """Points of the head or of the whole figure, as it stands now."""
    bpy.context.view_layer.update()
    return _corners(_meshes(char["head"] if part == "head" else char["root"]))


def _aim(cam, loc, target):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()


def _box(cam, pts):
    v = [world_to_camera_view(bpy.context.scene, cam, p) for p in pts]
    return min(p.x for p in v), max(p.x for p in v), min(p.y for p in v), max(p.y for p in v), min(p.z for p in v)


def frame_on(cam, chars, size="medium", turn=0.0, up=4.0, lens=40.0, tight=1.0, over=None):
    """Puts the camera where these figures fill the picture as the size says. turn: degrees to the side (+ = from our right)."""
    pts = [p for c in chars for p in body(c, "head" if size in ("close", "medium") else "all")]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    mid = (lo + hi) / 2
    cam.data.lens = lens
    a, b = math.radians(turn), math.radians(up)
    way = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
    if over:                                                  # behind the other one's shoulder, looking past his head
        h = body(over, "head")
        other = sum(h, Vector()) / len(h)
        d = (other - mid)
        flat = Vector((d.x, d.y, 0)).normalized()
        side = Vector((-flat.y, flat.x, 0)) * (1 if turn >= 0 else -1)
        way = (flat + side * 0.78 + Vector((0, 0, 0.16))).normalized()
    want, dist, target = FILL[size] * tight, 3.0, mid.copy()
    for _ in range(14):                                       # come closer or go away until it fits
        _aim(cam, target + way * dist, target)
        x0, x1, y0, y1, z = _box(cam, pts)
        if z <= 0.05:
            dist *= 1.6
            continue
        dist *= max(0.4, min(2.5, max((x1 - x0) / (0.94 if size != "wide" else 0.80), (y1 - y0) / want)))
        scale = 2 * dist * math.tan(cam.data.angle / 2)       # metres across the longer side of the picture
        m = cam.matrix_world.to_3x3()
        r = bpy.context.scene.render
        w, h = (scale * r.resolution_x / max(r.resolution_x, r.resolution_y), scale * r.resolution_y / max(r.resolution_x, r.resolution_y))
        target += m @ Vector((((x0 + x1) / 2 - 0.5) * w, ((y0 + y1) / 2 - FACE_Y[size]) * h, 0))
    _aim(cam, target + way * dist, target)
    return cam.location.copy()


def faults(cam, chars, speaker=None, small=0.055, rest=None, held=(), lies=(), air=(), twins=False,
           signs=(), hero_props=(), caption_y=0.22):
    """What is wrong with this picture, in words. chars = the figures who should be SEEN, {name: figure}.
    rest = all the others in the room: they may be away or whole, but never stand there without a head.
    held, lies, air, twins: who holds what, what lies, what may fly, who may look the same (see contact.loose).
    signs: 3D sign/calendar objects checked for edge clipping and occlusion by other props.
    hero_props: held hero objects checked to stay above the bottom caption band (y >= caption_y)."""
    sc, dg, out = bpy.context.scene, bpy.context.evaluated_depsgraph_get(), []
    eye = cam.matrix_world.translation
    for name, c in chars.items():
        head = body(c, "head")
        x0, x1, y0, y1, z = _box(cam, head)
        if z <= 0 or x1 < 0 or x0 > 1 or y1 < 0 or y0 > 1:
            out.append(f"{name} is not in the picture")
            continue
        cut = max(0, -x0) / (x1 - x0) + max(0, x1 - 1) / (x1 - x0) + max(0, y1 - 1) / (y1 - y0) + max(0, -y0) / (y1 - y0)
        if cut > 0.12:
            out.append(f"{name}: {min(1, cut):.0%} of the head is cut off")
        if y1 - y0 < small:
            out.append(f"{name}: the head is tiny ({y1 - y0:.0%} of the height)")
        mine = {o.name for o in _meshes(c["root"])}
        mid = sum(head, Vector()) / len(head)
        right = cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
        above = cam.matrix_world.to_3x3() @ Vector((0, 1, 0))
        r = min(max(p.z for p in head) - min(p.z for p in head), 0.8) * 0.22
        hidden, by = 0, {}
        spots = [mid + right * (r * i) + above * (r * j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        for p in spots:
            d = (p - eye)
            ok, _, _, _, ob, _ = sc.ray_cast(dg, eye + d.normalized() * 0.06, d.normalized(), distance=max(0.01, d.length - 0.06))
            if ok and ob.name not in mine and not ob.hide_render:
                hidden += 1
                by[ob.name] = by.get(ob.name, 0) + 1
        if hidden >= (3 if name == speaker else 5):
            out.append(f"{name}: the face is covered by {max(by, key=by.get)}")
    m, tan = cam.matrix_world.to_3x3(), math.tan(cam.data.angle / 2)
    rx, ry = (x / max(sc.render.resolution_x, sc.render.resolution_y) for x in (sc.render.resolution_x, sc.render.resolution_y))
    grid = [(i / 4 - 1, j / 6 - 1) for i in range(9) for j in range(13)]
    empty = sum(not sc.ray_cast(dg, eye, (m @ Vector((x * tan * rx, y * tan * ry, -1))).normalized())[0] for x, y in grid) / len(grid)
    if empty > 0.04:
        out.append(f"the camera looks past the walls into nothing ({empty:.0%} of the picture): turn it, lower it, or build that wall")
    for name, c in (rest or {}).items():
        see = lambda pts: sum(0 < v.x < 1 and 0 < v.y < 1 and v.z > 0 for v in (world_to_camera_view(sc, cam, p) for p in pts)) / max(1, len(pts))
        face, whole = see(body(c, "head")), see(body(c))
        if whole > 0.12 and face < 0.75:
            out.append(f"{name} stands in the background without a whole head: turn the camera (turn=), or take {name} out of this picture")
    for s_obj in (signs or ()):
        s_meshes = _meshes(s_obj)
        if not s_meshes:
            continue
        s_pts = _corners(s_meshes)
        x0, x1, y0, y1, z = _box(cam, s_pts)
        if z <= 0 or x0 < -0.02 or x1 > 1.02 or y0 < -0.02 or y1 > 1.02:
            out.append(f"sign {s_obj.name} is clipped at the frame edge (x=[{x0:.2f},{x1:.2f}], y=[{y0:.2f},{y1:.2f}])")
        own_s = {o.name for o in s_meshes}
        lo_s = Vector([min(p[i] for p in s_pts) for i in range(3)])
        hi_s = Vector([max(p[i] for p in s_pts) for i in range(3)])
        mid_s = (lo_s + hi_s) / 2
        blocked, by = 0, {}
        for ix in (-0.32, 0.0, 0.32):
            for iz in (-0.30, 0.0, 0.30):
                p = Vector((mid_s.x + ix * (hi_s.x - lo_s.x), lo_s.y, mid_s.z + iz * (hi_s.z - lo_s.z)))
                d = p - eye
                if d.length < 0.08:
                    continue
                ok, _, _, _, ob, _ = sc.ray_cast(dg, eye + d.normalized() * 0.06, d.normalized(), distance=max(0.01, d.length - 0.08))
                if ok and ob.name not in own_s and not ob.hide_render:
                    blocked += 1
                    by[ob.name] = by.get(ob.name, 0) + 1
        if blocked >= 2:
            out.append(f"sign {s_obj.name} is covered by {max(by, key=by.get)} ({blocked}/9 samples)")
    for p_obj in (hero_props or ()):
        p_meshes = _meshes(p_obj)
        if not p_meshes:
            continue
        p_pts = _corners(p_meshes)
        _, _, y0, _, z = _box(cam, p_pts)
        if z > 0 and y0 < caption_y:
            out.append(f"prop {p_obj.name} sits inside the caption band (y={y0:.2f} < {caption_y:.2f})")
    try:                                                                       # hands that only seem to hold, things and people in the air, look-alikes
        out += contact.loose({**chars, **(rest or {})}, held=held, lies=lies, air=air, twins=twins)
    except (KeyError, AttributeError) as e:
        out.append(f"the hand check could not run ({e!r}): this figure is built differently, look at the hands yourself")
    return out
