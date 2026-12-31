"""Does a stranger understand the story? Run this BEFORE anything is drawn, rendered or spoken.

    python shared/story_test.py --comedy LINES.txt  for jokes and memes: did he laugh, and at which word?
    python shared/story_test.py LINES.txt        exit 0 = CLEAR, 1 = NOT YET, 2 = nobody could be asked

LINES.txt: only what the viewer hears, and in round brackets what he sees, one line each:
    Beside it must lie story.json, the story card with five lines (guides/STORY.md, "The story card"). Without it nobody is asked:
    {"story": "...", "thing": "...", "question": "...", "turn": "...", "last_picture": "..."}

    (On a cliff a man pushes a woman into the sea.)
    PRIEST: One year ago, this man pushed his wife off a cliff.
Write people as a stranger sees them (a man, a priest), never with names he cannot know. Do not add explanations: he will not get them either.

One fresh conversation reads it once and retells it. YOU compare: is what he retells the story you meant?
Costs little (text only). At most three rounds per story; still not clear then: take another idea.
Found on 27 Dec 2026: the user had said for days that he does not understand one story. A stranger gave it 3 of 10 at once. New base: 8 of 10.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CLEAR, EXCITING, FUNNY = 8, 7, 7
KEYS = ('"what_happened" (tell it to a friend in 2 sentences), "who_wants_what", "why_do_they_do_it", "confusing" (list everything you did not understand or that makes no sense), '
        '"first_moment_you_would_swipe_away" (the line, or "none"), "biggest_surprise", "saw_it_coming" (yes or no), "who_do_you_care_about" (and why, or "nobody"), '
        '"question_you_want_answered", "would_watch_next_part" (yes or no), "score_clear_1_to_10", "score_exciting_1_to_10"')

JOKE = (', "first_word_or_picture_where_you_smiled" (exact, or "nowhere"), "knew_the_joke_before" (yes or no: heard it before, or guessed the end), "whom_would_you_send_it_to" (a kind of person in your life, or "nobody"), '
        '"could_it_hurt_somebody" (who, or "no"), "score_funny_1_to_10" (10 = you laugh out loud alone in a room; most jokes on the phone are a 4)')


CARD = {"story": "the whole story in one sentence",
        "thing": "the ONE everyday thing that carries it (a blanket, a plate of fries, a grain of sand)",
        "question": "what the viewer asks himself in the first 2 seconds",
        "turn": "what we believed, and what is true",
        "last_picture": "the last picture, and how it leads back to the first"}


def card(folder):
    """The story card in this folder -> list of lines that are missing or empty talk."""
    f = os.path.join(folder, "story.json")
    try:
        c = json.load(open(f, encoding="utf-8-sig"))
    except FileNotFoundError:
        return [f"no story card: write {f} with " + "; ".join(f'"{k}": {v}' for k, v in CARD.items())]
    except ValueError as e:
        return [f"{f} can not be read: {e}"]
    if not isinstance(c, dict):
        return [f"{f} must be one object with the lines " + ", ".join(CARD)]
    least = {"thing": 1, "question": 3}
    bad = [f'"{k}" is missing or too short: {v}' for k, v in CARD.items() if len(str(c.get(k) or "").split()) < least.get(k, 5)]
    said = [" ".join(str(c.get(k) or "").lower().split()) for k in CARD]
    if len([s for s in said if s]) != len({s for s in said if s}):
        bad.append("two lines say the same")
    if len(str(c.get("story") or "").split()) > 40:
        bad.append('"story" is longer than one sentence can carry (40 words): find the one sentence')
    return bad


def verdict(a, comedy=False):
    """The answer of the stranger -> list of things that are not good enough."""
    num = lambda k: float(str(a.get(k, 0)).split("/")[0].strip() or 0)
    bad = []
    if num("score_clear_1_to_10") < CLEAR:
        bad.append(f"clear {num('score_clear_1_to_10'):g} of 10 (needs {CLEAR})")
    said = lambda k: str(a.get(k, "")).strip().lower()
    if comedy:      # a joke needs no next part and nobody to worry about
        if num("score_funny_1_to_10") < FUNNY:
            bad.append(f"funny {num('score_funny_1_to_10'):g} of 10 (needs {FUNNY})")
        if said("first_word_or_picture_where_you_smiled").startswith("nowhere"):
            bad.append("he smiled nowhere")
        if said("knew_the_joke_before").startswith("yes"):
            bad.append("he knew the joke or saw it coming")
        if said("whom_would_you_send_it_to").startswith("nobody"):
            bad.append("he would send it to nobody")
        if not said("could_it_hurt_somebody").startswith("no"):
            bad.append("could hurt: " + str(a.get("could_it_hurt_somebody") or "not answered"))
        return bad
    if num("score_exciting_1_to_10") < EXCITING:
        bad.append(f"exciting {num('score_exciting_1_to_10'):g} of 10 (needs {EXCITING})")
    if str(a.get("would_watch_next_part", "")).strip().lower().startswith("no"):
        bad.append("would not watch the next part")
    if str(a.get("who_do_you_care_about", "")).strip().lower().startswith("nobody"):
        bad.append("cares about nobody in it")
    return bad


def main():
    p = argparse.ArgumentParser()
    p.add_argument("lines")
    p.add_argument("--channel", default="review")
    p.add_argument("--comedy", action="store_true")
    a = p.parse_args()
    miss = card(os.path.dirname(os.path.abspath(a.lines)))
    if miss:
        print("NOT YET, nobody was asked: " + "\n  ".join(miss))
        return 1
    text = " ".join(open(a.lines, encoding="utf-8").read().split())
    if len(text) > 9000:
        sys.exit("Too long: test one episode, or the first minute.")
    import fresh_review as R
    name = os.path.splitext(os.path.basename(a.lines))[0]
    folder = os.path.join(__import__("os").environ.get("ENGINE_WORK", "C:/engine_work"), a.channel, "story_test")
    os.makedirs(folder, exist_ok=True)
    answer = os.path.join(folder, name + "_answer.json")
    q = ("Do not look at any project file and use no tool except writing one file. You are a normal person who scrolls on the phone. This is a short video, you see it ONCE and know nothing else about it: "
         + text + " --- Answer honestly and short, in simple words, as JSON with these keys: " + KEYS + (JOKE if a.comedy else "") + f". Write only this JSON to the file {answer} and stop.")
    r = R.ask(a.channel, "Story stranger", q, answer, 5)
    if not isinstance(r, dict):
        return 2
    print(json.dumps(r, indent=1, ensure_ascii=False))
    bad = verdict(r, a.comedy)
    print("CLEAR. Now compare what_happened with the story you meant: the same?" if not bad else "NOT YET: " + "; ".join(bad))
    print("Every point under 'confusing': answer it in the story, or make sure it is the question you WANT him to have.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
