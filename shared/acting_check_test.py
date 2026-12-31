"""Draws a simple puppet scene with a real voice, then hides one fault at a time. acting_check.py must find each, and say nothing about the good one.

    python shared/acting_check_test.py
"""
import copy
import math
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import acting_check as A  # noqa: E402

FPS, W, H = 30, 270, 480


def scene(style, seed):
    """One good performance. style: smooth, paper (held poses, 12 steps a second) or shapes (8 fixed mouths)."""
    r = np.random.default_rng(seed)
    with open(os.path.join(HERE, "test_data", "acting_timeline.json"), encoding="utf-8") as f:
        t = json.load(f)
    n = t["total_frames"]
    hold = lambda v: np.array([v[int(int(i * 12 / FPS) * FPS / 12)] for i in range(n)]) if style == "paper" else np.array(v)
    people = {}
    for k, who in enumerate(("owen", "clara")):
        m = np.array([v["open"] if v["speaker"] == who else 0 for v in t["visemes"]], float)
        if style != "smooth":
            m = np.round(m / max(m.max(), .01) * 4) / 4
        m, x0, s = hold(m), 80 + 110 * k, np.arange(n) / FPS
        wave = lambda a, f: a * np.sin(2 * np.pi * f * s + r.uniform(0, 6))
        pt = lambda x, y, a: np.stack([hold(x + wave(a, .5)), hold(y + wave(a * .6, .4))], 1).tolist()
        pts = {"head": pt(x0, 150, 5), "hand_left": pt(x0 - 30, 260, 30), "hand_right": pt(x0 + 30, 260, 30), "hip": pt(x0, 290, 3)}
        people[who] = {"height": 300, "mouth": m.tolist(), "mouth_box": [[h[0] - 9, h[1] + 6, 18, 14] for h in pts["head"]],
                       "feet": {"left": [[x0 - 14, 440, 1]] * n, "right": [[x0 + 14, 440, 1]] * n}, "points": pts, "blinks": [1.1, 4.2, 7.9]}
    return {"fps": FPS, "people": people, "lines": [{"who": q["speaker"], "start": q["start"], "end": q["end"]} for q in t["lines"]]}


def draw(d):
    import cv2
    n, out = len(d["people"]["owen"]["mouth"]), []
    for i in range(n):
        im = np.full((H, W), 200, np.uint8)
        for p in d["people"].values():
            h = tuple(int(v) for v in p["points"]["head"][i])
            cv2.circle(im, h, 26, 235, -1)
            cv2.ellipse(im, (h[0], h[1] + 13), (7, 1 + int(6 * min(1, p["mouth"][i] or 0))), 0, 0, 360, 30, -1)
        out.append(im)
    return np.stack(out).astype(np.int16)


def shift(v, k):
    return ([0.0] * k + v)[:len(v)] if k > 0 else v[-k:] + [0.0] * -k


def cut_away(d):
    """The camera leaves the speaker in the middle of every long sentence: the line is split, the second half is offscreen."""
    out = []
    for q in d["lines"]:
        c = q["start"] + .6 * (q["end"] - q["start"])
        if q["end"] - q["start"] < 1.5:
            out.append(q)
            continue
        out += [{**q, "end": c}, {**q, "start": c, "offscreen": True}]
        p = d["people"][q["who"]]
        for j in range(int(c * FPS) + 1, min(len(p["mouth"]), int(q["end"] * FPS) + 12)):
            p["mouth"][j] = None
    d["lines"] = out
    return d


