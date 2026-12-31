"""LIGHT BY MOOD. Every mood is a sky and a few lamps that belong together. One call in build(): moods.light("golden"). See them all: examples/blocks.jpg.

    evening studio (shop.evening, sets.studio)   day golden moon candle neon snow underwater horror (here)
    moods.falling("snow", 120) in build(), moods.fall(t) in pose(): snow, rain, leaves, sparks, bubbles, dust
Rules that hold for all: ONE lamp leads, the others only help. Warm against cold. Night is contrast and not darkness: dark houses, but a bright face. Shadows have a colour, never grey.
"""
import math
import random

import bpy

import place as L
import stuff as S
from clay import rgb

# sky below, sky above, how strong | lamps: (name, where, where to, watts, size, colour)
MOODS = {
    "day": (("#d9ecf5", "#7fb6dd"), .75, [("sun", (-1.7, -2.4, 3.0), (0, 0, .9), 165, .28, (1, .90, .72)), ("soft", (1.5, -2.6, 1.3), (0, 0, .95), 20, 1.4, (.84, .92, 1)), ("edge", (1.1, 1.1, 2.0), (0, 0, 1.0), 20, .4, (1, .92, .78))]),
    "golden": (("#ffb46a", "#b58fc0"), 1.25, [("sun", (2.3, 1.5, 1.25), (0, 0, .95), 150, .22, (1, .56, .20)), ("face", (-1.0, -2.4, 1.3), (0, 0, .95), 38, 1.0, (1, .66, .38)), ("blue", (1.4, -2.2, 1.6), (0, 0, .8), 10, 1.2, (.55, .60, 1))]),
    "moon": (("#2a3f78", "#0a1230"), .55, [("moon", (1.5, .9, 2.8), (0, 0, .95), 95, .14, (.66, .80, 1)), ("face", (-.9, -2.1, 1.5), (0, 0, 1.0), 26, .6, (.62, .74, 1)), ("lamp", (-1.2, -.3, 1.0), (0, 0, .9), 5, .15, (1, .62, .30))]),
    "candle": (("#1a1018", "#07060c"), .30, [("candle", (-.32, -.75, .72), (0, 0, 1.0), 9, .05, (1, .52, .20)), ("room", (.9, -1.9, 1.7), (0, 0, .9), 3.5, .9, (.42, .50, .95)), ("edge", (.8, .9, 1.5), (0, 0, 1.0), 7, .3, (1, .50, .24))]),
    "neon": (("#4a2a78", "#1a1040"), .70, [("pink", (-1.3, -.9, 1.5), (0, 0, .95), 34, .35, (1, .24, .60)), ("cyan", (1.35, -.7, 1.4), (0, 0, .95), 30, .35, (.18, .72, 1)), ("face", (-.2, -2.6, 1.3), (0, 0, .95), 15, .9, (1, .80, .70)), ("edge", (.4, 1.2, 2.0), (0, 0, 1.0), 26, .4, (.75, .35, 1))]),
    "snow": (("#eef3fa", "#b9c9e0"), .95, [("sky", (-1.2, -2.2, 2.6), (0, 0, .9), 46, 1.8, (.86, .92, 1)), ("window", (1.4, -1.3, 1.0), (0, 0, .9), 13, .3, (1, .70, .38)), ("edge", (.6, 1.2, 2.0), (0, 0, 1.0), 22, .5, (.80, .90, 1))]),
    "underwater": (("#0b4a63", "#35b8b4"), .75, [("sun", (-.3, -.7, 3.2), (0, 0, .8), 120, .12, (.50, 1, .92)), ("face", (-.8, -2.3, 1.2), (0, 0, .95), 34, .9, (.78, .95, .90)), ("deep", (1.3, .6, .4), (0, 0, .8), 14, .6, (.10, .40, .90))]),
    "horror": (("#101a1c", "#05080a"), .35, [("bulb", (.10, -.55, 1.95), (0, -.05, .8), 30, .05, (.86, .95, .62)), ("sick", (-1.4, .6, .9), (0, 0, .9), 16, .3, (.24, .78, .66)), ("floor", (.5, -1.5, .10), (0, 0, 1.0), 4, .3, (.70, .22, .16))]),
}


def light(mood, key=1.0):
    """key: all lamps together stronger or weaker."""
    (low, high), strong, lamps = MOODS[mood]; w = bpy.data.worlds.new(mood); bpy.context.scene.world = w; w.use_nodes = True; n = S.N(w.node_tree); bg = w.node_tree.nodes["Background"]; z = n.add("SeparateXYZ"); n.link(n.add("TexCoord").outputs["Generated"], z.inputs[0]); n.link(n.ramp(z.outputs["Z"], .02, .55, (*rgb(low), 1), (*rgb(high), 1)), bg.inputs[0]); bg.inputs[1].default_value = strong
    return {q[0]: L.area(q[0], q[1], q[2], q[3] * key, q[4], q[5]) for q in lamps}


_F = {}
KINDS = {"snow": ("#ffffff", .0, .006, (.22, .10), .5), "rain": ("#cfe2ff", .6, .0022, (3.2, .02), 0), "leaves": ("#d9822b", .0, .016, (.35, .30), 1), "sparks": ("#ffae42", 9.0, .0032, (-.45, .16), 0), "bubbles": ("#c9fbff", .5, .010, (-.30, .07), 0), "dust": ("#ffe2b0", 2.0, .0022, (-.02, .06), 0)}


def falling(kind, n=120, box=((-1.0, -1.6, 0), (1.0, 1.6, 2.2)), seed=1):
    """Things in the air. Speed and sway belong to the kind; the number should be small near faces."""
    c, glow, r, (v, sway), turn = KINDS[kind]; rnd = random.Random(seed); m = S.plain("Air_" + kind, c, .5, glow=glow); out = []
    for i in range(n):
        s = r * rnd.uniform(.6, 1.5)
        if kind == "rain":
            o = L.lathe("air", [(0, -s * 16), (s, 0), (0, s * 16)], m, n=6, dents=0)
        elif kind == "leaves":
            o = L.sheet("air", lambda u, q: ((u - .5) * s * 3, (q - .5) * s * 2 * math.sin(math.pi * min(1, max(0, u))), s * .7 * math.sin(u * 3)), 6, 4, S.plain("Leaf_%d" % (i % 3), ("#d9822b", "#b8432a", "#e0b43c")[i % 3], .7), "#d9822b", .0008)
        else:
            o = L.lathe("air", [(0, -s), (s * .87, -s * .5), (s * .87, s * .5), (0, s)], m, n=8, dents=0)
        o.visible_shadow = kind in ("snow", "leaves"); out.append((o, [rnd.uniform(box[0][k], box[1][k]) for k in range(3)], rnd.uniform(.7, 1.3), rnd.uniform(0, 6.28)))
    _F[kind] = (out, box, v, sway, turn)


def fall(t):
    for out, box, v, sway, turn in _F.values():
        h = box[1][2] - box[0][2]
        for o, (x, y, z), k, a in out:
            o.location = (x + sway * math.sin(t * 1.3 * k + a), y + sway * .5 * math.cos(t * 1.1 * k + a), box[0][2] + (z - box[0][2] - v * k * t) % h)
            if turn:
                o.rotation_euler = (t * 2 * k * turn + a, math.sin(t * k + a) * turn, a + t * turn)
