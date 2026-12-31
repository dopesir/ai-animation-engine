"""4 FLAT COMIC: ink lines, three clear tones, dots in the shadow. What makes it: loud feelings, big gestures, one gag; clear flat colours with a lot of contrast between the two people;
yellow strokes where somebody shouts. No small patterns, no fog, no soft light: ink does not know them.
Story: the inspector finds a hair in the soup. Impossible, says the chef, and lifts his hat."""
import math
import bodies as B
import place as L
import sets as X
import shop as H
import stuff as S
from crowd import CROWD
from stage import act, mix

B.CHECK.update(size=.056, thread=.080)
CAST = {"inspector": ("Inspector", *CROWD["inspector"]), "chef": ("Chef", *CROWD["chef"])}
W = {}


def pan(x, y, z, r, m, turn=0):
    o = L.lathe("pan", [(0, 0), (r * .84, 0), (r, .035), (r * .97, .036), (r * .80, .006), (0, .006)], m, (x, y, z), 36, .001); o.rotation_euler = (math.pi / 2, math.radians(turn), 0); L.block("grip", (0, 0, 0), (.018, .010, r * 1.5), S.plain("Grip", "#22242c", .5), soft=.004, parent=o).location = (0, r * 1.7, .02); o.children[0].rotation_euler.x = math.pi / 2


def build():
    H.evening(sky=("#f0d9a0", "#e0b060", "#c08040"), town=False, key=1.05); a, b = S.plain("Tile_a", "#f0e6cf", .4), S.plain("Tile_b", "#3a9a92", .4)
    for i in range(9):
        for j in range(8):
            L.block("tile", (-.80 + i * .20, .80, .52 + j * .20), (.192, .03, .192), a if (i + j) % 2 else b, soft=.008, wonky=.001, step=9, seed=i + 9 * j)
    L.block("grout", (0, .83, 1.1), (2.4, .02, 2.2), S.plain("Grout", "#7a6f5e", .9), soft=0, wonky=0, step=9)
    plank = S.painted_wood("Plank", "#8a5a30", "#a87340", .5, grain=(.8, 9, 9)); H.goods(-.62, .62, .70, (1.56,), 11, plank, 1.35)
    L.tube("rail", [(-.7, .60, 1.50), (0, .60, 1.50), (.7, .60, 1.50)], [.008] * 3, S.plain("Rail", "#c9a24a", .3, 1.0)); copper = S.plain("Copper", "#d0703a", .3, .6)
    for x, r in ((-.42, .075), (-.10, .055), (.52, .070)):
        pan(x, .60, 1.27, r, copper)
    H.tin_lamp((-.02, .05, 1.62), .3, .11, 6)
    cl = S.cloth("Table_cloth", 700, .2); sq = lambda u, v: "#d8402f" if (int(u * 17) + int(v * 13)) % 2 else "#f6efe0"
    L.sheet("cloth", lambda u, v: ((u - .5) * 1.5, -.10 - .46 * min(1, v / .55), .572 if v < .55 else .572 - (v - .55) * .75 + .006 * math.sin(u * 40) * (v - .55) * 3), 90, 40, cl, sq, .008); L.block("table", (0, -.32, .545), (1.46, .44, .03), plank)
    white = S.plain("China", "#fbf6ea", .2); L.lathe("plate", [(0, 0), (.07, 0), (.135, .016), (.132, .020), (.07, .007), (0, .007)], white, (-.03, -.36, .578), 48, .0005); L.lathe("bowl", [(0, 0), (.045, 0), (.092, .050), (.088, .053), (.045, .010), (0, .009)], white, (-.03, -.36, .586), 48, .0005)
    L.lathe("soup", [(0, 0), (.083, 0), (.083, .002), (0, .003)], S.plain("Soup", "#e87f2a", .15), (-.03, -.36, .630), 40, 0); L.tube("hair", [(-.07, -.40, .636), (-.04, -.37, .642), (-.01, -.39, .637), (.02, -.35, .646), (.045, -.37, .640)], [.0022] * 5, S.plain("One_hair", "#16120f", .5), 6, 6)
    for x in (.18, .30):
        L.lathe("glass", [(0, 0), (.026, 0), (.030, .075), (.027, .075), (.023, .008), (0, .007)], S.plain("Glass_blue", "#7fc4d8", .1), (x + .10, -.40, .576), 30, 0)
    p, c = B.person(*CAST["inspector"]), B.person(*CAST["chef"]); p["root"].location, p["root"].rotation_euler.z = (-.29, .10, .0), math.radians(16); c["root"].location, c["root"].rotation_euler.z = (.25, .16, .05), math.radians(-14)
    W["hat"] = next(o for o in c["head"]["root"].children if o.name.startswith("Chef_hat")); W["b"] = [X.burst((-.20, -.12, 1.34), .05, 60, 130, 4, "#ffd23c", long=.07), X.burst((.25, -.10, 1.30), .16, 35, 145, 6, "#ffd23c", long=.08)]
    return {"inspector": p, "chef": c}


