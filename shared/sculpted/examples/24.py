"""24 SCIENCE FILM: one true answer to one good question. What makes it: the thing is cut open and big, you SEE what happens inside, a curve on a glass card runs along in time,
the scientist points and never stands in front of it. Every number must be right (this one: pop at about 180 degrees Celsius, the water inside turns to steam and the shell bursts).
Story: why does popcorn pop?"""
import math
import random
import bpy
import bodies as B
import place as L
import sets as X
import stuff as S
from clay import Clay
from crowd import CROWD
from stage import act, mix

CAST = {"scientist": ("Scientist", *CROWD["scientist"])}
W = {}
AT, K = (.075, -.34, .60), 1.0


def kernel():
    c = Clay((-.17, -.13, -.22), (.17, .13, .20), .0015, .02); g = "#e9a52c"
    c.ball((0, 0, .015), (.142, .098, .140), g).ball((0, 0, -.10), (.078, .066, .085), g, .06).ball((0, 0, -.175), (.030, .030, .030), "#c98f3a", .03)
    c.ball((0, 0, .015), (.126, .20, .124), "#f6cf62", .007, paint=True).ball((0, 0, -.10), (.063, .20, .075), "#f6cf62", .007, paint=True).ball((0, 0, .035), (.100, .20, .092), "#fff6de", .010, paint=True).ball((0, 0, -.085), (.036, .20, .058), "#d9b06a", .006, paint=True).ball((0, 0, -.080), (.020, .20, .036), "#b98744", .006, paint=True)
    c.box((0, -.115, 0), (.3, .10, .3), None, .0008, .001, cut=True); return c.mesh("kernel", S.plain("Kernel", "#ffffff", .32))


def popped():
    c = Clay((-.26, -.20, -.22), (.26, .20, .26), .0042, .02); r = random.Random(5)
    for i in range(26):
        a, b = r.uniform(0, 6.28), r.uniform(-1.1, 1.3); d = r.uniform(.07, .14); c.ball((math.cos(a) * math.cos(b) * d * 1.2, math.sin(a) * math.cos(b) * d * .9, math.sin(b) * d + .02), r.uniform(.040, .062), ("#fffaf0", "#fdf3dc", "#fff7e4")[i % 3], .012)
    for i in range(70):                                                     # small folds: popcorn is never smooth
        a, b = r.uniform(0, 6.28), r.uniform(-1.2, 1.4); d = r.uniform(.125, .158); c.ball((math.cos(a) * math.cos(b) * d * 1.05, math.sin(a) * math.cos(b) * d * .8, math.sin(b) * d + .02), r.uniform(.018, .034), ("#fffaf0", "#fbeccb", "#fff7e4")[i % 3], .010)
    for i in range(5):
        c.ball((r.uniform(-.06, .06), -.09 + .03 * i / 5, -.10 + .012 * i), (.040, .020, .028), "#e9a52c", .008)
    return c.mesh("popped", S.skin("Corn"))


def build():
    X.studio(); p = B.person(*CAST["scientist"]); p["root"].location, p["root"].rotation_euler.z = (-.215, .16, .125), math.radians(15); L.camera((0, -2.5, .95), (0, 0, .86), 50)
    k = kernel(); m = k.data.materials[0]; n = S.N(m.node_tree); n.link(S._col(n), m.node_tree.nodes["Principled BSDF"].inputs["Base Color"]); b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Subsurface Weight"].default_value = .15; b.inputs["Subsurface Scale"].default_value = .02
    W["root"] = r = bpy.data.objects.new("corn", None); bpy.context.scene.collection.objects.link(r); r.location, r.scale = AT, (K,) * 3; k.parent = r; W["kernel"] = k; q = popped(); q.parent = r; W["pop"] = q
    wm = S.plain("Water", "#4fb6ff", .08, glow=1.8); rnd = random.Random(3); W["drops"] = []                                                   # the water inside, a drop for a drop
    for i in range(16):
        a, d = i * 2.4, math.sqrt((i + .5) / 16); x, z = math.cos(a) * .078 * d, .035 + math.sin(a) * .070 * d; o = L.lathe("drop", [(0, -.0085), (.0065, -.005), (.0085, 0), (.0055, .0065), (0, .013)], wm, (x, -.020, z), 18, 0, parent=r); W["drops"].append((o, x, z, rnd.uniform(0, 6)))
    iron, brass = S.plain("Iron", "#3a3e48", .35, .9, .2), S.plain("Brass", "#c9963f", .26, 1.0, .25); x, y, _ = AT                               # burner and ring stand
    L.lathe("burner", [(0, 0), (.070, 0), (.074, .012), (.030, .026), (.022, .040), (.022, .090), (.028, .096), (.028, .108), (.018, .108), (.016, .098), (0, .098)], brass, (x, y, .205), 40, .0005)
    L.tube("ring", [(x + math.cos(a) * .082, y + math.sin(a) * .082, AT[2] - .160) for a in [i * math.pi / 14 for i in range(29)]], [.0055] * 29, iron, 10, 2); L.tube("holder", [(x + .082, y, AT[2] - .160), (x + .18, y + .02, AT[2] - .160), (x + .245, y + .03, AT[2] - .160)], [.006] * 3, iron); L.tube("stand", [(x + .245, y + .03, .20), (x + .245, y + .03, .55), (x + .245, y + .03, .92)], [.009] * 3, iron); L.block("foot", (x + .22, y + .03, .205), (.16, .16, .018), iron, soft=.006)
    L.block("bench", (0, -.25, .175), (2.2, .75, .05), S.painted_wood("Bench", "#2f4350", "#7a5230", .25, grain=(.8, 9, 9)), soft=.01)
    W["flame"] = []
    for i in range(7):
        a = i * 2 * math.pi / 6; rr = .016 if i < 6 else 0; o = L.lathe("flame", [(0, 0), (.0075, .006), (.0085, .020), (.0045, .052), (0, .075)], S.plain("Flame_blue", "#2f78ff", .5, glow=2.2), (x + math.cos(a) * rr, y + math.sin(a) * rr, .312), 14, 0); W["flame"].append(o)
    f = L.lathe("flame", [(0, 0), (.006, .010), (.007, .025), (0, .055)], S.plain("Flame_in", "#ffb45a", .5, glow=3.5), (x, y, .315), 14, 0); W["flame"].append(f); l = bpy.data.lights.new("fire", "POINT"); l.energy, l.color, l.shadow_soft_size = 1.6, (.45, .62, 1), .03; o = bpy.data.objects.new("fire", l); bpy.context.scene.collection.objects.link(o); o.location = (x, y - .06, .38)
    W["bits"] = [(L.lathe("bit", [(0, -.012), (.012, -.006), (.014, .004), (.007, .012), (0, .014)], S.plain("Bit", "#fff3d8", .6), AT, 12, .003, i), i * 2.39996, .30 + .25 * ((i * 5) % 7) / 7) for i in range(14)]
    rise = lambda u: .10 + .84 * (1 - math.exp(-2.6 * u)) / (1 - math.exp(-2.6)); W["card"] = X.card((.116, -.75, 1.126), .235, .200, title="Inside the corn", curve=rise, axes=("time", "180 °C"))[1]; W["steam"] = X.mist("steam", (x, y - .02, AT[2] + .10), (.34, .22, .50), .12, .42, 13.0, "#eef4ff", .5)
    L.block("bench_front", (0, -.55, .07), (2.2, .12, .16), S.painted_wood("Bench", "#2f4350", "#7a5230", .25, grain=(.8, 9, 9)), soft=.01); L.area("on_face", (-.75, -1.2, 1.35), (-.2, .1, 1.05), 9, .35, (1, .88, .72)); return {"scientist": p}


