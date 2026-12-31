"""25 MOVING ICONS: no people, only things cut from printed paper that pop up exactly when their word is said; dashed ways lead the eye. What makes it: ONE thing per thought, thick light rims, three or four colours,
the last thing is the point of the story and gets the biggest move. Something moves in every second (the ship rocks, steam rises, the tag swings).
Story: how a cherry for 5 becomes a cup for 400."""
import math
import bpy
import place as L
import sets as X
from stage import mix

FIXED_CAMERA = True
CAST = {}
W = {}
AT = {"cherry": ((-.21, 0, .64), 1.0, -4), "sack": ((.24, 0, .50), .92, 6), "ship": ((-.18, 0, .23), 1.0, -3), "shop": ((.28, 0, .04), .82, 5), "cup": ((-.13, 0, -.26), 1.08, -3), "tag": ((.25, 0, -.29), 1.0, 10)}


def build():
    X.board(); W["i"] = {n: X.icon(n, at, k, turn) for n, (at, k, turn) in AT.items()}
    W["s"] = {"cherry": X.corners((-.21, .02, .64), .52, .44), "tag": X.burst((.25, .015, -.29), .17, 20, 160, 7)}; L.camera((0, -3.0, .015), (0, 0, .015), 55, size=(1080, 1920)); return {}


def pose(t, V, who):
    q = [V.line(i) for i in range(4)]; s = {"cherry": 0.02, "sack": q[1].start - .1, "ship": q[2].start - .1, "shop": q[2].start + (q[2].end - q[2].start) * .62, "cup": q[3].start - .1, "tag": q[3].start + (q[3].end - q[3].start) * .45}
    pop = lambda a: max(.001, mix(t, (a, 0.0), (a + .16, 1.16), (a + .28, .97), (a + .38, 1.0)))
    for n, o in W["i"].items():
        (x, y, z), k, turn = AT[n]; o.scale = (pop(s[n]) * k,) * 3; live = t - s[n]; o.rotation_euler.y = math.radians(turn + {"ship": 5 * math.sin(t * 2.6), "tag": 9 * math.exp(-max(0, live) * 1.2) * math.sin(live * 11) + 1.5 * math.sin(t * 2), "cherry": 2.5 * math.sin(t * 2.2)}.get(n, 1.0 * math.sin(t * 1.7 + x * 9))); o.location.z = z + (.010 * math.sin(t * 2.6 + 1) if n == "ship" else 0)
        if n in W["s"]:
            W["s"][n].scale = (max(.001, mix(t, (s[n] + .20, 0.0), (s[n] + .36, 1.12), (s[n] + .46, 1.0)) * (1 + .04 * math.sin(t * 7))),) * 3
    grow = lambda a: mix(t, (a, 0.0), (a + .35, 1.0))
    X.arrow("1", (.06, .74), (.20, .72), grow(s["sack"] - .3), .05); X.arrow("2", (.09, .43), (-.05, .39), grow(s["ship"] - .3), .04); X.arrow("3", (.07, .27), (.24, .24), grow(s["shop"] - .3), .05); X.arrow("4", (.16, -.10), (.03, -.10), grow(s["cup"] - .3), .04)

    c = bpy.context.scene.camera; near, two, three, four, all_ = (-.20, -1.85, .52), (0, -2.75, .36), (0, -2.85, .20), (0, -2.9, .10), (0, -3.0, .015)      # the camera begins close at the cherry and goes back when something new comes: the picture is always full
    c.location = mix(t, (0, near), (s["sack"] - .25, tuple(a + b for a, b in zip(near, (0, -.10, 0)))), (s["sack"] + .30, two), (s["ship"] - .15, two), (s["ship"] + .35, three), (s["shop"] - .15, three), (s["shop"] + .35, four), (s["cup"] - .2, four), (s["cup"] + .35, all_))


def shots(V):
    return [(0, {})]
