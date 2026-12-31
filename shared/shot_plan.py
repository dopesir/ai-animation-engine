"""Is the plan of an animated scene good enough to be drawn? One second here saves hours of rendering.

    python shared/shot_plan.py PLAN.json            exit 0 = draw it. Otherwise it says what to change, in words.

Every scene that was rejected in December had its faults already in the plan: people who only talk, the same wide
picture again, "$500" on the sign while he says billions, an ending without a last blow. Write the plan FIRST:

{"format": "short",                                   short (up to 60 s) or long
 "story": {"want": "...", "obstacle": "...", "turn": "...", "feeling": "...", "end": "the last blow, what the viewer takes along",
           "question": "what the viewer asks himself after the first seconds", "expects": "what he believes will happen before the turn"},
 "first_picture": "what is already happening in picture 1, bright and readable",
 "lines": [{"who": "walter", "start": 1.6, "end": 5.3, "text": "..."}],                the real times of the finished voices
 "shots": [{"from": 0, "to": 1.4, "place": "cafe", "size": "close",                    wide, full, medium, close, detail
            "people": ["walter", "slick"],                                              from left to right in the picture
            "does": "Slick rips the card out of Walter's hand",                         the action that shows the words
            "reacts": "Walter grabs into empty air",                                    whoever does not speak
            "touches": "hand and card",                                                 people or things that really touch
            "shows": "$4.5 BILLION",                                                    words or numbers standing in the picture
            "beats": [2.4, 3.1],                                                        times when something NEW happens inside a longer shot
            "sound": "card snaps, chair creaks"}]}
Allowed on purpose, with a reason of four words or more: "quiet": "why" (a held picture), "loop": "why" (ends like it began),
"cross": "why" (left and right change sides). Keys that start with "_" are your own notes.
"""
import json
import os
import re
import sys

SIZES = ("wide", "full", "medium", "close", "detail")
NEW = {"short": 2.0, "long": 3.0}             # seconds until something new must happen
LAZY = set("""a an and at the to of in on his her their its he she they it is are while who with into as him them then still just
 talk talks talking speak speaks speaking say says saying tell tells telling explain explains explaining narrate narrates stand stands standing
 sit sits sitting look looks looking blink blinks blinking smile smiles smiling nod nods nodding wait waits waiting listen listens listening
 idle mouth moves moving gesture gestures gesturing camera viewer viewers us straight calmly slowly there here pose poses holds hold holding""".split())
UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
BIG = {"thousand": 1e3, "k": 1e3, "million": 1e6, "m": 1e6, "billion": 1e9, "b": 1e9, "trillion": 1e12}


def numbers(text):
    """All numbers in a text, spoken or written: 'four and a half billion' = '$4.5 BILLION', 'twenty sixteen' = 2016."""
    t = re.sub(r"(?<=\d),(?=\d{3})", "", (text or "").lower())
    words = re.findall(r"\d+(?:\.\d+)?|[a-z]+", t)
    out, total, cur, have = [], 0.0, 0.0, False

    def close():
        nonlocal total, cur, have
        if have:
            out.append(round(total + cur, 4))
        total, cur, have = 0.0, 0.0, False
    i = 0
    while i < len(words):
        w = words[i]
        if re.match(r"\d", w):
            if have and cur:
                close()
            cur, have = cur + float(w), True
        elif w in TENS and i + 1 < len(words) and not have and (words[i + 1] in TENS or 10 <= UNITS.get(words[i + 1], 0)):
            nxt = words[i + 1]                                     # a year: twenty sixteen, nineteen eighty is below
            v = TENS[w] * 100 + (TENS.get(nxt) or UNITS.get(nxt))
            if nxt in TENS and i + 2 < len(words) and 0 < UNITS.get(words[i + 2], 0) < 10:
                v, i = v + UNITS[words[i + 2]], i + 1
            out.append(float(v))
            i += 1
        elif w == "nineteen" and not have and i + 1 < len(words) and words[i + 1] in TENS:
            v = 1900 + TENS[words[i + 1]]
            if i + 2 < len(words) and 0 < UNITS.get(words[i + 2], 0) < 10:
                v, i = v + UNITS[words[i + 2]], i + 1
            out.append(float(v))
            i += 1
        elif w in UNITS or w in TENS:
            v = UNITS.get(w, TENS.get(w))
            if have and cur % 100 and not (cur % 100 >= 20 and v < 10 and cur % 10 == 0):
                close()
            cur, have = cur + v, True
        elif w == "hundred" and (have or (i and words[i - 1] == "a")):
            cur, have = max(1, cur) * 100, True
        elif w in BIG and (have or (i and words[i - 1] == "a")):
            total, cur, have = total + max(cur, 0 if total else 1) * BIG[w], 0.0, True
        elif w == "half" and have and i and words[i - 1] == "a":
            cur += .5
        elif w in ("and", "a") and have:
            pass
        else:
            close()
        i += 1
    close()
    return out


