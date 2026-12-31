"""1 PAPER THEATRE: a small stage made of cut paper. What makes it: flat layers one behind the other, each a bit darker or lighter, a light cut edge, a real shadow on the layer behind,
things that hang on strings, a red curtain round everything. The figures act in front of the layers; big things move as whole pieces (a moon is pulled up).
Story: the king says the moon is his, his name stands on it. The thief pulls it away."""
import math
import bodies as B
import place as L
import sets as X
import shop as H
import stuff as S
from crowd import CROWD
from icons import STAR
from stage import act, mix

B.CHECK.update(size=.056, thread=.080)                                      # drawn look: thin threads would break into dots
CAST = {"king": ("King", *CROWD["king"]), "thief": ("Thief", *CROWD["thief"])}
W = {}


def cloud(at, k, colour, seed=0):
    lumps = ((-.55, .02, .20), (-.22, .13, .27), (.18, .10, .30), (.52, .03, .19)); xs = [-.76 + 1.48 * i / 60 for i in range(61)]
    top = [(x, max([math.sqrt(max(0, r * r - (x - c - .03 * seed) ** 2)) + b for c, b, r in lumps] + [0])) for x in xs]
    o = X._plate("cloud", [(x * k, z * k) for x, z in top] + [(.72 * k, -.02 * k), (-.76 * k, -.02 * k)], .008, S.paper("P" + colour, colour, .7), at); return o


def hills(y, base, amp, colour, seed, w=2.2):
    xs = [-w + 2 * w * i / 70 for i in range(71)]
    return X._plate("hill", [(x, base + amp * (.6 * math.sin(x * 2.1 + seed) + .4 * math.sin(x * 4.7 + seed * 2.3))) for x in xs] + [(w, 0), (-w, 0)], .010, S.paper("P" + colour, colour, .8), (0, y, 0))


def string(x, y, z0, z1, parent=None):
    return L.tube("string", [(x, y, z0), (x, y, (z0 + z1) / 2), (x, y, z1)], [.0022] * 3, S.plain("Thread", "#d9c9a0", .8), 6, 2, parent)


