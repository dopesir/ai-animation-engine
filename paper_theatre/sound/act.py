"""Voices that act (Chatterbox, MIT licence, runs on this laptop, no internet needed). Kokoro only reads.

    python act.py scene.json OUT_FOLDER [phrase numbers]

Every person keeps their own sound: a short Kokoro sample of their voice mix is the voice Chatterbox speaks with.
For each phrase it makes takes and listens to them. OUT_FOLDER gets p<number>_<who>_t<take>.wav, samples/<who>.wav and takes.json.
Then put the chosen take into the scene ("wav": "C:/.../p5_theo_t2.wav") and run make_sound.py as always.

In the phrase:  "act": {"feeling": 0.8, "pace": 0.35, "takes": 3}
  feeling  0.3 dry, 0.5 normal, 0.8 strong, above 1.0 it gets unnatural. Strong feeling speaks faster.
  pace     0.5 normal, 0.3 slower and freer
Needs about 4 GB of graphics memory: never beside a Blender render. Start it with
    python .../act.py scene.json OUT_FOLDER
Never use the voice of a real person as a sample.
Hindi: "language": "hi" in scene.json, the text in Devanagari, voices hf_alpha, hf_beta (women), hm_omega, hm_psi (men). Nothing else changes.
"""
import difflib
import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")           # Windows cannot print Hindi otherwise
HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "chatterbox")          # not in the set-up: python -m venv tools/chatterbox/.venv, then its pip install chatterbox-tts (about 6 GB)
KOKORO = sys.executable
NUM = dict(zip("0 1 2 3 4 5 6 7 8 9 10 11 12".split(), "zero one two three four five six seven eight nine ten eleven twelve".split()))
SAMPLE = "I have lived in this house for many years. You learn to listen here. The stairs creak, the clock is always late, and nobody ever tells you the whole story."
SAMPLES = {"hi": "मैं इस घर में बहुत सालों से रहता हूँ। यहाँ इंसान सुनना सीख जाता है। सीढ़ियाँ चरमराती हैं, घड़ी हमेशा देर से चलती है, और पूरी कहानी कोई नहीं बताता।"}


def model_side(jobs_file):  # runs in the Chatterbox python
    import torch
    import torchaudio
    jobs = json.load(open(jobs_file, encoding="utf-8"))
    lang, dev = jobs[0].get("lang", "en"), "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    if lang == "en":
        from chatterbox.tts import ChatterboxTTS
        m, more = ChatterboxTTS.from_pretrained(device=dev), {}
    else:
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        m, more = ChatterboxMultilingualTTS.from_pretrained(device=dev), {"language_id": lang}
    for j in jobs:
        torch.manual_seed(j["seed"])
        x = m.generate(j["say"], audio_prompt_path=j["sample"], exaggeration=j["feeling"], cfg_weight=j["pace"], temperature=j["temperature"], **more)
        torchaudio.save(j["out"], x.cpu(), m.sr)
    if torch.cuda.is_available():
        print(f"graphics memory used: {torch.cuda.max_memory_allocated() / 1e9:.1f} GB")


def main():
    scene, out = json.load(open(sys.argv[1], encoding="utf-8")), os.path.abspath(sys.argv[2])
    only = [int(n) for n in sys.argv[3:]] or range(len(scene["phrases"]))
    os.makedirs(os.path.join(out, "samples"), exist_ok=True)
    say, jobs, lang = [], [], scene.get("language", "en")
    for who in {scene["phrases"][i]["who"] for i in only}:
        say.append({"lang": "en-gb" if lang == "en" else lang, "say": SAMPLES.get(lang, SAMPLE), "voice": scene["voices"][who], "speed": 1.0, "out": os.path.join(out, "samples", who + ".wav")})
    for i in only:
        p = scene["phrases"][i]
        a = p.get("act", {})
        for k in range(a.get("takes", 3)):
            jobs.append({"lang": lang, "phrase": i, "who": p["who"], "text": p["text"], "say": p.get("say", p["text"]), "sample": os.path.join(out, "samples", p["who"] + ".wav"),
                         "feeling": round(a.get("feeling", .6) + (0, .15, -.15)[k % 3], 2), "pace": a.get("pace", .4), "temperature": a.get("temperature", .8), "seed": 7 + k,
                         "out": os.path.join(out, f"p{i}_{p['who']}_t{k}.wav")})
    for name, data, cmd in (("say.json", say, [KOKORO, os.path.join(HERE, "say.py")]), ("act.json", jobs, [os.path.join(TOOL, ".venv", "Scripts", "python.exe"), os.path.abspath(__file__), "--model"])):
        f = os.path.join(out, name)
        json.dump(data, open(f, "w", encoding="utf-8"))
        subprocess.run([*cmd, f], check=True, env=dict(os.environ, HF_HOME=os.path.join(TOOL, "models"), PYTHONWARNINGS="ignore", TQDM_DISABLE="1"))
        os.remove(f)
    import numpy as np
    from faster_whisper import WhisperModel
    ear = WhisperModel("base.en" if lang == "en" else "small", device="cpu", compute_type="int8")
    clean = lambda s: [NUM.get(w, w) for w in re.sub(r"[^a-z0-9' \u0900-\u097f]", "", s.lower().replace("\u0921\u093c", "र").replace("\u095c", "र").replace("\u092b\u093c", "व").replace("\u095e", "व").replace("\u093c", "").replace("ँ", "ं")).split()]
    names = ", ".join(sorted({w.title() for w in scene["voices"]}))  # it may know the names, never the sentence
    for j in jobs:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", j["out"], "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True, stdin=subprocess.DEVNULL).stdout
        x = np.frombuffer(raw, np.float32)  # as numbers: this whisper cannot open files itself
        seg, _ = ear.transcribe(x, language=lang, hotwords=names)
        heard, want = clean(" ".join(s.text for s in seg)), clean(j["text"])
        ok = heard == want
        if lang != "en":                                          # other scripts are spelled many ways: the sound counts, not the letters
            bones = lambda q: re.sub(r"[\u093e-\u094d\u0902\u0901 ]", "", " ".join(q)).translate(str.maketrans("छझथढधठफटडखदल", "चजततततपततकतर"))
            ok = difflib.SequenceMatcher(None, bones(heard), bones(want)).ratio() >= .74
        j.update(heard=" ".join(heard), all_words=ok, seconds=round(len(x) / 16000, 2))
        print(j["phrase"], j["who"], f"feeling {j['feeling']}", f"{j['seconds']} s", "OK " if j["all_words"] else "CHECK", j["heard"])
    json.dump(jobs, open(os.path.join(out, "takes.json"), "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    model_side(sys.argv[2]) if sys.argv[1] == "--model" else main()