def lazy(does):
    """True when the action is only talking, standing or looking."""
    w = [x for x in re.findall(r"[a-z']+", (does or "").lower())]
    return len(w) < 3 or not [x for x in w if x not in LAZY and not x.endswith("'s")][1:]


def faults(p):
    out, fmt = [], p.get("format")
    if fmt not in NEW:
        return ['"format" must be short or long']
    reason = lambda d, k: len(str(d.get(k) or "").split()) >= 4
    st = p.get("story") or {}
    for k in ("want", "obstacle", "turn", "feeling", "end"):
        if len(str(st.get(k) or "").split()) < 3:
            out.append(f'story: "{k}" is missing. Without want, obstacle, turn, feeling and end nobody stays')
    if len(str(p.get("first_picture") or "").split()) < 5:
        out.append('"first_picture": say what is ALREADY happening in the very first picture (not a room that waits)')
    lines, shots = sorted(p.get("lines") or [], key=lambda x: x["start"]), p.get("shots") or []
    if not shots:
        return out + ["no shots"]
    if lines and lines[0]["start"] > 1.0 and not reason(p, "quiet"):
        out.append(f"the first words come at {lines[0]['start']:.1f} s: begin within 1 s, or give \"quiet\" a reason")
    end, seen, two, last_react, last_touch = 0.0, {}, False, 0.0, 0.0
    for i, s in enumerate(shots, 1):
        a, b, me = float(s["from"]), float(s["to"]), f"shot {i} ({s['from']}-{s['to']} s)"
        if abs(a - end) > .05:
            out.append(f"{me}: must begin where the last one ended ({end:g} s)")
        end = b
        if s.get("size") not in SIZES:
            out.append(f"{me}: size must be one of {', '.join(SIZES)}")
        if b - a < .4:
            out.append(f"{me}: {b - a:.1f} s is too short to be understood")
        ts = [a, *sorted(t for t in s.get("beats") or [] if a < t < b), b]
        gap = max(y - x for x, y in zip(ts, ts[1:]))
        if gap > NEW[fmt] + .05 and not reason(s, "quiet"):
            out.append(f"{me}: {gap:.1f} s without anything new (at most {NEW[fmt]:g}). Cut, move the camera with a new action (\"beats\"), or say why it is held (\"quiet\")")
        if lazy(s.get("does")):
            out.append(f"{me}: \"does\" is only talking, standing or looking: \"{s.get('does') or ''}\". Which action SHOWS these words? None found: change the sentence")
        key = re.sub(r"\W+", " ", str(s.get("does") or "").lower()).strip()
        if key in seen:
            out.append(f"{me}: does the same as shot {seen[key]}")
        seen.setdefault(key, i)
        if not str(s.get("sound") or "").strip():
            out.append(f"{me}: no sound for the action")
        ppl = s.get("people") or []
        if i > 1:
            q = shots[i - 2]
            if q.get("size") == s.get("size") and q.get("people") == ppl and q.get("place") == s.get("place") and s.get("size") != "detail":
                out.append(f"{me}: same people, same size, same place as the shot before, that looks like a mistake. Go clearly closer, further away or to the other one")
            both = [x for x in ppl if x in (q.get("people") or [])]
            if len(both) > 1 and q.get("place") == s.get("place") and [x for x in q["people"] if x in both] != both and not reason(s, "cross"):
                out.append(f"{me}: {' and '.join(both)} changed sides. Who stands left stays left (or \"cross\" with a reason)")
        if len(ppl) > 1:
            two = True
        if str(s.get("reacts") or "").strip():
            last_react = b
        elif two and b - last_react > 8:
            out.append(f"{me}: for {b - last_react:.0f} s nobody reacts to what is said or done. Show the other one's face or body")
            last_react = b
        if str(s.get("touches") or "").strip():
            last_touch = b
        elif b - last_touch > 12:
            out.append(f"{me}: for {b - last_touch:.0f} s nobody touches anybody or anything. Hands must do something real")
            last_touch = b
        # numbers: what is said must stand there, and nothing else
        near = " ".join(x["text"] for x in lines if x["end"] > a - 1.0 and x["start"] < b + .5)
        said = set(numbers(near))
        for n in numbers(str(s.get("shows") or "")):
            if n >= 13 and said and n not in said:
                out.append(f"{me}: \"{s['shows']}\" stands in the picture, but the words say {', '.join(f'{x:,.10g}' for x in sorted(said))}")
    for x in lines:
        there = [s for s in shots if float(s["to"]) > x["start"] - .3 and float(s["from"]) < x["end"] + 1.0]
        shown = {n for s in there for n in numbers(str(s.get("shows") or ""))}
        for n in numbers(x["text"]):
            if n >= 13 and n not in shown:
                out.append(f"line at {x['start']:.1f} s: the number {n:,.10g} is said but never stands big in the picture (\"shows\")")
    total = float(shots[-1]["to"])
    kinds = {s.get("size") for s in shots}
    if total > 10 and len(kinds) < 3:
        out.append(f"only {', '.join(sorted(map(str, kinds)))}: use at least three sizes, close for a feeling, wide for a place, detail for a thing")
    if total > 8 and not kinds & {"close"}:
        out.append("no close shot: the turn needs a face, big")
    if lines and total - lines[-1]["end"] > (1.2 if fmt == "short" else 2.5) and not reason(shots[-1], "quiet"):
        out.append(f"{total - lines[-1]['end']:.1f} s pass after the last word: stop on the blow")
    f, z = shots[0], shots[-1]
    if len(shots) > 2 and (f.get("size"), f.get("place"), f.get("people")) == (z.get("size"), z.get("place"), z.get("people")) and not reason(p, "loop"):
        out.append("the last picture is the first one again: end on something the viewer has not seen (or \"loop\" with a reason)")
    return out


