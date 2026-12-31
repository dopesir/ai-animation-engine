"""Draws the sheet of building blocks: the same corner in every mood of light and in every material. Run by make.py blocks (about 2 minutes)."""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def corner(mood, world="clay", block=None):
    import bodies as B
    import moods
    import people as P
    import place as L
    import shop as H
    import sets as X
    import stuff as S
    from crowd import CROWD
    S.MAKE["all"] = world; p = B.person("Captain", *CROWD["captain"]); p["root"].rotation_euler.z = .30; p["root"].location.x = -.10; P.talk(p["head"], open=.35, wide=.3, look=(8, 0), brows=(4, 4)); B.reach(p, "L", (.10, -.30, .66), palm="up", out=.3); B.fingers(p, "L", .2, .5); B.reach(p, "R", (-.42, -.18, .50), palm="in", out=.3); B.fingers(p, "R", .5)
    m = block() if block else S.painted_wood("Blue", "#3f7f9a", "#8a5a34", .35); L.block("cube", (.30, .12, .68), (.24, .24, .24), m, (0, 0, 24), .018, .003); L.lathe("ball", [(0, 0), (.05, .01), (.09, .05), (.10, .10), (.09, .15), (.05, .19), (0, .20)], m if block else S.plain("Ball", "#d23f30", .3), (.33, -.20, .565), 36, .001)
    L.block("table", (0, 0, .545), (3, 1.4, .04), S.painted_wood("Table", "#8a5a34", "#b98a50", .3, grain=(.8, 9, 9)))
    if mood == "studio":
        X.studio()
    else:
        L.block("wall", (0, 1.0, 1.0), (4, .06, 2.4), H.wall("#5f8a86", 3, None, .9, .28), soft=0, wonky=.003); H.evening(town=False) if mood == "evening" else moods.light(mood); moods.falling({"snow": "snow", "underwater": "bubbles", "candle": "dust", "moon": "dust"}[mood], 60, ((-.5, -.5, .6), (.5, .9, 1.5))) if mood in ("snow", "underwater", "candle", "moon") else None; moods.fall(1.0)
    L.camera((0, -2.2, 1.02), (.06, 0, .93), 72, size=(720, 960)); L.quality(40, 50)


out, jobs = sys.argv[sys.argv.index("--") + 1], sys.argv[sys.argv.index("--") + 2].split(",")
for j in jobs:
    kind, name = j.split(":"); bpy.ops.wm.read_factory_settings(use_empty=True)
    for q in [q for q in sys.modules if q in ("bodies", "moods", "people", "place", "shop", "sets", "stuff", "crowd", "clay", "icons", "stage")]:
        del sys.modules[q]
    import stuff as S
    if kind == "mood":
        corner(name)
    elif kind == "world":
        corner("evening", name)
    else:
        corner("evening", block={"felt": lambda: S.felt("b", "#c9502f"), "porcelain": lambda: S.porcelain("b", "#3f6fb0"), "carved": lambda: S.carved("b", "#5f9a6a"), "cardboard": S.cardboard, "stone": S.stone, "ice": S.ice, "painted_wood": lambda: S.painted_wood("b", "#3f7f9a", "#8a5a34", .5), "metal": lambda: S.plain("b", "#d8a03c", .24, 1.0, .15)}[name])
    bpy.context.scene.render.filepath = os.path.join(out, f"{kind}_{name}.png"); bpy.ops.render.render(write_still=True); print("DONE", j, flush=True)
