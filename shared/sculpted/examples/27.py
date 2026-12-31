"""27 A HAND DRAWS IT: pencil on paper, a hand follows the growing drawing. What makes it: it is drawn while it is told, so the picture must be WORTH waiting for: one clear shape against an empty sky,
a face big in front, much white paper. Few things, no small patterns (they turn grey). The surprise is drawn last.
Story: for forty years the keeper gave light. Last night the sea answered."""
import math
import random
import bpy
import bodies as B
import place as L
import sets as X
import shop as H
import stuff as S
from clay import Clay
from crowd import CROWD
from stage import act, mix

B.CHECK.update(size=.056, thread=.080)
CAST = {"keeper": ("Keeper", *CROWD["keeper"])}
W = {}


def build():
    H.evening(sky=("#f4f0e6", "#efe9dc", "#e6dfd0"), town=False); white, dark, glow = S.plain("Tower_white", "#f3eee2", .7), S.plain("Tower_dark", "#4a4a55", .7), S.plain("Light", "#fff6d0", .5, glow=6); T = L.bpy.data.objects.new("tower", None); bpy.context.scene.collection.objects.link(T); T.location = (-.42, 1.5, .78)
    r = lambda z: .150 - .055 * z
    for i in range(5):
        z0, z1 = i * .20, (i + 1) * .20; L.lathe("tower", [(r(z0), z0), (r(z0), z0 + .001), (r(z0), z0 + .002), (r(z1), z1 - .002), (r(z1), z1 - .001), (r(z1), z1)], white if i % 2 == 0 else dark, n=36, dents=0, parent=T)
    L.lathe("gallery", [(0, 1.0), (.150, 1.0), (.155, 1.02), (.150, 1.04), (0, 1.04)], dark, n=36, dents=0, parent=T); L.lathe("lamp_room", [(0, 1.04), (.070, 1.04), (.070, 1.16), (0, 1.16)], glow, n=28, dents=0, parent=T); L.lathe("roof", [(.095, 1.16), (.090, 1.175), (.045, 1.235), (.010, 1.27), (.010, 1.31), (0, 1.315)], dark, n=30, dents=0, parent=T)
    for i in range(8):
        a = i * math.pi / 4; L.tube("rail", [(math.cos(a) * .140, math.sin(a) * .140, 1.04), (math.cos(a) * .140, math.sin(a) * .140, 1.07), (math.cos(a) * .140, math.sin(a) * .140, 1.10)], [.004] * 3, dark, 6, 2, T)
    L.arch("door", (0, -.150, 0), .075, .15, .02, dark, rise=.5, parent=T); L.arch("win", (0, -.128, .50), .04, .07, .02, dark, rise=.5, parent=T)
    c = Clay((-.75, -.45, -.35), (.80, .45, .20), .012, .05); rnd = random.Random(2)                                                               # the rock it stands on
    for i in range(26):
        x = rnd.uniform(-.55, .45); c.ball((x, rnd.uniform(-.25, .25), -.16 - .16 * abs(x) + rnd.uniform(-.05, .05)), (rnd.uniform(.12, .20), rnd.uniform(.12, .20), rnd.uniform(.08, .15)), ("#8a8880", "#77756e", "#9a978e")[i % 3], .02)
    c.box((-.02, 0, .10), (.30, .3, .10), None, .02, .01, cut=True); c.mesh("rock", S.skin("Rock")).location = (-.42, 1.5, .78)
    sea = S.plain("Sea", "#c9ccd0", .6); L.sheet("sea", lambda u, v: ((u - .5) * 9, .7 + v * 9, .50 + .022 * math.sin(v * 95 + 1.5 * math.sin(u * 40)) * (1 - v) + .012 * math.sin(u * 70 + v * 30) * (1 - v)), 160, 120, sea, "#c9ccd0", .004)
    s = Clay((-.26, -.07, -.03), (.28, .07, .16), .005, .01); s.ball((0, 0, .08), (.24, .055, .085), "#55555f").box((0, 0, .15), (.4, .2, .065), None, .003, .002, cut=True).box((-.04, 0, .095), (.075, .035, .028), "#f3eee2", .002, .004).box((-.07, 0, .130), (.016, .016, .028), "#55555f", .002, .004); W["ship"] = s.mesh("ship", S.skin("Rock")); W["ship"].location, W["ship"].scale = (.92, 3.6, .56), (1.30,) * 3
    W["answer"] = [L.lathe("signal", [(0, -.03), (.024, -.018), (.030, 0), (.024, .018), (0, .03)], glow, (.90, 3.52, .78), 20, 0), X.burst((.90, 3.5, .78), .09, 0, 330, 10, "#33323a", long=.24)]
    for x, z, k in ((.30, 1.72, 1), (.44, 1.80, .7), (.18, 1.84, .55)):                                                                            # gulls
        for q in (-1, 1):
            L.tube("gull", [(x, 2.0, z), (x + q * .035 * k, 2.0, z + .028 * k), (x + q * .085 * k, 2.0, z + .008 * k)], [.005 * k, .0055 * k, .002], dark, 6, 4)
    p = B.person(*CAST["keeper"]); p["root"].location, p["root"].rotation_euler.z = (.10, -.20, .06), math.radians(-6)
    e = bpy.data.objects.new("lantern", None); bpy.context.scene.collection.objects.link(e); W["lantern"] = e; L.lathe("lant", [(0, 0), (.040, 0), (.042, .012), (.030, .016), (0, .016)], dark, dents=0, n=28, parent=e); L.lathe("lant_glass", [(0, .016), (.027, .016), (.030, .045), (.027, .075), (0, .075)], glow, dents=0, n=24, parent=e); L.lathe("lant_top", [(.034, .075), (.036, .082), (.014, .100), (0, .102)], dark, dents=0, n=28, parent=e); L.tube("lant_grip", [(-.030, 0, .085), (-.024, 0, .125), (0, 0, .138), (.024, 0, .125), (.030, 0, .085)], [.0035] * 5, dark, 8, 4, e)
    for x in (-.032, .032):
        L.tube("wire", [(x, 0, .012), (x * 1.08, 0, .045), (x, 0, .080)], [.0028] * 3, dark, 6, 2, e)
    return {"keeper": p}


def pose(t, V, who):
    q = [V.line(i) for i in range(4)]; p = who["keeper"]; on = q[3].start; act(p, "keeper", t, V, feel="calm" if t < q[1].start else ("sad" if t < q[2].start else ("doubt" if t < on else "surprised")), at=(0, -2.9, 1.05) if t < on else (.3, -2.0, 1.15), show=.3, lean=2, much=1.1)
    B.reach(p, "L", (-.145, -.42, .90), palm="in", out=.35); B.fingers(p, "L", .85); W["lantern"].location = (-.145, -.425, .765); B.reach(p, "R", (.33, -.34, .62), palm="in", out=.4); B.fingers(p, "R", .5)
    for i, o in enumerate(W["answer"]):
        o.hide_render = t < on
        for c in o.children:
            c.hide_render = t < on
    W["ship"].location.x, W["ship"].location.z = .92 + mix(t, (V.line(2).start - .1, .95), (V.line(3).start - .05, 0.0)), .56 + .01 * math.sin(t * 1.5)          # the sea is empty until "last night"


def shots(V):
    return [(0, dict(at=(0, -2.9, 1.10), look=(0, 0, 1.085), lens=58, focus=(0, 0, .9), blur=8))]
