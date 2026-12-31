"""The smallest whole 3D scene: two people, three sentences, one card. Copy the folder and put your own story in.

  python run.py new FOLDER, then sound, look, film (run.py stands in the library and calls Blender for you)

Every moment hangs on a word (at, L). Pictures are drawn on twos: 15 a second, each stands twice.
"""
import json, math, os, sys, time
import bpy
from mathutils import Vector
LIB = os.environ.get('ROOM_3D') or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))       # run.py sets ROOM_3D
sys.path[:0] = [LIB, os.path.join(LIB, '..', '..', 'projects', 'look_3d'), os.path.join(LIB, 'motions')]
from bpy_extras.object_utils import world_to_camera_view
from shorts_characters import build_walter, build_scammer, set_hand_grip, get_or_create_collection
from shorts_sets import make_camera
from dolls_house_set import configure_cycles_optix
from dolls_house_rig import attach_tracking_armature
from drawn_face import attach_drawn_face, drive_drawn_face
from mix_styles import build_tiny_felt_house, build_foreground_cafe_props, apply_mix_style
from mix_styles import build_gift_card
from render_mix_chosen import _recolor_five_palette, build_mix_room, setup_mix_lighting
from motions.motions import play
from acting import reach, spot, hold_flat
from shots import frame_on, faults

A = sys.argv[sys.argv.index('--') + 1:]
SND, OUT, STEP, SIZE, SPP = A[0], A[1], int(A[2]), float(A[3]), int(A[4])
PART, PARTS = (int(A[5]), int(A[6])) if len(A) > 6 else (0, 1)
os.makedirs(OUT, exist_ok=True)
TL = json.load(open(os.path.join(SND, 'timeline.json'), encoding='utf-8'))
L, N = TL['lines'], TL['total_frames']


def at(line, word): return next(w['s'] for w in TL['words'] if w['line'] == f'p{line}' and ''.join(c for c in w['t'].lower() if c.isalpha()) == word)
def cl(x): return max(0.0, min(1.0, x))
def ss(x): x = cl(x); return x * x * (3 - 2 * x)
def back(x): x = cl(x); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2
def lp(a, b, u): return Vector(a).lerp(Vector(b), u)
def voice(t, who): v = TL['visemes'][min(N - 1, int(t * 30))]; return v['open'] if v['speaker'] == who else 0.0
def blink(t, seed): return 1.0 if (t + seed) % 2.7 < .12 else 0.0


# ---------------- the room and the people (stays)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
configure_cycles_optix(sc, width=int(1080 * SIZE), height=int(1920 * SIZE), fps=30, samples=SPP)
sc.render.use_persistent_data = False
setup_mix_lighting(sc); build_mix_room()
props = get_or_create_collection('SceneProps')
house = build_tiny_felt_house('TinyHouse', props, loc=(1.12, 1.2, 0.015), rot_z=math.radians(-24))
table = build_foreground_cafe_props(props, loc=(6, -1.7, 0.0))
walter = build_walter('Walter', outfit='jacket', loc=(0, 0, 0), rot_z=0); walter['root'].scale = (0.82,) * 3; walter['pelvis_rest_z'] = 0.50
slick = build_scammer('Slick', loc=(1, 0, 0), rot_z=0)
_recolor_five_palette()
for c in (walter, slick):
    attach_tracking_armature(c); attach_drawn_face(c, roughness=0.80, emit_boost=0.14)
card = build_gift_card('Card', props); card['root'].scale = (1.6,) * 3
apply_mix_style(sc, walter, slick, table, card, house)
cam = make_camera('Cam', get_or_create_collection('Cameras'), (0, -4, 1.5), (0, 0, 1.4), lens=40); sc.camera = cam

# ---------------- SCENE: the card. Replace it completely
CARD, WHAT, LIE, POINT = at(0, 'card'), L[1]['start'], L[1]['end'], at(2, 'hand')
CUTS = (0, L[1]['start'] - .12, L[2]['start'] - .12, L[2]['end'] + .12)                       # both, the liar, both, the liar caught
W0, S0 = Vector((-.50, -.62, 0)), Vector((.52, -.62, 0))


