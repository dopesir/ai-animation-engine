"""Is it worth downloading this stream? Looks inside a YouTube video in about 5 seconds, without downloading it and without an AI.

    python shared/stream_look.py VIDEO_ID_OR_LINK [more ...]

YouTube keeps one small picture for every 10 seconds of a video and writes down what is said. Both are read here.
What our own verdicts taught (27 Dec 2026, 21 streams that moment_check.py had judged, 9 with a good moment, 12 without):
  - too dark: every good stream was bright (57 or more of 255), 8 of the 12 bad ones were darker than that
  - nobody reacts: streams without a voice, or with hardly any "what / no way / oh my god", never gave a moment
  - people who only talk: more than a sixth of the pictures hardly change
  - the "most replayed" curve said NOTHING about whether a stream is good (bad ones had the highest peaks)
Inside a stream a good moment is a place where somebody reacts AND something is decided ("dead", "wiped", "won"): all three
YES we could compare were in the top 5 percent of their stream by that count.
It only sorts and drops. The real verdict still comes from moment_check.py.
"""
import concurrent.futures as cf
import io
import json
import os
import re
import sys
import time
import urllib.request

import numpy as np

KEEP = (__import__("os").environ.get("ENGINE_WORK", "C:/engine_work") + "/stream_look")
BRIGHT, TOO_DARK, DARK_MOMENT, STILL, FEW_REACTIONS, GOOD_MOMENT = 55, 45, 33, .18, 1.5, 4.0
REACT = {"what": 1, "wait": 1, "no": .7, "oh": .7, "whoa": 1.5, "woah": 1.5, "wow": 1.2, "bro": .5, "dude": .6, "god": 1.2, "gosh": 1.5, "holy": 1.5, "damn": 1, "yes": .7,
         "insane": .8, "crazy": .5, "jesus": 1.5, "laughter": 1.2, "screaming": 2, "huh": .8, "stop": .6, "run": .6, "help": .6, "sorry": .6}
DECIDED = {"died": 2, "dead": 2, "die": 1.2, "killed": 2, "kill": 1, "wipe": 2, "wiped": 2, "won": 1.5, "win": 1, "beat": 1.2, "dropped": .7, "broke": 1, "fell": 1.5, "falling": 1,
           "missed": 1, "try": .5, "gone": 1, "lost": 1.2, "survived": 2, "explode": 1.5, "exploded": 2, "clutch": 2, "easy": .3, "nice": .8, "down": .4}
BIN = 5


def _get(url):
    for k in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read()
        except OSError:
            time.sleep(1.5 * (k + 1))
    return None


