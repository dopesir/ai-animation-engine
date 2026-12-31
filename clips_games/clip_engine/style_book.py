"""Which style the next clip gets, and when a new style is due. the user likes the styles but wants them to change with time.

    python style_book.py next [N]                  the styles for the next N clips (default 4)
    python style_book.py used CLIP_ID STYLE        after a clip is approved or published (add --views 1234 later, same command)
    python style_book.py add NAME "what is new"    a new style: built in cut.py, first clip shown to the user
    python style_book.py rest NAME "why"           take a tired style out

Data: ../storage/style_book.json. Rules, all worked out from that file:
  - every second clip is "free": your own cut with free_edit.py, telling its own story. YouTube pays nothing for a channel whose
    clips look made from one template or only show other people's footage (support.google.com/youtube/answer/1311392, read 26 Dec 2026)
  - in between never the same style twice in a row
  - 1 clip in 5 is an experiment: the newest style that has fewer than 5 clips
  - a new style is due after 10 clips or 14 days without one
  - a style with 8+ measured clips and less than half the middle views of the others should rest; 4 to 6 styles stay active
"""
import datetime as dt
import json
import statistics
import sys
from pathlib import Path

BOOK = Path(__file__).resolve().parents[1] / "storage" / "style_book.json"
START = {"split": "face on top, game below", "meme": "joke card on top, cuts between game and face",
         "film": "full-screen cuts, big words", "spotlight": "game full screen, small face in the corner"}
FREE = "your own cut: shots, zoom, sound and text chosen for this one story (free_edit.py)"
NEW_AFTER_CLIPS, NEW_AFTER_DAYS, FEW, ENOUGH = 10, 14, 5, 8


def load(today=None):
    if BOOK.is_file():
        b = json.loads(BOOK.read_text(encoding="utf-8"))
        b["styles"].setdefault("free", {"what": FREE, "added": min(s["added"] for s in b["styles"].values()), "resting": None})
        return b
    day = str(today or dt.date.today())
    return {"styles": {k: {"what": v, "added": day, "resting": None} for k, v in {**START, "free": FREE}.items()}, "clips": []}


def save(b):
    BOOK.parent.mkdir(parents=True, exist_ok=True)
    BOOK.write_text(json.dumps(b, indent=1, ensure_ascii=False), encoding="utf-8")


def active(b):
    """The fixed styles. "free" is no style but editing itself: it never gets tired and always has its turn."""
    return [k for k, s in b["styles"].items() if not s["resting"] and k != "free"]


def new_style_due(b, today=None):
    today = today or dt.date.today()
    last = max(s["added"] for s in b["styles"].values())
    clips = sum(1 for c in b["clips"] if c["date"] >= last)
    days = (today - dt.date.fromisoformat(last)).days
    return clips >= NEW_AFTER_CLIPS or (days >= NEW_AFTER_DAYS and bool(b["clips"]))


def tired(b):
    v = {k: [c["views"] for c in b["clips"] if c["style"] == k and c.get("views") is not None] for k in active(b)}
    out = []
    for k, xs in v.items():
        others = [x for j, ys in v.items() if j != k for x in ys]
        if len(xs) >= ENOUGH and len(others) >= ENOUGH and statistics.median(xs) < statistics.median(others) / 2 and len(active(b)) - len(out) > 4:
            out.append(k)
    return out


def plan(b, n=4):
    used = [c["style"] for c in b["clips"]]
    count = {k: used.count(k) for k in active(b)}
    newest = max(active(b), key=lambda k: b["styles"][k]["added"])
    fresh = newest if count[newest] < FEW and b["styles"][newest]["added"] > min(s["added"] for s in b["styles"].values()) else None
    out = []
    for i in range(n):
        if (used + out)[-1:] != ["free"]:
            out.append("free")
            continue
        last = [k for k in used + out if k != "free"][-1:]
        if fresh and (len(used) + i) % 5 == 4 and last != [fresh]:
            out.append(fresh)
            continue
        choice = min((k for k in active(b) if [k] != last and k != fresh), key=lambda k: ((used + out)[-12:].count(k), count[k]))
        out.append(choice)
    return out


def main(a):
    b = load()
    cmd = a[0] if a else "next"
    if cmd == "used":
        clip, style = a[1], a[2]
        if style not in b["styles"]:
            sys.exit(f"unknown style {style}. Add it first.")
        row = next((c for c in b["clips"] if c["id"] == clip), None)
        if not row:
            row = {"id": clip, "style": style, "date": str(dt.date.today()), "views": None}
            b["clips"].append(row)
        if "--views" in a:
            row["views"] = int(a[a.index("--views") + 1])
        save(b)
    elif cmd == "add":
        b["styles"][a[1]] = {"what": a[2], "added": str(dt.date.today()), "resting": None}
        save(b)
    elif cmd == "rest":
        if len(active(b)) <= 4:
            sys.exit("Only 4 styles are active. Add a new one first.")
        b["styles"][a[1]]["resting"] = f"{dt.date.today()}: {a[2]}"
        save(b)
    elif cmd != "next":
        sys.exit(__doc__)
    print("Next clips:", ", ".join(plan(b, int(a[1]) if cmd == "next" and len(a) > 1 else 4)))
    if tired(b):
        print("Tired, let it rest:", ", ".join(tired(b)))
    if new_style_due(b):
        print("NEW STYLE DUE: design one now (HOWTO.md, 'New styles'), show the user its first clip.")


if __name__ == "__main__":
    main(sys.argv[1:])
