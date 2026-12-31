"""Style 25: things cut from printed paper, with a light rim, details in layers and small signs around them. Every icon is a holder: move, turn and scale it.

    i = icon("lamp" | "contract" | "photo" | "phone" | "note" | "coin" | "cherry" | "sack" | "ship" | "shop" | "cup" | "tag", at, k, turn)          x right, z up, about .4 m high
    burst(at, r, a0, a1)     yellow strokes beside something that surprises         corners(at, w, h)     yellow viewfinder corners
New icon: part(loops, colour) from the back to the front; loops are lines of points, a line inside another one is a hole; smooth() makes soft lines.
"""
import math
import random
import bpy
import numpy as np
import stuff as S
from shop import curve2d, smooth

RIM = "#f4e6c6"
ring = lambda r, x=0, y=0, ry=None, n=44: [(x + r * math.cos(2 * math.pi * i / n), y + (ry or r) * math.sin(2 * math.pi * i / n)) for i in range(n)]
box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
STAR = lambda r, x=0, y=0, turn=0: [(x + (r if i % 2 == 0 else r * .44) * math.sin(i * math.pi / 5 + turn), y + (r if i % 2 == 0 else r * .44) * math.cos(i * math.pi / 5 + turn)) for i in range(10)]


LAMP = dict(
    body=smooth([(-.150, .010), (-.115, .062), (-.05, .085), (.03, .085), (.095, .060), (.140, .040), (.190, .060), (.232, .110), (.262, .118), (.250, .080), (.205, .012), (.140, -.045), (.060, -.082), (-.050, -.085), (-.118, -.052)], 7),
    hand=[smooth([(-.135, .040), (-.185, .098), (-.245, .092), (-.268, .035), (-.240, -.030), (-.185, -.055), (-.120, -.040)], 7), smooth([(-.146, .022), (-.188, .064), (-.228, .060), (-.240, .030), (-.222, -.008), (-.182, -.024), (-.132, -.018)], 7)],
    foot=smooth([(-.030, -.075), (.040, -.075), (.050, -.105), (.095, -.128), (.095, -.142), (-.085, -.142), (-.085, -.128), (-.040, -.105)], 5), lid=smooth([(-.080, .078), (-.062, .112), (-.022, .128), (.020, .112), (.045, .078), (-.018, .070)], 7), knob=ring(.018, -.018, .142))


def round_box(x0, y0, x1, y1, r, n=7):
    out = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        out += [(cx + r * math.cos(math.radians(a + 90 * i / n)), cy + r * math.sin(math.radians(a + 90 * i / n))) for i in range(n + 1)]
    return out


def ragged(x0, y0, x1, y1, seed=1, rough=.006, step=.011):
    """Torn edge."""
    r = random.Random(seed); out = []; c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; d = 0.0
    for (ax, ay), (bx, by) in zip(c, [*c[1:], c[0]]):
        n = max(2, int(math.hypot(bx - ax, by - ay) / step))
        for i in range(n):
            t = i / n; d = d * .55 + r.uniform(-rough, rough); nx, ny = (by - ay), -(bx - ax); l = math.hypot(nx, ny); out.append((ax + (bx - ax) * t + nx / l * d, ay + (by - ay) * t + ny / l * d))
    return out


