"""The person's OWN voice in the film. One recording from a phone is enough: this program finds every sentence in it and cuts it out.

    python shared/my_voice.py sheet FOLDER                    READ_ALOUD.html: the lines in big letters, with the feeling. For the phone, or to print
    python shared/my_voice.py take FOLDER RECORDING [MORE]    any format (m4a, mp3, wav, mp4 ...). Cuts, chooses, puts every sentence into sound_scene.json
    python shared/my_voice.py take FOLDER RECORDING --who NAME      only the sentences of this figure (every friend sends their own recording)
    python shared/my_voice.py off FOLDER                      back to the voices of before

FOLDER is the folder of the film with sound_scene.json in it.
Somebody stumbles? Just say the sentence once more: the last good one is taken. A sentence is missing? Record only that one and call "take" again, the others stay.
One person speaks several figures? Give a figure "pitch": -2 (deeper) or 2 (higher) in its phrases, more than 3 sounds like a machine.
Then make the sound as always: mouths, captions and pauses follow the new voice by themselves.
ONLY the person's own voice, or somebody's who said yes to this film. Never a famous person, never a voice out of a video. The recording stays on this computer.
"""
import difflib, html, json, os, re, subprocess, sys
import numpy as np

SR = 48000
NUM = {"hi": dict(zip("0 1 2 3 4 5 6 7 8 9 10 11 12 15 20 50 100".split(), "शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह पंद्रह बीस पचास सौ".split())),
       "en": dict(zip("0 1 2 3 4 5 6 7 8 9 10 11 12 15 20 50 100".split(), "zero one two three four five six seven eight nine ten eleven twelve fifteen twenty fifty hundred".split()))}
SAME = str.maketrans({"ी": "ि", "ू": "ु", "ँ": "ं", "ऐ": "ए", "ै": "े", "औ": "ओ", "ौ": "ो", "श": "स", "ष": "स", "ण": "न"})      # what an ear writes in two ways


def flat(s, lang="en"):
    s = re.sub(r"\d+", lambda m: NUM.get(lang, {}).get(m[0], m[0]), s.lower().replace("\u093c", ""))
    return re.sub(r"[^\w\u0900-\u097f]|_", "", s).translate(SAME)


def scene_of(folder):
    p = folder if folder.endswith(".json") else os.path.join(folder, "sound_scene.json")
    if not os.path.exists(p):
        sys.exit(f"{p} is not there. First the story and its lines (sound_scene.json), then the voice.")
    with open(p, encoding="utf-8") as f:
        return p, json.load(f)


def save(p, s):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)


def feeling(q):
    f = q.get("act", {}).get("feeling")
    return "" if f is None else "dry, almost bored" if f < .4 else "normal, as to a friend" if f < .6 else "with feeling" if f < .8 else "strong: bigger than feels right"


def sheet(folder):
    p, s = scene_of(folder); out = os.path.join(os.path.dirname(os.path.abspath(p)), "READ_ALOUD.html"); e = html.escape
    rows = "".join(f'<li><small>{e(str(q["who"]))}{" · " + feeling(q) if feeling(q) else ""}</small><p>{e(q["text"])}</p>{"<i>" + e(q["meaning"]) + "</i>" if q.get("meaning") else ""}</li>' for q in s["phrases"])
    with open(out, "w", encoding="utf-8") as f:
        f.write(f"""<!doctype html><html lang="{e(s.get('language', 'en'))}"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Read aloud</title>
<style>body{{font:18px/1.5 system-ui,sans-serif;max-width:640px;margin:auto;padding:20px;background:#fffdf7;color:#222}}li{{margin:0 0 26px;padding-left:6px}}p{{font-size:30px;line-height:1.35;margin:2px 0}}small{{color:#a4460b;font-weight:600}}i{{color:#666}}.b{{background:#f3ead7;border-radius:12px;padding:12px 18px}}</style>
<h1>Read aloud</h1><div class="b"><b>Before:</b> a small room with a bed or curtains, window shut, fan off. Phone a hand's width from the mouth, a little to the side. Flight mode on.<br>
<b>How:</b> start the voice recorder once and leave it on until the end. Say a sentence, count "one, two" in your head, say the next.<br>
<b>Stumbled?</b> No matter. Wait a moment and say the whole sentence again: the last good one is taken.<br>
<b>Play it, do not read it:</b> look away from the page while you speak. Speak a little bigger than normal.</div><ol>{rows}</ol><p style="font-size:18px">Done? Send the recording as a FILE, not as a voice message: a messenger makes it dull.</p></html>""")
    who = list(dict.fromkeys(str(q["who"]) for q in s["phrases"]))
    print(f"{out}\n{len(s['phrases'])} sentences, about {max(1, round(len(s['phrases']) * 7 / 60))} minute(s) of recording. Figures: {', '.join(who)}.")
    if len(who) > 1:
        print("Best: a friend for every figure (each their own recording, take ... --who NAME). Alone? Read everything, then a \"pitch\" of -2 or 2 for one figure.")
    return out


