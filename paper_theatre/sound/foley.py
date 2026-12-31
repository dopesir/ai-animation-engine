"""Sounds of the paper theatre, all made here (no licence needed). Every function returns mono 48 kHz, peak about 1."""
import numpy as np

SR = 48000
_r = np.random.default_rng(24)


def t(d): return np.arange(int(d * SR)) / SR
def norm(x): return x / (np.abs(x).max() + 1e-9)


def band(x, lo, hi):
    f, q = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (lo / np.maximum(q, 1)) ** 4) / (1 + (q / hi) ** 4)      # soft edges, no ringing
    return np.fft.irfft(f * g, len(x))


def noise(d, lo, hi): return norm(band(_r.standard_normal(int(d * SR)), lo, hi))


def ring(d, freqs, decays, gains=None):
    x = t(d)
    return norm(sum(g * np.sin(2 * np.pi * f * x + _r.uniform(0, 6)) * np.exp(-x / k) for f, k, g in zip(freqs, decays, gains or [1] * len(freqs))))


def rain(d):                                     # soft rain and single drops on the window pane
    x = noise(d, 500, 5200) * .32 * (1 + .25 * np.interp(t(d), np.linspace(0, d, 9), _r.uniform(-1, 1, 9)))
    for a in _r.uniform(0, max(.05, d - .08), int(d * 26)):
        p = ring(.05, [_r.uniform(1500, 4200), _r.uniform(700, 1300)], [.006, .011]) * _r.uniform(.08, .5) ** 1.6
        i = int(a * SR); x[i:i + len(p)] += p[:len(x) - i]
    return norm(x)


def tick(tock=False):
    k = .82 if tock else 1.0
    x = ring(.12, [2350 * k, 3900 * k, 610 * k, 240 * k], [.004, .0025, .018, .03], [.8, .5, .7, .45])
    y = np.zeros(int(.16 * SR)); y[:len(x)] += x; i = int(.028 * SR); y[i:i + len(x)] += .35 * x[:len(y) - i]
    return norm(y)


def paper(d=.35, crisp=1.0):                     # a sheet that moves: many tiny crackles over a breath of air
    n = int(d * SR); e = np.sin(np.pi * np.linspace(0, 1, n)) ** 1.4; x = noise(d, 1400, 9000) * .3 * e
    for a in _r.beta(2.2, 2.2, int(90 * d * crisp + 8)):
        g = noise(.007, 1800, 11000) * np.exp(-t(.007) / .0018) * _r.uniform(.15, 1) ** 2; i = int(a * (n - len(g))); x[i:i + len(g)] += g
    return norm(x)


def swish(d=.28): n = int(d * SR); u = np.linspace(0, 1, n); return norm(noise(d, 700, 4200) * u ** 1.6 * (1 - u) ** .7 + .35 * paper(d, .5))
def cloth(d=.16): return norm(noise(d, 160, 1500) * np.exp(-t(d) / .035) + .8 * ring(d, [95, 150], [.03, .02]))
def tap(): return norm(ring(.14, [165, 320, 980], [.028, .016, .005], [1, .6, .5]) + .4 * np.pad(noise(.006, 1500, 8000), (0, int(.14 * SR) - int(.006 * SR))))


def chain(d=.5):                                 # watch chain
    x = np.zeros(int(d * SR))
    for a in np.sort(_r.beta(1.4, 2.6, 15)) * (d - .09):
        p = ring(.09, [_r.uniform(4200, 6200), _r.uniform(6500, 9500), _r.uniform(2700, 3500)], [.02, .012, .01]) * _r.uniform(.15, .8); i = int(a * SR); x[i:i + len(p)] += p
    return norm(x)


def clink(d=.9):                                 # two wine glasses touch: a hard little tick, then a clear high ring that fades
    x = ring(d, [2093, 2110, 3420, 5270, 7480], [.42, .40, .22, .10, .05], [1, .7, .55, .35, .2]); n = noise(.004, 3000, 12000); x[:len(n)] += .8 * n
    return norm(x * np.minimum(1.0, t(d) / .001) * np.minimum(1.0, (d - t(d)) / .03))


