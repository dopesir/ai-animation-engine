"""Does one long recording become the right sentences? A calculated voice plays the person: noise, stumbles, a repeated sentence, one forgotten. About 40 seconds."""
import difflib, json, os, shutil, subprocess, sys, tempfile
import numpy as np
from scipy.io import wavfile
sys.stdout.reconfigure(encoding="utf-8", errors="replace"); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import my_voice as M
ok = True


def t(name, good, more=""):
    global ok; ok &= bool(good); print("PASS" if good else "FAIL", name, "" if good else more)


H = lambda s: [(w, i * .5, i * .5 + .4) for i, w in enumerate(s.split())]
S = ["Two teas please", "How much is it", "Look at the old photo first"]; g = M.find(S, H("two teas please how much is it look at the old photo first"), "en")
t("words are shared out", [g[i][:2] for i in range(3)] == [(0, 3), (3, 7), (7, 13)], g)
g = M.find(S, H("two teas two teas please how much how much is it uh look at the old photo first"), "en"); t("a stumble is left out", [g[i][:2] for i in range(3)] == [(2, 5), (7, 11), (12, 18)], g)
g = M.find(S, H("two teas please look at the old photo first look at the old photo first"), "en"); t("the later of two tries, and a missing one is missing", 1 not in g and g[2][0] == 9, g)
g = M.find(S, H("the weather is nice today and tomorrow it rains"), "en"); t("somebody talks about other things: nothing is taken", not g, g)
h = [("zwo", 1, 1.4), ("teas", 1.4, 1.8), ("please", 1.8, 2.2), ("uh", 4, 4.3), ("how", 6, 6.2), ("much", 6.2, 6.5), ("is", 6.5, 6.7), ("it", 6.7, 7)]
g = M.whole({0: (1, 3, .8), 1: (4, 8, 1)}, S, h, [(0, 1), (2.2, 4), (4.3, 6)]); t("a first word the ear got wrong stays in, a cough before the pause does not", g[0][:2] == (0, 3) and g[1][:2] == (4, 8), g)
D = tempfile.mkdtemp()
try:
    LINES = {"hi": ("hm_omega", ["बधाई हो मंत्री जी। आखिर कुर्सी मिल ही गई।", "एक चाय बना। जल्दी।", "कितने हुए?", "आज नहीं यार। पुरानी फोटो तो देख लो।"], [0, "एक चाय", 1, 3, 3]),
             "en": ("am_michael", ["I waited forty years for this letter.", "Did you open it?", "No. I was afraid of the answer."], [0, 1, "No. I was", 2])}
    jobs, plan = [], {}
    for lang, (v, L, order) in LINES.items():
        for k, o in enumerate(order):
            f = os.path.join(D, f"{lang}{k}.wav"); plan.setdefault(lang, []).append(f); jobs.append({"say": L[o] if isinstance(o, int) else o, "voice": {v: 1.0}, "speed": .95, "lang": "hi" if lang == "hi" else "en-us", "out": f})
    json.dump(jobs, open(os.path.join(D, "j.json"), "w", encoding="utf-8")); subprocess.run([sys.executable, os.path.join(os.path.dirname(HERE), "paper_theatre", "sound", "say.py"), os.path.join(D, "j.json")], check=True)
    rng = np.random.default_rng(1)
    for lang, (v, L, order) in LINES.items():
        F = os.path.join(D, lang); os.makedirs(F); parts, spans, at = [np.zeros(SR := M.SR)], [], 1.0
        for f in plan[lang]:
            x = M.load(f, SR); parts += [x, np.zeros(int(.9 * SR))]; on = np.where(np.abs(x) > .02 * np.abs(x).max())[0]; spans.append((at + on[0] / SR, at + on[-1] / SR)); at += len(x) / SR + .9
        x = np.concatenate(parts); x = x / np.abs(x).max() * .5 + rng.normal(0, .002, len(x)); w = os.path.join(F, "r.wav"); wavfile.write(w, SR, x.astype(np.float32)); m4a = os.path.join(F, "phone.m4a")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", w, "-c:a", "aac", "-b:a", "96k", m4a], check=True, stdin=subprocess.DEVNULL)
        s = {"language": lang, "voices": {"a": {v: 1.0}}, "phrases": [{"who": "a", "text": q, "wav": "old.wav" if i == 0 else None} for i, q in enumerate(L)]}; s["phrases"] = [{k: b for k, b in q.items() if b} for q in s["phrases"]]
        json.dump(s, open(os.path.join(F, "sound_scene.json"), "w", encoding="utf-8")); left = M.take(F, [m4a]); d = json.load(open(os.path.join(F, "sound_scene.json"), encoding="utf-8"))["phrases"]
        want = {i: spans[max(k for k, o in enumerate(order) if o == i)] for i in range(len(L)) if i in order}; missing = len(L) - len(want)
        t(f"{lang}: every spoken sentence is found, the forgotten one is named", left == missing and all(("my_voice" in d[i].get("wav", "")) == (i in want) for i in range(len(L))), (left, d))
        bad = []
        for i, (a, b) in want.items():                                                    # is the right piece cut out, with all its words? Compared with the place in the recording
            y = M.load(d[i]["wav"], SR); on = b - a; bad += [] if on - .06 < len(y) / SR < on + .5 else [(i, round(len(y) / SR, 2), round(on, 2))]
        t(f"{lang}: no word cut off, no stumble left in", not bad, bad); M.sheet(F); page = open(os.path.join(F, "READ_ALOUD.html"), encoding="utf-8").read(); t(f"{lang}: the page to read from has every line", all(q in page for q in L))
        M.off(F); d = json.load(open(os.path.join(F, "sound_scene.json"), encoding="utf-8"))["phrases"]; t(f"{lang}: and back again", d[0].get("wav") == "old.wav" and not any("wav" in q for q in d[1:]), d)
    n = rng.normal(0, .05, SR * 4); n[SR:2 * SR] += .3 * np.sin(np.arange(SR) * .05); say, _ = M.judge(n, M.loudness(n)); t("a loud room is named", any("room" in q for q in say), say)
finally:
    shutil.rmtree(D, ignore_errors=True)
print("my_voice_test: " + ("all good" if ok else "NOT GOOD")); sys.exit(0 if ok else 1)