def load(f, sr):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, stdin=subprocess.DEVNULL)
    x = np.frombuffer(r.stdout, np.float32).astype(float)
    if r.returncode or len(x) < sr // 2:
        sys.exit(f"{f}: no sound can be read from it. {r.stderr.decode('utf-8', 'replace')[:200]}")
    return x


def loudness(x, sr=SR):
    """Every hundredth of a second, in dB."""
    k = sr // 100; n = len(x) // k; e = 10 * np.log10((x[:n * k].reshape(n, k) ** 2).mean(1) + 1e-10)
    return np.convolve(np.pad(e, 1, "edge"), np.ones(3) / 3, "valid")


def judge(x, e):
    """Is this recording good enough? In words somebody can act on."""
    lo, hi = np.percentile(e, 8), np.percentile(e, 95); say = []
    if hi - lo < 22:
        say.append(f"the room is loud: only {hi - lo:.0f} dB between voice and noise, 30 and more is good. Fan, window, fridge off, phone closer")
    if (np.abs(x) > .985).mean() > 2e-4:
        say.append("too loud: it crackles in the loud places. Phone further away or a little to the side, and once more")
    if hi < -42:
        say.append("very quiet: phone a hand's width from the mouth")
    return say, lo + .3 * (hi - lo)


def quiet_places(e, line):
    """[(from, to)] in seconds where nobody speaks for at least .12 s"""
    q = np.concatenate([[0], (e < line).astype(int), [0]]); d = np.diff(q)
    return [(a / 100, b / 100) for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0]) if b - a >= 12]


def find(sentences, heard, lang):
    """sentences: [text], heard: [(word, start, end)] -> {number: (first word, last word + 1, how alike)}. In the order of the story; of several tries the last good one."""
    H = [flat(w, lang) for w, _, _ in heard]; n, can = len(H), []
    for i, t in enumerate(sentences):
        want, k, m = flat(t, lang), len(t.split()), difflib.SequenceMatcher(autojunk=False); m.set_seq2(want)
        for a in range(n):
            for b in range(a + max(1, int(k * .6) - 1), min(n, a + int(k * 1.5) + 2) + 1):
                g = "".join(H[a:b])
                if not .55 * len(want) <= len(g) <= 1.6 * len(want):
                    continue
                m.set_seq1(g)
                if m.real_quick_ratio() > .6 and m.quick_ratio() > .6 and (r := m.ratio()) > .6:
                    can.append((i, a, b, r))
    # the best chain: sentence after sentence, word after word. Longer sentences weigh more; of equal tries the later one
    can.sort(key=lambda c: (c[2], c[0])); best = []
    for j, (i, a, b, r) in enumerate(can):
        own = (r - .5) * (4 + len(sentences[i]) ** .5) + .15 * a / max(1, n); before = max(((best[q][0], q) for q in range(j) if can[q][0] < i and can[q][2] <= a), default=(0, None))
        best.append((own + before[0], before[1]))
    got, j = {}, max(range(len(can)), key=lambda q: best[q][0]) if can else None
    while j is not None:
        i, a, b, r = can[j]; got[i] = (a, b, r); j = best[j][1]
    for i, a, b, r in sorted(can, key=lambda c: -c[3]):                       # spoken in another order: only what is really clear
        if i not in got and r > .8 and all(b <= x or a >= y for x, y, _ in got.values()):
            got[i] = (a, b, r)
    return got


def whole(got, sentences, heard, quiet):
    """A word the ear wrote wrongly at the edge of a sentence still belongs to it: no pause between, and a word is missing there."""
    pause = lambda i: any(y - x > .3 and x < heard[i + 1][1] + .25 and y > heard[i][2] - .25 for x, y in quiet); used = {j for a, b, _ in got.values() for j in range(a, b)}
    for i, (a, b, r) in list(got.items()):
        k = len(sentences[i].split())
        while a > 0 and b - a < k and a - 1 not in used and not pause(a - 1):
            a -= 1; used.add(a)
        while b < len(heard) and b - a < k and b not in used and not pause(b - 1):
            used.add(b); b += 1
        got[i] = (a, b, r)
    return got


def edges(a, b, before, after, quiet, total):
    """The ear's times are only rough. The cut goes into the real silence beside the words."""
    s = [(y - x, y) for x, y in quiet if x < a + .25 and y > max(a - .9, before - .2 if before is not None else 0) and y < b]; t = [(y - x, x) for x, y in quiet if x < b + .6 and y > b - .25 and x > a]      # of several the longest: a short one is a gap inside a word
    left = max(0, (max(s)[1] if s else max(a - .08, (before + a) / 2 if before is not None else 0)) - .07)
    return left, min(total, (max(t)[1] if t else min(b + .12, (after + b) / 2 if after is not None else total)) + .12)


