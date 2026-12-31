"""What the AI tells the person: true facts from this computer and this film, so that nobody has to guess and nobody only hears "done".

    python shared/talk.py hello                         before the first question: computer, styles, voices, what I remember, what is realistic today
    python shared/talk.py voices "A sentence." [hi]     the same sentence in several voices, to choose by ear -> my_videos/voices/
    python shared/talk.py report my_videos/NAME         after stills, a check or a film: what is good, what is still wrong and where, what comes next

It prints FACTS, not a speech. Say them in your own plain words, in the person's language, and leave out what does not matter to them now.
How to talk: guides/TALK.md
"""
import glob
import json
import os
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)          # so that lines of the called programs stand in the right place
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); MINE = os.path.join(ROOT, "my_videos")
SOUND = os.path.join(ROOT, "paper_theatre", "sound"); ACTING = os.path.join(ROOT, "tools", "chatterbox", "ready.txt")
VOICES = {"en": {"woman": "bf_emma", "man": "bm_george", "deep_man": "am_fenrir", "young_woman": "af_heart"}, "hi": {"woman": "hf_alpha", "second_woman": "hf_beta", "man": "hm_omega", "second_man": "hm_psi"}}
WORDS = {"acting": "somebody in the picture stands still for too long", "not_frozen": "the picture stands completely still", "loudness": "the film is too loud or too quiet", "true_peak": "the sound is too loud at one point",
         "captions_found": "the captions are missing", "captions_too_wide": "captions are wider than the picture allows", "captions_too_many_words": "too many words in one caption", "captions_joins_two_sentences": "one caption joins two sentences",
         "captions_not_in_script": "captions say something else than the voice", "editor_eye": "something is wrong in the cut (a black or repeated picture, a stutter, a very short shot)", "plan_is_good": "the plan of the shots is not good enough yet",
         "mouth_feet_body": "mouth, feet or body do not move as they should", "heads_from_every_side": "a head looks wrong from one side"}


def load(f, other=None):
    try:
        with open(f, encoding="utf-8-sig") as h:
            return json.load(h)
    except (OSError, ValueError):
        return other


def notes(name):
    """What stands in TASTE.md or LESSONS.md, without the explanation at the top."""
    try:
        with open(os.path.join(MINE, name), encoding="utf-8-sig") as h:
            return [x.strip()[2:] for x in h if x.startswith("- ")]
    except OSError:
        return []


def hello():
    styles = load(os.path.join(HERE, "styles", "styles.json"), {}).get("styles", {})
    sculpted = len(glob.glob(os.path.join(HERE, "sculpted", "examples", "*.py")))
    print("SAY FIRST which AI model you are, whether you can see pictures, and whether this app has a stronger one.")
    kinds = {}
    for s in styles.values():
        kinds.setdefault(s.get("kind", "other"), []).append(s["name"])
    print(f"\nTHE STYLES (open START.html, there each has a picture)\n{len(styles)} drawn or built styles and {sculpted} sculpted worlds. New ones can be learned from the person's own pictures.")
    for k, n in kinds.items():
        print(f"  {k}: {', '.join(n)}")
    print("\nTHE VOICES, HONESTLY")
    if os.path.exists(ACTING):
        print("The acting voices are here: anger, tiredness, whispering, in English and Hindi. They are good, not a real actor: one sentence sometimes needs three takes.")
    else:
        need = "6.7 GB, and need a Mac with 16 GB memory" if sys.platform == "darwin" else "9 GB, and need an NVIDIA card with 6 GB"
        print("Only the simple voices are here: every word is clear, but they READ, they do not act. That is the first thing people dislike in a film. The acting voices are free, " + need + ". Say this BEFORE the film is made, not after it.")
    print("HINDI IS THE WEAKEST: people who speak it say these voices are not good. Do not praise them. For a Hindi film, and whenever a voice is not liked, offer this first: THEIR OWN VOICE. One recording on the phone, "
          "all sentences in one go, stumbles do not matter. It costs nothing and beats every voice we have. python shared/my_voice.py sheet FOLDER makes a page to read from, python shared/my_voice.py take FOLDER RECORDING cuts it and puts it into the film; mouths and captions follow. "
          "Only their own voice, or somebody's who said yes. They do not want to speak? Then a story that works with pictures, sounds and words on the screen, without any voice.")
    print("Places (a market, rain, a night street, a room) and what happens (steps, doors, cups, coins, cloth) are real recordings, free for everything: python paper_theatre/sound/places.py. There are 15 real pieces of music too, also free (\"track\"); single notes can still be calculated.\nOffer: \"Shall I let you hear the voices first?\" -> python shared/talk.py voices \"A SENTENCE OF THEIR STORY\"")
    likes, lessons = notes("TASTE.md"), notes("LESSONS.md")
    films = sorted((f for f in glob.glob(os.path.join(MINE, "*", "*.mp4")) if os.path.basename(f) != "flow.mp4"), key=os.path.getmtime)
    print("\nWHAT I REMEMBER")
    print("Of this person: " + ("; ".join(likes[:5]) if likes else "nothing yet. Tell them: what you like and what you do not like, I write down and read before every film."))
    print(f"Faults I learned from: {len(lessons)}" + (f", the newest: {lessons[0][:160]}" if lessons else ""))
    if films:
        print(f"The last film: {os.path.relpath(films[-1], ROOT)} -> python shared/talk.py report {os.path.relpath(os.path.dirname(films[-1]), ROOT)}")
    print("\nSTYLES IN WORK AND STYLES THAT REST (do not offer a resting one as if it were ready)", flush=True)
    subprocess.run([sys.executable, os.path.join(HERE, "loop.py"), "list"], stdin=subprocess.DEVNULL)
    print("\nWHAT IS MISSING ON THIS COMPUTER, AND WHAT IS REALISTIC TODAY")
    subprocess.run([sys.executable, os.path.join(HERE, "engine.py"), "level"], stdin=subprocess.DEVNULL)
    print("\nTHEN ASK, at most three things: what is the video about, who watches it and what shall they feel, which language. Name one style and one second choice with a reason from THEIR story.")


