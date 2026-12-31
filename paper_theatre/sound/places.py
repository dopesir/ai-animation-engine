"""Where are we, and what does one hear happen? Real recordings, free for everything. (31 December 2026)

    python paper_theatre/sound/places.py                      all places and all sounds
    python paper_theatre/sound/places.py hear NAME out.wav     listen to one place or piece of music (12 s) or one sound

In sound_scene.json:   "place": "tea_stall_night"            one of PLACES, or your own mixture: "place": [["market", 0.6], ["rain", 0.4]]
Moves the film somewhere else? "place": [{"from": "start", "is": "street_night"}, {"from": "3.start", "is": "room_day"}]
"track": "lofi_tea"        real music under the whole film. Or {"is": "lofi_tea", "gain": 1, "from": "2.start", "to": "5.end", "skip": 12}  (skip: begin inside the piece)
"cues": what one SEES happen is also heard, exactly then: {"on": "2.start", "plus": 0.1, "sfx": "pour", "gain": 0.3}
        a long sound cut to length: "args": [1.5]. The same sound twice takes another recording by itself. One certain take: "sfx": "cloth_2".

Why: somebody made a film with three little sounds and a wind nobody could hear, and said: no sounds, no place. The engine had let it through.
And why recordings: calculated pouring, coins and steps were heard by a stranger as a cartoon. A place under the voices, a hand, a door: real or not at all.
A sound that is not here: look for a free recording (public domain or CC0, note the source in assets/sounds/SOURCES.md) and put it into assets/sounds/NAME.ogg. Then it can be used by its name.
Few and right beats many: two to five sounds in ten seconds. A sound nobody can see the reason for disturbs. Put it between the words, not on them: a listener heard paper crackle over the punch line.
"""
import glob
import os
import subprocess
import sys

import numpy as np

import foley as F
from foley import SR

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOX = os.path.join(ROOT, "assets", "sounds")
KIND = (".wav", ".mp3", ".flac", ".ogg")
_turn, _kept = {}, {}
TUNES = os.path.join(ROOT, "assets", "music")
MUSIC = {"ambient_piano": "piano, no beat: the safest under a long voice", "contemplation": "floating, no melody", "calm_loop": "calm, short", "lofi_tea": "calm with a pulse, explaining", "lofi_chill_loop": "relaxed", "lofi_lobby": "waiting, gentle",
         "cozy_acoustic": "warm, friendly guitar", "emotional_piano_loop": "a personal story, an ending", "inspiring_orchestral": "sunrise, a big result", "tension_soft": "dark and quiet: something is wrong", "tension_22s": "a problem, a countdown",
         "energetic_22s": "happy and fast, a hook", "energetic_jazz_funk": "lively, a montage; not under much talking", "funky_house": "fast, advertising; not under much talking", "happy_clap_17s": "light, funny, clapping"}

LAYERS = {"crickets": "night insects", "night": "open land at night", "birds": "a wood by day", "stream": "a small river", "market": "a covered market, many people", "crowd": "a restaurant", "cars": "a road",
          "street": "a lively street", "town_night": "a town at night", "boiling": "water comes to the boil", "fire": "a fireplace", "room": "a quiet flat, windows closed", "wind": "wind", "rain": "summer rain", "rain_window": "rain on glass",
          "sea": "waves", "leaves": "wind in trees", "clock": "an old clock", "ship": "below deck", "station": "a train station", "keyboard": "somebody types", "corridor": "a hospital corridor", "machine": "a hall with machines", "frying": "something fries"}

