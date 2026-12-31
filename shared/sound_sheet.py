"""See a sound. For everybody who cannot hear: Claude, and agents without ears.

    python shared/sound_sheet.py VIDEO_OR_SOUND [--from 0 --to 60]        writes NAME_sound.jpg and NAME_sound.json

The picture shows, over time: loudness (white), hits (yellow lines), silence (blue), the spoken words, and below it the
spectrum: deep sounds at the bottom, voice in the middle, hiss and sparkle at the top. The json has the same as numbers:
loudness per half second, hits, silent places, beats per minute (only when regular), words with times.
It says WHEN something sounds and HOW LOUD, and what is said. It cannot say whether music is beautiful or a voice touching: ask the user.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

SR = 16000
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def read(path, a, b):
    cut = ["-ss", str(a)] + (["-t", str(b - a)] if b else [])
    r = subprocess.run(["ffmpeg", "-v", "error", *cut, "-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
    x = np.frombuffer(r.stdout, np.float32)
    if len(x) < SR // 2:
        sys.exit("no sound in this file: " + r.stderr.decode(errors="replace")[-200:])
    return x


def measure(x):
    n, hop = 1024, 160                                                      # 100 values per second
    w = np.hanning(n)
    y = np.pad(x, (n // 2, n // 2))
    S = np.abs(np.stack([np.fft.rfft(y[i:i + n] * w) for i in range(0, len(x), hop)])).T
    rms = np.sqrt(np.maximum(1e-12, np.convolve(x ** 2, np.ones(800) / 800, "same")[::hop][:S.shape[1]]))
    loud = 20 * np.log10(rms + 1e-6)
    L = np.log1p(100 * S)
    rise = np.maximum(0, np.diff(L, axis=1, prepend=L[:, :1])).mean(0)
    base = np.convolve(rise, np.ones(41) / 41, "same")
    k = 7
    hits = [i for i in range(k, len(rise) - k) if rise[i] == rise[i - k:i + k + 1].max() and rise[i] > 1.8 * base[i] + .02 and loud[min(len(loud) - 1, i + 3)] > -45]
    r = rise - rise.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(r, 2 * len(r))) ** 2)[:len(r)]
    ac = ac / (ac[0] + 1e-9)
    lags = np.arange(33, 101)                                                # 60 to 180 beats per minute
    bpm = None
    if len(ac) > 400:
        best = max(lags, key=lambda q: ac[q])
        if ac[best] > .25:
            bpm = round(6000 / float(best))
    quiet, i = [], 0
    while i < len(loud):
        j = i
        while j < len(loud) and loud[j] < max(-50, loud.max() - 38):
            j += 1
        if j - i > 25:
            quiet.append([round(i / 100, 2), round(j / 100, 2)])
        i = max(j, i + 1)
    return S, loud, [round(h / 100, 2) for h in hits], bpm, quiet


def words(x):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    seg, _ = WhisperModel("base.en", device="cpu", compute_type="int8").transcribe(x, language="en", word_timestamps=True, vad_filter=True)
    return [[round(float(w.start), 2), round(float(w.end), 2), w.word.strip()] for s in seg for w in s.words]


def picture(out, S, loud, hits, quiet, said, start):
    from PIL import Image, ImageDraw, ImageFont
    n = S.shape[1]
    secs, W = n / 100, 1600
    per = 20.0                                                               # seconds in one row
    rows = int(np.ceil(secs / per))
    im = Image.new("RGB", (W, 330 * rows), (12, 12, 16))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("arial.ttf", 15) if os.name == "nt" else ImageFont.load_default()
    edges = np.geomspace(60, 8000, 121)
    q = np.fft.rfftfreq(1024, 1 / SR)
    band = np.stack([S[max(1, np.searchsorted(q, a)):max(2, np.searchsorted(q, b) + 1)].mean(0) for a, b in zip(edges, edges[1:])])
    v = 20 * np.log10(band + 1e-5)
    v = np.clip((v - np.percentile(v, 99.5) + 60) / 60, 0, 1)
    X = lambda t: int((t % per) / per * W)
    for r in range(rows):
        y0, a, b = r * 330, int(r * per * 100), min(n, int((r + 1) * per * 100))
        m = v[::-1, a:b]
        rgb = np.stack([np.clip(m * 1.8, 0, 1), np.clip(m * 1.8 - .7, 0, 1), np.clip(.55 * m + (m > .85) * .4, 0, 1)], -1)
        im.paste(Image.fromarray((rgb * 255).astype(np.uint8)).resize((max(1, int((b - a) / 100 / per * W)), 180)), (0, y0 + 145))
        for s, e in quiet:
            s2, e2 = max(s, r * per), min(e, (r + 1) * per - .001)
            if s2 < e2:
                d.rectangle((X(s2), y0 + 20, X(e2), y0 + 100), fill=(20, 50, 110))
        for h in hits:
            if r * per <= h < (r + 1) * per:
                d.line((X(h), y0 + 20, X(h), y0 + 100), fill=(230, 190, 40))
        d.line([(X(i / 100) if i < b - 1 else X((b - 1) / 100), y0 + 100 - int(np.clip((loud[i] + 60) / 60, 0, 1) * 78)) for i in range(a, b, 2)], fill="white", width=2)
        for s in range(int(per) + 1):
            d.text((int(s / per * W) + 2, y0 + 2), str(int(start + r * per + s)), font=f, fill=(150, 150, 150))
        last = [-99, -99]
        for s, _, w in said or []:
            if r * per <= s < (r + 1) * per:
                k = 0 if X(s) > last[0] else 1
                d.text((X(s), y0 + 104 + 18 * k), w, font=f, fill=(140, 255, 170))
                last[k] = X(s) + d.textlength(w + " ", font=f)
    im.save(out, quality=88)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--from", dest="a", type=float, default=0)
    ap.add_argument("--to", dest="b", type=float, default=0)
    a = ap.parse_args()
    x = read(a.file, a.a, a.b)
    S, loud, hits, bpm, quiet = measure(x)
    said = words(x)
    stem = os.path.splitext(a.file)[0] + "_sound"
    picture(stem + ".jpg", S, loud, hits, quiet, said, a.a)
    half = [round(float(loud[i:i + 50].max()), 1) for i in range(0, len(loud), 50)]
    json.dump({"from": a.a, "seconds": round(len(x) / SR, 2), "loudness_db_per_half_second": half, "hits": hits, "beats_per_minute": bpm, "silence": quiet, "words": said}, open(stem + ".json", "w", encoding="utf-8"))
    print(f"{len(x) / SR:.1f} s, {len(hits)} hits, " + (f"about {bpm} beats a minute" if bpm else "no regular beat") + f", silent places: {quiet or 'none'}")
    print("said:", " ".join(w for _, _, w in said) if said else ("nothing" if said == [] else "no speech tool here"))
    print(stem + ".jpg")


if __name__ == "__main__":
    main()
