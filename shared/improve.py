"""MAKE IT BETTER. For every finished film, also one from another tool or another day. (31 December 2026)

    python shared/improve.py FILM ["what the person said, word for word"]      large pictures of every shot, the mistakes in order of weight, the plan of this round
    python shared/improve.py after NEW_FILM OLD_FILM "what was changed"        is it really better? Two strangers see both and do not know which is new
    add --own to either: nobody else can look (no subagent, no second chat): you look yourself, and tell the person that only you have looked

Why: a person got a film with a thumb like a sausage and a photo out of focus. They wrote "make it better" and the AI answered "done". It had no way to go. This is the way.
It never says that a film is finished. It says what is wrong, what comes first and whether the last step helped. Everything is kept in improve.json beside the film.
"""
import glob
import hashlib
import json
import os
import random
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from ask_llm import ask, load  # noqa: E402

LOOK = {"hands": "every hand: five fingers of the right length, thumb on the right side and not like a stick, the hand joined to the sleeve, really holding what it holds",
        "heads": "every head, hair, body, also the small ones far behind: nothing see-through that is solid, no part missing, nothing floating or doubled",
        "in_front": "nothing that belongs elsewhere runs through or in front of a head, a word or the main thing (lamp, cord, post, steam)",
        "focus": "is the thing this moment is about sharp, bright and big enough to be understood on a phone",
        "space": "a quarter of the picture or more that is empty or black without a reason; people standing at the edge",
        "words": "captions there, readable, not over a face, right words; signs not cut off"}
SAY = "Now tell the person in their language, in your own words, before you do anything: what is good, EVERY mistake with its second, which of them you repair now, and why it happened. Never only \"okay\" or \"done\". WRITE THAT MESSAGE NOW, before your next command, then go on at once without waiting for an answer: whoever waits an hour and hears nothing thinks nothing happens. A word again after every repair they can look at."


def run(*a):
    return subprocess.run(a, check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=300).stdout


def probe(film):
    d = json.loads(run("ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", film))
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    return float(d["format"]["duration"]), v["width"], v["height"], any(s["codec_type"] == "audio" for s in d["streams"])


def moments(film, dur, most=14):
    """-> seconds to look at, seconds of the cuts, what can be measured. A long shot is looked at more than once."""
    a = np.frombuffer(run("ffmpeg", "-v", "error", "-i", film, "-vf", "fps=8,scale=72:128,format=gray", "-f", "rawvideo", "-"), np.uint8).reshape(-1, 128, 72).astype(float)
    d = np.abs(np.diff(a, axis=0)).mean((1, 2)) if len(a) > 1 else np.zeros(1)
    cuts = [(i + 1) / 8 for i in range(len(d)) if d[i] > 12 and d[i] > 3 * np.median(d[max(0, i - 4):i + 5])]
    edges, ts = [0.0, *cuts, dur], []
    for x, y in zip(edges, edges[1:]):
        if y - x >= .35:
            k = max(1, round((y - x) / 2.5)); ts += [round(x + (y - x) * (i + .5) / k, 2) for i in range(k)]
    ts = [ts[round(i * (len(ts) - 1) / (most - 1))] for i in range(most)] if len(ts) > most else ts or [dur / 2]
    facts, still = [], d < .25
    run_, best, at = 0, 0, 0
    for i, s in enumerate(still):
        run_ = run_ + 1 if s else 0
        if run_ > best:
            best, at = run_, i - run_ + 1
    if best / 8 >= 1.5:
        facts.append(f"the picture stands completely still for {best / 8:.1f} s from second {at / 8:.1f}")
    low = a[:, 102:]
    if low.mean() < 45 and low.std(axis=(1, 2)).mean() < 14:
        facts.append("the lowest fifth of the picture is dark and empty nearly all the time")
    return ts, [round(c, 1) for c in cuts], facts


def sound(film):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", film, "-vn", "-af", "silencedetect=n=-50dB:d=0.7,ebur128", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=300).stderr
    out = [f"dead silence of {float(m.group(1)):.1f} s" for m in re.finditer(r"silence_duration: ([\d.]+)", e)][:3]
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
    if lufs and not -19 <= float(lufs[-1]) <= -11:
        out.append(f"the whole film is too {'quiet' if float(lufs[-1]) < -19 else 'loud'} ({lufs[-1]} LUFS, right is about -15)")
    return out


def frame(film, t):
    raw = run("ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", film, "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-")
    import io
    return Image.open(io.BytesIO(raw)).convert("RGB")


