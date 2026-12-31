"""Runs inside Blender (make.py starts it): time, acting, camera, pictures, and the check of every picture.

A scene.py has three things:
    def build():            makes the place and the people once, returns {"customer": person, ...}
    def pose(t, V, who):    puts everything where it is at second t (who = what build() returned)
    def shots(V):           [(second, dict(at=, look=, lens=, focus=, blur=, to=(at, look)))]   to = where the camera slowly goes
Help for pose():
    mix(t, (1.0, a), (1.6, b), ...)      from a to b with a soft start and end; numbers or places
    act(p, "customer", t, V, feel="angry", at=other)     mouth, blinking, brows, breathing, eyes and head to the other person: by itself
    V.at("word"), V.line(0).start / .end, V.total, V.says(t) = who speaks
"""
import importlib.util
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402

FEEL = {  # brows up in mm (left, right), + angry / - worried, corners of the mouth up / down, how far the lids are down, head forward
    "calm": ((0, 0), 0, .10, 0, .0, 0), "happy": ((3, 3), -.2, .75, 0, .10, 0), "angry": ((-5, -5), 1.0, 0, .55, .18, 6), "surprised": ((9, 9), -.35, 0, .05, -.55, -5), "sad": ((2, 2), -1.0, 0, .75, .22, 9),
    "smug": ((-2, 6), .35, .60, 0, .12, -4), "doubt": ((-5, 6), .55, 0, .35, .04, 3), "scared": ((8, 8), -.9, .15, .45, -.6, -6), "tired": ((-2, -2), -.4, 0, .3, .5, 8), "begging": ((6, 6), -1.0, .45, 0, -.2, 8)}
LET = {"open": "aअआाऐैh", "wide": "eiyइईिीएेsज", "round": "ouwउऊुूओोऔौवv", "shut": "mbpमबपभ"}


class V_:
    def __init__(self, d):
        self.d, self.total = d, d["duration_s"]
        self.w = d["words"]

    def at(self, word, n=0):
        c = lambda s: "".join(q for q in s.lower() if q.isalnum() or "\u0900" <= q <= "\u097f").replace("\u093c", "").replace("।", "")
        k = [q for q in self.w if c(q["t"]) == c(word)]
        if len(k) <= n:
            raise ValueError(f'nobody says "{word}"; there is: ' + " ".join(q["t"] for q in self.w))
        return k[n]["s"]

    def line(self, i):
        q = self.d["lines"][i]
        return type("Line", (), {"start": q["start"], "end": q["end"], "who": q["speaker"], "text": q["text"]})

    def says(self, t):
        return next((q["speaker"] for q in self.d["lines"] if q["start"] - .04 <= t <= q["end"] + .04), None)

    def mouth(self, t, who):
        """how open, wide, round: loudness from the sound, the shape from the letters that are spoken now"""
        v = self.d["visemes"]; q = v[max(0, min(len(v) - 1, round(t * self.d["fps"])))]
        if q.get("speaker") != who:
            return 0.0, 0.0, 0.0
        o = q["open"]; w = next((x for x in self.w if x["speaker"] == who and x["s"] <= t < x["e"]), None)
        if not w:
            return o * .8, 0.0, 0.0
        s = w["t"].lower(); a = s[min(len(s) - 1, int((t - w["s"]) / max(.05, w["e"] - w["s"]) * len(s)))]
        if a in LET["shut"]:
            return o * .15, 0.0, .1
        return min(1.0, o * (1.15 if a in LET["open"] else .75)), (.55 if a in LET["wide"] else .1) * min(1, o * 2), (.85 if a in LET["round"] else 0) * min(1, o * 2)


def mix(t, *k):
    soft = lambda x: x * x * (3 - 2 * x)
    if t <= k[0][0]:
        return k[0][1]
    for (a, x), (b, y) in zip(k, k[1:]):
        if t < b:
            u = soft((t - a) / max(1e-6, b - a))
            return tuple(p + (q - p) * u for p, q in zip(x, y)) if hasattr(x, "__len__") else x + (y - x) * u
    return k[-1][1]


