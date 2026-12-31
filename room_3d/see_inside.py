"""See inside a thing (3D): a line of light wipes the skin off and what is hidden in it becomes visible.

    skin = strip(objs, axis, "z")            every material on these objects gets the wipe. axis = the empty the thing hangs on
    show(skin, 0.05)                         skin is gone above 0.05 (measured on the axis, before its scale), whole below
    wire = build_wire("Coil", col, pts, parent)      a wire with a light that can run along it
    plate(...)                               a card or chip with round corners
    run(wire, 0.0, 0.6)                      lit from its beginning to 60 % of its length; run(wire, 0, 0) = dark
    at(wire, 0.6)                            the place there (on the parent), for a spark or for the camera
Works on any mesh or text: a card, a phone, a lock, an animal. Put the inner parts in first, they are not touched.
Example: examples/card_inside/card_inside.py
"""
import math
import bpy
from mathutils import Vector


def strip(objs, axis, along="z", glass=(0.35, 0.85, 1.0), line=(1.0, 0.72, 0.25), width=0.010, tint=0.02):
    vals, seen = [], {}
    for o in objs:
        for slot in o.material_slots:
            if not slot.material:
                continue
            if slot.material.name not in seen:
                m = slot.material.copy()                       # the same material on other things stays whole
                seen[slot.material.name] = m
                nt = m.node_tree
                N, L = nt.nodes, nt.links
                out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
                whole = out.inputs["Surface"].links[0].from_socket
                tc, sep, cut = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValue")
                tc.object = axis
                L.new(tc.outputs["Object"], sep.inputs[0])
                pos = sep.outputs["XYZ".index(along.upper())]
                gone = N.new("ShaderNodeMath"); gone.operation = "GREATER_THAN"
                L.new(pos, gone.inputs[0]); L.new(cut.outputs[0], gone.inputs[1])
                near = N.new("ShaderNodeMath"); near.operation = "COMPARE"; near.inputs[2].default_value = width
                L.new(pos, near.inputs[0]); L.new(cut.outputs[0], near.inputs[1])
                clear, rim, edge, lay = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeEmission"), N.new("ShaderNodeEmission"), N.new("ShaderNodeLayerWeight")
                rim.inputs[0].default_value, rim.inputs[1].default_value = (*glass, 1), 1.1
                edge.inputs[0].default_value, edge.inputs[1].default_value = (*line, 1), 9
                lay.inputs[0].default_value = 0.5
                pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 3
                L.new(lay.outputs["Facing"], pw.inputs[0])
                add = N.new("ShaderNodeMath"); add.operation = "ADD"; add.use_clamp = True; add.inputs[1].default_value = tint
                L.new(pw.outputs[0], add.inputs[0])
                g, a, b = N.new("ShaderNodeMixShader"), N.new("ShaderNodeMixShader"), N.new("ShaderNodeMixShader")
                L.new(add.outputs[0], g.inputs[0]); L.new(clear.outputs[0], g.inputs[1]); L.new(rim.outputs[0], g.inputs[2])
                L.new(gone.outputs[0], a.inputs[0]); L.new(whole, a.inputs[1]); L.new(g.outputs[0], a.inputs[2])
                L.new(near.outputs[0], b.inputs[0]); L.new(a.outputs[0], b.inputs[1]); L.new(edge.outputs[0], b.inputs[2])
                L.new(b.outputs[0], out.inputs["Surface"])
                vals.append(cut)
            slot.material = seen[slot.material.name]
    return vals


def plate(name, col, mat, w, h, thick, r, parent=None, loc=(0, 0, 0), bevel=0.0025):
    """A flat thing with really round corners, standing upright, front to -Y: card, chip, phone, sign."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.fill_mode, cu.bevel_depth, cu.bevel_resolution = "2D", "BOTH", bevel, 3
    cu.extrude = max(0.0, thick / 2 - bevel)
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (r - w / 2, h / 2 - r, 90), (r - w / 2, r - h / 2, 180), (w / 2 - r, r - h / 2, 270)):
        pts += [(cx + (r - bevel) * math.cos(math.radians(a0 + 11.25 * k)), cy + (r - bevel) * math.sin(math.radians(a0 + 11.25 * k))) for k in range(9)]
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*q, 0, 1)
    sp.use_cyclic_u = True
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu)
    col.objects.link(o)
    o.parent, o.location, o.rotation_euler = parent, loc, (math.radians(90), 0, 0)
    return o


def show(skin, at_height):
    for v in skin:
        v.outputs[0].default_value = at_height


def build_wire(name, col, pts, parent, mat, mat_lit, r=0.0032):
    out = {}
    for tag, m, rr in (("Wire", mat, r), ("Lit", mat_lit, r * 1.55)):
        cu = bpy.data.curves.new(f"{name}_{tag}", "CURVE")
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", rr, 3, True
        cu.bevel_factor_mapping_start = cu.bevel_factor_mapping_end = "SPLINE"
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts):
            p.co = (*q, 1)
        cu.materials.append(m)
        o = bpy.data.objects.new(f"{name}_{tag}", cu)
        col.objects.link(o)
        o.parent = parent
        out[tag] = o
    P = [Vector(p) for p in pts]
    d = [0.0]
    for a, b in zip(P, P[1:]):
        d.append(d[-1] + (b - a).length)
    out["pts"], out["len"] = P, [x / d[-1] for x in d]
    return out


def run(wire, a, b):
    o = wire["Lit"]
    o.hide_render = o.hide_viewport = b - a < 0.002
    o.data.bevel_factor_start, o.data.bevel_factor_end = max(0.0, a), min(1.0, b)


def at(wire, u):
    P, d = wire["pts"], wire["len"]
    u = max(0.0, min(1.0, u))
    for i in range(1, len(P)):
        if u <= d[i]:
            return P[i - 1].lerp(P[i], (u - d[i - 1]) / max(1e-9, d[i] - d[i - 1]))
    return P[-1].copy()
