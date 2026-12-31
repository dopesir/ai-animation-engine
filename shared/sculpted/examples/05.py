"""5 YOU ARE ...: the camera is in YOUR head. What makes it: your own two hands in the lower part of the picture, the other one looks straight into the lens, everything on the table lies turned towards you,
and what is said hits YOU. The person opposite never looks away for long.
Story: you stand at the border. The officer reads your file: you have been dead for years."""
import math
import bpy
import bodies as B
import place as L
import sets as X
import shop as H
import stuff as S
from crowd import CROWD
from stage import act, mix

CAST = {"officer": ("Officer", *CROWD["officer"]), "you": ("You", *CROWD["cityman"])}
W = {}


def build():
    green = S.painted_wood("Desk_green", "#3f5a48", "#8a6238", .42, grain=(.8, 9, 9)); wood = S.painted_wood("Desk_wood", "#7a4a28", "#9a6838", .5, grain=(.8, 9, 9)); iron = S.plain("Iron", "#2c2e33", .45, .6, .2); two = H.wall("#d6c79a", 5, "#4f7060", 1.06, .42)
    L.block("wall", (0, .98, 1.0), (2.6, .06, 2.2), two, soft=0, wonky=.004)
    for i in range(3):
        L.block("top", (0, -.32 + i * .19, .550), (1.7, .185, .034), green, (0, 0, (i - 1) * .1), .006, .003, .08, i)
    L.block("front_strip", (0, -.42, .545), (1.7, .03, .05), wood, soft=.006)
    for x in (-.52, .60):                                                   # steel cupboards with drawers
        L.block("cabinet", (x, .82, .62), (.34, .24, 1.26), S.painted_wood("Cabinet", "#6f7f78", "#3c4440", .30), soft=.008, wonky=.003)
        for j in range(4):
            L.block("drawer", (x, .695, .20 + j * .29), (.30, .02, .26), S.painted_wood("Cabinet", "#6f7f78", "#3c4440", .30), soft=.008, wonky=.002); L.block("label", (x, .682, .25 + j * .29), (.10, .006, .04), S.paper("Label", "#e8dcb8", .6), soft=.001, wonky=0); L.tube("grip", [(x - .04, .68, .17 + j * .29), (x, .660, .165 + j * .29), (x + .04, .68, .17 + j * .29)], [.005] * 3, iron)
        for j in range(5):
            L.block("files", (x - .10 + .05 * j, .80, 1.33 + .012 * (j % 2)), (.042, .20, .17 + .02 * (j % 3)), S.paper("File%d" % (j % 3), ("#b0432f", "#c99a45", "#8f8a72")[j % 3], .7), (0, (j % 3 - 1) * 3, 0), soft=.003)
    L.arch("glass", (.07, .93, 1.12), .36, .42, .02, S.plain("Night_glass", "#5f8fd0", .4, glow=1.3), rise=.25); L.arch("frame", (.07, .915, 1.10), .42, .48, .05, wood, rise=.25, frame=.035)
    for x in (-.03, .07, .17):
        L.tube("bar", [(x, .90, 1.10), (x, .90, 1.3), (x, .90, 1.56)], [.008] * 3, iron)
    H.tin_lamp((-.13, .18, 1.345), .4, .10, 7)
    L.lathe("clock", [(0, 0), (.085, 0), (.095, .012), (.092, .024), (.082, .020), (0, .018)], S.plain("Clock_white", "#efe6cc", .4), (-.30, .94, 1.50), 40, 0).rotation_euler.x = math.pi / 2
    for a, l in ((40, .05), (190, .07)):
        L.block("hand", (-.30 + math.sin(math.radians(a)) * l * .45, .912, 1.50 + math.cos(math.radians(a)) * l * .45), (.006, .004, l), iron, (0, a, 0), 0, 0, 9)
    f = S.paper("Folder", "#c99a55", .8); L.sheet("folder", lambda u, v: (.03 + (u - .5) * .36, -.13 + (v - .5) * .25, .572 + .004 * math.sin(u * 6)), 14, 10, f, "#c99a55", .003)          # your file, turned towards you
    p = L.sheet("page", lambda u, v: (.035 + (u - .5) * .32, -.13 + (v - .5) * .22, .580 + .003 * math.sin(u * 5 + v * 3)), 14, 10, S.paper("Page", "#efe6cc", .7), "#efe6cc", .001)
    ink = S.plain("Ink", "#2c2a33", .8)
    for i in range(7):
        L.block("line", (.075, -.055 - i * .021, .5845), (.17 - .05 * (i % 3 == 2), .0035, .0008), ink, soft=0, wonky=0, step=9)
    L.block("photo", (-.082, -.085, .586), (.062, .078, .002), S.paper("Photo", "#8b8478", .5), (0, 0, 4), soft=.001, wonky=0); X._plate("face", X.circle(.017, 24)[:-1], .001, S.plain("Ph_dark", "#3a342e", .8), (-.082, -.075, .5876), (0, 0, 0), soft=0); X._plate("face", X.circle(.027, 24, 0, 0, 0, math.pi), .001, S.plain("Ph_dark", "#3a342e", .8), (-.082, -.117, .5876), (0, 0, 0), soft=0)
    c = bpy.data.curves.new("dead", "FONT"); c.body, c.size, c.align_x, c.align_y, c.extrude = "DEAD", .070, "CENTER", "CENTER", .0004; c.font = bpy.data.fonts.load((__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/impact.ttf"), check_existing=True); c.materials.append(S.plain("Stamp_red", "#c4261d", .7)); o = bpy.data.objects.new("dead", c); bpy.context.scene.collection.objects.link(o); o.location, o.rotation_euler = (.075, -.13, .5885), (0, 0, math.radians(11)); o.visible_shadow = False; W["dead"] = o
    st = L.lathe("stamp", [(0, 0), (.034, 0), (.034, .020), (.014, .030), (.012, .060), (.021, .078), (.018, .094), (0, .100)], S.painted_wood("Stamp", "#7a2f22", "#a8743c", .3), (.26, -.02, .568), 30, .0006); W["stamp"] = st; st["may_touch"] = 1; L.lathe("pad", [(0, 0), (.048, 0), (.05, .012), (0, .013)], S.plain("Pad", "#8f1f1a", .8), (.36, -.06, .568), 30, 0)
    ps = L.block("passport", (-.30, -.10, .575), (.085, .115, .012), S.cloth("Passport", 900, .2), (0, 0, 14), soft=.004, wonky=.001); ps.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*S.rgb("#1f3f7a"), 1)
    w = bpy.data.worlds.new("office"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.10, .13, .16, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .9
    L.area("key", (-.9, -1.3, 1.9), (0, .3, .95), 26, .5, (1, .84, .62)); L.area("cold", (1.3, -.6, 1.7), (.1, .3, .9), 20, .7, (.62, .80, 1)); L.area("back", (.4, .85, 1.7), (.1, .3, 1.0), 9, .3, (.6, .78, 1)); L.area("hands", (.1, -1.0, 1.7), (0, -.3, .6), 7, .4, (1, .88, .72))
    b, a = B.person(*CAST["officer"]), B.person(*CAST["you"]); b["root"].location = (.02, .38, .0)
    a["root"].location, a["root"].rotation_euler.z, a["_away"] = (0, -.66, -.05), math.pi, True
    for o in [a["neck"], *a["neck"].children_recursive, *[q for q in a["chest"].children if q.type == "MESH"]]:
        o.hide_render = True
    return {"officer": b, "you": a}


def pose(t, V, who):
    q = [V.line(i) for i in range(4)]; b, a = who["officer"], who["you"]; hit = q[2].start - .16; you = (0, -.80, 1.15); page = (.05, -.13, .58)
    act(b, "officer", t, V, feel="calm" if t < hit else "angry", was="calm", since=hit if t >= hit else None, at=page if q[0].end + .1 < t < hit - .1 else you, lean=5, show=0, much=1.1)
    s = mix(t, (hit - .55, (.27, -.03, .67)), (hit - .18, (.12, -.10, .84)), (hit, (.075, -.12, .680)), (hit + .16, (.075, -.12, .682)), (hit + .5, (.27, -.03, .69)), (V.total, (.27, -.03, .67))); W["stamp"].location = (s[0], s[1], s[2] - .088); W["dead"].hide_render = t < hit
    B.reach(b, "R", (s[0] + .010, s[1] + .02, s[2] + .012), palm="down", out=.4); B.fingers(b, "R", .62); lay = mix(t, (0, 0.0), (q[0].end, 0.0), (q[0].end + .4, 1.0)); B.rest(b, "L", -.28 + .10 * lay, .06 - .06 * lay, .568 + .05 * math.sin(math.pi * lay), out=.4)
    sh = mix(t, (q[3].start - .12, 0.0), (q[3].start, 1.0), (q[3].start + .10, 0.0)); up = mix(t, (q[1].start - .1, 0.0), (q[1].start + .1, .04), (q[1].end, 0.0))
    B.reach(a, "L", (.205, -.235, .604 + .10 * sh), palm="down", point=(-.40, 1, 0)); B.reach(a, "R", (-.170, -.225, .604 + .10 * sh + up), palm="down", point=(.40, 1, 0)); B.fingers(a, "L", .12, .6); B.fingers(a, "R", .12, .6)


def shots(V):
    q = [V.line(i) for i in range(4)]; hit = q[2].start - .16
    return [(0, dict(at=(.0, -.84, 1.17), look=(.02, .30, .835), lens=31, focus=(.02, .25, .95), blur=6, to=((.0, -.80, 1.16), (.02, .30, .83)))), (hit + .55, dict(at=(.01, -.58, 1.10), look=(.02, .30, .955), lens=32, focus=(.02, .25, .95), blur=6, to=((.01, -.52, 1.09), (.02, .30, .96)))), (q[3].start - .05, dict(at=(.0, -.90, 1.22), look=(.02, .30, .83), lens=31, focus=(.02, .25, .95), blur=6))]