def halves(im):
    """The two halves of one moment beside each other, large: in a small picture nobody sees a broken thumb."""
    w, h = im.size
    if h > w:
        a, b = im.crop((0, 0, w, int(h * .54))), im.crop((0, int(h * .46), w, h))
    else:
        a, b = im.crop((0, 0, int(w * .54), h)), im.crop((int(w * .46), 0, w, h))
    k = 860 / a.width; a, b = [x.resize((860, round(x.height * k)), Image.LANCZOS) for x in (a, b)]
    s = Image.new("RGB", (1730, max(a.height, b.height)), "white"); s.paste(a, (0, 0)); s.paste(b, (870, 0)); return s


def sheet(film, ts, to, width=300):
    ims = [frame(film, t) for t in ts]; k = width / ims[0].width; h = round(ims[0].height * k); n = min(7, len(ims)); rows = -(-len(ims) // n)
    s = Image.new("RGB", (n * width, rows * (h + 26)), "white"); d = ImageDraw.Draw(s); f = ImageFont.load_default(size=18)
    for i, (t, im) in enumerate(zip(ts, ims)):
        x, y = i % n * width, i // n * (h + 26); s.paste(im.resize((width, h), Image.LANCZOS), (x, y + 26)); d.text((x + 6, y + 3), f"{t:.1f} s", font=f, fill="black")
    s.save(to, quality=92)


def lay(film, box):
    os.makedirs(box, exist_ok=True)
    for f in glob.glob(os.path.join(box, "*.jpg")):
        os.remove(f)
    dur, w, h, has_sound = probe(film); ts, cuts, facts = moments(film, dur)
    sheet(film, ts, os.path.join(box, "whole_film.jpg")); names = []
    for t in ts:
        halves(frame(film, t)).save(os.path.join(box, f"second_{t:05.1f}.jpg"), quality=93); names.append(f"second_{t:05.1f}.jpg")
    facts += sound(film) if has_sound else ["the film has no sound at all"]
    if min(w, h) < 1080:
        facts.append(f"it is small, {w} x {h}: a phone film has 1080 x 1920")
    return dur, ts, cuts, facts, names


def question(box, names, ts, dur, cuts, facts, wish, spoken, answer):
    look = "; ".join(f'"{k}": {v}' for k, v in LOOK.items())
    return (f"You look at a finished animated film of {dur:.0f} seconds that somebody else made, and help to make it better. You are strict, exact and kind, and you know that makers do not see their own mistakes. Open every picture in {box}, each one alone and big: whole_film.jpg (the film from left to right, with seconds), then {', '.join(names)} (upper and lower half of one moment beside each other). Read nothing else, change nothing. "
            f"Cuts at seconds {cuts or 'none'}. Measured: {'; '.join(facts) or 'nothing wrong'}. " + (f"Spoken: {spoken}. " if spoken else "") + (f'The person who ordered it says: "{wish}". Their words weigh more than your taste. ' if wish else "")
            + f"FIRST look at every one of the {len(ts)} moments for these six things and write for each \"ok\" or exactly what is wrong and where: {look}. Look twice at hands and at small people far behind. An honest \"ok\" is fine, a guessed one is not. "
            "THEN think of the whole film: does the first second make you stay, does the story come to its end, does every face show what the sentence says, do the shots differ (near, far, thing), is there something to look at all the time. "
            "BROKEN is what everybody would call a mistake (a wrong hand, a see-through head, the main thing out of focus, a story without its end). WEAK is what is right but dull. Never ask for another style or story. "
            f'Write only this JSON to {answer}: {{"moments": [one for EACH of the {len(ts)} pictures, {{"second": 0.0, "hands": "", "heads": "", "in_front": "", "focus": "", "space": "", "words": ""}}], "keep": ["two or three things that are good and must stay"], '
            '"broken": [the heaviest first, {"second": "from - to", "what": "what is wrong, so that a child finds it", "cause": "the likely reason", "repair": "what exactly to change", "check": "how one sees that it is right now"}], '
            '"weak": [at most four, the one that would bring most first, same five fields], "story_complete": true or false, "one_step": "the ONE change after the repairs that a viewer would notice most"}')


def bad_answer(a, n):
    if not isinstance(a, dict):
        return ["no answer that can be read"]
    bad, m = [], a.get("moments")
    if not isinstance(m, list) or len(m) < n or any(not isinstance(x, dict) or any(not str(x.get(k) or "").strip() for k in LOOK) for x in m):
        bad.append(f"it did not write down all six things for all {n} moments")
    for name in ("broken", "weak"):
        if not isinstance(a.get(name), list) or any(not isinstance(x, dict) or any(len(str(x.get(k) or "").strip()) < 3 for k in ("second", "what", "cause", "repair", "check")) for x in a[name]):
            bad.append(f"\"{name}\" is missing or says no second, cause, repair or check")
    if not a.get("keep"):
        bad.append("it does not say what is good")
    if not a.get("broken") and not a.get("weak"):
        bad.append("it found nothing at all: nobody looked")
    said = [k for x in m or [] if isinstance(x, dict) for k in LOOK if str(x.get(k) or "ok").strip().lower().rstrip(".") not in ("ok", "none", "n/a")] if isinstance(m, list) else []
    if said and not a.get("broken") and not a.get("weak"):
        bad.append("it saw mistakes in the moments and forgot them in the list")
    return bad


def book(film):
    p = os.path.join(os.path.dirname(film), "improve.json"); return p, load(p) or []


def write(p, L):
    with open(p, "w", encoding="utf-8") as h:
        json.dump(L, h, indent=1, ensure_ascii=False)


def digest(*files):
    return hashlib.sha1(b"".join(open(f, "rb").read() for f in files)).hexdigest()[:10]


def own_or_ask(film, title, text, answer, own):
    if own:
        q = os.path.splitext(answer)[0] + "_question.txt"
        if load(answer) is None:
            with open(q, "w", encoding="utf-8") as h:
                h.write(text)
            print(f"LOOK YOURSELF, as if somebody you do not know had made it: do what stands in\n  {q}\nopen every picture in it large, write the answer file, then run this command again with --own."); return None
        return load(answer)
    r = ask(os.path.basename(os.path.dirname(film)) or "film", title, text, answer)
    if r is None:
        print("How: start a subagent, or ask the person to open a new chat in this folder and paste:  Read the file above and do what it says.\nNeither is possible? Then the same command with --own. Do not stop here and do not say \"done\": nothing has been made better yet.")
    return r


def look(film, wish="", own=False):
    p, L = book(film); k = digest(film) + ("_" + hashlib.sha1(wish.encode()).hexdigest()[:4] if wish else ""); box = os.path.join(os.path.dirname(film), "improve", k); answer = os.path.join(box, "answer.json")
    dur, ts, cuts, facts, names = lay(film, box); spoken = ""
    for s in (os.path.splitext(film)[0] + "_script.txt", os.path.join(os.path.dirname(film), "snd", "script.txt")):
        if os.path.exists(s):
            spoken = " / ".join(x for x in open(s, encoding="utf-8").read().splitlines() if x.strip())[:1500]; break
    a = own_or_ask(film, "Make a finished film better", question(box, names, ts, dur, cuts, facts, wish, spoken, answer), answer, own)
    if a is None:
        return 2
    bad = bad_answer(a, len(ts))
    if bad:
        print("This answer does not count, ask again: " + "; ".join(bad)); os.remove(answer); return 2
    B, W = a["broken"], a["weak"]; todo = B + W[:1]
    write(p, [x for x in L if x.get("key") != k] + [{"key": k, "film": os.path.basename(film), "said": wish, "by": "own eyes only" if own else "a stranger", "measured": facts, "keep": a["keep"], "broken": B, "weak": W, "one_step": a.get("one_step", ""), "story_complete": a.get("story_complete")}])
    show = lambda i, x: f"  {i}. second {x['second']}: {x['what']}\n     because: {x['cause']}\n     repair:  {x['repair']}\n     right when: {x['check']}"
    print("\n".join(["WHAT IS GOOD AND STAYS", *(f"  + {x}" for x in a["keep"]), "", *(["MEASURED", *(f"  - {x}" for x in facts), ""] if facts else []),
                     f"THIS ROUND: repair everything that is broken ({len(B)}), then ONE step that makes it better", *(show(i, x) for i, x in enumerate(todo, 1)), "",
                     *(["LATER, not now", *(f"  - second {x['second']}: {x['what']}" for x in W[1:]), ""] if W[1:] else []),
                     *(["THE STORY HAS NO END. Finish it, that comes before everything else.", ""] if a.get("story_complete") is False else []),
                     *(["Only you have looked, nobody else. Say that to the person.", ""] if own else []),
                     "HOW: one repair, draw THAT second as a still, look at it large, only then the next. Two tries at one thing without success: take another way (hide the hand, another angle, another gesture).",
                     f"Then render the changed seconds again under a NEW name, the old film stays, and run:\n  python shared/improve.py after NEW_FILM \"{film}\" \"what was changed\"", "", SAY]))
    return 0


def after(new, old, what, own=False):
    p, L = book(new); k = digest(new, old); box = os.path.join(os.path.dirname(new), "improve", "after_" + k); os.makedirs(box, exist_ok=True); votes = []
    if digest(new) == digest(old):
        print("That is the same film twice. Nothing was changed."); return 1
    todo = next((x["broken"] for x in reversed(L) if x.get("film") == os.path.basename(old)), [])
    for turn in range(1 if own else 2):
        first = (random.Random(k).random() < .5) ^ bool(turn); pair = (new, old) if first else (old, new); names = []      # the second stranger gets them the other way round
        for tag, f in zip("AB", pair):
            ts = moments(f, probe(f)[0], 10)[0]; sheet(f, ts, os.path.join(box, f"{turn}_{tag}_whole.jpg")); names.append(f"{turn}_{tag}_whole.jpg")
            for t in ts:
                halves(frame(f, t)).save(os.path.join(box, f"{turn}_{tag}_{t:05.1f}.jpg"), quality=92); names.append(f"{turn}_{tag}_{t:05.1f}.jpg")
        ans = os.path.join(box, f"answer_{turn}.json")
        r = own_or_ask(new, "Which of two versions is better", f"Two versions of the same film, A and B. Nobody tells you which is newer. Open these pictures in {box}, each one alone and big: {', '.join(names)}. The _whole pictures show a film from left to right, the others the upper and lower half of one moment. Read nothing else. "
                       "Compare hands, heads, faces, what is sharp, light, empty places, captions, story. Which one would you rather show to others? Only if you really see no difference, say \"same\". "
                       f'Write only this JSON to {ans}: {{"better": "A|B|same", "why": "what decides it, with the second", "worse_in_the_better_one": "what the other one does better, or nothing", "still_broken_in_A": ["with the second"], "still_broken_in_B": ["with the second"]}}', ans, own)
        if r is None:
            return 2
        b = str(r.get("better", "")).strip().upper()[:1]
        votes.append({"vote": "new" if b == "AB"[0 if first else 1] else "old" if b in ("A", "B") else "same", "why": r.get("why", ""), "lost": r.get("worse_in_the_better_one", ""), "still": r.get("still_broken_in_A" if first else "still_broken_in_B") or []})
    v = {x["vote"] for x in votes}; verdict = "BETTER" if v == {"new"} else "WORSE" if v == {"old"} else "NOT CLEARLY BETTER"
    still = [s for x in votes for s in x["still"]]
    write(p, [x for x in L if x.get("key") != k] + [{"key": k, "film": os.path.basename(new), "after": os.path.basename(old), "changed": what, "verdict": verdict, "by": "own eyes only" if own else "two strangers", "votes": votes}])
    print(f"{verdict}: {what}"); print("\n".join(f"  {x['vote']}: {x['why']}" + (f" Lost: {x['lost']}" if len(str(x['lost'])) > 9 else "") for x in votes))
    if todo:
        print("Look at each of these yourself in the new film:\n" + "\n".join(f"  second {x['second']}: {x['what']}" for x in todo))
    print("STILL WRONG\n" + ("\n".join(f"  - {s}" for s in still) or "  they named nothing. They do not find everything"))
    print({"BETTER": "Keep the new one.", "WORSE": "Go back to the old one and say so. Take another way for the same mistake.", "NOT CLEARLY BETTER": "The step was too small or helped and hurt at once. Do not sell it as better: say it, and take a bigger step."}[verdict])
    print("Show the person the OLD and the NEW one, say what changed, what is still wrong, and ask: shall I go on with the next round? Next round: python shared/improve.py " + (f"\"{old}\"" if verdict == "WORSE" else f"\"{new}\""))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace"); a = [x for x in sys.argv[1:] if x != "--own"]; own = "--own" in sys.argv
    if a[:1] == ["after"] and len(a) == 4 and all(os.path.isfile(x) for x in a[1:3]):
        sys.exit(after(os.path.abspath(a[1]), os.path.abspath(a[2]), a[3], own))
    if a and a[0] != "after" and len(a) <= 2 and os.path.isfile(a[0]):
        sys.exit(look(os.path.abspath(a[0]), a[1] if len(a) > 1 else "", own))
    sys.exit(__doc__)