class Sheet:
    def __init__(self, name, at, k, turn):
        o = bpy.data.objects.new("icon_" + name, None); bpy.context.scene.collection.objects.link(o); o.location, o.scale, o.rotation_euler = at, (k,) * 3, (0, math.radians(turn), 0); self.o, self.y = o, 0.0

    def part(self, loops, colour, lift=.0032, thick=.0022, grow=0.0):
        self.y = min(self.y - lift, getattr(self, "front", 0.0) - .0006 + thick); self.front = self.y - thick; curve2d("cut", loops, S.paper("Icon_" + colour, colour, .7), (0, self.y, 0), thick=thick, grow=grow, soft=.0003, parent=self.o); return self

    def rim(self, *shapes, by=.011):
        """The light paper all round: every outline once more, wider, in one height."""
        for loops in shapes:
            self.front = 0.0; y = self.y; self.part([loops[0]], RIM, .0004, .003, by); self.y = y - .0002
        self.y -= .003; self.front = self.y - .003; return self

    def words(self, t, x, y, size, colour="#2b2230", font=(__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/ariblk.ttf"), turn=0.0):
        self.y -= .0024; c = bpy.data.curves.new("words", "FONT"); c.body, c.size, c.extrude, c.align_x, c.align_y = t, size, .0004, "CENTER", "CENTER"; c.font = bpy.data.fonts.load(font, check_existing=True); c.materials.append(S.paper("Icon_" + colour, colour, .7))
        o = bpy.data.objects.new("words", c); bpy.context.scene.collection.objects.link(o); o.parent, o.location, o.rotation_euler = self.o, (x, self.y, y), (math.pi / 2, math.radians(turn), 0); return self


def _town(s, x0, y0, x1, y1, seed, colours):
    """A printed old photo: sky, moon, far roofs, near roofs."""
    r = random.Random(seed); w, h = x1 - x0, y1 - y0; s.part([box(x0, y0, x1, y1)], colours[0], .002, .001); s.part([ring(.09 * w, x0 + .78 * w, y0 + .78 * h)], colours[1], .0006, .0006)
    for q, (base, up) in enumerate(((.34, .30), (.20, .20))):
        pts = [(x0, y0)]; x = x0
        while x < x1 - 1e-4:
            b = min(x1, x + r.uniform(.10, .19) * w); t = y0 + h * (base + r.uniform(0, up)); m = r.random()
            pts += [(x, t), ((x + b) / 2, t + .10 * h), (b, t)] if m < .4 else ([(x, t), (b, t)] if m < .7 else [(x, t), (x + (b - x) * .3, t), *[((x + b) / 2 + (b - x) * .24 * math.cos(a), t + (b - x) * .55 * math.sin(a)) for a in [math.pi - i * math.pi / 8 for i in range(9)]], (b - (b - x) * .3, t), (b, t)]); x = b
        s.part([pts + [(x1, y0)]], colours[2 + q], .0008, .0006)


def icon(kind, at, k=1.0, turn=0.0, seed=0):
    s = Sheet(kind, at, k, turn)
    if kind == "lamp":
        body, hand, foot, lid, knob = (LAMP[q] for q in ("body", "hand", "foot", "lid", "knob"))
        s.rim(hand, [foot], [lid], [knob], [body]); s.part(hand, "#b0721f").part([foot], "#a5681c").part([knob], "#e8b548").part([lid], "#c98a2b").part([body], "#dc9a2f")
        s.part([smooth([(-.118, -.052), (-.050, -.085), (.060, -.082), (.140, -.045), (.205, .012), (.250, .080), (.190, .020), (.120, -.018), (.050, -.045), (-.050, -.048)], 7)], "#b87820", .0008, .0006).part([smooth([(-.105, .030), (-.070, .060), (-.010, .070), (-.010, .058), (-.062, .046), (-.090, .020)], 6)], "#f6cf78", .0008, .0006)
        for i in range(5):
            s.part([STAR(.0135, -.062 + i * .040, -.012 - .003 * (i - 2) ** 2)], "#7d4a14", .0002, .0005)
        for dx, w in ((0, 1), (.045, .7)):                                                                 # smoke from the spout
            s.part([smooth([(.262 + dx, .140), (.240 + dx, .185 * w + .02), (.282 + dx, .235 * w + .03), (.262 + dx, .300 * w + .03), (.300 + dx, .345 * w + .04), (.284 + dx, .296 * w + .03), (.312 + dx, .236 * w + .03), (.268 + dx, .186 * w + .02)], 7)], RIM, .0004, .0015)
    elif kind == "contract":
        back = ragged(-.158, -.205, .172, .205, 5, .003); page = ragged(-.150, -.200, .150, .200, 3, .003); spine = [(-.176, -.215), (-.116, -.212), (-.112, .208), (-.172, .212)]
        s.rim([back], [spine]); s.part([back], "#c9a96a").part([page], "#ecd6a2").part([spine], "#8c2a26").part([box(-.128, -.205, -.120, .200)], "#6b1c1b", .0006, .0006)
        s.words("THREE", .020, .118, .062).words("WISHES", .020, .062, .062)
        for i, w in enumerate((.095, .100, .080, .060)):
            s.part([box(.020 - w, .010 - i * .030, .020 + w * .9, .016 - i * .030)], "#6a5238", .0002, .0006)
        s.part([ring(.030, .098, -.140)], "#b3302a", .0012, .003).part([STAR(.016, .098, -.140)], "#7d1a18", .002, .0008).part([smooth([(-.080, -.150), (-.055, -.128), (-.040, -.160), (-.015, -.132), (.005, -.158), (.030, -.140), (.030, -.147), (.004, -.167), (-.016, -.142), (-.042, -.170), (-.056, -.140), (-.078, -.158)], 4)], "#263a6b", .0002, .0005)
        s.part([round_box(.120, .015, .190, .031, .007)], "#8c2a26", .002, .003)
    elif kind == "photo":
        s.rim([ragged(-.255, -.170, .255, .170, 7, .007)], by=.004); s.part([ragged(-.250, -.165, .250, .165, 8, .006)], "#e6d3a8"); _town(s, -.226, -.138, .226, .142, 4 + seed, ("#c6ad80", "#efdcae", "#a08a66", "#7c6a50"))
        dark, mid, light = "#2f2723", "#5a4a3c", "#b79a70"
        man = smooth([(-.200, -.138), (-.192, -.082), (-.150, -.058), (-.128, -.050), (-.126, -.030), (-.146, -.004), (-.150, .040), (-.128, .070), (-.094, .066), (-.078, .046), (-.076, .022), (-.058, .004), (-.074, -.004), (-.076, -.030), (-.092, -.046), (-.060, -.062), (-.030, -.090), (-.026, -.138)], 6)
        gran = smooth([(.010, -.138), (.018, -.090), (.052, -.066), (.082, -.056), (.066, -.030), (.052, -.010), (.066, .006), (.070, .036), (.092, .056), (.112, .058), (.116, .078), (.140, .078), (.144, .056), (.156, .036), (.156, -.010), (.140, -.044), (.168, -.062), (.202, -.090), (.210, -.138)], 6)
        s.part([man], dark, .003).part([gran], dark, .0004)
        s.part([smooth([(-.120, -.052), (-.100, -.052), (-.096, -.138), (-.124, -.138)], 4)], light, .0024, .0006).part([smooth([(-.120, .036), (-.092, .034), (-.076, .016), (-.062, .003), (-.078, -.004), (-.082, -.016), (-.100, -.018), (-.118, .000)], 5)], light, .0004, .0006).part([smooth([(-.108, -.012), (-.080, -.010), (-.078, -.030), (-.094, -.044), (-.110, -.030)], 5)], dark, .0008, .0006).part([box(-.098, .022, -.082, .027)], dark, .0002, .0006)
        s.part([smooth([(.082, .026), (.070, .010), (.060, -.008), (.074, -.018), (.082, -.036), (.110, -.044), (.130, -.026), (.130, .024), (.108, .034)], 5)], light, .0004, .0006).part([ring(.013, .082, .008), ring(.0095, .082, .008)], dark, .0008, .0006).part([box(.095, .007, .134, .010)], dark, .0002, .0006).part([smooth([(.046, -.080), (.108, -.060), (.180, -.082), (.170, -.100), (.112, -.124), (.056, -.100)], 5)], mid, .0004, .0006)
        t = [round_box(-.036, .150, .036, .182, .003)]; s.part(t, "#d9a441", .003, .001)                       # a strip of tape
    elif kind == "phone":
        out = round_box(-.112, -.205, .112, .205, .028); s.rim([out]); s.part([out], "#39456b", .003, .008).part([round_box(-.094, -.150, .094, .158, .008)], "#131a30", .0062, .001).part([round_box(-.026, .176, .026, .183, .003)], "#131a30", .0002, .0008).part([ring(.013, 0, -.178)], "#131a30", .0002, .0008)
        for i in range(13):
            h = .010 + .062 * abs(math.sin(i * 1.9 + 1)) * math.exp(-((i - 6) / 4.4) ** 2); s.part([round_box(-.0765 + i * .0122, .040 - h, -.0700 + i * .0122, .040 + h, .003)], RIM, .0001, .0016)
        s.part([ring(.036, 0, -.090)], "#e0483c", .001, .003).part([[(-.011, -.108), (.018, -.090), (-.011, -.072)]], RIM, .003, .001)
    elif kind == "note":
        s.rim([ragged(-.215, -.150, .215, .150, 13, .007)], by=.004); s.part([ragged(-.210, -.145, .210, .145, 12, .006)], "#ecd6a2"); s.words("WISHES LEFT", 0, .092, .042)
        for i in range(3):
            s.part([STAR(.052, -.125 + i * .125, -.010)], "#dc9a2f" if i < 2 else "#c3ad84", .0006, .002)
        a = [i * 2 * math.pi / 40 for i in range(41)]; s.part([[(.125 + (.078 + .006 * math.sin(3 * t)) * math.cos(t), -.010 + (.070 + .004 * math.cos(2 * t)) * math.sin(t)) for t in a[:-1]], [(.125 + (.068 + .006 * math.sin(3 * t + .4)) * math.cos(t), -.010 + (.061 + .004 * math.cos(2 * t + .5)) * math.sin(t)) for t in a[:-1]]], "#c8322b", .003, .001)
        s.part([box(-.150, -.105, .070, -.100)], "#6a5238", .0002, .0006); s.part([ring(.020, -.165, .140)], "#d23b33", .006, .012).part([ring(.007, -.171, .147)], "#ff9a8c", .010, .001)
    elif kind == "cherry":                                                  # a branch with two leaves and three red cherries
        leaf = lambda x, y, k, a: [(x + k * (u * math.cos(a) - v * math.sin(a)), y + k * (u * math.sin(a) + v * math.cos(a))) for u, v in smooth([(0, 0), (.06, .045), (.15, .050), (.24, 0), (.15, -.050), (.06, -.045)], 5)]
        A, C2, twig = leaf(-.01, .08, .95, 2.75), leaf(.01, .08, .95, .45), smooth([(-.02, .17), (.02, .17), (.012, .08), (.016, .0), (-.004, .0), (-.012, .08)], 4); balls = ((-.075, -.045, .068), (.070, -.040, .070), (.0, -.120, .074)); s.rim([A], [C2], [twig], *[[ring(r, x, y)] for x, y, r in balls])
        s.part([A], "#4f8a3f").part([C2], "#66a34c").part([twig], "#7a4a26", .002)
        for a, x in ((2.75, -.01), (.45, .01)):
            s.part([[(x + .02 * math.cos(a) - .003 * math.sin(a), .08 + .02 * math.sin(a) + .003 * math.cos(a)), (x + .20 * math.cos(a), .08 + .20 * math.sin(a)), (x + .02 * math.cos(a) + .003 * math.sin(a), .08 + .02 * math.sin(a) - .003 * math.cos(a))]], "#2f5f2c", .0006, .0006)
        for x, y, r in balls:
            s.part([ring(r, x, y)], "#c9352a").part([ring(r * .80, x + r * .14, y - r * .14)], "#a8241f", .0006, .0006).part([ring(r * .20, x - r * .42, y + r * .42, r * .13)], "#f6b9a4", .0006, .0006).part([STAR(r * .22, x + r * .1, y - r * .35)], "#7d1a18", .0004, .0006)
        s.part([round_box(.085, -.205, .215, -.130, .016)], RIM, .004, .003).words("5", .150, -.168, .070, "#23407a")
    elif kind == "sack":
        body = smooth([(-.135, -.180), (.0, -.195), (.140, -.180), (.165, -.060), (.120, .090), (.060, .125), (-.055, .125), (-.120, .090), (-.160, -.060)], 7); top = smooth([(-.060, .120), (-.110, .185), (-.045, .175), (.0, .205), (.050, .175), (.112, .185), (.062, .120)], 6); s.rim([body], [top]); s.part([top], "#c99a5c").part([body], "#d8ae6e").part([round_box(-.070, .108, .072, .134, .010)], "#8c3a26")
        s.part([smooth([(.140, -.180), (.165, -.060), (.120, .090), (.085, .05), (.115, -.07), (.09, -.182)], 6)], "#bd8f50", .0006, .0006)
        for x, y, a in ((-.045, -.025, .5), (.050, -.060, -.4), (-.020, -.115, .1)):                      # coffee beans printed on it
            c_, s_ = math.cos(a), math.sin(a); bean = lambda rx, ry, dx=0: [(x + (u + dx) * c_ - v * s_, y + (u + dx) * s_ + v * c_) for u, v in ring(rx, 0, 0, ry, 30)]; s.part([bean(.030, .042)], "#5a2f1a", .0008, .0008).part([bean(.0035, .034)], "#c98a55", .0006, .0006)
    elif kind == "ship":
        hull = smooth([(-.215, -.020), (.225, -.020), (.185, -.110), (.150, -.125), (-.150, -.125), (-.185, -.105)], 4); wave = [(x / 40 * .52 - .26, -.105 + .014 * math.sin(x * .9)) for x in range(41)] + [(.26, -.165), (-.26, -.165)]; house = [box(-.185, -.020, -.085, .100)]; chim = [box(-.155, .095, -.115, .165)]
        crates = [(x, y, c) for x, y, c in ((-.070, -.020, "#c9352a"), (.012, -.020, "#dc9a2f"), (.094, -.020, "#2f7f78"), (-.030, .036, "#2f7f78"), (.052, .036, "#c9352a"))]; s.rim([hull], house, chim, *[[box(x, y, x + .076, y + .052)] for x, y, _ in crates]); s.part(chim, "#c9352a").part([box(-.155, .130, -.115, .146)], RIM, .0008, .0006).part(house, "#f0e4c8")
        for i in range(3):
            s.part([round_box(-.170 + i * .029, .045, -.150 + i * .029, .070, .003)], "#23407a", .0004, .0006)
        for x, y, c in crates:
            s.part([box(x, y, x + .076, y + .052)], c, .0006, .002)
            for i in range(4):
                s.part([box(x + .012 + i * .016, y + .006, x + .016 + i * .016, y + .046)], "#f4e6c6", .0002, .0005)
        s.part([hull], "#23407a").part([box(-.195, -.052, .205, -.040)], RIM, .0008, .0006).part([wave], "#4f9fc0", .004)
        for dx, dy, r in ((-.150, .200, .024), (-.185, .235, .032), (-.235, .262, .026)):
            s.part([ring(r, dx, dy)], "#d9dbe0", .0004, .002)
    elif kind == "shop":
        wall_ = [box(-.165, -.185, .165, .090)]; aw = [box(-.195, .040, .195, .140)]; board = [round_box(-.120, .145, .120, .205, .010)]; s.rim(wall_, aw, board); s.part(wall_, "#f0c98c").part([box(-.145, -.185, -.050, .020)], "#7a4a26").part([box(-.130, -.090, -.065, .005)], "#ffd98a", .0008, .0006).part([box(-.025, -.110, .145, .020)], "#7a4a26").part([box(-.013, -.098, .133, .010)], "#ffd98a", .0008, .0006)
        s.part([smooth([(.030, -.030), (.090, -.030), (.080, -.085), (.040, -.085)], 4)], "#c9352a", .0008, .0008).part([box(.024, -.094, .096, -.087)], "#7a4a26", .0004, .0006).part(board, "#23407a").words("COFFEE", 0, .175, .046, "#f4e6c6")
        for i in range(6):
            x = -.195 + i * .065; s.part([[(x, .140), (x + .065, .140), (x + .065, .048), *[(x + .0325 + .0325 * math.cos(a), .048 - .024 * math.sin(a)) for a in [j * math.pi / 8 for j in range(9)]]]], "#c9352a" if i % 2 == 0 else "#f4e6c6", .0003, .002)
    elif kind == "cup":
        body = smooth([(-.130, .065), (.130, .065), (.118, -.030), (.078, -.105), (-.078, -.105), (-.118, -.030)], 7); grip = [smooth([(.115, .045), (.190, .045), (.200, -.020), (.150, -.065), (.095, -.060)], 7), smooth([(.122, .020), (.165, .020), (.170, -.012), (.142, -.040), (.108, -.036)], 7)]; dish = [ring(.185, 0, -.125, .030)]; s.rim(dish, grip, [body]); s.part(dish, "#d8c9a4").part([ring(.150, 0, -.120, .018)], "#bfae86", .0006, .0006).part(grip, "#e6574a").part([body], "#e6574a")
        s.part([smooth([(.130, .065), (.118, -.030), (.078, -.105), (.030, -.105), (.075, -.030), (.085, .065)], 6)], "#c8402f", .0006, .0006).part([ring(.128, 0, .066, .022)], RIM, .0008, .0008).part([ring(.114, 0, .064, .016)], "#5a2f1a", .0006, .0006).part([smooth([(0, -.075), (-.050, -.030), (-.046, .010), (-.020, .016), (0, -.004), (.020, .016), (.046, .010), (.050, -.030)], 6)], RIM, .001, .0008)
        for dx, w in ((-.055, .8), (.0, 1.1), (.055, .8)):
            s.part([smooth([(dx, .105), (dx - .018, .135 * w + .02), (dx + .016, .175 * w + .02), (dx - .004, .215 * w + .025), (dx + .010, .220 * w + .025), (dx + .032, .176 * w + .02), (dx, .136 * w + .02), (dx + .014, .105)], 6)], RIM, .0003, .0015)
    elif kind == "tag":
        body = [(-.170, -.080), (.090, -.080), (.170, 0), (.090, .080), (-.170, .080)]; s.rim([body]); s.part([body, ring(.016, .118, 0)], "#f0b93a").part([[(x * .90 - .004, y * .84) for x, y in body], ring(.026, .112, 0)], "#c9352a", .001, .001).words("400", -.050, .002, .100, "#fff3d0")
        s.part([smooth([(.118, .004), (.165, .070), (.235, .080), (.238, .088), (.160, .080), (.110, .008)], 5)], "#f4e6c6", .002, .002)
    elif kind == "coin":
        s.rim([ring(.13)]); s.part([ring(.13)], "#dc9a2f").part([ring(.112), ring(.100)], "#a5681c", .0006, .0008).part([STAR(.062)], "#f6cf78", .0008, .001)
    return s.o


def burst(at, r=.05, a0=100, a1=170, n=3, colour="#f0b93a", turn=0.0, long=.055):
    o = bpy.data.objects.new("burst", None); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler.y = math.radians(turn)
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * i / max(1, n - 1)); d, q = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a))); l = long * (1.25 if i == n // 2 else 1); p = [d * r - q * .004, d * (r + l) - q * .0075, d * (r + l) + q * .0075, d * r + q * .004]
        curve2d("stroke", [[tuple(x) for x in p]], S.paper("Icon_" + colour, colour, .6), (0, 0, 0), thick=.002, parent=o)
    return o


def corners(at, w, h, arm=.05, colour="#f0b93a"):
    o = bpy.data.objects.new("corners", None); bpy.context.scene.collection.objects.link(o); o.location = at; t = .0055
    for sx in (-1, 1):
        for sy in (-1, 1):
            curve2d("corner", [[(sx * w / 2, sy * h / 2), (sx * (w / 2 - arm), sy * h / 2), (sx * (w / 2 - arm), sy * (h / 2 - t * 2)), (sx * (w / 2 - t * 2), sy * (h / 2 - t * 2)), (sx * (w / 2 - t * 2), sy * (h / 2 - arm)), (sx * w / 2, sy * (h / 2 - arm))]], S.paper("Icon_" + colour, colour, .6), thick=.002, parent=o)
    return o
