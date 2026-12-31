"""EXAMPLE for "see inside a thing" (library/see_inside.py) and "hold a flat thing" (acting.hold_flat): what is really inside your bank card? 15 s, a test.
Good: seconds 0 to 13. NOT good (strict reviewer, FIX): his arm at 0:13 and the pocket and chip at 0:14. Do not copy that part.
  blender -b --factory-startup --python-exit-code 1 -P card_inside.py -- 12 0.35 8     every 12th picture, small
  ... -- 1 1 18     all pictures (on twos)     ... -- -1 0.4 10 145,151,201     only these pictures"""
import json, math, os, sys, time
import bpy
from mathutils import Vector, Matrix, Euler
HERE = (__import__("os").environ.get("ENGINE_WORK", "C:/engine_work") + "/card_inside/")                 # pictures go here
DATA = os.path.dirname(os.path.abspath(__file__)) + '/'
LIB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.makedirs(HERE + 'f', exist_ok=True)
sys.path[:0] = [LIB, os.path.join(LIB, 'motions')]
from shorts_characters import build_walter, build_scammer, set_hand_grip, get_or_create_collection, create_uv_sphere, create_bevel_box, make_mat, make_empty, create_capsule, create_curved_tube, create_tapered_cylinder
from shorts_sets import make_camera, aim_camera
from dolls_house_set import configure_cycles_optix, add_area_light
from dolls_house_rig import attach_tracking_armature
from drawn_face import attach_drawn_face, drive_drawn_face
from mix_styles import PALETTE, build_tiny_felt_house, build_foreground_cafe_props, build_twisted_wool_thread, update_twisted_wool_thread, apply_mix_style
from render_mix_chosen import _recolor_five_palette, build_mix_room, setup_mix_lighting, attach_held_props_clean
from motions.motions import play
from acting import reach, spot, hold_flat
import see_inside as SI

