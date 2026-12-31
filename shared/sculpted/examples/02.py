"""2 DOLL'S HOUSE: a small old house, built by hand, on a violet evening. What makes it: one warm lamp that really glows against a cold sky, things with a past (worn paint, tiles, full shelves),
cloth you can feel, big hands, the camera like a person who bends down and looks in.
Story: a customer wants a discount at the shop that sells three wishes. It costs a wish."""
import math
import bodies as B
import place as L
import shop as H
from crowd import CROWD
from stage import act, mix

CAST = {"customer": ("Customer", *CROWD["customer"]), "granny": ("Granny", *CROWD["granny"])}


def build():
    L.ground(); H.shop("THREE WISHES"); H.evening(); L.brass_lamp((-.02, .0, .566), 200, 1.05); a, b = B.person(*CAST["customer"]), B.person(*CAST["granny"])
    a["root"].location, a["root"].rotation_euler.z = (-.30, -.18, .012), math.radians(14); b["root"].location, b["root"].rotation_euler.z = (.29, .28, .04), math.radians(-16); return {"customer": a, "granny": b}


def pose(t, V, who):
    q = [V.line(i) for i in range(4)]; gone = q[3].start - .45; a, b = who["customer"], who["granny"]                                          # gone: the moment he loses a wish
    act(a, "customer", t, V, feel="doubt" if t < q[1].end else ("begging" if t < gone else "surprised"), was="calm" if t < q[1].end else ("doubt" if t < gone else "begging"), since=q[0].start if t < q[1].end else (q[2].start - .15 if t < gone else gone), at=b, lean=8, show=.6)
    act(b, "granny", t, V, feel="calm" if t < q[1].start else ("smug" if t < gone else "happy"), was="calm" if t < gone else "smug", since=q[1].start - .1 if t < gone else gone, at=a, lean=8, show=.6)
    lift = mix(t, (q[0].start - .3, 0.0), (q[0].start, 1.0), (q[1].start, 1.0), (q[1].start + .3, 0.0), (q[2].start - .2, 0.0), (q[2].start + .1, .8), (q[2].end + .2, 0.0))
    B.reach(a, "R", (-.11 + .06 * lift, -.17 - .05 * lift, .605 + .13 * lift), palm="up" if lift > .4 else "down", out=.12); B.fingers(a, "R", .18, .4); B.reach(a, "L", (-.45, -.24, .50), palm="in", out=.25); B.fingers(a, "L", .35)
    three = q[1].start - .15 < t < q[1].end + .25; two = gone < t; h = mix(t, (q[1].start - .2, 0.0), (q[1].start, 1.0), (q[1].end + .2, 1.0), (q[1].end + .45, 0.0), (gone - .1, 0.0), (gone + .05, 1.0))
    B.reach(b, "L", (.17 - .10 * h, .08 + .06 * h, .60 + .20 * h), palm="front" if h > .5 else "down", point=(0, -.1, 1) if h > .5 else None); B.fingers(b, "L", [.9, 0, 0, 0, .95] if three else ([.9, 0, 0, .95, .95] if two else .15), .6); B.reach(b, "R", (.46, .05, .60), palm="down"); B.fingers(b, "R", .12, .4)


def shots(V):
    q = [V.line(i) for i in range(4)]; wide = dict(at=(-.05, -3.0, .98), look=(0, 0, 1.12), lens=62, focus=(0, .02, .95), blur=1.7, to=((-.03, -2.8, .98), (0, 0, 1.09))); gran = dict(at=(.22, -1.52, 1.00), look=(.25, .28, .895), lens=66, focus=(.28, .16, .95), blur=2.4)
    return [(0, wide), (q[1].start - .15, gran), (q[2].start - .15, {**wide, "at": (-.03, -2.30, 1.0), "look": (-.01, 0, .95), "lens": 52, "to": None}), (q[3].start - .55, gran)]