# name: (what it is for, layers with their strength). One layer carries, the others are hardly noticed.
PLACES = {
    "tea_stall_night": ("a stall, a kiosk, a snack bar in the evening", (("town_night", 1), ("boiling", .3), ("crickets", .15))),
    "tea_stall_day": ("the same by day", (("street", 1), ("boiling", .3))),
    "street_day": ("a town by day", (("street", 1),)),
    "street_night": ("a town at night", (("town_night", 1),)),
    "road": ("beside a big road, in a taxi", (("cars", 1),)),
    "market": ("a bazaar, a fair, a big shop", (("market", 1),)),
    "restaurant": ("people eat and talk, a bar, a party", (("crowd", 1),)),
    "station": ("a train station, an airport", (("station", 1),)),
    "room_day": ("a flat, a school, a talk by day", (("room", 1), ("birds", .15))),
    "room_night": ("a bedroom, a secret, a wait", (("room", 1), ("clock", .3))),
    "office": ("an office, a police station, a counter", (("room", 1), ("keyboard", .35))),
    "kitchen": ("somebody cooks", (("room", .6), ("frying", .8), ("boiling", .4))),
    "forest": ("trees, a garden, a park", (("birds", 1), ("leaves", .4))),
    "river": ("a river, a bridge", (("stream", 1), ("birds", .2))),
    "field_night": ("a village, a camp, stars", (("crickets", 1), ("night", .4))),
    "campfire": ("a story by the fire", (("fire", 1), ("crickets", .3))),
    "sea_side": ("a beach, a harbour, a lighthouse", (("sea", 1), ("wind", .2))),
    "ship": ("inside a ship or a machine", (("ship", 1),)),
    "desert": ("a road into nothing, a mountain, a ruin", (("wind", 1),)),
    "rain_street": ("rain over a town", (("rain", 1), ("town_night", .4))),
    "rain_room": ("inside while it rains", (("rain_window", 1), ("clock", .2))),
    "hospital": ("a hospital, an office building", (("corridor", 1),)),
    "workshop": ("a factory, a laboratory, a workshop", (("machine", 1),)),
}
SAME = {"cafe": "restaurant", "bar": "restaurant", "steps": "steps_stone", "door": "door_close", "lid": "pot", "strike": "bell", "splash_big": "splash"}


def takes(name):
    """The recordings of a sound: NAME.ogg or NAME_1.ogg, NAME_2.ogg ..."""
    name = SAME.get(name, name)
    return sorted(f for f in glob.glob(os.path.join(BOX, name + ".*")) + glob.glob(os.path.join(BOX, name + "_[0-9].*")) if f.lower().endswith(KIND))


def read(f, ch=1):
    if (f, ch) not in _kept:
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True, stdin=subprocess.DEVNULL).stdout
        _kept[f, ch] = np.frombuffer(r, np.float32).astype(float).reshape(-1, ch)
    return _kept[f, ch]


def names(): return sorted({os.path.splitext(os.path.basename(f))[0].rstrip("0123456789").rstrip("_") for f in glob.glob(os.path.join(BOX, "*.*")) if f.lower().endswith(KIND)} - set(LAYERS))


def one(name, *args):
    """One sound by its name, the recording first; the next time another take."""
    T = takes(name)
    if T:
        k = _turn[name] = _turn.get(name, -1) + 1; x = read(T[k % len(T)])[:, 0]
        if args and isinstance(args[0], (int, float)) and args[0] * SR < len(x):
            x = x[:int(args[0] * SR)].copy(); r = min(len(x) // 3, int(.12 * SR)); x[-r:] *= np.linspace(1, 0, r)
        w = int(.08 * SR); e = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, "same")).max()           # equally loud for the ear, not equally high peaks: so gain .3 means the same for a tap and for pouring
        return np.tanh(x / (e + 1e-9) * .25)
    f = getattr(F, name, None)
    if f is None:
        sys.exit(f"no sound called \"{name}\". There are: {', '.join(names())}. Another one: a free recording (public domain or CC0) as assets/sounds/{name}.ogg")
    return f(*args)


def _layers(place):
    if isinstance(place, str):
        place = SAME.get(place, place)
        if place not in PLACES:
            sys.exit(f"no place called \"{place}\". There are: {', '.join(PLACES)}. Or your own mixture: [[\"market\", 0.5], [\"rain\", 0.4]] out of: {', '.join(LAYERS)}")
        return PLACES[place][1]
    return place


