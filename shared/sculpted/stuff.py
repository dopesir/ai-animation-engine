"""Materials that look touched and used: skin of clay, wool, linen, worn painted wood, tin, brass, glass, paper, plaster. All counted, no picture files."""
import bpy
from clay import rgb


def _new(name):
    m = bpy.data.materials.get(name)
    if m:
        return m, None, None
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]


class N:
    """Short words for nodes."""
    def __init__(self, t):
        self.t = t

    def add(self, kind, **k):
        n = self.t.nodes.new("ShaderNode" + kind)
        for a, v in k.items():
            if a.startswith("i_"):
                n.inputs[a[2:].replace("_", " ")].default_value = v
            else:
                setattr(n, a, v)
        return n

    def link(self, a, b):
        self.t.links.new(a, b)

    def noise(self, scale, detail=4, rough=.55, vec=None, stretch=None, dist=0.0):
        co = self.add("TexCoord").outputs["Object"] if vec is None else vec
        if stretch:
            m = self.add("Mapping"); m.inputs["Scale"].default_value = stretch
            self.link(co, m.inputs["Vector"]); co = m.outputs["Vector"]
        n = self.add("TexNoise", i_Scale=scale, i_Detail=detail, i_Roughness=rough, i_Distortion=dist)
        self.link(co, n.inputs["Vector"])
        return n.outputs["Fac"]

    def ramp(self, fac, a, b, ca=(0, 0, 0, 1), cb=(1, 1, 1, 1)):
        r = self.add("ValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = a, b
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = ca, cb
        self.link(fac, r.inputs["Fac"])
        return r.outputs["Color"]

    def mix(self, fac, a, b, mode="MIX"):
        m = self.add("MixRGB", blend_type=mode)
        for v, s in ((fac, m.inputs[0]), (a, m.inputs[1]), (b, m.inputs[2])):
            if hasattr(v, "links"):
                self.link(v, s)
            else:
                s.default_value = v if not isinstance(v, tuple) else (*v[:3], 1)
        return m.outputs[0]

    def bump(self, heights, bsdf):
        """[(height, how strong, how deep in metres)]"""
        last = None
        for h, k, d in heights:
            b = self.add("Bump", i_Strength=k, i_Distance=d)
            self.link(h, b.inputs["Height"])
            if last:
                self.link(last, b.inputs["Normal"])
            last = b.outputs["Normal"]
        self.link(last, bsdf.inputs["Normal"])


def _col(n):
    return n.add("VertexColor", layer_name="Col").outputs["Color"]


MAKE = {"all": "clay", "shine": False}                                                       # what the WHOLE world is made of: clay | felt | porcelain | carved | plastic. Set it at the top of scene.py: import stuff as S; S.MAKE["all"] = "felt"


def _made_of(kind, n, b, c):
    """Skin, hair and cloth in one other material; c = the colour of the part."""
    MAKE["shine"] = MAKE["shine"] or kind in ("porcelain", "plastic")         # place.area then lets the lamps be seen in the glaze
    if kind == "felt":                                                      # needle felt: no shine, soft hairs that catch light at the edge, colour mixed out of many wool fibres
        f = n.noise(210, 6, .8, dist=1.6); c = n.mix(n.ramp(f, .35, .70), c, n.mix(.5, c, (1, .97, .90), "SOFT_LIGHT")); c = n.mix(n.ramp(n.noise(18, 4), .3, .75), c, (.80, .78, .78), "MULTIPLY"); n.link(c, b.inputs["Base Color"])
        b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value, b.inputs["Sheen Weight"].default_value, b.inputs["Sheen Roughness"].default_value = 1, .05, .9, .55; n.bump([(n.noise(22, 4), .5, .006), (f, .75, .0030), (n.noise(520, 4, .8), .5, .0012)], b)
    elif kind == "porcelain":                                               # fired and glazed: deep shine, fine cracks, colour a bit washed out like paint under glaze
        v = n.add("TexVoronoi", feature="DISTANCE_TO_EDGE", i_Scale=17.0, i_Randomness=1.0); n.link(n.add("TexCoord").outputs["Object"], v.inputs["Vector"]); c = n.mix(.16, c, (.93, .92, .88)); c = n.mix(n.ramp(v.outputs["Distance"], .0, .012, (.16, .16, .16, 1), (0, 0, 0, 1)), c, (.35, .28, .22)); n.link(c, b.inputs["Base Color"])
        b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value, b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Scale"].default_value = .22, 1, .04, .12, .02; n.bump([(n.noise(14, 2), .12, .004)], b)
    elif kind == "carved":                                                  # cut with a knife, painted thin: flat cuts, grain comes through
        v = n.add("TexVoronoi", feature="F1", i_Scale=19.0); n.link(n.add("TexCoord").outputs["Object"], v.inputs["Vector"]); g = n.noise(16, 7, .7, stretch=(5, 5, .5), dist=.7); c = n.mix(n.ramp(g, .46, .74, (0, 0, 0, 1), (.62, .62, .62, 1)), c, n.mix(.55, c, (.36, .20, .10))); c = n.mix(n.ramp(v.outputs["Distance"], .35, .9), c, (.93, .90, .87), "MULTIPLY"); n.link(c, b.inputs["Base Color"])
        b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .55, .18, .35; n.bump([(v.outputs["Distance"], .75, .009), (g, .35, .0014)], b)
    elif kind == "plastic":                                                 # moulded toy: even colour, soft window in the shine
        n.link(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value, b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Scale"].default_value, b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .32, .10, .01, .5, .12


def felt(name, colour):
    return _one(name, colour, "felt")


def porcelain(name, colour):
    return _one(name, colour, "porcelain")


def carved(name, colour):
    return _one(name, colour, "carved")


def _one(name, colour, kind):
    m, t, b = _new(name)
    if t:
        n = N(t); q = n.add("RGB"); q.outputs[0].default_value = (*rgb(colour), 1); _made_of(kind, n, b, q.outputs[0])
    return m


def cardboard(name="Cardboard", colour="#b98a56"):
    """Corrugated board: flutes shine through, torn fibres, no shine."""
    m, t, b = _new(name)
    if t:
        n = N(t); w = n.add("TexWave", i_Scale=26.0, i_Distortion=.4, bands_direction="X"); n.link(n.add("TexCoord").outputs["Object"], w.inputs["Vector"]); c = rgb(colour); q = n.mix(n.ramp(n.noise(70, 7, .7), .3, .72), tuple(x * .74 for x in c), tuple(min(1, x * 1.15) for x in c)); n.link(n.mix(.13, q, w.outputs["Color"], "SOFT_LIGHT"), b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .95; n.bump([(w.outputs["Color"], .22, .0018), (n.noise(240, 5), .30, .0010)], b)
    return m


def stone(name="Stone", colour="#8d8a82"):
    """Old wall stone: pits, lighter edges, lichen."""
    m, t, b = _new(name)
    if t:
        n = N(t); c = rgb(colour); f = n.noise(7, 9, .66); q = n.mix(n.ramp(f, .32, .70), tuple(x * .48 for x in c), tuple(min(1, x * 1.35) for x in c)); n.link(n.mix(n.ramp(n.noise(4.5, 6, .7), .60, .68), q, (.30, .33, .12)), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .9; n.bump([(f, .8, .020), (n.noise(60, 6, .7), .5, .004)], b)
    return m


def ice(name="Ice", colour="#bfe6f5"):
    """Ice or thick coloured glass: light goes through, small white cracks inside."""
    m, t, b = _new(name)
    MAKE["shine"] = True
    if t:
        n = N(t); c = rgb(colour); n.link(n.mix(n.ramp(n.noise(9, 8, .75, dist=1.2), .52, .70), c, (.97, .99, 1)), b.inputs["Base Color"]); b.inputs["Transmission Weight"].default_value, b.inputs["IOR"].default_value = .75, 1.25; n.link(n.ramp(n.noise(14, 5), .4, .7, (.06, .06, .06, 1), (.42, .42, .42, 1)), b.inputs["Roughness"]); n.bump([(n.noise(11, 5), .35, .010)], b)
    return m


def skin(name="Skin", wet=0.0):
    """Clay skin: warm light goes a little way in, colour is never even, fingerprints and tiny dents."""
    m, t, b = _new(name)
    if t and MAKE["all"] != "clay":
        n = N(t); _made_of(MAKE["all"], n, b, _col(n))
    elif t:
        n = N(t)
        c = n.mix(n.ramp(n.noise(26, 5), .35, .75), _col(n), (.95, .80, .70), "MULTIPLY")
        c = n.mix(.10, c, n.ramp(n.noise(9, 2), .4, .65, (.60, .30, .14, 1), (1, .88, .66, 1)), "OVERLAY")
        n.link(c, b.inputs["Base Color"])
        b.inputs["Subsurface Weight"].default_value = .07
        b.inputs["Subsurface Radius"].default_value = (1.0, .45, .28)
        b.inputs["Subsurface Scale"].default_value = .012
        n.link(n.ramp(n.noise(60, 3), .3, .8, (.74 - wet,) * 3 + (1,), (.92 - wet,) * 3 + (1,)), b.inputs["Roughness"])
        b.inputs["Specular IOR Level"].default_value = .22; b.inputs["Sheen Weight"].default_value = .10; b.inputs["Sheen Roughness"].default_value = .5
        n.bump([(n.noise(30, 4), .46, .0050), (n.noise(120, 4), .20, .0016), (n.noise(330, 3), .22, .0012)], b)
    return m


def hair(name="Hair"):
    m, t, b = _new(name)
    if t and MAKE["all"] != "clay":
        n = N(t); _made_of(MAKE["all"], n, b, _col(n))
    elif t:
        n = N(t)
        n.link(n.mix(n.ramp(n.noise(90, 3), .35, .7), _col(n), (.55, .5, .48), "MULTIPLY"), b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .5
        n.bump([(n.noise(110, 3, stretch=(1, .25, 1)), .28, .0016)], b)
    return m


def cloth(name="Cloth", weave=980, fuzz=.35):
    """Wool or linen: threads, pilling, light on the fuzz at the edge."""
    m, t, b = _new(name)
    if t and MAKE["all"] in ("felt", "porcelain", "carved", "plastic"):
        n = N(t); _made_of(MAKE["all"], n, b, _col(n))
    elif t:
        n = N(t)
        co = n.add("TexCoord").outputs["Object"]
        w1 = n.add("TexWave", i_Scale=weave / 6.3, i_Distortion=1.2, bands_direction="X"); w2 = n.add("TexWave", i_Scale=weave / 6.3, i_Distortion=1.2, bands_direction="Z")
        n.link(co, w1.inputs["Vector"]); n.link(co, w2.inputs["Vector"])
        w = n.mix(.5, w1.outputs["Color"], w2.outputs["Color"], "ADD")
        c = n.mix(n.ramp(n.noise(30, 5), .3, .75), _col(n), (.62, .6, .6), "MULTIPLY")
        c = n.mix(n.ramp(n.noise(300, 2), .56, .80, (0, 0, 0, 1), (.10, .10, .10, 1)), c, (1, .92, .80), "SCREEN")                 # light flecks as in tweed
        n.link(n.mix(.42, c, w, "SOFT_LIGHT"), b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .92
        b.inputs["Sheen Weight"].default_value = fuzz
        b.inputs["Sheen Roughness"].default_value = .45
        n.bump([(n.noise(24, 3), .4, .005), (w, .40, .0010), (n.noise(260, 4), .4, .0014)], b)
    return m


def eye(name, iris="#5a3a1e"):
    """Eyeball: iris and pupil look towards -Y of the ball itself (radius 1 before scaling)."""
    m, t, b = _new(name)
    if t:
        n = N(t)
        sep = n.add("SeparateXYZ"); n.link(n.add("TexCoord").outputs["Object"], sep.inputs[0])
        r = n.add("Math", operation="ARCCOSINE"); neg = n.add("Math", operation="MULTIPLY"); neg.inputs[1].default_value = -1
        n.link(sep.outputs["Y"], neg.inputs[0]); n.link(neg.outputs[0], r.inputs[0])
        a = r.outputs[0]
        i = rgb(iris)
        ir = n.mix(n.ramp(n.noise(9, 6, .7, stretch=(1, .1, 1)), .3, .7), tuple(x * .55 for x in i), tuple(min(1, x * 2.1) for x in i))
        c = n.mix(n.ramp(a, .66, .70), ir, (.84, .78, .70))
        c = n.mix(n.ramp(a, .60, .66, (0, 0, 0, 1), (1, 1, 1, 1)), c, n.mix(n.ramp(a, .67, .73), (.05, .03, .02), (.84, .78, .70)))
        c = n.mix(n.ramp(a, .35, .38), (.004, .003, .003), c)
        n.link(c, b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .08
        b.inputs["Coat Weight"].default_value = 1
    return m


def lens():
    """Spectacle glass: you see the eyes undistorted, with a little shine."""
    m, t, b = _new("Lens")
    if t:
        n = N(t); g = n.add("BsdfGlossy", i_Roughness=.03); tr = n.add("BsdfTransparent"); f = n.add("Fresnel", i_IOR=1.35); x = n.add("MixShader")
        front = n.add("Math", operation="SUBTRACT"); front.inputs[0].default_value = 1; n.link(n.add("NewGeometry").outputs["Backfacing"], front.inputs[1]); q = n.add("Math", operation="MULTIPLY"); n.link(f.outputs[0], q.inputs[0]); n.link(front.outputs[0], q.inputs[1])      # from inside it never mirrors: that made the glasses black from the side
        n.link(q.outputs[0], x.inputs[0]); n.link(tr.outputs[0], x.inputs[1]); n.link(g.outputs[0], x.inputs[2]); n.link(x.outputs[0], t.nodes["Material Output"].inputs["Surface"])
    return m


def plain(name, colour, rough=.5, metal=0.0, dents=0.0, glow=0.0, glass=0.0):
    m, t, b = _new(name)
    if t:
        n = N(t); c = (*rgb(colour), 1)
        b.inputs["Base Color"].default_value = c
        b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
        b.inputs["Transmission Weight"].default_value = glass
        if glow:
            b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = c, glow
        if metal:
            n.link(n.mix(n.ramp(n.noise(14, 6, .65), .42, .7), c[:3], tuple(x * .38 for x in c[:3])), b.inputs["Base Color"])
            n.link(n.ramp(n.noise(30, 5), .3, .75, (rough * .6,) * 3 + (1,), (min(1, rough * 1.7),) * 3 + (1,)), b.inputs["Roughness"])
        if dents:
            n.bump([(n.noise(20, 3), dents, .006), (n.noise(200, 3), dents * .5, .001)], b)
    return m


def painted_wood(name, paint, wood="#6b4526", worn=.5, grain=(1, 1, 12)):
    """Old paint that has come off at the places where people touch it; the wood shows. grain: along which axis the fibres run (small number = along)."""
    m, t, b = _new(name)
    if t:
        n = N(t); p, w = rgb(paint), rgb(wood)
        fib = n.noise(16, 7, .6, stretch=grain, dist=.6)
        woodc = n.mix(n.ramp(fib, .3, .72), tuple(x * .45 for x in w), tuple(min(1, x * 1.5) for x in w))
        paintc = n.mix(n.ramp(n.noise(5, 4), .3, .7), tuple(x * .72 for x in p), tuple(min(1, x * 1.15) for x in p))
        rub = n.ramp(n.add("NewGeometry").outputs["Pointiness"], .505, .60, (0, 0, 0, 1), (.42, .42, .42, 1))                       # (the Bevel node would cost minutes on this card)
        chips = n.mix(1.0, n.noise(9, 9, .72, stretch=tuple(1 + (g - 1) * .25 for g in grain)), rub, "ADD")
        gone = n.ramp(chips, .62 - worn * .16, .635 - worn * .16)
        n.link(n.mix(gone, paintc, woodc), b.inputs["Base Color"])
        n.link(n.mix(gone, (.42,) * 3, (.78,) * 3), b.inputs["Roughness"])
        inv = n.add("Invert"); n.link(gone, inv.inputs["Color"])
        n.bump([(fib, .35, .003), (inv.outputs[0], .55, .0025), (n.noise(120, 4), .15, .001)], b)
    return m


def paper(name, colour, fibre=.5, col=False):
    m, t, b = _new(name)
    if t:
        n = N(t); c = rgb(colour)
        f = n.ramp(n.noise(55, 8, .7), .3, .72); n.link((n.mix(1.0, _col(n), n.mix(f, (.74, .74, .74), (1, 1, 1)), "MULTIPLY") if col else n.mix(f, tuple(x * .74 for x in c), tuple(min(1, x * 1.12) for x in c))), b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .95
        n.bump([(n.noise(11, 5), fibre * .5, .006), (n.noise(300, 5, .7), fibre, .0012)], b)
    return m
