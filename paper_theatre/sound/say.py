"""Runs in the Kokoro python: say.py jobs.json. Voices can be mixed: {"bm_fable": 0.55, "am_fenrir": 0.45}."""
import json
import os
import sys

import soundfile as sf
from kokoro_onnx import Kokoro

M = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "kokoro")
k = Kokoro(M + "/kokoro-v1.0.int8.onnx", M + "/voices-v1.0.bin")
for j in json.load(open(sys.argv[1], encoding="utf-8")):
    s, sr = k.create(j["say"], voice=sum(k.get_voice_style(n) * w for n, w in j["voice"].items()), speed=j["speed"], lang=j.get("lang", "en-gb"))
    sf.write(j["out"], s, sr)