def act(p, who, t, V, feel="calm", at=None, much=1.0, lean=0.0, turn=0.0, nod=0.0, was="calm", since=None, show=0.0):
    """show 0..1: the old stage trick: he talks to the other one but keeps his face open to the audience (the eyes do the rest). Use .7 in wide pictures with two people. feel: a word from FEEL; was + since: the feeling before and the second when it changed. at: a person or a place he looks at."""
    import bodies as B
    import people as P
    seed = sum(map(ord, who)); h = p["head"]; o, w, r = V.mouth(t, who)
    a, b = FEEL[was if since is not None else feel], FEEL[feel]; u = 1.0 if since is None else mix(t, (since, 0.0), (since + .22, 1.0))
    m = lambda x, y: x + (y - x) * u
    br = tuple(m(x, y) * much for x, y in zip(a[0], b[0])); tn, up, dn, lid, fw = (m(a[i], b[i]) * much for i in range(1, 6))
    per = 2.6 + seed % 7 * .21; ph = (t + seed * .37) % per; bl = max(0.0, 1 - abs(ph - .09) / .09) if ph < .18 else 0.0
    if since is not None and 0 <= t - since < .16:
        bl = 1.0                                                                                    # people blink when a thought changes
    talk = V.says(t) == who; beat = math.sin(t * 5.3 + seed) * (1.0 if talk else .15)
    look, hx, hz = (math.sin(t * .8 + seed) * 1.5, math.cos(t * .6 + seed)), nod + fw * .45, 0.0
    B.lean(p, lean + fw * .5 + .5 * math.sin(t * 1.9 + seed) + (1.2 * beat if talk else 0), .6 * math.sin(t * .7 + seed), turn)
    if at is not None:
        bpy.context.view_layer.update()
        T = (at["head"]["face"].matrix_world.translation if isinstance(at, dict) else Vector(at)); q = p["chest"].matrix_world.inverted() @ T - Vector((0, 0, .53)); q.x, q.y = q.x, q.y
        yaw, pit = math.degrees(math.atan2(q.x, -q.y)), math.degrees(math.atan2(q.z, max(.05, math.hypot(q.x, q.y))))
        yaw, pit = max(-75, min(75, yaw)), max(-38, min(38, pit)); hz, hx = yaw * .72 * (1 - .75 * show), hx - pit * .60
        look = (max(-15, min(15, yaw * (.28 + .30 * show))) + look[0], pit * .40 + look[1])
    B.nod(p, hx + (2.2 * o * much if talk else 0) + beat * .8, 1.4 * math.sin(t * .9 + seed) + (2 * beat if talk else 0), hz)
    P.talk(h, open=o * (.75 + .35 * much), wide=max(w, up * (1 - o)), round=r, down=dn * (1 - o * .7), blink=max(bl, min(1, max(0, lid))), look=look, brows=(br[0] + 3 * o, br[1] + 3 * o), brow_turn=tn)
    p["_mouth"], p["_blink"] = o, bl


def aim(c, at, look, lens=50, focus=None, blur=2.8, roll=0.0, **_):
    c.location = at; d = Vector(look) - Vector(at); c.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); c.data.lens = lens
    if roll:
        c.rotation_euler.rotate_axis("Z", math.radians(roll))
    c.data.dof.use_dof = focus is not None
    if focus is not None:
        c.data.dof.aperture_fstop, c.data.dof.focus_distance = blur, max(.05, (Vector(focus) - Vector(at)).dot(d.normalized()))


def checked(people):
    """build() must give back only the people, by name. Things belong into a variable of your scene. Said in words, because a KeyError helps nobody."""
    if not isinstance(people, dict):
        sys.exit("scene.py: build() must end with: return {\"name\": person, ...} (no people: return {})")
    wrong = [k for k, p in people.items() if not (isinstance(p, dict) and ("head" in p or p.get("_away")))]
    if wrong:
        sys.exit(f"scene.py: build() gives back {', '.join(wrong)}, and that is no person. Return only people; keep things in a variable of the scene (PROPS = {{}}).")
    return people


def body_points(p, sc, cam, M):
    """Hands, hip and height in pixels of the finished film: shared/acting_check.py proves with them that somebody acts."""
    px = lambda v: (lambda q: [round(q.x * 1080, 1), round((1 - q.y) * 1920, 1)])(world_to_camera_view(sc, cam, v)); o = {}
    for side, name in (("L", "hand_left"), ("R", "hand_right")):
        a = (p.get("arms") or {}).get(side)
        if a is not None and a.pose and "hand" in a.pose.bones:
            o[name] = px(a.matrix_world @ a.pose.bones["hand"].matrix.translation)
    if p.get("hip") is not None and p.get("root") is not None:
        o["hip"] = px(p["hip"].matrix_world.translation); a, b = px(p["root"].matrix_world.translation), px(M @ Vector((0, 0, .17)))
        return {"points": o, "tall": round(math.dist(a, b), 1)}
    return {"points": o}