def _long(x, n):
    """A recording as long as the scene: laid over itself softly, the seam is not heard."""
    k = min(int(1.5 * SR), len(x) // 4); a = np.linspace(0, 1, k)[:, None]; y = x
    while len(y) < n:
        y = np.concatenate([y[:-k], y[-k:] * np.sqrt(1 - a) + x[:k] * np.sqrt(a), x[k:]])
    return y[:n]


def bed(place, d):
    """The sound of a place, in stereo, loudness 1 (root mean square)."""
    n = int(d * SR); out = np.zeros((n, 2))
    for name, g in _layers(place):
        T = takes(name)
        if not T:
            sys.exit(f"the recording of \"{name}\" is not there (assets/sounds). There are: {', '.join(LAYERS)}")
        x = _long(read(T[0], 2), n); out += x / (np.sqrt((x ** 2).mean()) + 1e-9) * g
    return out / (np.sqrt((out ** 2).mean()) + 1e-9) if out.any() else out


def beds(scene, total, when):
    """-> the whole background of a film. One place, or several with a soft change between them."""
    p = scene.get("place"); n = int(total * SR); out = np.zeros((n, 2))
    if not p:
        return out
    parts = p if isinstance(p, list) and isinstance(p[0], dict) else [{"from": "start", "is": p}]
    at = [0.0 if x["from"] == "start" else when({"on": x["from"], "plus": x.get("plus", 0)}) for x in parts] + [total]
    for x, a, b in zip(parts, at, at[1:]):
        a, b = max(0, a - .25), min(total, b + .25); y = bed(x["is"], b - a) * x.get("gain", 1); k = min(int(.5 * SR), len(y) // 2); w = np.ones(len(y))
        if a > 0:
            w[:k] = np.linspace(0, 1, k)
        if b < total:
            w[-k:] *= np.linspace(1, 0, k)
        i = int(a * SR); m = min(len(y), n - i); out[i:i + m] += (y * w[:, None])[:m]
    return out


def tune(scene, total, when):
    """A real piece of music under the film, loudness 1. Loops softly, comes and goes softly."""
    q = scene.get("track"); n = int(total * SR); out = np.zeros((n, 2))
    if not q:
        return out
    q = {"is": q} if isinstance(q, str) else q; f = [f for f in glob.glob(os.path.join(TUNES, q["is"] + ".*")) if f.lower().endswith(KIND)]
    if not f:
        sys.exit(f"no music called \"{q['is']}\". There is: {', '.join(MUSIC)}. Another piece: free for everything (CC0), as assets/music/NAME.ogg, with its source in assets/music/SOURCES.md")
    at = lambda k, usual: usual if q.get(k, "start" if k == "from" else "end") in ("start", "end") else when({"on": q[k]})
    a, b = int(at("from", 0) * SR), min(n, int(at("to", total) * SR)); x = read(f[0], 2)[int(q.get("skip", 0) * SR):]
    if b - a < SR or len(x) < 3 * SR:
        sys.exit("\"track\": less than a second is left of the music. Look at from, to and skip")
    x = _long(x, b - a).copy(); x /= np.sqrt((x ** 2).mean()) + 1e-9
    i, o = min(len(x) // 4, int((.05 if a == 0 else .6) * SR)), min(len(x) // 3, int(1.2 * SR)); x[:i] *= np.linspace(0, 1, i)[:, None]; x[-o:] *= np.cos(np.linspace(0, np.pi / 2, o))[:, None]
    out[a:b] = x * q.get("gain", 1); return out


LONG = 5.0                                       # seconds without a single sound that happens


def thin(scene, cues, notes, total):
    """What is missing. An empty list = the film has a place and things that happen."""
    if scene.get("quiet_on_purpose"):
        return []
    long_ones = {*LAYERS, "bloodflow"}; bad = []
    if not (any(scene.get(k) for k in ("place", "track", "rain", "sea", "wind")) or any(c["sfx"] in long_ones for c in cues)):
        bad.append("no place: one hears only voices in an empty room. Add \"place\" (a film that only explains may have a \"track\" instead)")
    at = sorted([0.0, *[c["t"] for c in cues if c["sfx"] not in long_ones], *notes, total]); gap, a = max((b - a, a) for a, b in zip(at, at[1:]))
    if gap > LONG:
        bad.append(f"nothing is heard happening for {gap:.1f} s from second {a:.1f}: which hand, foot, door, cup, cloth moves there? Give it its sound")
    return bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace"); a = sys.argv[1:]
    if a[:1] == ["hear"] and len(a) == 3:
        from scipy.io import wavfile
        x = tune({"track": a[1]}, 12, None) * .12 if a[1] in MUSIC else bed(a[1], 12) * .12 if a[1] in PLACES else bed([[a[1], 1]], 12) * .12 if a[1] in LAYERS else np.stack([one(a[1])] * 2, 1) * .6
        wavfile.write(a[2], SR, np.clip(x, -1, 1).astype(np.float32)); print(a[2]); sys.exit()
    print("PLACES (\"place\": NAME)\n" + "\n".join(f"  {n:<16} {w}" for n, (w, _) in PLACES.items()))
    print("\nLAYERS for your own mixture\n  " + "; ".join(f"{n} ({w})" for n, w in LAYERS.items()))
    print("\nMUSIC (\"track\": NAME), real pieces, free for everything\n" + "\n".join(f"  {n:<22} {w}" for n, w in MUSIC.items()))
    print("\nSOUNDS THAT HAPPEN (\"sfx\": NAME), all recorded\n  " + ", ".join(f"{n} ({len(takes(n))})" if len(takes(n)) > 1 else n for n in names()))