def voices(sentence, language="en"):
    out = os.path.join(MINE, "voices"); os.makedirs(out, exist_ok=True)
    who = VOICES.get(language)
    if not who:
        sys.exit(f"voices for: {', '.join(VOICES)}")
    jobs = os.path.join(out, "jobs.json")
    with open(jobs, "w", encoding="utf-8") as h:
        json.dump([{"say": sentence, "voice": {v: 1.0}, "speed": 1.0, "lang": "en-gb" if language == "en" else language, "out": os.path.join(out, f"simple_{n}.wav")} for n, v in who.items()], h, ensure_ascii=False)
    subprocess.run([sys.executable, os.path.join(SOUND, "say.py"), jobs], check=True, stdin=subprocess.DEVNULL); os.remove(jobs)
    if os.path.exists(ACTING):                                        # the same way as in a film: takes that babble are thrown away, then mixed in a room
        for n in ("woman", "man"):
            d = os.path.join(out, "acting_" + n); os.makedirs(d, exist_ok=True); mix = os.path.join(d, "snd", "audio_mix.wav")
            with open(os.path.join(d, "sound_scene.json"), "w", encoding="utf-8") as h:
                json.dump({"language": language, "voices": {n: {who[n]: 1.0}}, "phrases": [{"who": n, "text": sentence, "gap": .3, "act": {"feeling": .7, "pace": .4, "takes": 2}}], "cues": []}, h, ensure_ascii=False)
            r = subprocess.run([sys.executable, os.path.join(HERE, "sculpted", "make.py"), "sound", d], stdin=subprocess.DEVNULL)
            if r.returncode or not os.path.exists(mix):
                print(f"The acting {n} did not speak this time (is a 3D film being drawn?). The simple voices are ready.")
            else:
                shutil.copy(mix, os.path.join(out, f"acting_{n}.wav"))
            shutil.rmtree(d, ignore_errors=True)
    print(f"Ready in {os.path.relpath(out, ROOT)}. Open the folder for the person (start my_videos\\voices) and ask which one they like and what disturbs them. You can not judge a voice from its numbers.")


