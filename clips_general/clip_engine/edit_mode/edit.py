"""A real edit: the music leads, every hit in the picture lands on a beat.
python edit.py PLAN.json OUT.mp4
Times in the plan are beats, 0 = the drop. A shot starts on beat `at`; its hit lands on beat `at + hit`.
"""
import glob, json, os, subprocess, sys
from multiprocessing import Pool
import cv2, numpy as np

W, H, FPS, SR = 1080, 1920, 60, 48000
P = json.load(open(sys.argv[1], encoding='utf8')); OUT = sys.argv[2]
HIT = json.load(open('hit.json')); B = P['beat']; S = P['shots']; B0 = S[0]['at']; END = P['end']
fr = lambda b: int(round((b - B0) * B * FPS))          # beat -> picture number
TOP = P.get('cut_top', 95)                              # hides the boss name, which would be cut off at the sides


def source_offset(x):
    """Seconds from the hit in the edit -> seconds from the hit in the recording.
    Fast towards the hit, real speed around it, a little faster after. Never slower than the recording: no doubled pictures."""
    if x < -.12: return -.12 + (x + .12) * 1.7
    if x > .40: return .40 + (x - .40) * 1.35
    return x


def frames(name):
    c = cv2.VideoCapture(f'src/{name}.mp4'); L = []
    while True:
        ok, x = c.read()
        if not ok: return L
        L.append(x)


