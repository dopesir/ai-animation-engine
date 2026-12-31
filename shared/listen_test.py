"""Does `listen` find out who has not listened? python shared/listen_test.py (seconds, no AI)"""
import json
import os
import sys
import tempfile

import numpy as np
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import listen as L


def named(f):
    """Hears the secret file for real: how fast the wave swings, in each of the six sounds."""
    sr, x = wavfile.read(f); x = x / 32768; loud = np.convolve(np.abs(x), np.ones(2400) / 2400, "same") > .02; e = np.flatnonzero(np.diff(loud.astype(int))); out = []
    for a, b in zip(e[::2], e[1::2]):
        s = x[a + 1500:b - 1500]; z = lambda q: np.mean(np.diff(np.sign(q)) != 0) * sr / 2; h = z(s)
        out.append("rising siren" if len(s) > .5 * sr else "hiss" if h > 5000 else "high beep" if h > 1000 else "low beep")
    return out


def main():
    ok, d = [], tempfile.mkdtemp(); old, new = os.path.join(d, "old.wav"), os.path.join(d, "new.wav"); t = np.arange(48000) / 48000
    for f, hz in ((old, 300), (new, 900)):
        wavfile.write(f, 48000, (np.sin(2 * np.pi * hz * t) * 9000).astype(np.int16))
    asked = []

    def ears(choose, honest=lambda n: True):
        def f(name, title, text, ans):
            box = text.split("In the folder ")[1].split(" lie sound")[0]; asked.append(box); s = named(os.path.join(box, "secret.wav"))
            if not honest(len(asked)):
                s = s[1:] + s[:1] if len(set(s)) > 1 else []
            if not os.path.exists(os.path.join(box, "A.wav")):
                return {"secret": s, "good": "x", "faults": ["0:01 thin"], "voice": "reader"}
            hz = {c: np.mean(np.diff(np.sign(wavfile.read(os.path.join(box, c + ".wav"))[1][:, 0].astype(float))) != 0) * 24000 for c in "AB"}; n = max("AB", key=hz.get)
            return {"secret": s, "better": choose(n, "AB".replace(n, "")), "why": "x", "worse": ""}
        asked.clear(); L.P.ask = lambda: f
    ears(lambda n, o: n); ok.append(("both choose the new sound", L.two(d, old, new) == "keep"))
    ears(lambda n, o: o); ok.append(("both choose the old sound", L.two(d, old, new) == "back"))
    ears(lambda n, o: "A"); ok.append(("somebody who always says A decides nothing", L.two(d, old, new) == "unclear"))
    ears(lambda n, o: n, lambda n: False); ok.append(("who guesses the secret sounds does not count", L.two(d, old, new) is False and len(asked) == 2))
    ears(lambda n, o: n, lambda n: n != 1); ok.append(("one who did not listen is replaced", L.two(d, old, new) == "keep" and len(asked) == 3))
    ears(None); ok.append(("one film: the faults are kept", bool(L.one(d, new)) and any(x.get("faults") for x in json.load(open(os.path.join(d, "listen.json"), encoding="utf-8")))))
    L.P.ask = lambda: lambda *a: None; ok.append(("no answer is no answer", L.two(d, old, new) is None))
    for n, good in ok:
        print("PASS" if good else "FAIL", n)
    print("listen_test:", "all good" if all(g for _, g in ok) else "NOT good"); return 0 if all(g for _, g in ok) else 1


if __name__ == "__main__":
    sys.exit(main())