def scratch(d=.7, strokes=4):                    # a quill writing
    x = noise(d, 2200, 7600); u = t(d) / d; e = np.abs(np.sin(np.pi * strokes * u)) ** .6 * (.55 + .45 * np.repeat(_r.uniform(0, 1, len(x) // 180 + 1), 180)[:len(x)])
    return norm(x * e * np.minimum(1, np.minimum(u, 1 - u) * 14))


def flutter(d=.5): return norm(noise(d, 500, 3800) * np.maximum(0, np.sin(2 * np.pi * 17 * t(d))) ** 3 * np.sin(np.pi * t(d) / d))
def thunder(d=3.2): u = t(d); return norm(noise(d, 28, 170) * (1 - np.exp(-u / .22)) * np.exp(-u / 1.0) * (1 + .6 * np.interp(u, np.linspace(0, d, 24), _r.uniform(-1, 1, 24))))


def sea(d=16.0):                                 # ocean waves crashing against the cliff below
    u = t(d); swell = .55 + .45 * np.sin(2 * np.pi * u / 4.2 - .4) ** 2
    foam = band(_r.standard_normal(len(u)), 420, 3200) * swell * .45
    deep = band(_r.standard_normal(len(u)), 40, 260) * (.65 + .35 * np.sin(2 * np.pi * u / 5.4))
    env = np.minimum(1.0, u / .15) * np.minimum(1.0, (d - u) / .20)
    return norm((deep + foam) * env)


def wind(d=16.0):                                # cliff wind gusting past the open church arch
    u = t(d); g = .45 + .55 * np.interp(u, np.linspace(0, d, max(8, int(d * 1.4))), _r.uniform(.2, 1.0, max(8, int(d * 1.4))))
    w1 = band(_r.standard_normal(len(u)), 180, 950) * g
    w2 = band(_r.standard_normal(len(u)), 650, 2100) * (g ** 1.6) * .4
    env = np.minimum(1.0, u / .15) * np.minimum(1.0, (d - u) / .20)
    return norm((w1 + w2) * env)


def bell(d=2.8):                                 # heavy stone-steeple church bell
    u = t(d)
    x = ring(d, [196, 294, 392, 588, 784, 1176], [2.2, 1.6, 1.1, 0.7, 0.45, 0.22], [1.0, 0.85, 0.65, 0.45, 0.28, 0.14])
    return norm(x * np.minimum(1.0, u / 0.005) * np.minimum(1.0, (d - u) / 0.04))


def shadow(d=1.1):                               # our shadow sound: air drawn in, then a deep soft bow
    u = t(d); a = noise(d, 90, 900) * (u / d) ** 2.4 * (u < d * .86)
    return norm(.6 * a + .8 * sum(np.sin(2 * np.pi * f * u * (1 - .05 * u / d)) / (i + 1) for i, f in enumerate((73.4, 110, 146.8, 155.6))) * np.sin(np.pi * u / d) ** 2)


def strike(d=1.6):                               # grandfather clock chime strike (2ms fade-in prevents sample-0 click)
    x = ring(d, [220, 440, 659, 880, 1318], [1.1, 0.75, 0.45, 0.28, 0.14], [1.0, 0.7, 0.45, 0.3, 0.15])
    u = t(d)
    return norm(x * np.minimum(1.0, u / 0.004) * np.minimum(1.0, (d - u) / 0.02))


def pluck(freq, d=1.1, bright=.45):              # plucked string (pizzicato)
    n = int(SR / freq); b = band(_r.uniform(-1, 1, max(n, 64)), 40, 1200 + 5200 * bright)[:n]; out = np.zeros(int(d * SR)); prev = 0.0
    out[:n] = b
    for i in range(n, len(out), n):              # one whole period at a time: fast
        s = out[i - n:i]; w = .5 * (s + np.concatenate(([prev], s[:-1]))) * .992; prev = s[-1]; m = min(n, len(out) - i); out[i:i + m] = w[:m]
    x = t(d); return norm((out + .5 * np.sin(2 * np.pi * freq * x) * np.exp(-x / .16)) * np.exp(-x / .42) * np.minimum(1, x / .002))


NOTE = {n: 440 * 2 ** ((i - 9) / 12) for i, n in enumerate("C C# D D# E F F# G G# A A# B".split())}
def note(s): return NOTE[s[:-1]] * 2 ** (int(s[-1]) - 4)


def air(d):                                      # a quiet room nobody speaks in: soft, dark, slowly breathing. Never zero, or the film sounds like a file with holes
    u = t(d); x = band(_r.standard_normal(len(u)), 60, 420) + .12 * band(_r.standard_normal(len(u)), 400, 2600)
    return x / (np.sqrt((x ** 2).mean()) + 1e-9) * (1 + .18 * np.sin(2 * np.pi * u / 5.3 + _r.uniform(0, 6)))


def room(x, wet=.12, size=.32):                  # a small wooden room around the sound
    n = int(size * SR); h = np.stack([band(_r.standard_normal(n), 180, 4200) * np.exp(-np.arange(n) / (n * .24)) for _ in range(2)], 1)
    h /= np.sqrt((h ** 2).sum(0)); x = x if x.ndim == 2 else np.stack([x, x], 1); m = len(x) + n
    return x + wet * np.fft.irfft(np.fft.rfft(x, m, axis=0) * np.fft.rfft(h, m, axis=0), m, axis=0)[:len(x)]


def splash(d=1.3):                               # a body falls into the sea: a deep thump, then water that comes down again
    u = t(d)
    return norm(1.3 * noise(d, 40, 190) * np.exp(-u / .09) + noise(d, 300, 5200) * (1 - np.exp(-u / .03)) * np.exp(-u / .26) + .35 * noise(d, 1500, 7000) * np.exp(-((u - .55) / .22) ** 2))


def heartbeat(d=1.1, bpm=68.0):                  # warm muffled lub-dub cardiac thump inside the body
    u = t(d); dt = 0.25 * (60.0 / bpm)
    lub = (np.sin(2 * np.pi * (56 - 14 * np.minimum(1, u / .18)) * u) + .45 * np.sin(2 * np.pi * 104 * u)) * np.exp(-u / .075) * np.minimum(1, u / .008)
    u2 = np.maximum(0, u - dt); m = u >= dt
    dub = m * (np.sin(2 * np.pi * (68 - 18 * np.minimum(1, u2 / .15)) * u2) + .35 * np.sin(2 * np.pi * 124 * u2)) * np.exp(-u2 / .055) * np.minimum(1, u2 / .006)
    body = band(lub + .78 * dub, 28, 220)
    return norm(body * np.minimum(1, (d - u) / .04))


def bloodflow(d=20.0, bpm=68.0):                 # deep rhythmic vascular current bed pulsing softly with the heartbeat
    u = t(d); per = 60.0 / bpm; ph = (u % per) / per
    pulse = .45 + .55 * np.exp(-((ph - .14) / .09) ** 2) + .32 * np.exp(-((ph - .38) / .08) ** 2)
    deep = band(_r.standard_normal(len(u)), 42, 240) * pulse
    mid = band(_r.standard_normal(len(u)), 220, 950) * (.35 + .30 * pulse)
    bed = deep + .22 * mid
    for k in range(int(d / per) + 1):
        i = int(k * per * SR)
        if i < len(bed):
            hb = heartbeat(min(.95, d - k * per), bpm) * .85
            bed[i:i + len(hb)] += hb[:len(bed) - i]
    env = np.minimum(1.0, u / .25) * np.minimum(1.0, (d - u) / .65)
    return norm(bed * env)


def bio_tear(d=.95):                             # elastic vessel wall rift + tiny chemical spark crackle
    u = t(d)
    rip = band(_r.standard_normal(len(u)), 120, 1400) * np.sin(np.pi * np.minimum(1, u / .55)) ** 1.3 * (1 - np.exp(-u / .04))
    sub = np.sin(2 * np.pi * (88 - 32 * u / d) * u) * np.exp(-u / .22)
    fizz = np.zeros(len(u))
    for a in _r.uniform(.08, d - .06, 18):
        g = noise(.022, 2200, 9000) * np.exp(-t(.022) / .006) * _r.uniform(.25, .9)
        i = int(a * SR); fizz[i:i + len(g)] += g[:len(u) - i]
    return norm(.85 * rip + .75 * sub + .55 * fizz)


def fibrin_bloom(d=1.9):                         # glistening silk-like fibrin net bursting and settling in warm resonance
    u = t(d)
    swell = np.minimum(1, (u / .24) ** 1.6) * np.exp(-np.maximum(0, u - .24) / .85)
    chime = sum(g * np.sin(2 * np.pi * f * u + .2 * np.sin(2 * np.pi * 4.5 * u)) * np.exp(-u / k)
                for f, k, g in zip((261.6, 392.0, 523.3, 659.3, 784.0, 1046.5), (1.3, 1.1, .95, .8, .65, .45), (1, .75, .65, .5, .38, .22)))
    shimmer = band(_r.standard_normal(len(u)), 1800, 8200) * swell * .28
    whoosh = noise(d, 180, 1600) * np.exp(-u / .35) * np.minimum(1, u / .04) * .55
    return norm(chime * swell + shimmer + whoosh)