def read(vid: str, info: dict | None = None):
    """(pictures, seconds per picture, [(second, word)], length, English?) or None if the internet did not deliver."""
    from PIL import Image
    p = os.path.join(KEEP, vid + ".npz")
    if os.path.exists(p):
        z = np.load(p)
        return z["pics"], float(z["step"]), json.loads(str(z["words"])), float(z["length"]), bool(z["english"])
    if info is None:
        import stream_finder
        info = stream_finder.ydl().extract_info("https://www.youtube.com/watch?v=" + vid, download=False)
    sb = max((f for f in info.get("formats") or [] if str(f.get("format_id", "")).startswith("sb") and f["width"] <= 160), key=lambda f: f["width"], default=None)
    pics, step = [], 10.0
    if sb:
        step = 1 / (sb.get("fps") or .1)
        for fr in sb["fragments"]:
            raw = _get(fr["url"])
            if raw is None:
                return None
            im, h, w = np.asarray(Image.open(io.BytesIO(raw)).convert("RGB")), sb["height"], sb["width"]
            pics += [im[r * h:r * h + h, c * w:c * w + w] for r in range(im.shape[0] // h) for c in range(im.shape[1] // w)]
    length = float(info.get("duration") or 0)
    pics = np.array(pics[:int(length / step) + 1]) if pics else np.zeros((0, 90, 160, 3), np.uint8)
    words, auto, own = [], info.get("automatic_captions") or {}, info.get("subtitles") or {}
    tracks = auto.get("en-orig") or own.get("en") or auto.get("en")
    english = bool(auto.get("en-orig") or own.get("en")) or not auto       # "en" alone is a machine translation of another language
    if tracks:
        url = next((t["url"] for t in tracks if t.get("ext") == "json3"), None)
        raw = _get(url) if url else None
        if url and raw is None:
            return None
        for e in json.loads(raw).get("events", []) if raw else []:
            words += [((e["tStartMs"] + s.get("tOffsetMs", 0)) / 1000, s["utf8"].strip()) for s in e.get("segs") or [] if s.get("utf8", "").strip()]
    os.makedirs(KEEP, exist_ok=True)
    np.savez_compressed(p, pics=pics, step=step, words=json.dumps(words), length=length, english=english)
    return pics, step, words, length, english


def count(words, length):
    """How much is reacted and decided in every 20 seconds, one number for each 5 seconds."""
    n = int(length // BIN) + 1
    a, b = np.zeros(n), np.zeros(n)
    seen = {}
    for t, w in words:
        for k in re.findall(r"[a-z]+", w.lower()):
            j = min(n - 1, int(t // BIN))
            seen[j, k] = seen.get((j, k), 0) + 1
            if seen[j, k] > 3:                                  # "no no no no no no no" is one shout, not seven
                continue
            a[j] += REACT.get(k, 0)
            b[j] += DECIDED.get(k, 0)
    A, B = np.convolve(a, np.ones(4), "same"), np.convolve(b, np.ones(4), "same")
    return A * (1 + np.minimum(B, 4) / 2), a.sum() / max(1, length) * 60


def judge(vid: str, info: dict | None = None, n: int = 8) -> dict | None:
    got = read(vid, info)
    if got is None:
        return None
    pics, step, words, length, english = got
    grey = pics.astype(np.float32).mean(3) if len(pics) else np.zeros((1, 1, 1), np.float32)
    light = grey.mean((1, 2))
    change = np.abs(np.diff(grey, axis=0)).mean((1, 2)) if len(grey) > 1 else np.zeros(1)
    value, per_min = count(words, length)
    at = lambda s: light[max(0, int((s - 15) / step)):int((s + 15) / step) + 1]
    moments = []
    for j in np.argsort(-value):
        s = j * BIN
        if value[j] <= 0 or len(moments) == n:
            break
        if s < 30 or s > length - 10 or any(abs(s - m["at"]) < 45 for m in moments):    # the first seconds are a preview of later ones
            continue
        b = float(at(s).mean()) if len(at(s)) else 0
        moments.append({"at": int(s), "value": round(float(value[j]) * min(1, b / BRIGHT), 1), "bright": round(b),
                        "says": " ".join(w for t, w in words if s - 6 <= t <= s + 12)[:150]})
    moments.sort(key=lambda m: -m["value"])
    good = [m for m in moments if m["value"] >= GOOD_MOMENT and m["bright"] >= DARK_MOMENT]      # a boss at night may be darker than the whole stream
    bright, still, talk = float(np.median(light)), float((change < 8).mean()), len(words) / max(1, length) * 60
    why = ("not English" if not english else f"too dark ({bright:.0f}, good ones have {BRIGHT} or more)" if bright < TOO_DARK else
           f"people talk, the picture hardly moves ({still:.0%} still)" if still >= STILL else "" if talk < 10 else
           f"hardly anybody reacts ({per_min:.1f} a minute)" if per_min < FEW_REACTIONS else "no place where somebody reacts and something is decided" if not good else "")
    score = 1.0 if talk < 10 else sum(m["value"] for m in good[:4]) / 4 * min(1, bright / BRIGHT) ** 2 * min(1, 2700 / max(1, length)) ** .5     # long streams have more of everything; without a voice nothing can be counted: possible, but last
    return {"drop": why, "score": round(score, 1), "bright": round(bright), "still": round(still, 2), "reactions_per_min": round(per_min, 1), "voice": talk >= 10, "moments": good[:n]}


def clean(days: int = 14) -> None:
    if os.path.isdir(KEEP):
        for f in os.scandir(KEEP):
            if f.name.endswith(".npz") and time.time() - f.stat().st_mtime > days * 86400:
                os.remove(f.path)


def main() -> int:
    ids = [re.sub(r".*(?:v=|youtu\.be/|shorts/|live/)([\w-]{11}).*", r"\1", a) for a in sys.argv[1:]]
    if not ids:
        sys.exit(__doc__)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    with cf.ThreadPoolExecutor(5) as ex:
        for v, r in zip(ids, ex.map(judge, ids)):
            if r is None:
                print(v, "INTERNET TOO SLOW, says nothing about the video")
                continue
            print(v, "DROP: " + r["drop"] if r["drop"] else f"LOOK CLOSER, score {r['score']}", f"(bright {r['bright']}, reactions {r['reactions_per_min']} a minute)")
            for m in r["moments"][:5]:
                print(f"   {m['at'] // 60}:{m['at'] % 60:02d}  {m['value']:5}  {m['says'][:110]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