def label(text):
    """White capitals with a dark box, always at the same height. Returns picture and its transparency."""
    from PIL import Image, ImageDraw, ImageFont
    font = next(p for p in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', '**', '*.ttf'), recursive=True) if 'anton' in p.lower())
    size = 118; f = ImageFont.truetype(font, size); d = ImageDraw.Draw(Image.new('RGB', (9, 9)))
    while d.textlength(text, font=f) > W * .8: size -= 4; f = ImageFont.truetype(font, size)
    w = int(d.textlength(text, font=f)); im = Image.new('RGBA', (W, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle(((W - w) / 2 - 34, 10, (W + w) / 2 + 34, 220), 22, fill=(10, 8, 14, 205)); d.text((W / 2, 115), text, font=f, fill=(255, 255, 255, 255), anchor='mm')
    a = np.asarray(im).astype(np.float32); return a[..., 2::-1], a[..., 3:] / 255


def lin(m): return (np.asarray(m, np.float64) / 255) ** 2.2


def shot(job):
    """Draws one shot. gains=None: only measures how bright every picture is."""
    i, gains = job; s = S[i]; L = frames(s['src']); a, z = fr(s['at']), fr(S[i + 1]['at'] if i + 1 < len(S) else END); h = fr(s['at'] + s['hit'])
    lead = 2 if s['hit'] == 0 else 0                    # a shot that opens with its hit still shows 2 pictures of run-up
    big = s.get('big', 1); top = s.get('top', TOP); light = []; small = gains is None; words = [(fr(t['from']), fr(t['to']), label(t['text'])) for t in P.get('texts', [])] if not small else []; w, hh = (54, 96) if small else (W, H)
    if not small:
        e = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-threads', '3',
                              '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', f'parts/{i:02d}.mp4'], stdin=subprocess.PIPE)
    for f in range(a, z):
        t = (f - h - lead) / FPS; k = HIT[s['src']] + int(round(source_offset(t) * FPS)); x = L[min(max(k, 0), len(L) - 1)]
        zoom = 1 + .02 * big * min(1, (f - a) / max(1, z - a)) + (.085 * big * np.exp(-t / .09) if t >= 0 else 0)
        amp = 13 * big * np.exp(-t / .10) if t >= 0 else 0
        dx, dy = amp * np.sin(t * 95), amp * np.cos(t * 78)
        sw = x.shape[1]; bot = s.get('bottom', x.shape[0]); ch = (bot - top) / zoom; cw = ch * W / H; cx, cy = sw / 2 + dx, (top + bot) / 2 + dy
        cx = min(max(cx, cw / 2), sw - cw / 2); cy = min(max(cy, top + ch / 2), bot - ch / 2); g = w / cw
        dim = 1 - s['dim'] * (1 - (f - a) / max(1, h - a)) if s.get('dim') and f < h else 1
        if small:
            y = cv2.resize(x[int(cy - ch / 2):int(cy + ch / 2), int(cx - cw / 2):int(cx + cw / 2)], (w, hh), interpolation=cv2.INTER_AREA); light.append(float((lin(y.astype(np.float64) * dim) @ np.array([.0722, .7152, .2126])).mean())); continue   # as the eye sees it: green counts most
        y = cv2.warpAffine(x, np.float32([[g, 0, w / 2 - g * cx], [0, g, hh / 2 - g * cy]]), (w, hh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        q = cv2.GaussianBlur(y, (0, 0), 2.2); y = cv2.addWeighted(y, 1.45, q, -.45, 0)       # the crop is enlarged, so bring the edges back
        d = dim * gains[f - a]
        if d < .995: y = cv2.convertScaleAbs(y, alpha=d)
        for p, q, (c, m) in words:
            if p <= f < q: y[300:530] = (y[300:530] * (1 - m) + c * m).astype(np.uint8)      # height 300: free of the phone's own buttons
        e.stdin.write(y.tobytes())
    if small: return light
    e.stdin.close(); assert e.wait() == 0


def flash_guard(light, step=.06, recover=.06):
    """Only a planned hit may flash. After its peak the picture may get darker, but not brighter again by more than `step`
    until the next hit; that limit recovers slowly, so a bright scene is not kept dark. A white hit is toned down so that you still see the enemy."""
    out = np.minimum(light, P.get('white_limit', .34)); hits = {fr(s['at'] + s['hit']) - (1 if s['hit'] else 0) for s in S}; low = out[0]; until = top = -1
    for i in range(1, len(out)):
        if i in hits: until, top = i + 8, 0                          # the window of a planned hit opens
        if i <= until:
            top = max(top, out[i]); low = out[i]
            if out[i] >= top - .05: continue
            until = -1                                                   # past its peak: from here it may only get darker
        low = min(low + recover / FPS, out[i]); out[i] = min(out[i], low + step)
    return np.clip((out / np.maximum(light, 1e-6)) ** (1 / 2.2), .25, 1)


def picture():
    os.makedirs('parts', exist_ok=True); n = fr(END)
    with Pool(4) as p:
        light = p.map(shot, [(i, None) for i in range(len(S))], 1); flat = np.array(sum(light, [])); np.save('light.npy', flat); g = flash_guard(flat); k = 0; jobs = []
        for i, l in enumerate(light): jobs.append((i, g[k:k + len(l)])); k += len(l)
        p.map(shot, jobs, 1)
    open('parts/list.txt', 'w').write(''.join(f"file '{i:02d}.mp4'\n" for i in range(len(S))))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', 'parts/list.txt', '-c', 'copy', 'pic.mp4'], check=True)
    print('flash guard held down', int((g < .97).sum()), 'of', len(g), 'pictures'); return n


def load(p):
    p = p if os.path.exists(p) else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sounds', os.path.basename(p))   # sounds that come with the tool
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(r, np.float32).reshape(-1, 2)


def sound(n):
    N = int(n / FPS * SR); mix = np.zeros((N, 2)); m = load(P['music']['file']); a = int((P['music']['drop'] + B0 * B) * SR)
    m = m[a:a + N].copy(); m[:240] *= np.linspace(0, 1, 240)[:, None]
    q0, q1 = [int((b - B0) * B * SR) for b in P['quiet']]   # the one quiet moment before the drop
    r = 900; m[q0:q0 + r] *= np.linspace(1, .10, r)[:, None]; m[q0 + r:q1 - r] *= .10; m[q1 - r:q1] *= np.linspace(.10, 1, r)[:, None]
    mix[:len(m)] += m
    for c in P['sounds']:
        x = load(c['file']) * 10 ** (c['db'] / 20); pk = int(np.abs(x).max(1).argmax()); i = int((c['beat'] - B0) * B * SR) - (len(x) if c.get('ends') else pk)
        j = max(0, -i); i = max(0, i); x = x[j:j + N - i].copy(); f = min(400, len(x) // 2); x[:f] *= np.linspace(0, 1, f)[:, None]; x[-f:] *= np.linspace(1, 0, f)[:, None]; mix[i:i + len(x)] += x
    f = int(.25 * SR); mix[-f:] *= np.linspace(1, 0, f)[:, None]
    mix.astype('<f4').tofile('mix.f32')
    A = ['-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', 'mix.f32']; ln = 'loudnorm=I=-14:TP=-1.5:LRA=11'
    t = subprocess.run(['ffmpeg', '-hide_banner', *A, '-af', ln + ':print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    d = json.loads(t[t.rindex('{'):t.rindex('}') + 1])
    g = f"volume={-14 - float(d['input_i'])}dB,alimiter=limit=0.82:level=false:attack=2:release=60"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'pic.mp4', *A, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', g, '-ar', str(SR), '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', OUT], check=True)


def meta(n):
    json.dump({'kind': 'edit', 'id': os.path.basename(OUT)[:-4], 'style': 'edit', 'source_url': P.get('source_url'), 'attribution': P.get('attribution'), 'music': P['music'], 'duration_s': round(n / FPS, 2),
               'game_sound_used': False, 'shots_out': [{'t': round((s['at'] - B0) * B, 3), 'src': s['src']} for s in S], 'plan': P}, open(os.path.splitext(OUT)[0] + '_meta.json', 'w', encoding='utf8'), indent=1)


if __name__ == '__main__':
    n = picture(); sound(n); meta(n); print('made', OUT, round(n / FPS, 2), 's')
