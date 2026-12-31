"""Scanned materials and old things from Poly Haven: free for everything, no name needed (CC0). They lie in assets/polyhaven.

    python assets.py find lamp brass                      names that fit (3D things and materials)
    python assets.py get brass_pot_01 cobblestone_floor_08 ...
In a scene:   wall = surface("peeling_painted_wall", size=1.6)        size = metres of one tile
              pot = thing("brass_pot_01", loc=(0, 0, 1), height=.25)
"""
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HOME, API = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "polyhaven").replace(os.sep, "/"), "https://api.polyhaven.com"
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough", "arm": "arm", "Displacement": "disp"}


def _load(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Blender-scene-builder"}), timeout=60) as r:
        return r.read()


def _save(url, path, size=None):
    if os.path.exists(path) and (not size or os.path.getsize(path) == size):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = _load(url)
    with open(path + ".part", "wb") as f:
        f.write(data)
    os.replace(path + ".part", path)


def get(name, res=None):
    d = json.loads(_load(f"{API}/files/{name}"))
    if "gltf" in d and "Diffuse" in d and "nor_gl" in d and not d.get("fbx"):                      # a material
        res = res or "2k"
        for k, short in MAPS.items():
            q = d.get(k, {}).get(res, {}).get("jpg")
            if q:
                _save(q["url"], f"{HOME}/{name}/{short}.jpg", q["size"])
    else:                                                                                            # a 3D thing
        q = d["gltf"][res or "1k"]["gltf"]
        _save(q["url"], f"{HOME}/{name}/{name}.gltf", q["size"])
        for rel, f in q["include"].items():
            _save(f["url"], f"{HOME}/{name}/{rel}", f["size"])
    return name


def find(*words):
    for kind in ("models", "textures"):
        d = json.loads(_load(f"{API}/assets?t={kind}"))
        print(kind + ":", *sorted(k for k, v in d.items() if all(w in (k + " " + " ".join(v.get("tags", []) + v.get("categories", []))).lower() for w in words)))


def surface(name, size=1.0, bump=1.0, tint=None, wet=0.0, turn=0.0, disp=0.0):
    """A scanned material laid on from all sides, no unwrapping. wet 0..1: rain in the low places. disp: real depth in metres (needs a fine mesh)."""
    import bpy
    import math
    from stuff import N
    key = f"{name}_{size}_{tint}_{wet}_{turn}_{disp}"
    m = bpy.data.materials.get(key)
    if m:
        return m
    m = bpy.data.materials.new(key); m.use_nodes = True
    n, b, p = N(m.node_tree), m.node_tree.nodes["Principled BSDF"], f"{HOME}/{name}/"
    if not os.path.exists(p + "diff.jpg"):
        raise FileNotFoundError(f"first: python shared/sculpted/assets.py get {name}")
    geo = n.add("NewGeometry")
    mp = n.add("Mapping"); mp.inputs["Scale"].default_value = (1 / size,) * 3; mp.inputs["Rotation"].default_value = (0, 0, math.radians(turn))
    n.link(geo.outputs["Position"], mp.inputs["Vector"])

    def tex(short, colour=False):
        t = n.add("TexImage", projection="BOX", projection_blend=.25)
        t.image = bpy.data.images.load(p + short + ".jpg", check_existing=True)
        t.image.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        n.link(mp.outputs["Vector"], t.inputs["Vector"])
        return t.outputs["Color"]
    c = tex("diff", True)
    if tint:
        from clay import rgb
        c = n.mix(1.0, c, tuple(x * 1.6 for x in rgb(tint)), "MULTIPLY")
    c = n.mix(n.ramp(n.noise(1.3, 5, vec=geo.outputs["Position"]), .3, .75), c, n.mix(1.0, c, (.55, .5, .5), "MULTIPLY"))      # dirt, so that no tile repeats
    h = tex("disp") if os.path.exists(p + "disp.jpg") else None
    if os.path.exists(p + "rough.jpg"):
        r = tex("rough")
    else:
        s = n.add("SeparateColor"); n.link(tex("arm"), s.inputs[0]); r = s.outputs["Green"]
    if wet and h is not None:
        low = n.mix(.5, h, n.noise(2.2, 4, vec=geo.outputs["Position"]), "ADD")
        pool = n.ramp(low, .62 + .25 * wet, .42 + .25 * wet)
        r = n.mix(pool, n.mix(1.0, r, (1 - .62 * wet,) * 3, "MULTIPLY"), (.035,) * 3)
        c = n.mix(1.0, c, n.mix(pool, (1 - .35 * wet,) * 3, (.42,) * 3), "MULTIPLY")
    n.link(c, b.inputs["Base Color"]); n.link(r, b.inputs["Roughness"])
    if h is not None:
        n.bump([(h, .9 * bump, .02 * size)], b)
        if disp:
            d = n.add("Displacement", i_Scale=disp, i_Midlevel=.5); n.link(h, d.inputs["Height"])
            n.link(d.outputs[0], next(x for x in m.node_tree.nodes if x.type == "OUTPUT_MATERIAL").inputs["Displacement"])
            m.displacement_method = "BOTH"
    return m


def thing(name, loc=(0, 0, 0), height=None, turn=0.0, parent=None):
    """One old thing, standing on loc. height in metres."""
    import bpy
    import math
    from mathutils import Vector
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f"{HOME}/{name}/{name}.gltf")
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
    lo, hi = Vector(map(min, zip(*pts))), Vector(map(max, zip(*pts)))
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    k = height / (hi.z - lo.z) if height else 1.0
    mid = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    for o in new:
        if o.parent is None:
            o.parent = root; o.location = o.location - mid
    root.scale, root.location, root.rotation_euler = (k,) * 3, loc, (0, 0, math.radians(turn))
    root.parent = parent
    return root


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "get":
        def one(x):
            try:
                return "ok " + get(x)
            except Exception as e:  # noqa: BLE001  one missing name must not stop the others
                return f"NOT {x}: {str(e)[:80]}"
        with ThreadPoolExecutor(6) as ex:
            print(*ex.map(one, sys.argv[2:]), sep="\n")
    elif len(sys.argv) > 2 and sys.argv[1] == "find":
        find(*sys.argv[2:])
    else:
        print(__doc__)