def build():
    X.curtains(); H.evening(town=False); L.area("footlight", (-.35, -2.6, 1.15), (-.1, 0, 1.0), 30, .8, (1, .88, .72))
    X._plate("sky", [(-3, 0), (3, 0), (3, 3.4), (-3, 3.4)], .01, S.paper("Psky", "#17204e", .7), (0, 1.9, 0))
    for r, c, y in ((.98, "#1f2c66", 1.75), (.74, "#2b3c80", 1.65), (.52, "#3d529b", 1.55)):                     # rings of light round the moon, cut from ever lighter paper
        X._plate("ring", X.circle(r, 60)[:-1], .008, S.paper("P" + c, c, .7), (.04, y, 1.62))
    m = L.bpy.data.objects.new("moon", None); L.bpy.context.scene.collection.objects.link(m); m.location = (.03, .75, 1.47); W["moon"] = m
    X._plate("moon_rim", X.circle(.222, 60)[:-1], .008, S.paper("Prim", "#fff3c9", .5), (0, .012, 0)).parent = m; X._plate("moon", X.circle(.208, 60)[:-1], .010, S.paper("Pmoon", "#f3cf6b", .6), (0, 0, 0)).parent = m
    for x, z, r in ((-.09, .08, .040), (.10, .10, .026), (.12, -.07, .034), (-.12, -.06, .022)):
        X._plate("crater", X.circle(r, 24)[:-1], .006, S.paper("Pcr", "#dba93f", .6), (x, -.006, z)).parent = m
    t = L.sign("KING", (0, -.02, -.012), .085, S.paper("Prim", "#fff3c9", .5), S.plain("Dark_ink", "#3a2350", .7), font=(__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/georgiab.ttf"), deep=.0008, w=.25, h=.095, tilt=-7); t.scale.y = .3; t.parent = m
    for x in (-.10, .10):
        string(x, .004, .16, 1.4, m)
    for y, b, a, c, s in ((1.35, 1.10, .10, "#33458c", .4), (1.05, .97, .09, "#293a78", 2.0), (.62, .80, .07, "#215064", 3.4), (.36, .66, .05, "#1d5f5c", 5.0)):
        hills(y, b, a, c, s)
    wall, roof = S.paper("Pcastle", "#5a4a8e", .7), S.paper("Proof", "#b5453a", .7); lit = S.plain("Lit", "#ffc65a", .6, glow=1.0)                                      # the castle on its hill
    for x, h, w in ((-.62, .42, .13), (-.47, .60, .12), (-.33, .36, .13)):
        X._plate("tower", [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], .010, wall, (x, .95, .98)); X._plate("roof", [(-w * .66, 0), (w * .66, 0), (0, w * 1.25)], .010, roof, (x, .94, .98 + h))
        X._plate("window", X.circle(.017, 14, 0, 0, 0, math.pi) + [(-.017, -.035), (.017, -.035)], .004, lit, (x, .935, .98 + h * .72))
    for x, k, y in ((.58, 1.0, .50), (.43, .72, .55), (.70, .8, .48), (-.66, .7, .30)):                                                # firs, three cuts each
        for i in range(3):
            w, z = (.15 - .035 * i) * k, (.13 * i) * k; X._plate("fir", [(-w, 0), (w, 0), (0, .20 * k)], .008, S.paper("Pfir%d" % i, ("#174a48", "#1f5c56", "#2b7065")[i], .8), (x, y - .012 * i, .70 + z))
    W["cloud"] = [cloud((-.42, .68, 1.66), .30, "#c9d2ee"), cloud((.46, .60, 1.70), .26, "#e6e4f0", 1), cloud((.50, 1.20, 1.36), .30, "#8fa0d4", 2)]
    for o, x in zip(W["cloud"], (-.42, .46, .50)):
        for d in (-.12, .10):
            string(d, .0, .02, 1.0, None).parent = o; o.children[-1].rotation_euler.x = -math.pi / 2
    for i, (x, z) in enumerate(((-.20, 1.74), (.28, 1.72), (-.60, 1.50), (.66, 1.55), (-.18, 1.30), (.34, 1.24))):
        X._plate("star", STAR(.026 + .008 * (i % 2)), .006, S.paper("Pstar", "#f6d98a", .5), (x, 1.0, z)); string(x, 1.004, z, 2.6)
    g = [(-1.2 + 2.4 * i / 90, .565 + .016 * math.sin(i * .55) + .022 * abs(math.sin(i * 1.9)) ** 3) for i in range(91)]                       # grass in front of the figures
    X._plate("grass", g + [(1.2, 0), (-1.2, 0)], .010, S.paper("Pgrass", "#2f7a5a", .8), (0, -.62, 0)); X._plate("grass", [(x + .05, z - .055) for x, z in g] + [(1.3, 0), (-1.2, 0)], .010, S.paper("Pgrass2", "#3f9168", .8), (0, -.68, 0))
    k, d = B.person(*CAST["king"]), B.person(*CAST["thief"])
    k["root"].location, k["root"].rotation_euler.z = (-.27, -.16, .02), math.radians(15); d["root"].location, d["root"].rotation_euler.z = (.30, -.12, .06), math.radians(-18)
    return {"king": k, "thief": d}


def pose(t, V, who):
    q = [V.line(i) for i in range(4)]; gone = q[3].start - .30; k, d = who["king"], who["thief"]; m = W["moon"]
    up = mix(t, (gone, 0.0), (gone + .18, -.05), (gone + .75, 1.0)); m.location.z, m.rotation_euler.y = 1.47 + up * .75, .05 * math.sin(t * 1.7)
    for i, o in enumerate(W["cloud"]):
        o.rotation_euler.y = .035 * math.sin(t * 1.1 + i * 2); o.location.x += 0.0004
    act(k, "king", t, V, feel="angry" if t < gone else "surprised", was="calm" if t < gone else "angry", since=q[0].start - .1 if t < gone else gone, at=d if t < gone + .2 else (.0, .4, 1.9), show=.6, much=1.15)
    act(d, "thief", t, V, feel="doubt" if t < q[2].end else "smug", was="calm" if t < q[2].end else "doubt", since=q[1].start - .1 if t < q[2].end else q[2].end, at=k, show=.6)
    point = mix(t, (q[0].start - .2, 0.0), (q[0].start, 1.0), (q[0].end, 1.0), (q[0].end + .3, .0), (q[2].start - .2, .0), (q[2].start, 1.0), (gone, 1.0), (gone + .4, .3))
    B.reach(k, "R", (-.07 + .05 * point, -.42, .70 + .42 * point), palm="in", out=.25); B.fingers(k, "R", [.8, .05, .9, .95, .95] if point > .4 else .3); B.reach(k, "L", (-.52, -.30, .66), palm="in", out=.4); B.fingers(k, "L", .8)
    pull = mix(t, (gone - .5, 0.0), (gone - .1, 1.0), (gone + .3, -.2), (V.total, -.2)); ask = mix(t, (q[1].start - .2, 0.0), (q[1].start, 1.0), (q[1].end + .2, 0.0))
    B.reach(d, "L", (.13 - .02 * ask, -.38, .74 + .14 * ask), palm="up", out=.2); B.fingers(d, "L", .15, .5); B.reach(d, "R", (.50, -.26, .80 + .26 * pull), palm="in", out=.3); B.fingers(d, "R", .85)


def shots(V):
    return [(0, dict(at=(0, -2.9, 1.10), look=(0, 0, 1.085), lens=49, focus=(0, 0, .9), blur=8))]