def seen(people):
    """Where the heads are, and what is wrong with the picture, in words."""
    sc = bpy.context.scene; cam = sc.camera; dg = bpy.context.evaluated_depsgraph_get(); rec, bad = {}, []; eye = cam.matrix_world.translation
    for n, p in people.items():
        if p.get("_away"):
            continue
        f = p["head"]["face"]; M = f.matrix_world; pts = [M @ Vector((x, y, z)) for x in (-.10, .10) for y in (-.13, .10) for z in (-.17, .15)]; q = [world_to_camera_view(sc, cam, x) for x in pts]
        if min(x.z for x in q) <= 0:
            continue
        x0, x1, y0, y1 = min(x.x for x in q), max(x.x for x in q), min(x.y for x in q), max(x.y for x in q); inside = max(0, min(1, x1) - max(0, x0)) * max(0, min(1, y1) - max(0, y0)) / max(1e-6, (x1 - x0) * (y1 - y0))
        front = (M.to_3x3() @ Vector((0, -1, 0))).normalized().dot((eye - M.translation).normalized()); mz = p["head"]["mouth_z"]; mq = [world_to_camera_view(sc, cam, M @ Vector((x, -.115, mz + z))) for x in (-.032, .032) for z in (-.016, .016)]
        rec[n] = {"head": [round((x0 + x1) / 2 * 1080), round((1 - (y0 + y1) / 2) * 1920)], "box": [round(v, 4) for v in (x0, 1 - y1, x1, 1 - y0)], "front": round(front, 2), "inside": round(inside, 2), "mouth": round(p.get("_mouth", 0), 3), "blink": round(p.get("_blink", 0), 2),
                  "mouth_box": [round(min(v.x for v in mq) * 1080), round((1 - max(v.y for v in mq)) * 1920), round((max(v.x for v in mq) - min(v.x for v in mq)) * 1080), round((max(v.y for v in mq) - min(v.y for v in mq)) * 1920)]}
        rec[n].update(body_points(p, sc, cam, M))
        if front < .15 or p.get("_back"):
            continue
        if .02 < inside < .80:
            bad.append(f"{n}: {1 - inside:.0%} of the head is cut off")
        mine = {o.name for o in [p["head"]["root"], *p["head"]["root"].children_recursive]}; hid = {}
        for x, z in ((-.045, .012), (.045, .012), (0, -.03), (0, mz)):
            s = M @ Vector((x, -.13, z)); d = s - eye; ok, _, _, _, ob, _ = sc.ray_cast(dg, eye + d.normalized() * .03, d.normalized(), distance=max(.01, d.length - .05))
            if ok and ob.name not in mine and not ob.hide_render:
                hid[ob.name] = hid.get(ob.name, 0) + 1
        if sum(hid.values()) >= 2 and inside > .5:
            bad.append(f"{n}: the face is covered by {max(hid, key=hid.get)}")
        elif inside > .5 and front > .35 and not p.get("drinks"):                                       # a kettle lifted before the mouth looks as if he drank from it (31 Dec 2026)
            hm = {}
            for x, z in ((x, z) for x in (-.022, 0, .022) for z in (mz, mz - .028)):
                s = M @ Vector((x, -.125, z)); d = s - eye; ok, _, _, _, ob, _ = sc.ray_cast(dg, eye + d.normalized() * .03, d.normalized(), distance=max(.01, d.length - .05))
                if ok and ob.name not in mine and not ob.hide_render:
                    hm[ob.name] = hm.get(ob.name, 0) + 1
            if sum(hm.values()) >= 3:
                bad.append(f'{n}: {max(hm, key=hm.get)} is in front of the mouth and chin: lower it or move it aside (he drinks, bites or whispers? person["drinks"] = 1)')
    bad += hands(people, cam, dg)
    for o in bpy.data.objects:                                                                          # painted words must lie ON their board, not in it
        if o.type == "FONT" and o.parent and o.parent.type == "MESH" and not o.hide_render:
            e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world; n = (M.to_3x3() @ Vector((0, 0, 1))).normalized(); top = max((v.co.z for v in me.vertices), default=0); pts = [M @ v.co for v in me.vertices if v.co.z > top - 1e-5]; pts = pts[::max(1, len(pts) // 40)]; e.to_mesh_clear()
            sunk = sum(1 for p in pts if (h := o.parent.ray_cast(o.parent.matrix_world.inverted() @ (p + n * .03), (o.parent.matrix_world.to_3x3().inverted() @ -n).normalized()))[0] and ((p + n * .03) - o.parent.matrix_world @ h[1]).length < .0299)
            if pts and sunk / len(pts) > .04:
                bad.append(f'the words "{o.data.body}" sink into their board ({sunk / len(pts):.0%})')
    return rec, bad


def hands(people, cam, dg, deep=.009):
    """Is a hand stuck in something (a counter, a book, another person)? Measured on the drawn shapes. 31 Dec 2026: fingertips came out under a counter for a whole film; every check was green, two strangers saw it at once."""
    sc = bpy.context.scene; bad = []; box = lambda o: (lambda P: (np.min(P, 0), np.max(P, 0)))([np.array(o.matrix_world @ Vector(c)) for c in o.bound_box])
    T = [(o, *box(o)) for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.visible_get() and len(o.data.polygons) > 5 and not o.get("may_touch")]
    for n, p in people.items():
        for side, a in (p.get("arms") or {}).items():
            own = {a, *a.children_recursive} if a is not None else set(); h = next((o for o in own if "_hand" in o.name and o.type == "MESH" and not o.hide_render), None)
            if h is None or p.get("_away"):
                continue
            e = h.evaluated_get(dg); me = e.to_mesh(); m = len(me.vertices); v = np.empty(m * 3, np.float32); me.vertices.foreach_get("co", v); e.to_mesh_clear(); M = np.array(h.matrix_world); v = (v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])[::max(1, m // 900)]
            q = world_to_camera_view(sc, cam, Vector(v.mean(0)))
            if q.z <= 0 or not (-.05 < q.x < 1.05 and -.05 < q.y < 1.05):
                continue
            head = {p["head"]["root"], *p["head"]["root"].children_recursive}; lo, hi = v.min(0), v.max(0); worst = (0, 0, "")
            for o, a0, b0 in T:
                if o in own or (a0 > hi).any() or (b0 < lo).any():
                    continue
                near = v[((v > a0) & (v < b0)).all(1)]
                if len(near) < 9:
                    continue
                ob = o.evaluated_get(dg); W = o.matrix_world; I = W.inverted(); N = W.to_3x3().inverted().transposed(); d = []
                for x in near:
                    y = I @ Vector(x); ok, c, nor, _ = ob.closest_point_on_mesh(y); r = Vector(x) - W @ c
                    if ok and r.length > deep and r.dot((N @ nor).normalized()) < -.85 * r.length and all((q := ob.ray_cast(y, z))[0] and q[2].dot(z) > 0 for z in (nor, -nor, nor.orthogonal())):   # inside = every way out leads through a back side; an open coat or sleeve has no inside
                        d.append(r.length)
                d = np.array(d); k = int((d > deep).sum()) if len(d) else 0
                if k >= 9 and k > worst[0]:
                    worst = (k, float(np.percentile(d, 95)), o.name)
            if worst[0]:
                bad.append(f'{n}: hand {side} is stuck {worst[1] * 100:.1f} cm deep in {worst[2]}. A hand that lies on something: bodies.rest(); meant so? thing["may_touch"] = 1')
    return bad


def halos(cam, people):
    """The glow of a lamp lies in the air BEHIND the people: a bright veil over dark hair made it look see-through (31 Dec 2026). A quarter of it stays in front."""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); eye = cam.matrix_world.translation; P_ = {o.name for p in people.values() if p.get("root") for o in p["root"].children_recursive}
    for o in [x for x in bpy.data.objects if x.get("lamp_at")]:
        at = Vector(o["lamp_at"]); r = o["lamp_r"]; d = at - eye; D = d.length; u = d / D; side = u.cross(Vector((0, 0, 1))).normalized(); up = side.cross(u); far = 1.1
        for w in (Vector(), side * .6, -side * .6, up * .6, -up * .6):
            s = at + w * r + u * .16; left = far
            for _ in range(12):
                ok, h, _, _, ob, _ = sc.ray_cast(dg, s, u, distance=max(.001, left))
                if not ok:
                    break
                left -= (h - s).length + .002
                if ob.name in P_ or ob.type == "FONT":
                    s = h + u * .002; continue
                far = min(far, (h - (at + w * r)).dot(u)); break
        far = max(0.0, far - .03); o.location = at + u * far; o.scale = (r * (D + far) / D,) * 3; o.rotation_euler = u.to_track_quat("-Z", "Y").to_euler()


def corners(limit=1.6):
    """Round things that show corners (a turn over 42 degrees is a real corner: boxes, plates, stars are left alone; a thing that shall look cut gets thing["corners_ok"] = 1): at the outline, how far (pixels of the finished film) is the straight edge from the curve it stands for? 29 Dec 2026: a cell like a cut stone went through four rounds of stills."""
    sc = bpy.context.scene; cam = sc.camera; dg = bpy.context.evaluated_depsgraph_get(); out = []; eye = np.array(cam.matrix_world.translation); W = np.array(cam.matrix_world.inverted()); f = cam.data.lens / cam.data.sensor_width * max(1080, 1920)
    dof = cam.data.dof; done = set()
    for o in bpy.data.objects:
        if o.type not in ("MESH", "CURVE", "SURFACE", "META") or o.hide_render or not o.visible_get() or o.get("corners_ok"):
            continue
        e = o.evaluated_get(dg)
        try:
            me = e.to_mesh()
        except RuntimeError:
            continue
        nv, ne, nf = len(me.vertices), len(me.edges), len(me.polygons)
        if not nf or nf > 400000:
            e.to_mesh_clear(); continue
        co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co); M = np.array(o.matrix_world); w = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; c = w @ W[:3, :3].T + W[:3, 3]; z = -c[:, 2]
        if (z > .02).mean() < .5:
            e.to_mesh_clear(); continue
        zz = np.maximum(z, .02); px = np.stack((540 + c[:, 0] / zz * f, 960 - c[:, 1] / zz * f), 1); inside = (z > .02) & (px[:, 0] > 0) & (px[:, 0] < 1080) & (px[:, 1] > 0) & (px[:, 1] < 1920)
        if inside.any() and np.ptp(px[inside], axis=0).max() > 90:
            n = np.empty(nf * 3, np.float32); me.polygons.foreach_get("normal", n); n = n.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); ce = np.empty(nf * 3, np.float32); me.polygons.foreach_get("center", ce); ce = ce.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            to = ((eye - ce) * n).sum(1) > 0; ls, lt = np.empty(nf, np.int32), np.empty(nf, np.int32); me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt); le = np.empty(len(me.loops), np.int32); me.loops.foreach_get("edge_index", le)
            face = np.repeat(np.arange(nf), lt); front = np.bincount(le, to[face], ne); every = np.bincount(le, minlength=ne); edge = np.where(((every == 2) & (front == 1)) | (every == 1))[0]; ev = np.empty(ne * 2, np.int32); me.edges.foreach_get("vertices", ev); ev = ev.reshape(-1, 2)[edge]
            nb = {}                                                                                      # ev = the outline, and the rim of flat things (a disc with ten corners)
            for a, b in ev.tolist():
                nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
            off = []; total = 0
            for v, q in nb.items():
                if len(q) != 2 or not inside[v]:
                    continue
                a, b = px[v] - px[q[0]], px[q[1]] - px[v]; la, lb = np.hypot(*a), np.hypot(*b)
                if min(la, lb) < 2:
                    continue
                total += 1; turn = abs(math.atan2(a[0] * b[1] - a[1] * b[0], a @ b)); s = (la + lb) / 2 * turn / 8
                if math.radians(5) < turn < math.radians(42):
                    if dof.use_dof:                                                                      # what is soft anyway may have corners
                        d0 = max(.05, dof.focus_distance); s -= f * cam.data.lens / 1000 / max(.5, dof.aperture_fstop) * abs(z[v] - d0) / z[v] / max(.05, d0) * .5
                    off.append(s)
            hard = [s for s in off if s > limit]
            if len(hard) >= 4 and len(hard) > .2 * total and (o.data.name, "x") not in done:
                done.add((o.data.name, "x")); out.append({"name": o.name, "px": round(float(np.median(hard)), 1), "n": len(hard)})
        e.to_mesh_clear()
    return out