def listen(ear, x, quiet, lang):
    """Piece by piece, cut in the silences, and without showing the ear the script: shown the script it "hears" it, or skips the beginning."""
    end, cuts = len(x) / 16000, [0.0]; long = [(a + b) / 2 for a, b in quiet if b - a > .35]
    for i, c in enumerate(long):
        nxt = long[i + 1] if i + 1 < len(long) else end
        if c - cuts[-1] > 3 and nxt - cuts[-1] > 12:
            cuts.append(c)
    out = []
    for a, b in zip(cuts, cuts[1:] + [end]):
        y = x[int(a * 16000):int(b * 16000)]; top = np.abs(y).max() if len(y) else 0
        if len(y) > 4000 and top > .004:
            out += [(w.word, a + w.start, a + w.end) for g in ear.transcribe(y / top * .7, language=lang, word_timestamps=True, condition_on_previous_text=False, no_speech_threshold=.8)[0] for w in g.words]
    return out


def take(folder, files, who=None):
    from faster_whisper import WhisperModel
    from scipy.io import wavfile
    p, s = scene_of(folder); lang = s.get("language", "en"); mine = [i for i, q in enumerate(s["phrases"]) if who in (None, str(q["who"]))]
    if not mine:
        sys.exit(f"no figure \"{who}\". There are: {', '.join(dict.fromkeys(str(q['who']) for q in s['phrases']))}")
    texts = [s["phrases"][i]["text"] for i in mine]; box = os.path.join(os.path.dirname(os.path.abspath(p)), "my_voice"); os.makedirs(box, exist_ok=True)
    ear, found = WhisperModel("small", device="cpu", compute_type="int8"), {}
    for f in files:
        x = load(f, SR); e = loudness(x); bad, line = judge(x, e); quiet = quiet_places(e, line)
        for b in bad:
            print(f"THE RECORDING {os.path.basename(f)}: {b}")
        heard = listen(ear, load(f, 16000).astype(np.float32), quiet, lang)
        for k, (a, b, r) in whole(find(texts, heard, lang), texts, heard, quiet).items():
            t0, t1 = edges(heard[a][1], heard[b - 1][2], heard[a - 1][2] if a else None, heard[b][1] if b < len(heard) else None, quiet, len(x) / SR)
            cut = x[int(t0 * SR):int(t1 * SR)].copy(); m = min(len(cut) // 4, int(.015 * SR)); cut[:m] *= np.linspace(0, 1, m); cut[-m:] *= np.linspace(1, 0, m)
            found[mine[k]] = (cut, r, t0, t1, "".join(w for w, _, _ in heard[a:b]).strip())
    for i, (cut, r, t0, t1, said) in sorted(found.items()):
        q, w = s["phrases"][i], os.path.join(box, f"{i:02d}.wav"); wavfile.write(w, SR, np.clip(cut, -1, 1).astype(np.float32))
        if q.get("wav") != w:
            q["wav_before"] = q.get("wav")
        q["wav"] = w; print(f"{'good  ' if r > .8 else 'LISTEN'} {i:2d}  {t0:6.1f}-{t1:5.1f} s  {q['text']}" + ("" if r > .8 else f"   (heard: {said})"))
    save(p, s); left = [i for i in mine if i not in found and not str(s["phrases"][i].get("wav", "")).startswith(box)]
    for i in left:
        print(f"MISSING {i:2d}  {s['phrases'][i]['text']}")
    print(f"{len(found)} of {len(mine)} sentences are in the film now." + (" The missing ones: record only them, then \"take\" again; until then our voice speaks them, that sounds like two different people." if left else "")
          + " Listen to the ones marked LISTEN (folder my_voice). Now make the sound: mouths and captions follow.")
    return len(left)


def off(folder):
    p, s = scene_of(folder); n = 0
    for q in s["phrases"]:
        if "wav_before" in q:
            old = q.pop("wav_before"); q.pop("wav", None); n += 1
            if old:
                q["wav"] = old
    save(p, s); print(f"{n} sentences have their voice of before. Your recordings stay in my_voice.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace"); a = sys.argv[1:]; name = a.pop(a.index("--who") + 1) if "--who" in a[:-1] else None; a = [q for q in a if q != "--who"]
    if len(a) == 2 and a[0] in ("sheet", "off"):
        {"sheet": sheet, "off": off}[a[0]](a[1])
    elif len(a) > 2 and a[0] == "take":
        take(a[1], a[2:], name)
    else:
        sys.exit(__doc__)
