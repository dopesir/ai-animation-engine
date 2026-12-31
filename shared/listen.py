"""SOMEBODY REALLY LISTENS. A stranger with ears for a film, or for two mixes of the same scene. (31 December 2026)

    python shared/listen.py FOLDER FILM_OR_SOUND                 what is wrong with the voice, the sounds, the room, the music
    python shared/listen.py FOLDER OLD NEW ["what was changed"]  which of the two sounds better? Two strangers, in opposite order

Why with a test: of two listeners with the same files one heard everything and one wrote "I can not hear" after one look. And who writes "I hear well" may have guessed.
So every question begins with a file of six secret sounds. Who does not name all six in the right order has not listened, and the answer does not count.
The answer is kept in FOLDER/listen.json. It judges no film as passed, it only says what is heard.
"""
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys

import numpy as np
from scipy.io import wavfile

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "sculpted")]
import proof as P

SR, KINDS = 48000, ("high beep", "low beep", "hiss", "rising siren")
HOW = ("Open each file with your normal file viewing tool: that is how you hear it. One look is not always enough: open it again with a start and an end time (AudioOptions) before you say that you can not hear. "
       "Run no program on the files and calculate nothing. FIRST secret.wav: six sounds one after the other, each a high beep, a low beep, a hiss or a rising siren; write down their order. It proves that you hear. Never guess: wrong answers are found out. ")


def secret(k, turn, to):
    """Six test sounds. The right order comes out of the question's number and is written down nowhere."""
    r = random.Random(f"ears {k} {turn}"); t = lambda d: np.arange(int(d * SR)) / SR; order = [r.choice(KINDS) for _ in range(6)]
    make = {"high beep": lambda: np.sin(2 * np.pi * 1800 * t(.35)), "low beep": lambda: np.sin(2 * np.pi * 180 * t(.35)), "hiss": lambda: np.random.default_rng(5).standard_normal(int(.35 * SR)) * .35, "rising siren": lambda: np.sin(2 * np.pi * (300 * t(.7) + 900 * t(.7) ** 2))}
    x = [np.zeros(SR // 2)]
    for o in order:
        x += [make[o]() * .5, np.zeros(int(r.uniform(.4, .7) * SR))]
    wavfile.write(to, SR, (np.clip(np.concatenate(x), -1, 1) * 32767).astype(np.int16)); return order


def wav(src, to):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-t", "120", "-vn", "-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le", to], check=True, stdin=subprocess.DEVNULL)


def key(*files):
    return hashlib.sha1(b"".join(open(f, "rb").read() for f in files)).hexdigest()[:10]


def heard(a, order):
    """Only somebody who named the secret sounds has listened."""
    return a is not None and [str(x).strip().lower() for x in a.get("secret") or []] == order


def put(folder, entry):
    p = os.path.join(folder, "listen.json"); L = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []
    json.dump([x for x in L if x["key"] != entry["key"]] + [entry], open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def ask(folder, k, turn, files, text, shape):
    """-> the answer of somebody who really heard; None = not answered yet; False = did not listen (asked again under a new number)"""
    for again in range(2):
        q = f"{k}_{turn}{'_again' if again else ''}"; box = os.path.join(folder, "proof", "ears_" + q); ans = os.path.join(folder, "proof", f"ears_answer_{q}.json")
        shutil.rmtree(box, ignore_errors=True); os.makedirs(box); order = secret(k, f"{turn}{again}", os.path.join(box, "secret.wav"))
        for n, f in files.items():
            wav(f, os.path.join(box, n + ".wav"))
        a = P.ask()(os.path.basename(folder), f"Listen {turn}", f"In the folder {box} lie sound files. {HOW}{text} (Question {q}.) Write only this JSON to {ans}: {{\"secret\": [the six sounds in order], {shape}}}", ans)
        if a is None:
            print(f"listen: nobody has answered yet (ears {turn}). Let somebody who did not make it answer, then the same command again."); return None
        if heard(a, order):
            return a
        print(f"listen: ears {turn} did not name the secret sounds, so they have not listened. Their answer does not count" + (", the next one is asked." if not again else "."))
    return False


def one(folder, film):
    k = key(film)
    a = ask(folder, k, 1, {"film": film}, "Then film.wav, completely, more than once. You are a viewer with headphones and a trained ear, and you did not make it. Does the voice sound like a person who means it, or like somebody reading, or like a machine? Is anything dull, thin, hissing, booming, metallic, too loud, too quiet, cut off? Is there air in the room or a hole between the sentences? Do the sounds fit, does the music help? Name the second.",
            '"good": "what works", "faults": ["second: what is heard, its cause, one repair", ... worst first, at most 5], "voice": "person, reader or machine"')
    if not a:
        return a
    put(folder, {"key": k, "file": os.path.basename(film), "good": a.get("good", ""), "faults": a.get("faults") or [], "voice": a.get("voice", "")})
    print("HEARD. Good:", a.get("good", ""), "| the voice sounds like:", a.get("voice", ""))
    for x in a.get("faults") or []:
        print("  -", x)
    return a


def two(folder, old, new, what=""):
    k, said, words = key(old, new), [], []
    for turn in (1, 2):
        first = (random.Random(k).random() < .5) == (turn == 1); who = {"A": "old", "B": "new"} if first else {"A": "new", "B": "old"}
        a = ask(folder, k, turn, {c: old if w == "old" else new for c, w in who.items()}, "Then A.wav and B.wav: the same scene, mixed in two ways. Listen to both completely. Which one would you put into the film? Do not guess which is newer. No real difference? Say same.",
                '"better": "A" or "B" or "same", "why": "what you heard that decides it, and at which second", "worse": "what the better one does worse, or nothing"')
        if not a:
            return a
        c = str(a.get("better", "")).strip().upper(); said.append(who.get(c, "same")); words.append({"ears": turn, "says": said[-1], "why": a.get("why", ""), "worse": a.get("worse", "")})
    v = "keep" if set(said) == {"new"} else "back" if set(said) == {"old"} else "unclear"
    put(folder, {"key": k, "old": os.path.basename(old), "new": os.path.basename(new), "what": what, "verdict": v, "ears": words})
    print({"keep": "THE NEW SOUND IS BETTER: keep it.", "back": "THE OLD SOUND IS BETTER: take the change back.", "unclear": "NOT CLEAR: the ears do not agree."}[v])
    for x in words:
        print(f"  ears {x['ears']} ({x['says']}): {x['why']} | worse: {x['worse']}")
    return v


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or not os.path.isdir(a[0]) or not all(os.path.isfile(x) for x in a[1:3]):
        sys.exit(__doc__)
    sys.exit(0 if (one if len(a) == 2 else two)(os.path.abspath(a[0]), *a[1:4]) else 1)