def stuck():
    """Many copies of one thing (cells, stones, coins, leaves): are two of them stuck through each other in front of the camera? Both strangers of 29 Dec 2026 saw it at once, four rounds of stills did not."""
    sc = bpy.context.scene; cam = sc.camera; G = {}; bad = []
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.hide_render and o.visible_get() and 24 <= len(o.data.polygons) <= 60000 and not o.get("may_touch"):
            G.setdefault(o.data.name, []).append(o)
    for name, L in G.items():
        if len(L) < 5:
            continue
        me = L[0].data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); r0 = float(np.linalg.norm(co, axis=1).max()); pick = co[np.linspace(0, n - 1, min(n, 160)).astype(int)]; Q = []
        for o in L:
            c = o.matrix_world.translation; q = world_to_camera_view(sc, cam, c); rad = r0 * max(o.matrix_world.to_scale())
            if q.z > 0 and -.1 < q.x < 1.1 and -.1 < q.y < 1.1 and rad / q.z * cam.data.lens / 36 > .02:                                   # tiny ones far away do not matter
                Q.append((o, c, rad))
        pairs = 0
        for i, (a, ca, ra) in enumerate(Q):
            for b, cb, rb in Q[i + 1:]:
                if (ca - cb).length < (ra + rb) * .97:
                    M = np.array(b.matrix_world.inverted() @ a.matrix_world); v = pick @ M[:3, :3].T + M[:3, 3]; near = v[np.linalg.norm(v, axis=1) < r0]; inn = 0
                    for x in near:
                        ok, hit, nor, _ = b.closest_point_on_mesh(Vector(x)); inn += ok and (Vector(x) - hit).dot(nor) < -.04 * r0
                    pairs += inn >= 3
        if pairs:
            bad.append(f"{pairs} times \"{L[0].name}\" and its copies are stuck through each other: place them with a distance (thing[\"may_touch\"] = 1 if they shall)")
    return bad


