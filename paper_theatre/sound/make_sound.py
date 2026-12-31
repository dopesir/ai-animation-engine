"""Voices, sounds and music for one scene, plus the timeline the pictures follow.

    python make_sound.py scene.json OUT_FOLDER      -> audio_mix.wav, audio_sfx_only.wav, captions.srt, script.txt, timeline.json

The picture follows the sound, never the other way round. Word times are measured (whisper), not guessed.
"place": "tea_stall_night" gives the film its background, "cues" give everything one sees happen its sound: python places.py shows all of them.
A cue hangs on a word: {"on": "2.pen", "plus": 0.1, "sfx": "scratch", "gain": 0.3, "pan": -0.5}; 2 = number of the phrase from 0.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

sys.stdout.reconfigure(encoding="utf-8", errors="replace")           # Windows cannot print Hindi otherwise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import foley as F  # noqa: E402
import places as PL  # noqa: E402

SR, FPS, HERE = 48000, 30, os.path.dirname(os.path.abspath(__file__))
KOKORO = sys.executable
VOICE_CHAIN = ("highpass=f=70,equalizer=f=210:t=q:w=1:g=1.8,equalizer=f=3300:t=q:w=1:g=1.0,equalizer=f=7500:t=q:w=1:g=-1.5,deesser=i=0.45,"
               "acompressor=threshold=-22dB:ratio=3:attack=6:release=120:makeup=2")
clean = lambda w: re.sub(r"[^a-z0-9'\u0900-\u097f]", "", w.lower().replace("\u093c", ""))      # English and Hindi letters (without the dot under them)
EAR = {"en": "base.en"}                                          # every other language: the ear that knows them all


def ff(src, dst, chain): subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", chain, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_f32le", dst], check=True, stdin=subprocess.DEVNULL)


def words_of(x, text, dur, model, language="en"):
    """Start and end of each written word. Whisper gives the times; words it wrote differently are placed between their neighbours."""
    heard = [(clean(w.word), w.start, w.end) for s in model.transcribe(resample_poly(x, 1, 3).astype(np.float32), language=language, word_timestamps=True, initial_prompt=text)[0] for w in s.words]
    want, out, j = text.split(), [], 0
    for w in want:
        k = next((i for i in range(j, min(j + 3, len(heard))) if heard[i][0] == clean(w)), None)
        out.append(None if k is None else [heard[k][1], heard[k][2]])
        j = j if k is None else k + 1
    known = sum(o is not None for o in out)
    for i, o in enumerate(out):
        if o is None:
            a = out[i - 1][1] if i else 0.0
            n = next((m for m in range(i + 1, len(out)) if out[m]), None)
            b = out[n][0] if n is not None else dur
            out[i] = [a, a + max(.06, (b - a) / ((n if n is not None else len(out)) - i))]
    return want, out, known / len(want)


def build(scene, out):
    os.makedirs(out, exist_ok=True)
    tmp = tempfile.mkdtemp(dir=out)
    lang = scene.get("language", "en")                               # "hi" = Hindi: text in Devanagari, voices hf_alpha hf_beta (women) hm_omega hm_psi (men)
    jobs = [{"say": p.get("say", p["text"]), "voice": scene["voices"][p["who"]], "speed": p.get("speed", 1.0), "lang": "en-gb" if lang == "en" else lang, "out": p.get("wav") or os.path.join(tmp, f"{i}.wav")} for i, p in enumerate(scene["phrases"])]  # "wav": a take from act.py, or a recording of the person (any format, one file for each sentence)
    with open(os.path.join(tmp, "j.json"), "w", encoding="utf-8") as f:
        json.dump([j for j, p in zip(jobs, scene["phrases"]) if not p.get("wav")], f)
    subprocess.run([KOKORO, os.path.join(HERE, "say.py"), os.path.join(tmp, "j.json")], check=True)
    from faster_whisper import WhisperModel
    model, at, parts, lines, words, caps, sure = WhisperModel(EAR.get(lang, "small"), device="cpu", compute_type="int8"), 0.0, [], [], [], [], []
    for i, p in enumerate(scene["phrases"]):
        w = os.path.join(tmp, f"{i}c.wav")
        own = bool(p.get("wav")) and "takes" not in p["wav"].replace("\\", "/").split("/")                   # somebody spoke this into a phone: take the room noise out
        ff(jobs[i]["out"], w, ("afftdn=nr=14:tn=1," if own else "") + VOICE_CHAIN + ((lambda x: f",aresample={SR},asetrate={int(SR * x)},aresample={SR},atempo={1 / x:.4f}" if __import__("sys").platform == "darwin" else f",rubberband=pitch={x:.4f}")(2 ** (p['pitch'] / 12)) if p.get("pitch") else ""))
        x = wavfile.read(w)[1].astype(float)
        on = np.where(np.abs(x) > .012 * np.abs(x).max())[0]
        if own:                                                       # quiet noise before and after the words is no speech: measured against the noise of this recording, not against silence
            e = np.sqrt(np.convolve(x ** 2, np.ones(720) / 720, "same")); on = np.where(e > max(.03 * e.max(), min(3 * np.percentile(e, 5), .15 * e.max())))[0]
        x = x[max(0, on[0] - 480):on[-1] + 2400]
        x *= .11 / (np.sqrt((x[np.abs(x) > .02 * np.abs(x).max()] ** 2).mean()) + 1e-9) * p.get("loud", 1.0)      # every phrase equally loud before the acting
        x[-1200:] *= np.linspace(1, 0, 1200)
        wavfile.write(w, SR, x.astype(np.float32))
        at += p.get("gap", .1)
        d = len(x) / SR
        ws, ts, ok = words_of(x, p["text"], d, model, lang)
        sure.append(ok)
        lines.append({"id": f"p{i}", "speaker": p["who"], "start": round(at, 3), "end": round(at + d, 3), "text": p["text"], "phrases": p.get("captions", [p["text"]])})
        words += [{"speaker": p["who"], "line": f"p{i}", "t": a, "s": round(at + b, 3), "e": round(at + e, 3), "f0": int(round((at + b) * FPS)), "f1": int(round((at + e) * FPS))} for a, (b, e) in zip(ws, ts)]
        shown, k, hot = p.get("captions", [p["text"]]), 0, p.get("hot")
        assert " ".join(shown) == p["text"], f"the captions must be the spoken words: {shown}"
        for j, c in enumerate(shown):
            m = k + len(c.split())
            caps.append({"start": round(at + (ts[k][0] if j else 0), 3), "end": round(at + (ts[m][0] if m < len(ts) else d), 3), "text": c, "hot": next((h for h in ([hot] if isinstance(hot, str) else hot or []) if h in c.split()), None)})
            k = m
        parts.append((at, x, p.get("pan", scene.get("pans", {}).get(p["who"], 0))))
        at += d
    total = round((at + scene.get("tail", 1.0)) * FPS) / FPS
    n = int(total * SR)
    lay = lambda: np.zeros((n, 2))
    vo, fx, mu = lay(), lay(), lay()

    def put(b, x, at, gain=1.0, pan=0.0):
        i = int(at * SR)
        x = x[max(0, -i):][:n - max(0, i)]
        i = max(0, i)
        a = (pan + 1) * np.pi / 4
        if i >= len(b) or not len(x):                             # a note after the end of the video: nothing to hear
            return
        x = np.array(x, float)
        r = min(len(x), int(.002 * SR))                         # 2 ms in and out: a sound that starts in one step is heard as a click
        x[:r] *= np.linspace(0, 1, r)
        x[len(x) - r:] *= np.linspace(1, 0, r)
        b[i:i + len(x)] += np.stack([x * np.cos(a), x * np.sin(a)], 1) * gain * 1.414
    for s, x, pan in parts:
        put(vo, x, s, 1, pan)

    def when(c):
        if "at" in c:
            return c["at"]
        i, w = c["on"].split(".", 1)
        if w in ("start", "end"):
            return lines[int(i)][w] + c.get("plus", 0)
        return next(q["s"] for q in words if q["line"] == f"p{i}" and clean(q["t"]) == clean(w)) + c.get("plus", 0)
    cues = []
    for c in scene["cues"]:
        s = max(0, when(c))
        put(fx, PL.one(c["sfx"], *c.get("args", [])), s, c["gain"], c.get("pan", 0))
        cues.append({"t": round(s, 3), "sfx": c["sfx"], "name": c.get("name", c["sfx"])})
    anchors = [[round(when(a), 3), a["was"]] for a in scene.get("anchors", [])]        # ties poses written for an older voice to this one
    if anchors:
        anchors = [[0.0, 0.0], *anchors, [round(total, 3), scene["was_total"]]]
        assert all(p[0] < q[0] and p[1] < q[1] for p, q in zip(anchors, anchors[1:])), f"anchors must go forward: {anchors}"
    if scene.get("rain"):
        put(fx, F.rain(total), 0, scene["rain"], -.35)
    if scene.get("sea"):
        sea_x = F.sea(total)
        if scene.get("silence_window"):
            a0, a1 = scene["silence_window"]
            tt = np.arange(len(sea_x)) / SR
            duck_s = np.where((tt >= a0) & (tt <= a1), 0.12, 1.0)
            duck_s = np.convolve(duck_s, np.ones(4800) / 4800, "same")
            sea_x = sea_x * duck_s
        if scene.get("sea_quiet"):                                                     # inside a house the sea is far away: {"from": {"on": ..}, "to": {"on": ..}, "gain": .25}
            q = scene["sea_quiet"]
            tt = np.arange(len(sea_x)) / SR
            sea_x = sea_x * np.convolve(np.where((tt >= when(q["from"])) & (tt <= when(q["to"])), q["gain"], 1.0), np.ones(9600) / 9600, "same")
        put(fx, sea_x, 0, scene["sea"], -.25)
    if scene.get("wind"):
        wind_x = F.wind(total)
        if scene.get("silence_window"):
            a0, a1 = scene["silence_window"]
            tt = np.arange(len(wind_x)) / SR
            duck_w = np.where((tt >= a0) & (tt <= a1), 0.10, 1.0)
            duck_w = np.convolve(duck_w, np.ones(4800) / 4800, "same")
            wind_x = wind_x * duck_w
        put(fx, wind_x, 0, scene["wind"], .25)
    if scene.get("clock"):
        for k in range(int(total)):
            put(fx, F.tick(k % 2 == 1), .5 + k, scene["clock"], .45)
    played = []                                                                         # every note with its second, so the picture can move with it
    for m in scene.get("music", []):
        s = when(m)
        for b, nn, g in m["notes"]:
            put(mu, F.pluck(F.note(nn)), s + b * m.get("beat", .3), g * m.get("gain", .1), m.get("pan", .1))
            played.append({"t": round(s + b * m.get("beat", .3), 3), "note": nn, "g": g})
    at_ = lambda c: 0.0 if c["on"] == "start" else when(c)
    ground = PL.beds(scene, total, at_)                                                 # where we are, under everything
    tune = PL.tune(scene, total, at_)                                                    # "track": a real piece of music
    missing = PL.thin(scene, cues, [q["t"] for q in played], total)
    # 31 Dec: a stranger with headphones heard thin voices, hissing sounds and dead silence between the sentences ("a cheap demo"). So: the hiss and the
    # rumble of calculated sounds are taken off, all three stand in ONE room, and the air of that room never stops. "air": 0 in the scene = really silent.
    fx = np.stack([F.band(fx[:, c], 70, 7500) for c in (0, 1)], 1)
    vo, fx, mu = F.room(vo, .13), F.room(fx, .20), F.room(mu, .30, .6)
    air = np.stack([F.air(total)[:n] for _ in (0, 1)], 1) * scene.get("air", 1.0) * .0045
    env = np.convolve(np.abs(vo).max(1), np.ones(4800) / 4800, "same")
    duck = 1 - .45 * np.clip(env * 9, 0, 1)[:, None]
    bed = fx * (1 - 1.1 * (1 - duck)) + mu * duck + ground * .0140 * scene.get("place_gain", 1.0) * (1 - .35 * (1 - duck) / .45) + tune * .0200 * (1 - .5 * (1 - duck) / .45)      # the place steps back a little while somebody speaks
    pause = env < .02 * env.max()                                                        # is the background really heard where nobody speaks?
    if not scene.get("quiet_on_purpose") and pause.sum() > .4 * SR:
        low = 20 * np.log10(np.sqrt((bed[pause] ** 2).mean()) / np.sqrt((vo[env > .1 * env.max()] ** 2).mean()) + 1e-9)
        if low < -30:
            missing.append(f"where nobody speaks it is almost silent ({low:.0f} dB under the voices; -14 to -26 is good): raise place_gain or the gain of the cues")
    end = np.ones(n); k = min(n, int(.35 * SR)); end[-k:] = np.cos(np.linspace(0, np.pi / 2, k))      # the last note fades, it is not cut off
    bed = (bed + air) * end[:, None]; mix = vo * end[:, None] + bed
    for name, x in (("audio_mix", mix), ("audio_sfx_only", bed)):
        raw = os.path.join(tmp, name + ".wav")
        wavfile.write(raw, SR, (x / max(1, np.abs(x).max() / .95)).astype(np.float32))
        if name == "audio_mix":
            r = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, stdin=subprocess.DEVNULL).stderr
            gain = -14.3 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.83:attack=2:release=60:level=0,aresample=48000", "-c:a", "pcm_s16le", os.path.join(out, name + ".wav")], check=True, stdin=subprocess.DEVNULL)
    from visemes import compute_viseme_track
    frames = int(round(total * FPS))
    vis = compute_viseme_track(vo.mean(1), SR, FPS, frames)
    for i, v in enumerate(vis):
        v["speaker"] = next((q["speaker"] for q in lines if q["start"] - .05 <= i / FPS <= q["end"] + .05), None)
    tc = lambda s: f"{int(s // 3600):02d}:{int(s // 60 % 60):02d}:{int(s % 60):02d},{int(round(s % 1 * 1000)) % 1000:03d}"
    with open(os.path.join(out, "captions.srt"), "w", encoding="utf-8") as f:
        f.write("\n".join(f"{i + 1}\n{tc(c['start'])} --> {tc(c['end'])}\n{c['text']}\n" for i, c in enumerate(caps)))
    with open(os.path.join(out, "script.txt"), "w", encoding="utf-8") as f:
        f.write(" ".join(c["text"] for c in caps) + "\n")
    with open(os.path.join(out, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump({"fps": FPS, "duration_s": total, "total_frames": frames, "lines": lines, "words": words, "captions": caps, "anchors": anchors, "cues": sorted(cues, key=lambda c: c["t"]), "notes": sorted(played, key=lambda c: c["t"]), "place": scene.get("place"), "sound_missing": missing, "visemes": vis}, f, indent=1)
    for q in os.listdir(tmp):
        os.remove(os.path.join(tmp, q))
    os.rmdir(tmp)
    for q in missing:
        print("SOUND NOT FINISHED: " + q)
    print(f"{total:.2f} s, words heard clearly: {min(sure):.0%} to {max(sure):.0%}")
    for c in caps:
        print(f"  {c['start']:5.2f}-{c['end']:5.2f}  {c['text']}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as f:
        build(json.load(f), sys.argv[2])