def report(folder):
    good, bad, seen = [], [], False
    for f in sorted(glob.glob(os.path.join(folder, "*_quality.json")), key=os.path.getmtime)[-1:]:
        d, seen = load(f, {}), True
        for k, ok in d.get("checks", {}).items():
            if ok is False:
                bad.append(("measured", WORDS.get(k, k.replace("_", " "))))
        if d.get("passed"):
            good.append("the measuring check passed")
        m = d.get("movement") or {}
        if (m.get("longest_without_acting_s") or 0) > 2 and m.get("starts_at_s") is not None:
            bad.append(("measured", f"nothing acts for {m['longest_without_acting_s']} seconds, from second {m['starts_at_s']}"))
    for f in sorted(glob.glob(os.path.join(folder, "*_review.json")), key=os.path.getmtime)[-1:]:
        d, seen = load(f, {}), True
        if d.get("keep"):
            good.append(d["keep"])
        bad += [("a stranger saw", x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)) for x in d.get("notes") or d.get("defects") or []]
        print("The stranger's verdict: " + str(d.get("verdict", "?")))
    p = load(os.path.join(folder, "proof.json"))
    for x in (p.get("one") or p.get("rounds") or [])[-1:] if isinstance(p, dict) else []:
        if isinstance(x, dict):
            seen = True; pts = x.get("points") or {}
            if pts.get("ours") and pts.get("reference"):
                good.append(f"beside the reference it got {pts['ours']} points, the reference {pts['reference']}")
            bad += [("the picture judge", y) for y in x.get("faults") or []]
    for x in (load(os.path.join(folder, "improve.json"), []) or [])[-1:]:
        seen = True; good += [x["changed"] + " (two strangers prefer the new film)"] if x.get("verdict") == "BETTER" and x.get("by") != "own eyes only" else x.get("keep") or []
        bad += [(x.get("by", "a stranger"), f"second {y['second']}: {y['what']}") for y in (x.get("broken") or []) + (x.get("weak") or [])] + [("a stranger", y) for v in x.get("votes") or [] for y in v.get("still") or []]
        if x.get("verdict") not in (None, "BETTER"):
            bad.append((x.get("by", "strangers"), f"the last step ({x['changed']}) did not make it better"))
    b = load(os.path.join(folder, "better.json"), [])
    kept = [x.get("what") for x in b if isinstance(x, dict) and x.get("verdict") == "keep" and x.get("what")] if isinstance(b, list) else []
    good += [f"better than before, two strangers agreed: {x}" for x in kept[-3:]]
    for x in (load(os.path.join(folder, "listen.json"), []) or [])[-1:]:
        if x.get("good"):
            good.append("heard: " + x["good"])
        bad += [("somebody who listened", y) for y in x.get("faults") or []]
    if seen and not os.path.exists(os.path.join(folder, "listen.json")) and glob.glob(os.path.join(folder, "*.mp4")):
        bad.append(("not checked", "nobody has listened with a proof yet: python shared/listen.py FOLDER FILM"))
    films = sorted((f for f in glob.glob(os.path.join(folder, "*.mp4")) if os.path.basename(f) != "flow.mp4"), key=os.path.getmtime)
    if films and not any(not x.get("before") and x.get("film") == os.path.basename(films[-1]) for x in load(os.path.join(folder, "improve.json"), []) or []):
        bad.append(("not judged", "nobody else has looked at this film. FIRST: python shared/improve.py " + films[-1] + ", repair what stops a viewer, THEN show it. What the person sees first shall be your second try, not your first"))
    if not seen:
        print("NOTHING IN THIS FOLDER HAS BEEN CHECKED. Do not say it is good and do not say it is finished. Check it first (AGENTS.md part 3), or say plainly: \"I have not checked this yet.\""); return 1
    print("\nWHAT IS GOOD"); print("\n".join(f"  + {x}" for x in good) or "  nothing was praised")
    print("\nWHAT IS STILL WRONG, tell them ALL of it, before they find it"); print("\n".join(f"  - ({who}) {x}" for who, x in bad) or "  nothing was found. Say also that the checks do not find everything")
    print("\nNOW SAY IT IN YOUR OWN WORDS: what I made, what I like in it, what is wrong and at which second, which of it is MY mistake and why it happened, what I repair next and how long that takes. Show the picture or the film with it. Then name the ONE change that would help most and offer to make it: python shared/improve.py FILM.")
    print("It is " + ("NOT finished: call it a try, not a film." if bad else "ready to be shown. Whether it is good, the person decides."))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["hello"]:
        hello()
    elif a[:1] == ["voices"] and len(a) > 1:
        voices(*a[1:3])
    elif a[:1] == ["report"] and len(a) == 2 and os.path.isdir(a[1]):
        sys.exit(report(a[1]))
    else:
        sys.exit(__doc__)