def pose(t, V, who):
    q = [V.line(i) for i in range(4)]; p = who["scientist"]; pop = q[3].start + .10; heat = mix(t, (q[0].end, 0.0), (q[2].end, 1.0), (pop, 1.0)); W["card"]["line"].bevel_factor_end = mix(t, (0, .04), (pop, 1.0)); done = t >= pop; x, y, z = AT
    W["root"].location = (x + (.0045 * math.sin(t * 61) * heat ** 3 if not done else 0), y, z + (.004 * math.sin(t * 47) * heat ** 3 if not done else mix(t, (pop, 0.0), (pop + .14, .085), (pop + .34, .02)))); W["kernel"].hide_render = done; W["pop"].hide_render = not done; s = mix(t, (pop, .45), (pop + .12, 1.12), (pop + .26, .98), (pop + .4, 1.0)); W["pop"].scale = (s,) * 3
    for o, dx, dz, a in W["drops"]:                                          # the hotter, the faster and the bigger
        f, r = 3 + 15 * heat, .004 + .011 * heat; o.location = (dx + r * math.sin(t * f + a), -.020, dz + r * math.cos(t * f * 1.17 + a * 2)); o.scale = (1 + .75 * heat,) * 3; o.hide_render = done
    for i, o in enumerate(W["flame"]):
        o.scale = (1 + .10 * math.sin(t * 23 + i), 1, (.35 + .75 * min(1, heat * 3 + .15)) * (1 + .16 * math.sin(t * 19 + i * 1.7)))
    for o, a, sp in W["bits"]:
        u = t - pop; o.hide_render = not (0 < u < .9); u = max(0, u); o.location = (x + math.cos(a) * sp * u * 1.5, y - .10 - .10 * abs(math.sin(a)) * u, z + (.75 * sp + .45) * u * 1.6 - 2.6 * u * u); o.rotation_euler = (u * 9, u * 7, a)
    X.drift("steam", t); W["steam"].hide_render = heat < .05; W["steam"].scale.z = .34 + .16 * heat
    act(p, "scientist", t, V, feel="calm" if t < q[2].start else ("surprised" if done else "doubt"), was="calm" if t < pop else "doubt", since=q[2].start if q[2].start <= t < pop else (pop if done else None), at=(0, -2.5, 1.0) if V.says(t) and not (q[2].start < t) else (x, y, z), lean=3 - (6 if done else 0), show=.35, much=1.15)
    h = mix(t, (q[0].start - .2, 0.0), (q[0].start + .1, 1.0), (pop - .1, 1.0), (pop + .1, 0.0)); B.reach(p, "R", (-.06 - .02 * (1 - h), -.20 + .06 * (1 - h), .62 + .035 * math.sin(t * 2) + (.30 if done else 0)), palm="up" if not done else "front", out=.35, point=None if not done else (0, -.1, 1)); B.fingers(p, "R", .15, .6); B.reach(p, "L", (-.42, -.12, .60 + (.32 if done else 0)), palm="in" if not done else "front", out=.45, point=None if not done else (0, -.1, 1)); B.fingers(p, "L", .3 if not done else .1, .6)


def shots(V):
    q = [V.line(i) for i in range(4)]; far = dict(at=(0, -2.1, .98), look=(.0, 0, .72), lens=54, focus=(0, -.34, .7), blur=22, to=((0, -2.06, .98), (.0, 0, .72)))
    return [(0, far), (q[1].start - .1, dict(at=(.075, -1.55, .72), look=(.095, -.3, .565), lens=64, focus=(.08, -.36, .62), blur=9, to=((.090, -1.47, .68), (.112, -.3, .535)))), (q[2].start - .33, {**far, "to": None})]
