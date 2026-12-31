"""THE PROOF: is this film going to be good? A few samples answer it in minutes, before the whole film is rendered. (29 December 2026)

    make.py proof FOLDER        one sample for every 12 seconds, never fewer than four (2 minutes = 10): first, last, the rest out of the middle, in full quality; every one has to pass
    make.py proof FOLDER one [SECOND]   ONE picture first (a new style from reference pictures): build only this one until it stands beside the reference, then the other places
Without a passed proof `film FOLDER` does not start (`film FOLDER 720`, the quick test, always does).

What it asks, cheapest first; it stops at the first stage that fails, so a bad idea costs seconds:
    1 build    corners on round shapes and copies stuck through each other, measured on the shapes themselves; heads cut off or covered (nothing is rendered)
    2 picture  is a sample too black, too burnt out or too empty against the reference; does anything move from one picture to the next
    3 eyes     somebody who did not make it sees samples and reference pictures MIXED, without knowing which is which, and gives points
Why eyes: on 29 December `beside` gave the reel's own pictures distances of .36 to 1.24 and ours .33 to .88. A number sees colour and light; it does not see whether something looks real.
The program picks the seconds, not you, and the two in the middle change with every round: repairing the samples does not repair a film.

A version that is clearly too weak is DROPPED, not patched: more than DROP points behind the reference, or a round that brought nothing. Then the scene goes to FOLDER/versions with its marks,
and the next one is built new: other place, other camera, other light, other way of building. Only the story, the voices and the style card stay. A dropped version with a few changed numbers is refused.
"""
import difflib
import glob
import hashlib
import json
import math
import os
import random
import re
import shutil
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); ROUNDS, TRIES = 5, 8
EVERY, DROP, GAIN = 12, 1.5, .3; SHIFT = (0, -.30, .30, -.15, .15)               # seconds for one sample; points behind the reference; points a round has to bring
POINTS = {"real": "do you believe the material (wet, soft, hard, woven ...), or does it look like plastic, wire or a computer shape", "light": "light, glow and colours: rich and right, or flat, muddy, burnt out",
          "full": "depth and fullness: something near, something in the middle, something far; no dead area that looks forgotten", "clean": "clean shapes: no corners on round things, nothing cut off, floating, stuck through something else or unfinished",
          "stop": "would you stop scrolling for this picture"}
FLOOR = 5                                                                       # never good enough below this, however weak the reference is
# The mark comes from the reference, judged by the same eyes in the same minute. 29 December: a reel with 162,000 likes got 5.7, ours 2.9. A fixed 7 would never let anything through, a fixed 5 would let nearly everything through.