def pose(t, V, who):
    q = [V.line(i) for i in range(4)]; p, c = who["inspector"], who["chef"]; up = q[3].start - .05; soup = (-.03, -.36, .62)
    act(p, "inspector", t, V, feel="angry" if t < q[1].end else ("doubt" if t < up else "surprised"), was="calm" if t < q[1].end else ("angry" if t < up else "doubt"), since=q[0].start - .1 if t < q[1].end else (q[1].end if t < up else up + .1), at=soup if V.says(t) == "inspector" and t < q[0].start + .5 else c, lean=6, show=.55, much=1.2)
    act(c, "chef", t, V, feel="angry" if t < up else "smug", was="calm" if t < up else "angry", since=q[1].start - .15 if t < up else up, at=p, show=.6, much=1.25)
    d = mix(t, (q[0].start - .2, 0.0), (q[0].start + .05, 1.0), (q[0].end + .2, 1.0), (q[0].end + .5, .0)); B.reach(p, "R", (-.10 + .02 * d, -.26 - .04 * d, .66 + .03 * (1 - d)), palm="down", out=.15); B.fingers(p, "R", [.7, .05, .9, .95, .95] if d > .3 else .3); B.reach(p, "L", (-.46, -.18, .62), palm="down", out=.3); B.fingers(p, "L", .25, .4)
    h = mix(t, (up - .35, 0.0), (up, .75), (up + .16, 1.10), (up + .3, 1.0)); W["hat"].location.z = .20 * h; W["hat"].rotation_euler.y = .16 * h; B.reach(c, "R", (.45 - .02 * h, -.12 + .16 * h, .64 + .60 * h), palm="in" if h > .3 else "down", out=.5); B.fingers(c, "R", .25 if h < .3 else .55, .4)
    f = mix(t, (q[1].start - .1, 0.0), (q[1].start, 1.0), (q[1].end, 1.0), (q[1].end + .3, 0.0)); B.reach(c, "L", (.10, -.18 - .04 * f, .64 + .24 * f), palm="front" if f > .4 else "down", out=.3, point=(0, -.1, 1) if f > .4 else None); B.fingers(c, "L", .1, .6)
    for o, on in zip(W["b"], (V.says(t) == "inspector", up < t < up + 1.4)):
        o.scale = (max(.001, (1 + .10 * math.sin(t * 16)) if on else 0),) * 3


def shots(V):
    q = [V.line(i) for i in range(4)]; two = dict(at=(-.02, -2.9, 1.10), look=(-.01, 0, 1.02), lens=66, focus=(0, .1, 1), blur=30); chef = dict(at=(.20, -1.75, 1.04), look=(.245, .1, .995), lens=70, focus=(.2, .1, 1), blur=30)
    return [(0, two), (q[1].start - .12, chef), (q[2].start - .12, two), (q[3].start - .40, dict(at=(.0, -3.05, 1.18), look=(-.01, .1, 1.13), lens=65, focus=(.2, .1, 1), blur=30))]