def pose(t, set_cam=True):
    ask, lie, point = back((t - CARD + .15) / .3), back((t - WHAT + .1) / .3), back((t - POINT + .25) / .28)
    last, jab = ss((t - CUTS[2]) / .3), math.sin((t - POINT) * 16) * ss((t - POINT) / .1) * (1 - ss((t - POINT - .5) / .3))      # he takes a breath, then points; every sentence moves the whole body
    play(walter, 'Idle_Talking_Loop', t, loc=tuple(W0), rot_z=30, over={'torso': (4 - 9 * last + 16 * point + 5 * jab, 0, 6 - 16 * last + 20 * point), 'head': (4 * ask - 8 * last + 6 * jab, 6 * last - 6 * point, 14 + 10 * math.sin(t * 5) * last * (1 - ss(point)))}, floor=True)
    play(slick, 'Idle_Talking_Loop', t + 1.3, loc=tuple(S0), rot_z=-26, over={'torso': (-4 * lie, 0, -4), 'head': (-6 * lie + 14 * ss((t - POINT) / .2), 0, -16 + 40 * ss((t - POINT) / .2))}, floor=True)
    # he holds the card the whole time, and lifts it a little when he says he has none
    where = spot(slick, 'torso', (.30, -.52, .34 + .10 * lie))
    card['root'].location, card['root'].rotation_euler = where, (math.radians(-6), 0, math.radians(-8))
    hold_flat(slick, 'R', card['root'], (.16, 0, 0), (-1, 0, 0), (0, -1, 0), out=.7)
    reach(slick, 'L', lp(spot(slick, 'torso', (-.42, -.35, .10)), spot(slick, 'torso', (-.62, -.40, .74)), lie * (1 - ss((t - LIE - .3) / .3))), out=1.0)
    reach(walter, 'L', spot(walter, 'torso', (-.42, -.30, .10)), out=1.0)
    reach(walter, 'R', lp(spot(walter, 'torso', (.40, -.45, .30 + .25 * ask)), where + Vector((-.17, -.07, .0)), point), out=.4)
    set_hand_grip(walter['arms']['R']['hand'], curl_deg=105 if point > .4 else 26, thumb_deg=60 if point > .4 else 16)
    if point > .4: bpy.data.objects[walter['arms']['R']['hand']['finger_knuckles'][0]].rotation_euler.x = 0                 # one finger points
    drive_drawn_face(walter, talk=voice(t, 'walter'), expr='determined', blink=blink(t, .4))
    drive_drawn_face(slick, talk=.25 if t >= CUTS[3] else voice(t, 'slick'), expr='smug' if t < POINT else 'shock', blink=blink(t, 1.5))
    if set_cam:
        i = max(k for k, c in enumerate(CUTS) if t >= c)
        cam.location, cam.rotation_euler, cam.data.lens = VIEWS[i]


def views():
    """The camera of every shot is found once and then stands still while they speak."""
    out = []
    for t, how in ((.9, dict(chars=[walter, slick], size='medium', up=5)), (CUTS[1] + .5, dict(chars=[slick], size='close', turn=-14, tight=.86)),
                   (POINT, dict(chars=[walter, slick], size='medium', turn=-8, up=6, tight=1.05)), (CUTS[3] + .3, dict(chars=[slick], size='close', turn=4, tight=.84))):
        pose(t, set_cam=False); frame_on(cam, **how)
        out.append((cam.location.copy(), cam.rotation_euler.copy(), cam.data.lens))
    return out


VIEWS = views()


def record(t):
    """For the check of mouths and movement: where is what in the picture."""
    bpy.context.view_layer.update()
    px = lambda p: (lambda v: [round(v.x * 1080), round((1 - v.y) * 1920)])(world_to_camera_view(sc, cam, p))
    out = {}
    for who, c in (('walter', walter), ('slick', slick)):
        if who == 'walter' and (CUTS[1] <= t < CUTS[2] or t >= CUTS[3]): continue
        df = c['drawn_face']; M, w, z = df['mouth_pivot'].matrix_world, df['mouth_w'] * .34, df['mouth_h'] * .27
        q = [px(M @ Vector((x, 0, y))) for x in (-w, w) for y in (-z, z)]                                                 # exactly the drawn mouth (its picture has empty edges); a bigger box only measures the head
        x0, y0 = min(p[0] for p in q), min(p[1] for p in q)
        h = px(spot(c, 'head', (0, 0, 0)))
        out[who] = {'mouth': voice(t, who), 'mouth_box': [x0, y0, max(p[0] for p in q) - x0, max(p[1] for p in q) - y0], 'head': h, 'hand_left': px(c['arms']['L']['hand'].matrix_world.translation), 'hand_right': px(c['arms']['R']['hand'].matrix_world.translation),
                    'hip': px(spot(c, 'pelvis', (0, 0, 0))), 'blink': blink(t, .4 if who == 'walter' else 1.5), 'cam': max(k for k, x in enumerate(CUTS) if t >= x)}
    return out


t0, F, acts = time.time(), list(range(0, N, 2))[::STEP][PART::PARTS], {}
for f in F:
    pose(f / 30); acts[f] = record(f / 30)
    if SPP:                                                              # 0 = no pictures, only the data for the check (seconds)
        sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95
        sc.render.filepath = os.path.join(OUT, f'{f:05d}.jpg')
        bpy.ops.render.render(write_still=True)
    if f % 20 == 0: print(f, faults(cam, {'walter': walter, 'slick': slick}))
json.dump(acts, open(os.path.join(OUT, f'acts_{PART}.json'), 'w'))
print('DONE', len(F), 'pictures', round(time.time() - t0, 1), 's')
