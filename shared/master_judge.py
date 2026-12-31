"""The judge that teaches. It knows the craft (guides/MASTER_EYE.md), sees the reference, the last try and the new one side by side and large, and says:
what is good and must stay, the RIGHT mistakes in order of weight, the likely cause, and what to do next. (30 December 2026)

    python shared/master_judge.py FOLDER [--about face,hair,light] [--picture NEW.png] [--before OLD.png] [--wish "one sentence: what shall this picture be?"]

FOLDER: a work folder with reference/ (sculpted films: the picture of `proof FOLDER one` and the best old version are found by themselves).
It gives NO points and lets NOTHING pass. The blind judge (`make.py proof`) keeps that right; ask both at the same time, one for the mark, one for the way.
Why: on 30 December one face was judged eight times. The blind judge named one mistake each time, five times the hair, and never said what was good or how to do better. The marks went 3.2 3.4 2.8 2.0 2.6 2.6 2.8 3.4.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
GUIDE = os.path.join(os.path.dirname(HERE), "guides", "MASTER_EYE.md")
ORDER = ("idea", "shape", "light", "colour", "material", "detail")
NEED = ("what", "where", "level", "cause", "next", "check")


def newest(folder):
    f = sorted(glob.glob(os.path.join(folder, "proof", "one", "one_*.png")), key=os.path.getmtime)
    return f[-1] if f else None


def best(folder, but=None):
    """The old version with the highest mark in its name: best_v2_3.4.png"""
    f = [(float(m.group(1)), p) for p in glob.glob(os.path.join(folder, "versions", "*.png")) + glob.glob(os.path.join(folder, "best_*.png")) if (m := re.search(r"_(\d+\.\d)\.png$", p)) and p != but]
    return max(f)[1] if f else None


def lay(folder, box, now, before):
    """NOW whole and in six enlarged pieces, BEFORE and up to three REFERENCE pictures whole."""
    os.makedirs(box, exist_ok=True)
    for f in glob.glob(os.path.join(box, "*.jpg")):
        os.remove(f)
    out, im = [], Image.open(now).convert("RGB")

    def put(i, name):
        if max(i.size) > 1600:
            i = i.copy(); i.thumbnail((1600, 1600), Image.LANCZOS)
        i.save(os.path.join(box, name + ".jpg"), quality=93); out.append(name + ".jpg")
    put(im, "NOW")
    w, h = im.size; nx, ny = (2, 3) if h >= w else (3, 2)
    for y in range(ny):
        for x in range(nx):
            a, b, m = w / nx, h / ny, .08                                         # a little overlap, so that nothing hides on a border
            t = im.crop((int(max(0, (x - m) * a)), int(max(0, (y - m) * b)), int(min(w, (x + 1 + m) * a)), int(min(h, (y + 1 + m) * b))))
            put(t.resize((900, round(900 * t.height / t.width)), Image.LANCZOS), f"NOW_{'top middle bottom'.split()[y] if ny == 3 else 'top bottom'.split()[y]}_{'left right'.split()[x] if nx == 2 else 'left middle right'.split()[x]}")
    for y, n in ((0, "upper"), (.25, "middle"), (.5, "lower")) if h >= w else ():     # whole width: pairs (eyes, brows, ears, mouth corners, hands) must be seen on ONE picture. A lowered eye was missed without it
        put(im.crop((0, int(h * y), w, int(h * (y + .5)))), f"NOW_pairs_{n}")
    k = 1400 / max(im.size); g = im.resize((round(w * k), round(h * k)), Image.LANCZOS); d = ImageDraw.Draw(g, "RGBA"); f = ImageFont.load_default(size=15)
    for i in range(2, 100, 2):                                                   # a ruler: eyes see that something is odd, lines show what slipped
        y, x = round(g.height * i / 100), round(g.width * i / 100); s = 150 if i % 10 == 0 else 70
        d.line((0, y, g.width, y), fill=(255, 255, 255, s)); d.text((3, y - 8), str(i), font=f, fill=(255, 230, 80, 255)); d.text((g.width - 22, y - 8), str(i), font=f, fill=(255, 230, 80, 255))
        if i % 10 == 0:
            d.line((x, 0, x, g.height), fill=(255, 255, 255, 60)); d.text((x + 2, 2), str(i), font=f, fill=(120, 230, 255, 255))
    put(g, "NOW_ruler")
    if before:
        put(Image.open(before).convert("RGB"), "BEFORE")
    r = sorted(p for p in glob.glob(os.path.join(folder, "reference", "*.*")) if p.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))
    for i, p in enumerate(r if len(r) < 4 else [r[0], r[len(r) // 2], r[-1]]):
        put(Image.open(p).convert("RGB"), f"REFERENCE_{i + 1}")
    return out


def question(box, names, answer, about="", wish=""):
    old, ref = "BEFORE.jpg" in names, any(n.startswith("REFERENCE") for n in names)
    return (f"You are a master of the art of animated pictures, thirty years of modelling, light and painting, and a good teacher. First read {GUIDE} completely: how to look, what you are bad at, and the parts for what you see"
            + (f" (here above all: {about})" if about else "") + f". Then open these pictures in {box}, each one alone and big: {', '.join(names)}. Read nothing else. "
            "NOW is the picture that was just made, the NOW_... files are its enlarged pieces. " + ("BEFORE is an older try. " if old else "") + ("REFERENCE is the level of craft to reach: never ask for its person, clothes, hair or story, only for what makes it good. " if ref else "")
            + (f"What the picture shall be: {wish}. " if wish else "")
            + "Work like this: look far away, then the big order (idea, shape, light, colour, material, detail), then the pieces. Write a list for yourself, compare every pair (both eyes, brows, ears, mouth corners, hands: height, size, direction, light) in the NOW_pairs_... files and read their heights off NOW_ruler.jpg (its lines and numbers are hundredths of the picture, they do not belong to the picture), look at every place a second time, throw out what is not really there or is style. Ask of the worst one: if only this were repaired, would the picture be good? If not, something bigger comes first. "
            "You give no points and you do not say whether it passes. Be honest, exact and helpful; plain words, no flattery. "
            f'Write only this JSON to {answer}: {{"one_second": "what you see and feel in the first second", '
            '"keep": ["two to four things that are already right and must not be lost, each with the reason why it works"], '
            '"reference_secret": "the ONE thing of craft the reference does and NOW does not, and how it is done", '
            '"pairs": "read off the ruler, left and right: height of the pupils, of the brow bottoms, of the space between brow and upper lid, of the mouth corners; then: do these lines run together, or did one part slip?", "mistakes": [one to five, only real ones, the heaviest first (is the picture good? then one is enough, and say in do_first that it is nearly done), each {"what": "...", "where": "the place in the picture", "level": "idea|shape|light|colour|material|detail", "cause": "the likely reason in the making", "next": "what exactly to do now, as you would tell an assistant at the computer", "check": "how he sees that it worked", "sure": "yes|not sure"}], '
            + ('"since_before": {"better": "what NOW does better than BEFORE", "lost": "what BEFORE did better, or nothing", "all_in_all": "better|same|worse"}, ' if old else "")
            + '"do_first": "the ONE step that brings most, small enough for a single try, and what must not be touched while doing it", "leave_for_later": "what would be a waste of time now", "cannot_judge": "what you can not see from these pictures"}')


def faults(a, before=False):
    """An answer that does not teach is no answer."""
    if not isinstance(a, dict):
        return ["no answer that can be read"]
    bad, M = [], a.get("mistakes")
    if not isinstance(a.get("keep"), list) or not [k for k in a["keep"] if str(k).strip()]:
        bad.append("does not say what is good")
    if not isinstance(M, list) or not 1 <= len(M) <= 6:
        return bad + ["needs one to six mistakes"]
    for i, m in enumerate(M, 1):
        miss = [k for k in NEED if not isinstance(m, dict) or len(str(m.get(k) or "").strip()) < 4]
        if miss:
            bad.append(f"mistake {i} lacks: {', '.join(miss)}")
        elif str(m["level"]).strip().lower() not in ORDER:
            bad.append(f"mistake {i}: level \"{m['level']}\" is none of {', '.join(ORDER)}")
    for k in ("do_first", "reference_secret") + (("since_before",) if before else ()):
        if not a.get(k):
            bad.append(f"{k} is empty")
    return bad


def tell(a):
    s = a.get("since_before") or {}
    L = ["THE MASTER SAYS (no mark, no pass: that is the blind judge's work)", f"In one second: {a.get('one_second', '')}", "", "KEEP, do not lose this:", *(f"  + {k}" for k in a["keep"]), ""]
    if s:
        L += [f"Against the older try: {s.get('all_in_all', '?')}. Better: {s.get('better', '')} Lost: {s.get('lost', '')}", ""]
    if a.get("pairs"):
        L += [f"Measured: {a['pairs']}", ""]
    L += [f"What the reference does and we do not: {a['reference_secret']}", "", "MISTAKES, the heaviest first:"]
    for i, m in enumerate(a["mistakes"], 1):
        L += [f"  {i}. [{m['level']}] {m['what']} ({m['where']})" + (" NOT SURE" if "not" in str(m.get("sure", "")).lower() else ""), f"     cause: {m['cause']}", f"     do:    {m['next']}", f"     check: {m['check']}"]
    return "\n".join(L + ["", f"DO FIRST: {a['do_first']}", "In the next try change ONLY that and what hangs on it. Write the other points down for later tries. (On its first evening an agent repaired ten points at once: the lips got better, the brows and the colour worse, and nobody could tell what had helped.)", f"Leave for later: {a.get('leave_for_later', '')}", f"Could not be judged: {a.get('cannot_judge', '')}"])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder"); p.add_argument("--about", default=""); p.add_argument("--picture"); p.add_argument("--before"); p.add_argument("--wish", default="")
    a = p.parse_args(); folder = os.path.abspath(a.folder); now = a.picture or newest(folder)
    if not now or not os.path.exists(now):
        sys.exit("No picture to look at: give --picture FILE, or run `make.py proof FOLDER one` first.")
    before = a.before or best(folder, but=now); k = hashlib.sha1(b"".join(open(f, "rb").read() for f in (now, before, GUIDE) if f)).hexdigest()[:10]
    if a.about or a.wish:                                                        # another question, another drawer: on its first evening a finished answer was thrown away because the wish was missing the second time
        k += "_" + hashlib.sha1(f"{a.about}|{a.wish}".encode()).hexdigest()[:4]
    box = os.path.join(folder, "master", k); names = lay(folder, box, now, before); answer = os.path.join(box, "answer.json")
    from ask_llm import ask
    r = ask(os.path.basename(folder), "The master looks at one picture", question(box, names, answer, a.about, a.wish), answer)
    if r is None:
        return 2
    bad = faults(r, bool(before))
    if bad:
        print("The answer does not teach, ask somebody else again: " + "; ".join(bad)); os.remove(answer); return 2
    text = tell(r); open(os.path.join(folder, "MASTER.md"), "w", encoding="utf-8").write(text + "\n"); print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