def spoil(name, d, r):
    p = d["people"]["owen"]
    i = int(r.integers(60, 200))
    if name == "mouth_off":
        p["mouth"] = shift(p["mouth"], int(r.choice([-8, -6, 6, 9])))
    elif name == "mouth_not_the_words":
        p["mouth"] = [float(.5 + .5 * np.sin(j * .9 + i)) if v or any(p["mouth"][max(0, j - 6):j + 6]) else 0.0 for j, v in enumerate(p["mouth"])]
    elif name == "mouth_open_in_silence":
        p["mouth"][115:150] = [.7] * 35
    elif name == "foot_slides":
        p["feet"]["left"] = [[x + max(0, min(j - i, 20)) * .5, y, o] for j, (x, y, o) in enumerate(p["feet"]["left"])]
    elif name in ("stiff_speaker", "frozen_body"):
        a, b = (200, 262) if name == "stiff_speaker" else (100, 175)
        for q in p["points"].values():
            q[a:b] = [q[a]] * (b - a)
    elif name == "never_blinks":
        p["blinks"] = [.8]
    elif name == "no_data":
        p["mouth_box"] = [None] * len(p["mouth"])
    elif name == "face_cut_off":
        for q in (*p["points"].values(), p["mouth_box"], *p["feet"].values()):
            q[:] = [[v[0] - 76, *v[1:]] for v in q]
    elif name == "speaker_not_seen":                               # half the tries: written, but no mouth; the others: nobody wrote her down
        if i % 2:
            p["mouth"] = [None] * len(p["mouth"])
        else:
            d["lines"][0]["who"] = "nobody_knows"
    return d


FAULTS = ["mouth_off", "mouth_not_the_words", "mouth_open_in_silence", "mouth_not_drawn", "foot_slides", "stiff_speaker", "frozen_body", "never_blinks", "no_data", "face_cut_off", "speaker_not_seen"]


def held(kind):
    """Six seconds, one hand, one glass near it. 27 Dec: nobody noticed glasses that lay on open hands and floated beside them."""
    rows, n = [], 180
    for i in range(n):
        up = 1 if kind == "ignores_the_lean" else min(1, i / 25)
        hx, hy = 500 + 40 * up + 14 * np.sin(i / 9), 900 - 130 * up + 8 * np.sin(i / 13)
        x, y = {"on_the_hand": (hx + 5, hy - 20), "beside_the_hand": (hx - 70, hy + 9), "stands_on_the_table": (470, 930),
                "ignores_the_lean": (520 + 6 * np.sin(i / 16), 790 - 18 * np.sin(i / 11)), "falls_past": (560, 500 + 9 * i), "lantern_of_a_still_man": (510, 880)}[kind]
        if kind == "lantern_of_a_still_man":
            hx, hy = 500, 900
        rows.append([["!lantern" if "lantern" in kind else "glass", float(x), float(y), "theo_2", float(hx), float(hy), 1.0]] if np.hypot(x - hx, y - hy) < 170 else [])
    return bool(A.not_held({"fps": FPS, "shots": ["s1"] * n, "by_hands": rows}))


def stands_still():
    """28 Dec 2026: a frozen shot must be found, also without a line and with a moving camera; real acting, a slow big one and an acting shadow must pass."""
    def film(move, **more):
        rows = []
        for i in range(90):                                    # 3 s; the whole figure drifts with 1 % sway as every figure does
            t, sway = i / 30, 4 * math.sin(i / 9)
            hand = {"none": 0, "grab": 160 * min(1, max(0, (t - 1.2) / .25)), "slow": 600 * t / 3, "early": 160 * min(1, t / .25)}.get(move, 0)
            rows.append({"theo": {"size": 850, "body": [500 + sway, 900], "head": [500 + sway, 500], "hands": [[400 + sway, 800], [600 + sway + hand, 800]]}, **{k: f(t) for k, f in more.items()}})
        return A.nobody_acts({"fps": 30, "people": {}, "lines": [], "shots": ["s1"] * 90, "camera_still": [False] * 90, "figures": rows})
    speaks = lambda lines: A.nobody_acts({"fps": 30, "shots": ["s1"] * 90, "lines": lines, "people": {"walter": {"height": 800, "mouth": [0] * 90, "points": {
        k: [[x + i, y] for i in range(90)] for k, x, y in (("head", 500, 300), ("hip", 500, 700), ("hand_left", 400, 700), ("hand_right", 600, 700))}}}})
    line = [{"who": "walter", "start": 0.0, "end": 3.0}]
    return [k for k, got, want in (("frozen", film("none"), 1), ("grab", film("grab"), 0), ("slow and big", film("slow"), 0), ("acts once, then stands 2.5 s", film("early"), 1),
                                   ("its shadow acts", film("none", **{"~shadow": lambda t: [[300 + 90 * t, 400]]}), 0), ("its shadow stands too", film("none", **{"~shadow": lambda t: [[300, 400]]}), 1),
                                   ("3D speaker, only the camera moves", speaks(line), 1), ("3D, a thing is shown, nobody speaks", speaks([]), 0)) if len(got) != want]


