"""Find footage we may use whose best seconds viewers have already chosen. No login, no download, no AI, about a minute.

    python shared/stream_finder.py --channel clips_general                       all games whose maker says yes (game_rules.json)
    python shared/stream_finder.py --channel clips_games --game "Elden Ring"     one game
    python shared/stream_finder.py --channel ... --creator "https://www.youtube.com/@name"   everything free from one creator

It asks YouTube's own search for Creative Commons videos, reads the licence of each one, and then looks INSIDE every one with
stream_look.py: bright enough, does somebody react, is something decided, or do people only talk? What fails is dropped for good.
Until 27 Dec 2026 the "most replayed" curve and the views decided. Checked against 21 judged streams they said nothing: the list
began with ten talks about game news. The curve is still shown, inside a good stream it helps a little.
Result: <channel>/storage/footage.json, best first. Next step: clip_engine/find.py with that link, look at the `replayed` seconds first.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import json
import re
import statistics
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stream_look  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCRATCH = __import__("os").environ.get("ENGINE_WORK", "C:/engine_work")
CC, MOST_VIEWED = "creative commons", "&sp=CAMSAjAB"  # YouTube's filter "Creative Commons", sorted by views
RELEVANT = "&sp=EgIwAQ%253D%253D"  # the same filter, best match first: finds the small ones nobody has cut yet
# What gave a YES so far: a boss falls, a run dies, a plan goes wrong, a twist, and somebody shouts. So we ask for that.
ASK = (("{g} gameplay reaction", MOST_VIEWED), ("{g} funny moments", MOST_VIEWED), ("{g} first time playing", MOST_VIEWED), ("{g} no commentary gameplay", MOST_VIEWED),
       ("{g} boss fight reaction", RELEVANT), ("{g} finally beat", RELEVANT), ("{g} hitless run", RELEVANT), ("{g} rage", RELEVANT), ("{g} first playthrough blind", RELEVANT),
       ("{g} everything went wrong", RELEVANT), ("{g} biggest fail", RELEVANT))
MIN_MIN, MAX_MIN, MIN_VIEWS = 7, 150, 1_500  # clip_engine/find.py listens to 150 minutes at most
# Plain gameplay without a face or a voice is footage too. Few people watch it, so other limits hold.
PLAIN, PLAIN_MIN, PLAIN_VIEWS = re.compile(r"no commentary|without commentary|free to use|no copyright gameplay", re.I), 4, 300
# Other people's best scenes glued together: the uploader does not own them, so his licence is worth nothing.
NOT_OWN = re.compile(r"compilation|best moments of|top \d+|highlights of|moments that|clips? of the|montage|trailer|cutscene|all endings|full movie|\bost\b|soundtrack|esports|championship|champions |tournament|\bvs\b.*\bmap\b", re.I)
TALK = re.compile(r"tips|guide|how to|explained|review|news|tier list|lore|origins of|patch notes|best build|settings|blizzard (just|devs)|just (made|revealed|dropped|announced)|we need to talk|my honest opinion|\bban\b|changes|should not look|thoughts on|tactics", re.I)  # no moments in a lecture


OTHER = re.compile(r"asmon|xqc|kai cenat|moistcr1tikal|penguinz0|ishowspeed|pro plays|star wars|hololive|holo members|\beng ?sub|'s reaction to|’s reaction to|summary of|funny moments (and|vol)|moments to watch|\breacts? to\b", re.I)  # somebody else's stream, or another game


def forbidden(rules: dict) -> re.Pattern:
    """Games whose maker did not say yes to earning money: never in the list."""
    n = [x.strip() for g, v in rules.items() if isinstance(v, dict) and str(v.get("monetization_status")).lower() != "yes"
         for x in re.split(r"[(),]", g) if len(x.strip()) >= 4 and "games" not in x.lower()]
    return re.compile("|".join(map(re.escape, n)) or "$^", re.I)


ALLOWED: list = []  # every game with a yes, filled in main()
flat = lambda t: re.sub(r"[^a-z0-9 ]", "", t.lower())


def allowed(rules: dict) -> list:
    names = [x.strip() for g, v in rules.items() if isinstance(v, dict) and str(v.get("monetization_status")).lower() == "yes" for x in re.split(r"[(),]", g)]
    names = [n for n in names if len(n) >= 3 and "games" not in n.lower()]
    return names + (["WoW"] if "World of Warcraft" in names else [])


def about(title: str, game: str) -> bool:
    """The game's name must stand in the title: YouTube also mixes in reactions to films and hardware news, and one streamer's list has his shopping trips."""
    t = f" {flat(title)} "
    return any(f" {flat(g)} " in t for g in ALLOWED) if game == "?" else flat(game).split(" 2077")[0] in t


def ydl(**k):
    import yt_dlp
    return yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True, "socket_timeout": 20, "ignore_no_formats_error": True,
                             "extractor_args": {"youtube": {"skip": ["hls", "dash", "translated_subs"], "player_skip": ["js"]}},
                             "logger": type("L", (), {m: staticmethod(lambda *a: None) for m in ("debug", "info", "warning", "error")})(), **k})


def listing(url: str, n: int) -> list:
    try:
        r = ydl(extract_flat=True, playlistend=n).extract_info(url, download=False)
    except Exception:
        return []
    return [e for e in r.get("entries") or [] if e and e.get("id")]


def wanted(e: dict, used: set, no: re.Pattern) -> bool:
    m, title = (e.get("duration") or 0) / 60, e.get("title") or ""
    plain = PLAIN.search(title)
    return (PLAIN_MIN if plain else MIN_MIN) <= m <= MAX_MIN and (e.get("view_count") or 0) >= (PLAIN_VIEWS if plain else MIN_VIEWS) and e["id"] not in used and not NOT_OWN.search(title) and not TALK.search(title) and not OTHER.search(title) and not no.search(title)


def peaks(heat: list, n: int = 6) -> list:
    """The most replayed places, apart from each other, without the start (everybody sees the start)."""
    rows = [h for h in heat if h["start_time"] >= 45]
    if not rows:
        return []
    mid, out = statistics.median(h["value"] for h in rows) or .01, []
    for h in sorted(rows, key=lambda h: -h["value"]):
        if all(abs(h["start_time"] - p["from"]) > 40 for p in out):
            out.append({"from": round(h["start_time"]), "to": round(h["end_time"]), "times_normal": round(h["value"] / mid, 1)})
        if len(out) == n:
            break
    return [p for p in out if p["times_normal"] >= 1.5]


def look(e: dict) -> dict | None:
    try:
        i = ydl().extract_info("https://www.youtube.com/watch?v=" + e["id"], download=False)
    except Exception:
        return None
    if CC not in str(i.get("license") or "").lower() or not str(i.get("language") or "en").startswith("en"):
        return None
    p = peaks(i.get("heatmap") or [])
    return {"id": e["id"], "url": "https://www.youtube.com/watch?v=" + e["id"], "title": i.get("title"), "maker": i.get("uploader") or i.get("channel"),
            "maker_url": i.get("uploader_url") or i.get("channel_url"), "licence": i.get("license"), "minutes": round((i.get("duration") or 0) / 60),
            "views": i.get("view_count"), "followers": i.get("channel_follower_count"), "date": i.get("upload_date"), "chat_replay": "live_chat" in (i.get("subtitles") or {}), "replayed": p, **inside(e["id"], i), "plain_gameplay": bool(PLAIN.search(i.get("title") or "")),
            }


def inside(vid: str, info: dict | None = None) -> dict:
    """What stream_look.py saw. No answer from the internet: score 0.5, it stays on the list and is asked again."""
    try:
        r = stream_look.judge(vid, info)
    except Exception:
        r = None
    return {"score": r["score"], "drop": r["drop"], "bright": r["bright"], "reactions_per_min": r["reactions_per_min"], "moments": r["moments"]} if r else {"score": .5, "drop": "", "moments": None}


def said_no() -> set:
    """Makers on the "no" list of either clipper (good_streamers.json)."""
    out = set()
    for c in ("clips_general", "clips_games"):
        try:
            no = json.loads((ROOT / c / "storage" / "good_streamers.json").read_text(encoding="utf-8-sig")).get("no") or []
        except (OSError, ValueError):
            continue
        out |= set(no) if isinstance(no, dict) else {n.get("maker") for n in no if isinstance(n, dict)}
    return out


def learn(old: dict) -> dict:
    """What moment_check said about each video, kept for good: {id: {"maker", "yes", "of"}}. Both clippers learn from each other."""
    tried = dict(old.get("tried") or {})
    makers = {r["id"]: r.get("maker") for r in old.get("videos") or []}
    for c in ("clips_general", "clips_games"):
        for f in (ROOT / c / "storage" / "sources").glob("*.json"):
            try:
                makers.setdefault(f.stem, json.loads(f.read_text(encoding="utf-8-sig")).get("maker"))
            except (OSError, ValueError, AttributeError):
                pass
    for c in ("clips_general", "clips_games"):
        for f in Path(SCRATCH, c, "clip_engine").glob("*/moments.json"):
            try:
                m = json.loads(f.read_text(encoding="utf-8"))["moments"]
            except (OSError, ValueError, KeyError):
                continue
            if len(m) < 3 and not any(str(x.get("verdict", "")).strip().upper() == "YES" for x in m):
                continue  # hardly anything was seen (slow line): that says nothing about the video
            tried[f.parent.name] = {"maker": makers.get(f.parent.name) or (tried.get(f.parent.name) or {}).get("maker"),
                                    "yes": sum(str(x.get("verdict", "")).strip().upper() == "YES" for x in m), "of": len(m)}
    return tried


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--channel", required=True, choices=["clips_general", "clips_games"])
    ap.add_argument("--game", action="append")
    ap.add_argument("--creator", action="append")
    ap.add_argument("--look", type=int, default=36, help="how many finds are read closely")
    a = ap.parse_args()
    storage = ROOT / a.channel / "storage"
    used = {p.stem for c in ("clips_general", "clips_games") for p in (ROOT / c / "storage" / "sources").glob("*.json")}
    out = storage / "footage.json"
    both = [json.loads(f.read_text(encoding="utf-8")) for f in (ROOT / c / "storage" / "footage.json" for c in ("clips_general", "clips_games")) if f.exists()]
    tried = learn({"videos": [v for b in both for v in b.get("videos", [])], "tried": {k: v for b in both for k, v in (b.get("tried") or {}).items()}})
    used |= set(tried)
    by_maker: dict = {}
    for t in tried.values():
        by_maker.setdefault(t.get("maker"), []).append(t["yes"])
    good = {m for m, y in by_maker.items() if m and sum(y)}
    empty = ({m for m, y in by_maker.items() if m and len(y) >= 2 and not sum(y)} | said_no()) - good
    old_file = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    dropped = {k: v for b in both for k, v in (b.get("dropped") or {}).items()}
    used |= set(dropped)
    stream_look.clean()
    rules = json.loads((storage / "game_rules.json").read_text(encoding="utf-8-sig"))
    rules = rules.get("games") or rules
    no = forbidden(rules)
    ALLOWED[:] = allowed(rules)
    games = a.game or [re.sub(r"\s*\(.*", "", g) for g, v in rules.items() if isinstance(v, dict) and str(v.get("monetization_status")).lower() == "yes" and "games" not in g.lower()]
    if not a.game and len(games) > 5:  # five games a day in turn, so it stays a matter of a minute
        k = dt.date.today().toordinal() * 5 % len(games)
        games = (games + games)[k:k + 5]
    jobs = [(u.rstrip("/") + "/videos", 60, "?") for u in a.creator or []] or \
        [("https://www.youtube.com/results?search_query=" + urllib.parse.quote(q.format(g=g)) + how, 20, g) for g in games for q, how in ASK]
    found: dict = {}
    with cf.ThreadPoolExecutor(10) as ex:
        for (_, _, g), rows in zip(jobs, ex.map(lambda j: listing(j[0], j[1]), jobs)):
            for e in rows:
                if wanted(e, used, no) and about(e.get("title") or "", g):
                    found.setdefault(e["id"], {**e, "game": g})
        # one maker must not fill the list, and every game gets its share
        per, first = {}, []
        for e in sorted(found.values(), key=lambda e: -(e.get("view_count") or 0)):
            k = (e.get("channel") or e.get("uploader") or "?", e["game"])
            per[k] = per.get(k, 0) + 1
            if per[k] <= (20 if a.creator else 3):
                first.append(e)
        plain = lambda e: bool(PLAIN.search(e.get("title") or ""))  # ranked among themselves, or plain gameplay would never be looked at
        first.sort(key=lambda e: sum(x["game"] == e["game"] and plain(x) == plain(e) and (x.get("view_count") or 0) > (e.get("view_count") or 0) for x in first) * (2 if plain(e) else 1))
        known = {r["id"]: r for r in old_file.get("videos", [])}
        first = [e for e in first if e["id"] not in known and (e.get("channel") or e.get("uploader")) not in empty][:a.look]
        rows = [r and {**r, "game": e["game"]} for e, r in zip(first, ex.map(look, first))]
        # videos that came onto the list before anybody looked inside
        again = [r for r in known.values() if r.get("moments") is None and r["id"] not in used and r.get("maker") not in empty][:a.look]
        rows += [{**r, **x} for r, x in zip(again, ex.map(lambda r: inside(r["id"]), again))]
    rows = [r for r in rows if r and r["maker"] not in empty]
    for r in rows:
        if r["drop"]:
            dropped[r["id"]] = f"{r['drop']} | {str(r['maker'])[:30]}: {r['title'][:60]}"
    out_n = sum(bool(r["drop"]) for r in rows)
    rows = [r for r in rows if not r["drop"]]
    for r in rows:
        r["score"] = round(r["score"] * (1.5 if r["maker"] in good else 1), 1)  # his last video gave a clip
    rows.sort(key=lambda r: -r["score"])
    old = {r["id"]: r for r in old_file.get("videos", []) if r["id"] not in dropped}
    old.update({r["id"]: r for r in rows})
    keep = sorted((r for r in old.values() if wanted({**r, "duration": r["minutes"] * 60, "view_count": r["views"]}, used, no) and about(r["title"], r["game"]) and r.get("maker") not in empty), key=lambda r: -r["score"])[:80]
    out.write_text(json.dumps({"_readme": "Made by shared/stream_finder.py. Free licence, best first. Check yourself: is it the maker's own recording, does the game's maker allow it?",
                               "updated": dt.datetime.now().isoformat(timespec="minutes"), "tried": tried, "dropped": dropped, "videos": keep}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(found)} free videos seen, {len(rows) + out_n} looked at from inside, {out_n} dropped, {len(keep)} on the list. Best first:")
    for r in keep[:12]:
        print(f"{r['score']:6} {r['id']} {r['minutes']:>4} min {r['views'] // 1000:>5}k  {r['game'][:18]:18} {str(r['maker'])[:22]:22} {r['title'][:60]}")
        for m in (r.get("moments") or [])[:3]:
            print(f"       {m['at'] // 60}:{m['at'] % 60:02d} {m['says'][:110]}")
    return 0 if keep else 1


if __name__ == "__main__":
    sys.exit(main())