def main():
    import place as L
    folder, job, times, out, pct, spp = sys.argv[sys.argv.index("--") + 1:][:6]
    style = json.load(open(os.path.join(folder, "style.json"), encoding="utf-8")); V = V_(json.load(open(os.path.join(folder, "snd", "timeline.json"), encoding="utf-8")))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    spec = importlib.util.spec_from_file_location("scene", os.path.join(folder, "scene.py")); S_ = importlib.util.module_from_spec(spec); S_.STYLE = style["style"]; spec.loader.exec_module(S_)
    t0 = time.time(); people = checked(S_.build()); drawn = style.get("look") not in (None, "")
    if drawn:
        L.passes()
    sc = bpy.context.scene
    cam = sc.camera or L.camera((0, -3, 1), (0, 0, 1)); L.quality(int(spp), int(pct)); fixed = getattr(S_, "FIXED_CAMERA", False)
    print("BUILT", round(time.time() - t0, 1), "s", flush=True)
    log = {}
    for q in times.split(","):
        i, t = q.split(":"); t = float(t)
        S_.pose(t, V, people)
        if not fixed:
            sh = [x for x in S_.shots(V) if x[0] <= t + 1e-6]; s0, s = sh[-1]; nxt = min([x[0] for x in S_.shots(V) if x[0] > t + 1e-6] + [V.total]); a, l = Vector(s["at"]), Vector(s["look"])
            if s.get("to"):
                u = (t - s0) / max(.1, nxt - s0); a, l = a.lerp(Vector(s["to"][0]), u), l.lerp(Vector(s["to"][1]), u)
            aim(cam, a, l, **{k: v for k, v in s.items() if k not in ("at", "look", "to")} | ({"blur": 40} if drawn else {}))
        bpy.context.view_layer.update(); halos(cam, people); bpy.context.view_layer.update(); rec, bad = seen(people); log[i] = {"t": round(t, 3), "people": rec, "bad": bad, "cam": [round(v, 4) for r in cam.matrix_world for v in r][:12] + [round(cam.data.lens, 2)]}
        if job == "proof":
            log[i]["corners"] = corners(); log[i]["stuck"] = stuck()
        if job not in ("check", "proof"):
            f = os.path.join(out, i + (".exr" if drawn else ".png"))
            if not os.path.exists(f):
                sc.render.filepath = f; bpy.ops.render.render(write_still=True)
        print("PIC", i, round(t, 2), "; ".join(bad), flush=True)
        json.dump(log, open(os.path.join(out, "seen.json"), "w", encoding="utf-8"))
    print("DONE", round(time.time() - t0, 1), "s", flush=True)


if __name__ == "__main__":
    main()