def key(folder):
    """The same scene, the same proof. Every change of the scene or of the engine's own building files needs a new one."""
    h = hashlib.sha1()
    for f in [os.path.join(folder, n) for n in ("scene.py", "style.json", "snd/timeline.json")] + sorted(f for f in glob.glob(os.path.join(HERE, "*.py")) if os.path.basename(f) not in ("make.py", "learn.py", "proof.py", "worlds.py", "worlds_test.py")):
        if os.path.exists(f):
            h.update(open(f, "rb").read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def seconds(total, rnd, pps=12):
    """First, last, and the middles shifted a little in every round."""
    n = max(8, int(round(total * pps))); k = min(20, max(4, math.ceil(total / EVERY - .01))); w = SHIFT[rnd % len(SHIFT)]
    return [i / pps for i in (0, *(round(n * (m + w) / (k - 1)) for m in range(1, k - 1)), n - 4)]


def reference(folder):
    """The pictures it has to stand up to: those of the person, otherwise the finished example of the style."""
    r = sorted(glob.glob(os.path.join(folder, "reference", "*.*")))
    if r:
        return r if len(r) < 7 else [r[round(i * (len(r) - 1) / 5)] for i in range(6)]          # six out of the WHOLE film, not the first six: those were all red cells
    s = json.load(open(os.path.join(folder, "style.json"), encoding="utf-8"))["style"]
    return sorted(glob.glob(os.path.join(HERE, "examples", (f"{int(s):02d}" if str(s).isdigit() else str(s)) + "_*.jpg")))


def numbers(p):
    """Only what a number can really see. Without the strip where the words stand."""
    im = Image.open(p).convert("L"); w, h = im.size; y = np.asarray(im.crop((0, int(h * .08), w, int(h * .68))).resize((270, 288), Image.LANCZOS), np.float32) / 2.55
    b = 18; B = y.reshape(288 // b, b, 270 // b, b).swapaxes(1, 2).reshape(-1, b * b); return {"black": float((y < 7).mean() * 100), "burnt": float((y > 97).mean() * 100), "empty": float((B.std(1) < 1.0).mean() * 100)}


SAY = {"black": "of the picture is black, the darkest reference has {r:.0f} %: put something there (a wall that catches light, a far layer, haze) or light it", "burnt": "is burnt out to white, the brightest reference has {r:.0f} %: lower that lamp or glow",
       "empty": "is flat and empty, the emptiest reference has {r:.0f} %: a second layer behind, something near the lens in front, structure on the wall"}


def against(samples, ref):
    R = [numbers(p) for p in ref]; bad = []
    for n, p in samples:
        for k, v in numbers(p).items():
            r = max((x[k] for x in R), default=100)
            if v > r * 1.25 + 8:
                bad.append(f"{n}: {v:.0f} % {SAY[k].format(r=r)}")
    return bad


def tint(p):
    """The main colour of a picture: its hue in degrees, weighted by how strong the colour is, and that colour as #rrggbb."""
    im = Image.open(p).convert("RGB"); w, h = im.size; a = np.asarray(im.crop((0, int(h * .08), w, int(h * .68))).resize((90, 96), Image.BOX), np.float32).reshape(-1, 3) / 255
    top, low = a.max(1), a.min(1); d = top - low; q = np.maximum(d, 1e-6); R, G, B = a.T; hue = 60 * np.where(top == R, (G - B) / q % 6, np.where(top == G, (B - R) / q + 2, (R - G) / q + 4)); k = d * (top > .12)
    if k.sum() < 30:
        return None                                                             # nearly grey: no main colour to speak of
    around = lambda x: (hue - x + 180) % 360 - 180
    m = float(np.degrees(np.angle((k * np.exp(1j * np.radians(hue))).sum()))) % 360; o = np.argsort(around(m)); c = np.cumsum(k[o]); m = (m + float(around(m)[o][np.searchsorted(c, c[-1] / 2)])) % 360
    near = (np.abs(around(m)) < 8) * k; rgb = (a * near[:, None]).sum(0) / max(near.sum(), 1e-6); return m, "#%02x%02x%02x" % tuple(int(x * 255) for x in rgb)


def colour(samples, ref):
    """A hint, never a stop: a reference that keeps to one colour, and a film that keeps to another one."""
    far = lambda a, b: abs((a - b + 180) % 360 - 180); O, R = ([x for x in map(tint, q) if x] for q in ([p for _, p in samples], ref))
    if len(R) < 3 or not O:
        return None
    mid = lambda X: min(X, key=lambda x: sum(far(x[0], y[0]) for y in X)); r, o = mid(R), mid(O)
    if far(r[0], o[0]) < 8 or sum(far(x[0], r[0]) < 6 for x in R) * 2 <= len(R):
        return None
    return f"the main colour is off in the whole film: ours is {o[1]} (hue {o[0]:.0f}), the reference is {r[1]} (hue {r[0]:.0f}). Change the walls, the haze and the lamps, not only the things in front"


def painted(folder):
    """A hint: materials whose outline is painted bright (Layer Weight or Fresnel into Emission). Four versions of one film looked like an X-ray because of it, and every judge only said "plastic"."""
    try:
        with open(os.path.join(folder, "scene.py"), encoding="utf-8") as f:
            blocks = re.split(r"(?m)^(?=def )", f.read())
    except OSError:
        return None
    bad = [m.group(1) for t in blocks if (m := re.match(r"def (\w+)", t)) and re.search(r"LayerWeight|Fresnel", t) and "Emission" in t]
    return f"{', '.join(bad[:6])}: the outline is painted bright (Layer Weight or Fresnel into Emission). That reads as X-ray or plastic. Take it out and put a real lamp BEHIND the things: living.py" if bad else None


def moves(pairs):
    """Two neighbour pictures: a twelfth of a second apart something must have changed."""
    out = []; S = lambda p: np.asarray(Image.open(p).convert("L").resize((270, 480), Image.BOX), np.float32)
    for n, a, b in pairs:
        if (np.abs(S(a) - S(b)) > 2.5).mean() < .01:
            out.append(f"{n}: nothing moves from this picture to the next. Let the camera travel, things drift, light breathe")
    return out


def question(folder, samples, ref, k, turn=1):
    """Mixed and nameless, all the same size, so that nobody can tell from file or sharpness who made what."""
    n_ = "" if turn == 1 else str(turn); k = k if turn == 1 else f"{k}, eyes {turn}"; box = os.path.join(folder, "proof", "mixed" + n_); shutil.rmtree(box, ignore_errors=True); os.makedirs(box); r = random.Random(k); L = [(p, "ref") for p in ref] + [(p, n) for n, p in samples]; r.shuffle(L); who = {}
    w = min([1080] + [Image.open(p).width for p, _ in L])
    for c, (p, n) in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", L):
        im = Image.open(p).convert("RGB"); im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(os.path.join(box, c + ".jpg"), quality=93); who[c] = n
    ans = os.path.join(folder, "proof", f"answer{n_}.json")
    return who, ans, (f"Look at the pictures {', '.join(c + '.jpg' for c in who)} in the folder {box}, each one alone and big. They come from several films by several makers. Read nothing else in that folder or beside it. "
                      "You are a strict art director with a trained eye for 3D films. Ignore all words written in the pictures. Do not guess who made what; judge only what you see. 5 = ordinary, 7 = professional, 9 = you would show it to a colleague. Use the whole scale. "
                      "For every picture give 1 to 10 for: " + "; ".join(f'"{a}" ({b})' for a, b in POINTS.items()) + '; and "weakest" (the one thing that spoils it most, and where in the picture). '
                      f'(Question {k}.) Write only this JSON to {ans}: {{"A": {{"real": 0, "light": 0, "full": 0, "clean": 0, "stop": 0, "weakest": "..."}}, "B": ...}}')


def verdict(a, who):
    """Points -> what is not good enough. A picture without points is never a yes."""
    m, bad = {}, []
    for c, n in who.items():
        try:
            m[c] = sum(float(a[c][q]) for q in POINTS) / len(POINTS)
        except (KeyError, TypeError, ValueError):
            return [f"the answer has no points for picture {c}: ask again"], {}
    R, O = [m[c] for c in who if who[c] == "ref"], {who[c]: m[c] for c in who if who[c] != "ref"}; W = {who[c]: a[c] for c in who if who[c] != "ref"}
    o = sum(O.values()) / len(O); r = sum(R) / len(R) if R else None; need = max(FLOOR, r - 1) if R else 7
    for n, v in O.items():
        low = min(POINTS, key=lambda q: float(W[n][q]))
        if v < need or float(W[n][low]) < need - 1.5:
            bad.append(f"{n}: {v:.1f} of 10 (needs {need:.1f}), weakest in \"{low}\" ({float(W[n][low]):g}): {W[n].get('weakest', '')}")
    if R and o < r:
        n = min(O, key=O.get); bad.append(f"all together {o:.1f}, the reference gets {r:.1f} from the same eyes. Begin with {n}: {W[n].get('weakest', '')}")
    return bad, {"ours": round(o, 2), "reference": r and round(r, 2), "each": {n: round(v, 1) for n, v in O.items()}}


def together(A):
    """Several pairs of eyes -> one answer: our pictures get the average, all marks of the reference count. A: [(answer, who)]"""
    a, who, own = {}, {}, {}
    for i, (x, w) in enumerate(A):
        for c, n in w.items():
            if n == "ref":
                a[f"{c}{i}"] = x[c]; who[f"{c}{i}"] = "ref"
            else:
                own.setdefault(n, []).append(x[c])
    for n, L in own.items():
        L = sorted(L, key=lambda v: sum(float(v[q]) for q in POINTS)); a[n] = {q: sum(float(v[q]) for v in L) / len(L) for q in POINTS} | {"weakest": " / other eyes: ".join(str(v.get("weakest", "")) for v in L)}; who[n] = n
    return a, who


def eyes(folder, S, ref, k, title):
    """One pair of eyes is not steady: the same two reel pictures got 4.8 and forty minutes later 7.7 (30 December). A no stays a no; a yes counts only when a second pair, that knows nothing of the first, agrees: the average of both must pass.
    -> (answer, who, faults, points) or None: nobody has answered yet"""
    A = []
    for turn in (1, 2):
        who, ans, text = question(folder, S, ref, k, turn); a = ask()(os.path.basename(folder), title, text, ans)
        if a is None:
            if turn == 2:
                print("The first eyes say yes. That counts only when a second pair, who knows nothing of it, sees the same.")
            return None
        bad, pts = verdict(a, who)
        if not pts:
            return a, who, bad, pts
        A.append((a, who))
        if bad:
            break
    a, who = together(A); bad, pts = verdict(a, who); pts["eyes"] = len(A); return a, who, bad, pts


def ask():
    sys.path.insert(0, os.path.dirname(HERE))
    try:
        from ask_llm import ask as f
    except ImportError:
        from fresh_review import ask as f
    return f


def book(folder):
    p = os.path.join(folder, "proof.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"rounds": []}


def write(folder, b):
    json.dump(b, open(os.path.join(folder, "proof.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def one(folder, sec=1.0):
    """One picture instead of a film. On 29 December three versions with six places each were built and dropped (2.9, 2.6 ...) for faults that all showed in the first picture: the material, the light, the crowd."""
    import make
    fine = make.speed(folder); T, k, b = make.timeline(folder), key(folder), book(folder); look = make.style(folder).get("look"); L = b.setdefault("one", []); last = L[-1] if L and L[-1]["key"] == k and L[-1]["second"] == sec else None
    if last is None:
        name = f"one_{k}_{sec:.1f}"; last = {"key": k, "second": sec}; out = os.path.join(folder, "proof", "one"); p = os.path.join(out, name + ".png")
        if not os.path.exists(p):
            shutil.rmtree(out, ignore_errors=True); os.makedirs(out); make.run(folder, "film", [(name, sec)], out, 100, fine); make.finish(os.path.join(out, name + (".exr" if look else ".png")), p, look, make.pencil_done(sec, T))
        S = [("this picture", p)]; ref = reference(folder); sheet(folder, S, ref)
        bad = against(S, ref); hint = " | ".join(x for x in (colour(S, ref), painted(folder)) if x) or None; seen = eyes(folder, S, ref, f"{k}-{sec:.1f}", "Strict eyes for one picture")
        if seen is None:
            print("proof one: nobody has judged the picture yet, so it is NOT passed."); return False
        _, _, more, pts = seen; bad += [x for x in more if not x.startswith("all together")]; last.update(passed=not bad, faults=bad, points=pts, hint=hint); L.append(last); write(folder, b)
    return tell_one(L)


def tell_one(L):
    r = L[-1]; P_ = [x["points"].get("ours") for x in L if x.get("points")]
    print("proof, ONE picture: " + ("PASSED" if r["passed"] else "NOT YET") + f"   ours {r['points'].get('ours')}, reference {r['points'].get('reference')}; all tries: {P_}")
    for x in r["faults"] + ([f"look at this too: {r['hint']}"] if r.get("hint") else []):
        print("  -", x)
    if r["passed"]:
        print("Now the other places, out of the SAME materials, lamps and crowds: put them into functions and use them again. Then `stills`, `proof`.")
    elif len(P_) > 2 and max(P_[-2:]) < max(P_[:-2]) + GAIN:
        print("The last two tries brought nothing. Do not turn the same numbers again: make the weakest thing in ANOTHER way (other shape, other material, other lamp), look for how others make it, or begin the picture new.")
    else:
        print("Build nothing else yet. Repair the worst of these in this one picture, then `proof FOLDER one` again.")
    if not r["passed"]:
        print("The way to do it better: shared/master_judge.py FOLDER. Ask it before you build again, do what stands under DO FIRST and keep the rest as it is.")
    return r["passed"]


def wait_for_one(folder, b):
    """A new style from pictures: first one picture that is good enough. After TRIES honest tries the way is open, the eyes of `proof` decide then."""
    # The NEWEST picture counts: on 29 December an old pass kept the way open for a rebuilt picture that had failed twice.
    L = [x for x in b.get("one", []) if "passed" in x]; fails = next((i for i, x in enumerate(reversed(L)) if x["passed"]), len(L))
    return bool(glob.glob(os.path.join(folder, "reference", "*.*"))) and not (L and L[-1].get("passed")) and fails < TRIES


def proof(folder):
    import make
    fine = make.speed(folder); PPS = make.PPS; T, k, b = make.timeline(folder), key(folder), book(folder); look = make.style(folder).get("look"); last = b["rounds"][-1] if b["rounds"] else {}
    if last.get("key") == k and "passed" in last:
        print("the scene has not changed since this proof:"); return tell(last)
    if wait_for_one(folder, b):
        print(f"First ONE picture: make.py proof {folder} one 1.0\nBuild only what this second shows and bring it up to the reference (tries so far: {len(b.get('one', []))}). Six weak places cost six times as much as one."); return False
    if last.get("key") != k:
        same = too_near(folder, b)
        if same:
            print(f"This is still the dropped version {same[0]} ({same[1]:.0%} of the lines are the same). Small changes did not help it. Build the scene new: other place, other camera, other light, other way of making the things."); return False
        last = {"key": k, "seconds": seconds(T["duration_s"], len(b["rounds"]), PPS)}; b["rounds"].append(last); write(folder, b)
    ts = last["seconds"]; names = ["first", *(f"middle {i}" for i in range(1, len(ts) - 1)), "last"]; out = os.path.join(folder, "proof", k); sys.path.insert(0, HERE)

    def end(stage, bad, **more):
        last.update(stage=stage, passed=not bad, faults=bad, **more); write(folder, b); return tell(last)

    def there(q):
        return os.path.exists(os.path.join(out, q + ".png"))
    if not all(there(f"{i}{s}") for i in range(len(ts)) for s in "ab"):
        n = int(round(T["duration_s"] * PPS)); step = max(1, n // 24); rows = make.run(folder, "proof", [(f"{i:04d}", i / PPS) for i in range(0, n, step)], os.path.join(folder, "check"), 50, 1)
        bad = sorted({x for r in rows.values() for x in r["bad"]}); worst = {}
        for r in rows.values():
            for c in r.get("corners", []):
                if c["px"] > worst.get(c["name"], {"px": 0})["px"]:
                    worst[c["name"]] = c | {"t": r["t"]}
        bad += [f"\"{c['name']}\" is meant to be round but shows corners ({c['px']:.1f} pixels off, at {c['t']:.1f} s): more faces, a subdivision modifier, or further from the lens" for c in sorted(worst.values(), key=lambda c: -c["px"])[:6]]
        st = max((r for r in rows.values()), key=lambda r: sum(int(x.split()[0]) for x in r.get("stuck", [])), default={})
        bad += [f"at {st['t']:.1f} s: {x}" for x in st.get("stuck", [])]
        if bad:
            return end("1 build", bad)
        shutil.rmtree(os.path.join(folder, "proof"), ignore_errors=True); os.makedirs(out); t0 = time.time()
        make.run(folder, "film", [(f"{i}{s}", t + d) for i, t in enumerate(ts) for s, d in (("a", 0), ("b", 1 / PPS))], out, 100, fine)
        for i, t in enumerate(ts):
            for s in "ab":
                make.finish(os.path.join(out, f"{i}{s}" + (".exr" if look else ".png")), os.path.join(out, f"{i}{s}.png"), look, make.pencil_done(t, T))
        last["film_minutes"] = round((time.time() - t0) / (2 * len(ts)) * n / 60); write(folder, b)
    S = [(f"{n} ({t:.1f} s)", os.path.join(out, f"{i}a.png")) for i, (n, t) in enumerate(zip(names, ts))]; ref = reference(folder); sheet(folder, S, ref)
    last["hint"] = " | ".join(x for x in (colour(S, ref), painted(folder)) if x) or None; bad = against(S, ref) + ([] if look else moves([(n, p, p.replace("a.png", "b.png")) for n, p in S]))
    if bad:
        return end("2 picture", bad)
    seen = eyes(folder, S, ref, k, "Strict eyes for mixed pictures")
    if seen is None:
        print("proof: nobody has judged the samples yet, so it is NOT passed."); return False
    a, who, bad, pts = seen
    if bad:
        drop(folder, b, last, pts)
    return end("3 eyes", bad, points=pts, answer={who[c]: a.get(c) for c in who if who[c] != "ref"})


def drop(folder, b, last, pts):
    """Leave it and start new, instead of polishing something weak."""
    if not pts:
        return
    cut = max((i + 1 for i, x in enumerate(b["rounds"][:-1]) if x.get("dropped")), default=0); old = [x["points"]["ours"] for x in b["rounds"][cut:-1] if x.get("points")]; goal = pts["reference"] or 7
    far = pts["ours"] < goal - DROP; stuck = old and pts["ours"] < goal - .5 and pts["ours"] < max(old) + GAIN                          # close to the goal a small step is a step
    if far or stuck:
        v = os.path.join(folder, "versions"); os.makedirs(v, exist_ok=True); name = f"v{len(glob.glob(v + '/v*.py')) + 1}_{pts['ours']:.1f}.py"; shutil.copy(os.path.join(folder, "scene.py"), os.path.join(v, name))
        last["dropped"] = name; last["why"] = f"{pts['ours']} against {goal} needed" if far else f"this round brought nothing: {pts['ours']}, best so far {max(old)}"


def too_near(folder, b):
    """Is the new scene only a dropped one with other numbers?"""
    lines = lambda f: [q.strip() for q in open(f, encoding="utf-8") if q.strip()]; B = lines(os.path.join(folder, "scene.py")); R = []
    for d in {x["dropped"] for x in b["rounds"] if x.get("dropped")}:
        p = os.path.join(folder, "versions", d)
        if os.path.exists(p):
            R.append((d, difflib.SequenceMatcher(None, lines(p), B, autojunk=False).ratio()))
    r = max(R, key=lambda x: x[1], default=None); return r if r and r[1] > .6 else None


def sheet(folder, S, ref):
    h = 960; row = [Image.open(p).convert("RGB") for p in ref[:2]] + [Image.open(p).convert("RGB") for _, p in S]; row = [i.resize((round(i.width * h / i.height), h), Image.LANCZOS) for i in row]; im = Image.new("RGB", (sum(i.width + 8 for i in row) + 30, h), "#101010"); x = 0
    for n, i in enumerate(row):
        x += 30 if n == min(2, len(ref)) else 0; im.paste(i, (x, 0)); x += i.width + 8
    im.save(os.path.join(folder, "proof.jpg"), quality=92); print("LOOK at", os.path.join(folder, "proof.jpg"), "(left: the reference, right: our samples from first to last)")


def tell(r):
    print(f"proof, stage {r['stage']}: " + ("PASSED" if r["passed"] else "NOT YET") + (f"   points: ours {r['points'].get('ours')}, reference {r['points'].get('reference')}, {r['points'].get('each')}" if r.get("points") else "") + (f"   the whole film would take about {r['film_minutes']} minutes" if r.get("film_minutes") else ""))
    for x in r["faults"]:
        print("  -", x)
    if r.get("hint"):
        print("  - look at this too:", r["hint"])
    if r.get("dropped"):
        print(f"DROPPED ({r['why']}). Leave this version, do not repair it and do not render it. It lies in versions/{r['dropped']}. Now build scene.py NEW with what you learned from the points above; story, voices and STYLE_CARD.md stay. Then `stills`, `proof`.")
    elif not r["passed"]:
        print("Do not render the film. Repair these, everywhere in the film and not only in these samples, then `proof` again.")
    return r["passed"]


def may_film(folder):
    """film asks this. After ROUNDS honest rounds it lets the film through, but the film carries the mark: the person decides, not we."""
    b = book(folder); r = b["rounds"][-1] if b["rounds"] else {}
    if r.get("key") == key(folder) and r.get("passed"):
        return True
    tried = sum(1 for x in b["rounds"] if x.get("passed") is False and x.get("stage", "")[:1] in "23")
    if r.get("dropped"):
        sys.exit(f"This version was dropped ({r['why']}): it is not filmed, however many rounds there were. " + ("Five versions are enough: STOP, show proof.jpg and the points, say what you cannot make, and ask how to go on." if sum(1 for x in b["rounds"] if x.get("dropped")) >= ROUNDS else "Build the next one."))
    if tried >= ROUNDS and r.get("key") == key(folder) and "passed" in r:
        print(f"The proof has not passed in {tried} rounds. The film is made, but SAY SO when you show it:"); tell(r); return True
    sys.exit("First the proof: make.py proof " + folder + "\nA few samples in full quality, some minutes, instead of a whole film that nobody likes." + (f"\n(last: {'passed, but the scene was changed after it' if r.get('passed') else 'not passed'})" if r else ""))