def main():
    sound, bad = A.voice(os.path.join(HERE, "test_data", "acting_voice.wav"), FPS), 0
    found = dict.fromkeys(FAULTS, 0)
    tries = cuts = 0
    for style in ("smooth", "paper", "shapes"):
        for seed in range(3):
            tries += 1
            good, r = scene(style, seed), np.random.default_rng(seed + 50)
            f = A.judge(good, sound, draw(good))
            if f:
                bad += 1
                print("GOOD scene blamed:", style, seed, f[:3])
            quiet = copy.deepcopy(good)                            # a third figure that never says a word
            quiet["people"]["cat"] = {**copy.deepcopy(good["people"]["clara"]), "mouth": [0.0] * len(good["people"]["clara"]["mouth"])}
            f = A.judge(quiet, sound, draw(good))
            if f:
                bad += 1
                print("GOOD silent figure blamed:", style, seed, f[:3])
            quiet["people"]["cat"]["mouth"][115:150] = [.7] * 35
            if "mouth_open_in_silence" not in {x["fault"] for x in A.judge(quiet, sound, draw(good))}:
                bad += 1
                print("missed: the silent figure opens its mouth", style, seed)
            f = [x for x in A.judge(cut_away(copy.deepcopy(good)), sound) if x["fault"] in ("mouth_not_the_words", "mouth_off", "speaker_not_seen")]
            if f:
                bad += 1
                print("GOOD scene with cuts blamed:", style, seed, f[:3])
            kinds = {x["fault"] for x in A.judge(cut_away(spoil("mouth_not_the_words", copy.deepcopy(good), r)), sound)}
            cuts += bool(kinds & {"mouth_not_the_words", "mouth_off"})
            for name in FAULTS:
                d = spoil(name, copy.deepcopy(good), r)
                pic = draw(d)
                if name == "mouth_not_drawn":                      # the file says it moves, the drawing keeps it shut
                    q = copy.deepcopy(d)
                    q["people"]["owen"]["mouth"] = [0.0] * len(q["people"]["owen"]["mouth"])
                    pic = draw(q)
                kinds = {x["fault"] for x in A.judge(d, sound, pic)}
                hit = name in kinds or (name == "mouth_off" and "mouth_not_the_words" in kinds)
                found[name] += hit
                if not hit:
                    print("missed", name, style, seed, kinds)
    for k, v in found.items():
        print(f"  {k:22s} found {v} of {tries}")
    print(f"  wrong mouth beside a cut: found {cuts} of {tries}")
    wrong = [k for k, fault in (("on_the_hand", 1), ("beside_the_hand", 1), ("ignores_the_lean", 1), ("lantern_of_a_still_man", 1), ("stands_on_the_table", 0), ("falls_past", 0)) if held(k) != bool(fault)]
    print("  things and hands:", f"WRONG: {wrong}" if wrong else "found 3 of 3, nothing wrong said about 2 good ones")
    bad += len(wrong)
    still = stands_still()
    print("  nobody acts:", f"WRONG: {still}" if still else "found 4 of 4, nothing wrong said about 4 good ones")
    bad += len(still)
    ok = not bad and cuts == tries and all(v == tries for v in found.values())
    print("ALL GOOD" if ok else "NOT GOOD")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