def tips(p):
    """Advice, no fault. From 46 drawn Shorts with more than 60 million views each (cleancapture.co.uk, Nov 2026): 43 moved within the first
    second, stories open on a face, and many hold ONE picture for 6 seconds in which something keeps happening."""
    out, s = [], (p.get("shots") or [{}])[0]
    if s.get("size") not in ("close", "medium") or not s.get("people"):
        out.append("the biggest story Shorts open on a face that already moves. Could shot 1 be close?")
    if len(p["shots"]) > 3 and not any(x.get("beats") for x in p["shots"]):
        out.append("only cuts, no shot in which several things happen. One well played longer shot (\"beats\") is often stronger than three cuts")
    st = p.get("story") or {}
    if not str(st.get("question") or "").strip():
        out.append("story.question: which question does the viewer ask himself after the first seconds? (guides/STORY.md part 2, loops)")
    if not str(st.get("expects") or "").strip():
        out.append("story.expects: what does he believe will happen, before the turn shows something else?")
    if len(str(p.get("style_why") or "")) < 20:
        out.append("style_why: one sentence, why this style tells THIS story best (shared/styles/WHICH_STYLE.md)")
    return out


def of_video(video, seconds):
    """Faults of VIDEO_plan.json, for quality_check.py. A Short cut out of a long video: {"cut_from": "LONG_plan.json"}."""
    path = os.path.splitext(video)[0] + "_plan.json"
    try:
        with open(path, encoding="utf-8-sig") as fh:
            p = json.load(fh)
        if p.get("cut_from"):
            with open(os.path.join(os.path.dirname(path), p["cut_from"]), encoding="utf-8-sig") as fh:
                return faults(json.load(fh))
        bad = faults(p)
        if p.get("shots") and abs(float(p["shots"][-1]["to"]) - seconds) > 1.0:
            bad.append(f"the plan ends at {p['shots'][-1]['to']} s, the video at {seconds:.1f} s: this plan belongs to another version")
        return bad
    except OSError:
        return [f"no plan next to the video ({os.path.basename(path)}). See shared/shot_plan.py"]
    except (KeyError, TypeError, ValueError) as e:
        return [f"the plan cannot be read: {type(e).__name__} {e}"]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8-sig") as fh:
        p = json.load(fh)
    try:
        bad = faults(p)
    except (KeyError, TypeError, ValueError) as e:
        bad = [f"the plan cannot be read: {type(e).__name__} {e}"]
    print("DRAW IT" if not bad else f"NOT YET, {len(bad)} things to change:")
    for b in bad:
        print(" -", b)
    for b in ([] if bad else tips(p)):
        print(" tip:", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