A = sys.argv[sys.argv.index('--') + 1:]
STEP, SIZE, SPP = int(A[0]), float(A[1]), int(A[2])
PART, PARTS = (int(A[3]), int(A[4])) if len(A) > 4 else (0, 1)
wf = json.load(open(DATA + 'walter_face.json', encoding='utf-8'))
talk = json.load(open(DATA + 'talk.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
configure_cycles_optix(sc, width=int(1080 * SIZE), height=int(1920 * SIZE), fps=30, samples=SPP)
sc.render.use_persistent_data = False
setup_mix_lighting(sc)
build_mix_room()
props = get_or_create_collection('SceneProps')
rad = math.radians
house = build_tiny_felt_house('TinyHouse', props, loc=(1.12, 1.2, 0.015), rot_z=rad(-24))
table = build_foreground_cafe_props(props, loc=(6, -1.7, 0.0))
walter = build_walter('Walter', outfit='jacket', loc=(0, 0, 0), rot_z=0)
walter['root'].scale = (0.82,) * 3
walter['pelvis_rest_z'] = 0.50
he = build_scammer('Slick', loc=(9, 0.5, 0), rot_z=0)            # only the style needs him, never in the picture
_recolor_five_palette()
for c in (walter, he):
    attach_tracking_armature(c)
    attach_drawn_face(c, roughness=0.80, emit_boost=0.14)
gift, scissors, brush = attach_held_props_clean(walter, he, props)

# ---------------- the card, upright. Skin outside; wire and chip inside
M = lambda n, c, **k: make_mat(n, c, **k)
card = make_empty('Card', props)
card.scale = (0.82,) * 3
m_skin = M('Card_Skin', (0.30, 0.02, 0.10), roughness=0.38, coat=0.4)
m_stripe = M('Card_Stripe', PALETTE['gold'], roughness=0.4)
m_print = M('Card_Print', PALETTE['cream'], roughness=0.6)
m_gold = M('Chip_Gold', (0.86, 0.40, 0.035), roughness=0.38, metallic=0.35)
m_line = M('Chip_Line', (0.20, 0.09, 0.01), roughness=0.7)
m_wire = M('Card_Copper', (0.42, 0.09, 0.02), roughness=0.35, metallic=0.6, emission=(0.6, 0.10, 0.01), emission_strength=0.12)
m_lit = M('Card_Lit', (1, 0.8, 0.3), emission=(1.0, 0.33, 0.02), emission_strength=1.5)
m_arm = M('Chip_Arm', (0.85, 0.27, 0.07), roughness=0.4)
m_white = M('Chip_White', (0.95, 0.94, 0.9), roughness=0.4)
m_black = M('Chip_Black', (0.015, 0.01, 0.015), roughness=0.3)
m_glove = M('Chip_Glove', (0.92, 0.88, 0.8), roughness=0.7)


def text(name, t, size, parent, loc, mat, rot=(rad(90), 0, 0), font='seguibl.ttf', align='CENTER', ex=0.0012):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude = t, size, align, 'CENTER', ex
    cu.font = bpy.data.fonts.load((__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/") + font, check_existing=True)
    o = bpy.data.objects.new(name, cu)
    o.data.materials.append(mat)
    props.objects.link(o)
    o.parent, o.location, o.rotation_euler = parent, loc, rot
    return o


sc.cycles.transparent_max_bounces = 24
body = SI.plate('Card_Body', props, m_skin, .35, .56, .020, .032, card)
skins = [body,
         create_bevel_box('Card_Stripe', props, m_stripe, size=(0.35, 0.003, 0.05), bevel=0.001, loc=(0, -0.0105, -0.02), parent=card),
         text('Card_Bank', 'TOY BANK', 0.050, card, (-0.145, -0.0115, 0.232), m_print, align='LEFT'),
         text('Card_Num', '\u2022\u2022\u2022\u2022  1234', 0.044, card, (0, -0.0115, -0.13), m_print, font='bahnschrift.ttf'),
         text('Card_Name', 'WALTER', 0.036, card, (-0.145, -0.0115, -0.225), m_print, align='LEFT', font='bahnschrift.ttf')]
CZ = 0.105                                                                        # the chip's middle
pts, turns = [(-0.045, 0.004, CZ - .025), (-0.156, 0.004, CZ - .025)], 4
for i in range(turns):
    w, h, r = 0.156 - .011 * i, 0.262 - .011 * i, 0.035
    w2 = 0.156 - .011 * (i + 1)
    for cx, cz, a0 in ((-w + r, -h + r, 180), (w - r, -h + r, 270), (w - r, h - r, 0), (-w2 + r, h - r, 90)):
        for k in range(7):
            a = rad(a0 + 15 * k)
            pts.append((cx + r * math.cos(a), -0.002, cz + r * math.sin(a)))
pts += [(-(0.156 - .011 * turns), -0.002, CZ + .025), (-0.045, -0.002, CZ + .025)]
wire = SI.build_wire('Coil', props, pts, card, m_wire, m_lit, r=0.0040)
spark = create_uv_sphere('Spark', props, m_lit, radius=0.013, parent=card)
skin = SI.strip(skins, card, 'z')

# ---------------- the chip is somebody
chip = make_empty('Chip', props, parent=card, loc=(0, -0.006, CZ))
SI.plate('Chip_Body', props, m_gold, .112, .100, .024, .016, chip, bevel=.004)
for i, (x, z, a, b) in enumerate([(-.043, .022, .022, .0022), (-.043, -.006, .022, .0022), (-.043, -.030, .022, .0022), (.043, .022, .022, .0022), (.043, -.006, .022, .0022), (.043, -.030, .022, .0022), (0, .041, .0022, .016), (0, -.042, .0022, .014)]):
    create_bevel_box(f'Chip_L{i}', props, m_line, size=(a, .003, b), bevel=.0005, loc=(x, -.0118, z), parent=chip)
eyes = {'open': [], 'shut': []}
pupils = []
for sx in (-1, 1):
    e = create_uv_sphere(f'Chip_Eye{sx}', props, m_white, radius=.0165, scale=(1, .55, 1.12), loc=(sx * .0185, -.0125, .010), parent=chip)
    p = create_uv_sphere(f'Chip_Pup{sx}', props, m_black, radius=.0075, scale=(1, .5, 1.1), loc=(sx * .0175, -.0200, .010), parent=chip)
    g = create_uv_sphere(f'Chip_Gl{sx}', props, m_white, radius=.0025, loc=(sx * .0175 + .003, -.0235, .014), parent=chip)
    pupils += [(p, sx)]
    eyes['open'] += [e, p, g]
    eyes['shut'].append(create_curved_tube(f'Chip_Shut{sx}', props, m_black, [(sx * .0185 - .013, -.0135, .010), (sx * .0185, -.0145, .003), (sx * .0185 + .013, -.0135, .010)], [.0018, .0024, .0018], segs=8, parent=chip))
mouth = create_uv_sphere('Chip_Mouth', props, m_black, radius=.010, scale=(1, .35, 1), loc=(0, -.0125, -.022), parent=chip)
bubble = create_uv_sphere('Chip_Bubble', props, M('Chip_BubbleM', (.6, .9, 1.0), roughness=.05, coat=1, alpha=.35, emission=(.5, .85, 1), emission_strength=.25), radius=.022, parent=chip)
limbs = {}
for sx in (-1, 1):
    for kind, x, z, ln in (('arm', .054, -.005, .058), ('leg', .026, -.046, .052)):
        e = make_empty(f'Chip_{kind}{sx}', props, parent=chip, loc=(sx * x, 0, z))
        create_capsule(f'Chip_{kind}{sx}_s', props, m_arm, radius=.0052, depth=ln, loc=(0, 0, -ln / 2), parent=e, segs=10, rings=5)
        create_uv_sphere(f'Chip_{kind}{sx}_e', props, m_glove if kind == 'arm' else m_black, radius=.0125, scale=(1, 1, .9) if kind == 'arm' else (1, 1.5, .8), loc=(0, 0 if kind == 'arm' else -.006, -ln), parent=e)
        limbs[kind, sx] = e
lap = make_empty('Laptop', props, parent=chip, loc=(0, -.050, -.050))
m_lap = M('Lap_Plum', PALETTE['plum'], roughness=.5)
m_scr = M('Lap_Glow', (.5, .9, 1), emission=(.45, .85, 1), emission_strength=5)
create_bevel_box('Lap_Base', props, m_lap, size=(.128, .060, .008), bevel=.003, parent=lap)
keys = [create_bevel_box(f'Lap_K{i}_{j}', props, m_white if (i + j) % 5 else m_stripe, size=(.017, .014, .006), bevel=.002, loc=(-.050 + .020 * i, .017 - .017 * j, .006), parent=lap) for i in range(6) for j in range(3)]
pops = [text(f'Pop{i}', x, .026, chip, (0, 0, 0), m_, rot=(rad(72), 0, 0)) for i, (x, m_) in enumerate((('$3.20', m_scr), ('OK', m_scr), ('PAID', m_scr)))]
flag = make_empty('Flag', props, parent=limbs['arm', 1], loc=(0, 0, -.058))
create_capsule('Flag_Stick', props, M('Flag_Wood', PALETTE['terra'], roughness=.7), radius=.0028, depth=.115, loc=(0, 0, -.045), parent=flag, segs=8, rings=4)
create_bevel_box('Flag_Cloth', props, m_white, size=(.060, .003, .042), bevel=.001, loc=(.032, 0, -.078), parent=flag)

# ---------------- the shop: counter, machine, stool, battery
m_wood, m_plum, m_cream, m_teal = (M('Set_' + n, PALETTE[n], roughness=.75) for n in ('terra', 'plum', 'cream', 'teal'))
counter = make_empty('Counter', props, loc=(0, -.12, 0))
create_bevel_box('Counter_Top', props, m_wood, size=(2.6, .74, .07), bevel=.02, loc=(.35, -1.02, .765), parent=counter)
create_bevel_box('Counter_Front', props, m_plum, size=(2.5, .62, .73), bevel=.02, loc=(.35, -1.02, .365), parent=counter)
for i in range(6):
    create_bevel_box(f'Counter_Slat{i}', props, m_cream, size=(.30, .02, .50), bevel=.02, loc=(-.68 + i * .42, -1.335, .38), parent=counter)
mach = make_empty('Machine', props, loc=(.43, -.86, .80), rot=(0, 0, rad(-20)))
create_bevel_box('Mach_Foot', props, m_plum, size=(.30, .26, .05), bevel=.02, loc=(0, 0, .025), parent=mach)
mh = make_empty('Mach_Head', props, parent=mach, loc=(0, 0, .05), rot=(rad(-16), 0, 0))
SI.plate('Mach_Body', props, m_plum, .30, .46, .10, .05, mh, (0, 0, .22), bevel=.015)
m_ms = M('Mach_Screen', (.05, .3, .32), roughness=.3, emission=(.10, .55, .55), emission_strength=1.0)
create_bevel_box('Mach_Scr', props, m_ms, size=(.23, .012, .15), bevel=.01, loc=(0, -.050, .345), parent=mh)
mtxt = text('Mach_T', '$3.20', .072, mh, (0, -.058, .345), M('Mach_TM', PALETTE['cream'], emission=(1, .9, .7), emission_strength=2.5))
for r in range(3):
    for c_ in range(3):
        create_bevel_box(f'Mach_K{r}{c_}', props, m_cream if (r, c_) != (2, 2) else m_stripe, size=(.055, .022, .042), bevel=.008, loc=(-.075 + c_ * .075, -.052, .215 - r * .062), parent=mh)
thr = build_twisted_wool_thread('MainRedThread', props, [(0, 0, 0), (.1, 0, .1), (.2, 0, .2)], strand_r=.0052, twist_r=.0052, twists=14)
beads = [create_uv_sphere(f'Bead{i}', props, m_lit, radius=.017) for i in range(3)]
stool = make_empty('Stool', props, loc=(.30, -.55, 0))
create_tapered_cylinder('Stool_Seat', props, m_teal, r_bottom=.25, r_top=.25, height=.07, loc=(0, 0, .40), parent=stool)
create_tapered_cylinder('Stool_Leg', props, m_wood, r_bottom=.05, r_top=.05, height=.38, loc=(0, 0, .19), parent=stool)
create_tapered_cylinder('Stool_Foot', props, m_wood, r_bottom=.20, r_top=.12, height=.05, loc=(0, 0, .025), parent=stool)
pocket = make_empty('Pocket', props)
SI.plate('Pocket_P', props, M('Pocket_Teal', (0.03, 0.16, 0.19), roughness=.85), .20, .17, .03, .04, pocket, bevel=.01)
batt = make_empty('Batt', props, parent=card)
create_tapered_cylinder('Batt_B', props, M('Batt_Dark', (.03, .03, .035), roughness=.35), r_bottom=.050, r_top=.050, height=.13, loc=(0, 0, -.02), parent=batt)
create_tapered_cylinder('Batt_T', props, M('Batt_Copper', (.85, .35, .10), roughness=.3, metallic=.7), r_bottom=.050, r_top=.050, height=.045, loc=(0, 0, .067), parent=batt)
create_tapered_cylinder('Batt_N', props, m_white, r_bottom=.018, r_top=.018, height=.016, loc=(0, 0, .097), parent=batt)
text('Batt_P', '+', .07, batt, (0, -.052, .0), m_white)
cross = make_empty('Cross', props, parent=batt, loc=(0, -.075, .01))
m_red = M('Cross_Red', (.85, .02, .02), roughness=.5, emission=(1, .03, .02), emission_strength=.9)
for s in (-45, 45):
    create_bevel_box(f'Cross{s}', props, m_red, size=(.25, .014, .034), bevel=.006, rot=(0, rad(s), 0), parent=cross)
apply_mix_style(sc, walter, he, table, gift, house)
for o in [gift['root']] + list(gift['root'].children_recursive) + [brush] + list(brush.children_recursive):
    o.hide_render = o.hide_viewport = True
soft = add_area_light('CardLight', get_or_create_collection('MixLights'), loc=(-.7, -3.0, 2.3), rot_deg=(50, 0, -20), energy=22, color=(1, .93, .8), size=.8, shadow=False)
cam = make_camera('Cam', get_or_create_collection('Cameras'), (0, -4, 1.5), (0, 0, 1.4), lens=34)
cam.data.clip_start = .02
cam.data.dof.use_dof = True
sc.camera = cam


def cl(x): return max(0.0, min(1.0, x))
def ss(x): x = cl(x); return x * x * (3 - 2 * x)
def back(x): x = cl(x); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2
def lp(a, b, u): return Vector(a).lerp(Vector(b), u)
def look(a, b, lens, focus=None, f=2.8):
    cam.location = a; aim_camera(cam, tuple(a), tuple(b)); cam.data.lens = lens
    cam.data.dof.focus_distance = ((Vector(focus) if focus is not None else Vector(b)) - Vector(a)).length
    cam.data.dof.aperture_fstop = f
def vis(e, on):
    for o in [e] + list(e.children_recursive): o.hide_render = o.hide_viewport = not on
def put(loc, rx=0, ry=0, rz=0): card.location = loc; card.rotation_euler = (rad(rx), rad(ry), rad(rz)); bpy.context.view_layer.update()
def on_card(p): return card.matrix_world @ Vector(p)


CUTS = (2.15, 6.86, 8.95, 10.25, 13.05, 14.02)
CARD0 = Vector((.10, -1.125, 1.12))                                # in front of the lens
W0 = (0, -.62, 0)


def the_chip(t):
    awake = t >= 10.40
    pop = back((t - 10.58) / .22)
    for o in eyes['open']: o.hide_render = not awake
    for o in eyes['shut']: o.hide_render = awake
    jolt = math.exp(-max(0, t - 10.40) * 7) * (t >= 10.40)
    big = 1 + .35 * jolt
    for o in eyes['open'][0::3]: o.scale = (big, .55 * big, 1.12 * big)
    snore = .5 + .5 * math.sin(t * 4.2)
    talkm = .25 + .55 * abs(math.sin(t * 15)) if t > 11.6 else (1.1 if awake else .30 + .2 * snore)
    mouth.scale = (.9, .35, talkm)
    vis(bubble, 4.6 < t < CUTS[1] or CUTS[2] <= t < 10.36)
    k = .35 + .75 * snore
    bubble.scale = (k,) * 3
    bubble.location = (.018 + .017 * k, -.030, -.010 - .012 * k)
    for (kind, sx), e in limbs.items():
        vis(e, awake)
        e.scale = (max(.01, pop),) * 3
    chip.location = (0, -.006 - (.034 * ss((t - 10.55) / .2) if awake else 0), CZ + (.022 * math.sin(cl((t - 10.55) / .3) * math.pi) if awake else 0))
    chip.rotation_euler = (0, rad(2 * math.sin(t * 4.2)) if not awake else 0, 0)
    chip.scale = (1, 1, 1)
    for i, o in enumerate(pops):                                  # what it answers the shop
        a = (t - 11.90 - .33 * i) / .55
        o.hide_render = not 0 <= a <= 1
        a = cl(a); o.scale = (max(.02, back(a / .35)),) * 3
        o.location = ((-.050, .050, 0)[i], -.040, .072 + .050 * ss(a))
    vis(lap, 11.55 <= t < CUTS[4]); vis(flag, t >= CUTS[5])
    for p, sx in pupils: p.location = (sx * .0175, -.0205, .010)
    if awake and t < 11.55:                                       # stretches, looks left and right
        w = ss((t - 10.65) / .2)
        for sx in (-1, 1):
            limbs['arm', sx].rotation_euler = (0, rad(-sx * (20 + 125 * w)), 0)
            limbs['leg', sx].rotation_euler = (rad(-14 * math.sin(t * 20 + sx)), rad(-sx * 10), 0)
        for p, sx in pupils: p.location.x += .006 * (1 if t > 11.02 else -1)
    elif t >= 11.55 and t < CUTS[4]:                             # hammers on the keys
        op = back((t - 11.62) / .2)
        lap.scale = (max(.02, back((t - 11.55) / .15)),) * 3
        lap.rotation_euler = (rad(38), 0, 0)
        for i, k_ in enumerate(keys): k_.location.z = .006 - .004 * (math.sin(t * 31 + i * 2.3) > .75)
        for sx in (-1, 1):
            hit = .5 + .5 * math.sin(t * 24 + (sx > 0) * math.pi)      # one hand up, one down
            limbs['arm', sx].rotation_euler = (rad(-52 - 62 * hit), rad(sx * 26), 0)
            limbs['leg', sx].rotation_euler = (rad(-50 - 8 * math.sin(t * 9 + sx)), rad(-sx * 8), 0)
        chip.rotation_euler = (rad(6 * math.sin(t * 27)), rad(13 * math.sin(t * 8.5)), rad(8 * math.sin(t * 5)))
        chip.location.z += .012 * abs(math.sin(t * 8.5))
        for p, sx in pupils: p.location.x += .005 * math.sin(t * 13); p.location.z -= .004


def in_front(x0, x1, z0, z1):
    """The foremost point of his body (without arms and head) in this window, seen from the camera: nothing may lie behind it."""
    bpy.context.view_layer.update()
    best = 9.0
    for o in BODY:
        n = len(o.data.vertices); v = np.empty(n * 3); o.data.vertices.foreach_get('co', v)
        w = v.reshape(n, 3) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
        k = (w[:, 0] > x0) & (w[:, 0] < x1) & (w[:, 2] > z0) & (w[:, 2] < z1)
        if k.any(): best = min(best, w[k, 1].min())
    return best


import numpy as np
BODY = [o for c in (walter['torso'], walter['pelvis']) for o in c.children_recursive if o.type == 'MESH' and not any(k in o.name for k in ('_L', '_R', 'Head', 'head', 'Zip', 'Scarf', 'Pocket', 'Face', 'Drawn', 'Outline', 'GiftCard', 'Scissors', 'Beanie', 'Hair', 'Eye', 'Mouth', 'Skull', 'Nose', 'PomPom'))]
BODY += [o for o in walter['pelvis'].children_recursive if o.type == 'MESH' and o not in BODY and any(k in o.name.lower() for k in ('leg', 'thigh', 'shin', 'knee', 'pant'))]
FW, TZ, LX, HX = 0.0, -32, 9, 22                                 # nearer, shoulder forward, lean, head back
MISS, TILL = {}, float(os.environ.get('TILL', .15))


def pose(f):
    t = (f - 1) / 30
    m = talk[min(len(talk) - 1, int(round(t * 30)) + (3 if t > 13 else 0))]
    bl = wf['blink'][min(len(wf['blink']) - 1, int(t * 30))]
    vis(scissors['root'], False)
    for o in bpy.data.objects:
        if o.name.startswith('GiftCard'): o.hide_render = True
    for n_ in ('Zipper', 'ZipPull', 'ScarfTail'): bpy.data.objects['Walter_' + n_].hide_render = True   # they stand off the jacket when he turns
    bpy.data.objects['Walter_PocketFlap'].hide_render = True
    ex = 'happy'
    grip = dict(curl_deg=52, thumb_deg=34)
    vis(counter, CUTS[1] <= t < CUTS[4]); vis(mach, CUTS[1] <= t < CUTS[4]); vis(stool, t >= CUTS[4]); vis(pocket, False)
    thr['obj'].hide_render = True
    for o in beads: o.hide_render = True
    vis(card, True); vis(batt, 1.42 <= t < 3.05)
    for o in eyes['shut'] + eyes['open']: o.hide_render = False
    the_chip(t)
    SI.run(wire, 0, 0); spark.hide_render = True
    SI.show(skin, -.6 if t >= CUTS[0] - .05 else .6)
    if t < CUTS[1]:
        out = ss((t - .98) / .30)
        sh = math.sin(t * 38) * (1 - ss((t - .85) / .12))
        play(walter, 'Idle_Talking_Loop', t, loc=Vector(W0) + Vector((0, -FW * out, 0)), rot_z=0, over={'torso': (4 + LX * out, 0, -5 + (5 + TZ) * out), 'head': (4 - HX * out, -13 * (1 - out) + 2 * sh, 16 * (1 - out) - TZ * out)}, floor=True)
        ear = spot(walter, 'torso', (.52, -.14, .80))
        c = lp(ear + Vector((.012 * sh, 0, .045 * sh)), CARD0, out)
        tilt = math.sin((t - 2.85) * 4.4) * ss((t - 2.85) / .3) * (1 - ss((t - 4.3) / .4))
        c.z += .012 * math.sin(t * 2.2) * out
        put(c, rx=-6 * out + 2.0 * math.sin(t * 1.7), ry=14 * (1 - out) + 9 * tilt + 5 * sh * (1 - out) + 2 * math.sin(t * 1.3) * out, rz=38 * (1 - out) - 9 * out + 5 * math.sin(t * 1.4) * out + 17 * tilt)
        MISS[f] = hold_flat(walter, 'R', card, (.05, 0, -.28), (0, 0, 1), (0, -1, 0), out=.9); grip = None
        reach(walter, 'L', (-.42, -.95, .72), out=1.0)
        SI.show(skin, .32 - .64 * ss((t - 1.42) / .62))
        ex = 'determined' if t < .95 else 'shock'
        vis(cross, False)
        if t < CUTS[0]:
            u = ss((t - .98) / .5)
            look(lp((.15, -2.40, 1.38), (.03, -1.98, 1.22), u), lp((.13, -.7, 1.24), (.04, -1.08, 1.145), u), 38, focus=lp((.1, -.95, 1.3), card.location, out), f=lerp(4, 1.6, out))
        else:
            d = ss((t - 4.45) / .75)
            ch = on_card((0, 0, CZ - .012))
            sway = Vector((.05 * math.sin(t * .9), 0, .02 * math.sin(t * .7)))
            look(lp(CARD0 + Vector((-.02, -.90, .05)) + sway, ch + Vector((.05 - .02 * (t - 5), -.33 + .02 * (t - 5), .015)), d), lp(CARD0 + Vector((-.01, 0, -.025)), ch, d), 38, f=1.3)
            if 3.0 <= t < 4.45:                                   # nearer, from the side, round the wire
                w_ = ss((t - 3.0) / 1.45)
                look(CARD0 + lp((-.46, -.56, .16), Vector((-.02, -.90, .05)) + sway, w_), CARD0 + Vector((-.01, 0, -.025)), 38, f=1.4)
            # a battery? no
            batt.scale = (.95 * back((t - 1.95) / .2),) * 3 if t < 2.6 else (.95,) * 3
            fly = cl((t - 2.72) / .3)
            batt.location = (.55 * fly, -.06 - .15 * fly, -.03 + .25 * fly - .7 * fly * fly)
            batt.rotation_euler = (0, rad(10 * math.sin(t * 16) * (t > 2.3) + 260 * fly), 0)
            vis(cross, 2.34 <= t < 3.05)
            cross.scale = (2.2 - 1.2 * ss((t - 2.34) / .10),) * 3
            if 3.0 <= t < 4.75:                                   # one long wire
                u = ss((t - 3.02) / 1.55)
                SI.run(wire, max(0, u - .20), u)
                spark.hide_render = False; spark.location = SI.at(wire, u) + Vector((0, -.004, 0))
                if t > 4.6: SI.run(wire, 0, 0); spark.hide_render = True
    elif t < CUTS[4]:                                             # at the till
        push = ss((t - 6.95) / .5)
        jerk = back((t - 7.92) / .22) * (1 - .55 * ss((t - 8.4) / .4))
        play(walter, 'Idle_Talking_Loop', t, loc=(-.27 - .06 * jerk, -.50 - TILL, .24), rot_z=24, over={'torso': (9 * push - 24 * jerk, 4 * math.sin(t * 6) * jerk, 8), 'head': (4 - 14 * jerk, 7 * math.sin(t * 9) * jerk, 14 + 5 * math.sin(t * 14) * jerk)}, floor=True)
        C = lp((-.10, -.90, 1.07), (.12, -.89, 1.045), push) + Vector((-.015 * jerk, 0, .01 * math.sin(t * 5)))
        put(C, rx=-5, ry=4, rz=-14)
        MISS[f] = hold_flat(walter, 'R', card, (-.175, 0, -.13 if t < 10.25 else -.215), (1, 0, 0), (0, -1, 0), out=.6); grip = None
        reach(walter, 'L', lp((-.62, -.95, .84), (-.66, -.92, 1.42), jerk), out=1.0)
        ex = 'determined' if t < 7.9 else 'shock'
        m0 = mh.matrix_world @ Vector((-.03, 0, .455))
        HU = min(range(len(wire['pts'])), key=lambda i: (wire['pts'][i] - Vector((.02, 0, -.262))).length); HU = wire['len'][HU]
        hit = on_card(SI.at(wire, HU) + Vector((0, -.020, 0)))
        if t >= 7.92 and t < CUTS[2]:                             # the machine spits the thread out, it searches
            g = max(.3, back((t - 7.92) / .45))
            way = [Vector((0, 0, 0)), Vector((-.05, -.12, .10)), Vector((-.16, -.22, .20)), Vector((-.30, -.27, .16)), Vector((-.38, -.28, .04))]
            thr['obj'].hide_render = False
            for k, o in enumerate(beads):
                u = (t * 1.9 + k / 3) % 1 * 4; j = min(3, int(u)); u -= j
                o.hide_render = t < 8.1
                A_, B_ = (m0 + way[j_] * g + Vector((.045 * math.sin(t * 17 + j_), 0, .075 * math.cos(t * 13 + j_ * 1.3))) * (j_ / 4) for j_ in (j, j + 1))
                o.location = lp(A_, B_, u) + Vector((0, -.012, 0))
            update_twisted_wool_thread(thr, [m0 + w * g + Vector((.045 * math.sin(t * 17 + i), 0, .075 * math.cos(t * 13 + i * 1.3))) * (i / 4) for i, w in enumerate(way)])
        if t >= CUTS[2]:
            a = ss((t - 8.95) / .17)
            tip = lp(m0 + Vector((-.10, -.25, .12)), hit, a)
            mid = lp(m0, tip, .5) + Vector((.02, -.12, -.02 + .05 * math.sin(t * 30) * math.exp(-(t - 8.95) * 3)))
            thr['obj'].hide_render = t >= CUTS[3]
            update_twisted_wool_thread(thr, [m0, m0 + Vector((-.01, -.13, .03)), lp(m0, tip, .55) + Vector((.05, -.13, .02 + .05 * math.sin(t * 30) * math.exp(-(t - 8.95) * 3))), tip])
            r = ss((t - 9.12) / .85) * (1 - HU)
            if t >= 9.12: SI.run(wire, HU - r * HU / (1 - HU), HU + r)
            spark.hide_render = not 9.10 <= t < 10.0
            spark.location = SI.at(wire, HU + r) + Vector((0, -.004, 0))
            if 9.9 < t < 10.4: chip.rotation_euler.y = rad(5 * math.sin(t * 55)); chip.location.z = CZ + .003 * abs(math.sin(t * 40))
        ch = on_card((0, -.02, CZ))
        if t < CUTS[2]:
            u = ss((t - 6.86) / 2.0); look(lp((.06, -3.15, 1.52), (.07, -2.85, 1.48), u), (.07, -.8, 1.24), 38, f=4)
        elif t < CUTS[3]:
            u = ss((t - 9.15) / 1.0); look(lp((-.10, -1.78, 1.10), (.06, -1.62, 1.22), u), lp(on_card((0, 0, -.03)), on_card((0, 0, .045)), u), 38, f=2)
        else:
            u = ss((t - 11.45) / .35)
            z = .022 * ss((t - 10.40) / .15) * math.exp(-max(0, t - 10.55) * 4) * (t > 10.4)
            off = lp((-.05, -.34 + z, .03), (-.13, -.40, .15), u)
            look(ch + off, ch + lp((0, 0, .0), (0, -.02, -.012), u), 38, f=2.2)
    else:                                                         # into the back pocket, down
        put_in = ss((t - 13.05) / .45)
        drop = cl((t - 13.72) / .26) ** 2
        lift = .055 * (ss((t - 14.10) / .2) - (cl((t - 14.86) / .09)))
        if t < CUTS[5]: lift = 0
        yaw = -60
        mixy = ('Sitting_Talking_Loop', ss((t - 13.68) / .25))
        x = lp((.02, 0, 0), (.30, 0, 0), drop).x
        play(walter, 'Idle_Talking_Loop', t, mix=mixy, loc=(x, -.56, .115 * drop + lift), rot_z=yaw, over={'torso': (8 * (1 - drop) + 3, 0, -10 * (1 - drop)), 'head': (2, 0, 34)}, floor=False)
        P = walter['pelvis'].matrix_world
        pk = P @ Vector((.26, .03, -.09)) + Vector((-.045, 0, .06 * drop))
        # outer pocket: it hangs on the outside of him, the card slides in behind it
        pk = pk - Vector((0, 0, .06)); pz = pk.z - .045
        y0 = in_front(pk.x - .11, pk.x + .11, pz - .10, pz + .22)
        near, down = 1 - ss(put_in / .42), ss((put_in - .34) / .66)    # first over the pocket, then down into it
        cx, cz = pk.x + .08 * near, pk.z + .035 + .19 * (1 - down)
        for o in pops: o.hide_render = True
        put((cx, y0 - .022 - .12 * near, cz), rx=0, ry=8 * near, rz=0)
        vis(pocket, t < CUTS[5]); pocket.location = (pk.x, y0 - .050, pz); pocket.rotation_euler = (0, 0, 0)
        if t < 13.56: MISS[f] = hold_flat(walter, 'R', card, (.02, 0, .28), (0, 0, -1), (0, -1, 0), out=1.0); grip = None
        else: reach(walter, 'R', lp(on_card((.02, -.05, .36)), spot(walter, 'torso', (.42, -.50, .20)), ss((t - 13.55) / .2)), out=1.0)
        reach(walter, 'L', spot(walter, 'torso', (-.40, -.32, .10)), out=.8)
        ex = 'happy' if t < 13.9 else 'smug'
        for sx in (-1, 1):
            limbs['arm', sx].rotation_euler = (0, rad(-sx * (120 + 40 * math.sin(t * 26))), 0)
            limbs['leg', sx].rotation_euler = (0, 0, 0)
        chip.rotation_euler = (0, 0, rad(16 * math.sin(t * 24)))
        if t < CUTS[5]:
            look((.06 + .10 * drop, -2.75 + .30 * put_in, 1.0), (.0 + .15 * drop, -.55, .82 - .08 * drop), 38, f=4)
        else:                                                     # the little computer gives up
            vis(card, False); vis(chip, True); vis(lap, False); vis(bubble, False)
            for o in pops: o.hide_render = True
            for o in eyes['shut']: o.hide_render = True
            cr = back((t - 14.12) / .35)
            sq = cl((t - 14.90) / .07)
            card.rotation_euler = (0, 0, rad(-6)); card.scale = (1.55,) * 3
            card.location = Vector((.28, lp((0, -.60, 0), (0, -.86, 0), cr).y, .492)) - Vector((0, 0, CZ * 1.55))
            chip.scale = (1.16 + .35 * sq, 1.0, .72 - .50 * sq)
            chip.rotation_euler = (rad(-8), rad(5 * math.sin(t * 14) * (1 - sq)), 0)
            limbs['arm', 1].rotation_euler = (0, rad(-150 + 24 * math.sin(t * 19)), 0)
            limbs['arm', -1].rotation_euler = (0, rad(75), 0)
            for sx in (-1, 1): limbs['leg', sx].scale = (.01,) * 3
            mouth.scale = (.8 + .5 * sq, .35, .45)
            look(lp((.26, -1.78, .70), (.28, -1.68, .66), ss((t - 14.02) / 1.1)), (.335, -.80, .515), 44, f=3)
    if t < CUTS[5]: card.scale = (0.82 if t < CUTS[4] else .48,) * 3
    drive_drawn_face(walter, talk=m, expr=ex, blink=bl)
    set_hand_grip(walter['arms']['L']['hand'], curl_deg=26, thumb_deg=16)
    if grip: set_hand_grip(walter['arms']['R']['hand'], **grip)


def lerp(a, b, u): return a + (b - a) * u


PALM = json.loads(os.environ.get('PALM', '[[-0.165, 0.012, -0.12], [0, 0, 60], 62, 20]'))
F = list(range(1, 457, 2))[::STEP]
F = F[PART::PARTS]
if STEP < 0: F = [int(x) for x in A[3].split(',')] if len(A) > 3 else [-STEP]
t0 = time.time()
for f in F:
    pose(f)
    sc.frame_set(f)
    sc.render.filepath = f'{HERE}f/{f:04d}.png'
    bpy.ops.render.render(write_still=True)
print('DONE', len(F), round(time.time() - t0, 1), 's')
