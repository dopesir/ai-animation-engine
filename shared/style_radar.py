"""Finds newer animation styles: short animated videos with far more views than their channel is big.

    python shared/style_radar.py                 looks on YouTube, about a minute, no account, nothing is downloaded but preview pictures
    python shared/style_radar.py --words "felt puppet short,ink animation short"      own search words as well

Result in style_radar/: found.jpg (one row per video: preview pictures from the whole video) and found.json.
At most once a week. Videos shown once do not come back (seen.json). Only for looking: never copy figures, names, logos or a studio's look.
What to do with it: AGENTS.md part 5.
"""
import argparse, concurrent.futures as cf, io, json, os, re, subprocess, sys, time, urllib.request
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "style_radar")
WORDS = {"2D": ["paper cutout animation short film", "ink drawing animation short", "shadow puppet animation story", "hand drawn animation short story",
                "collage animation short", "motion graphics explainer short", "2d animated story shorts", "watercolor animation short"],
         "3D": ["blender animation short", "claymation short", "stop motion short film", "miniature diorama animation", "3d animated story shorts",
                "voxel animation short", "felt stop motion animation", "low poly animation short", "3d explainer what is inside"]}
NOT = re.compile(r"tutorial|how to|how i|course|kaise|compilation|nursery|abc|kids song|full movie|trailer|reaction|free download|template|part \d+|episode|\bep\b|anime|"
                 r"minecraft|roblox|disney|pixar|marvel|pokemon|mario|sonic|among us|spider|lego|peppa|skibidi|cocomelon|blippi|caillou|shaun|spongebob|thomas|fnaf|murder drones|digital circus|street fighter|naruto|gojo|goku|one piece|messi|ronaldo|saas|"
                 r"kickstarter|behind the scenes|making of|diy|craft|asmr|satisfying", re.I)
YT = [sys.executable, "-m", "yt_dlp", "--ignore-config", "--no-warnings"]


def yt(args, wait=45):
    try:
        r = subprocess.run(YT + args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=wait, stdin=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        return []
    return [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]


def search(job):
    engine, words, sp = job                                        # under 4 minutes, most watched first
    url = "https://www.youtube.com/results?search_query=" + urllib.request.quote(words) + "&sp=" + sp
    return [dict(d, engine=engine, words=words) for d in yt(["--flat-playlist", "--playlist-end", "25", "-j", url])]


def details(c):
    d = (yt(["-j", "--no-playlist", "https://www.youtube.com/watch?v=" + c["id"]], 40) or [None])[0]
    if not d or not d.get("view_count"):
        return None
    subs = d.get("channel_follower_count") or 0
    boards = [f for f in d.get("formats", []) if str(f.get("format_id", "")).startswith("sb") and f.get("fragments")]
    return dict(id=c["id"], url="https://www.youtube.com/watch?v=" + c["id"], title=d["title"], channel=d.get("channel"), engine=c["engine"], words=c["words"],
                seconds=d.get("duration"), views=d["view_count"], followers=subs, date=d.get("upload_date"),
                times=round(d["view_count"] / max(subs, 1000), 1), board=max(boards, key=lambda f: f.get("width", 0)) if boards else None)


def pictures(v, n=10):
    """n pictures from the whole video, cut from YouTube's own preview sheets."""
    b = v.get("board")
    if not b:
        return []
    out = []
    for f in b["fragments"][:4]:
        try:
            im = Image.open(io.BytesIO(urllib.request.urlopen(f["url"], timeout=15).read())).convert("RGB")
        except OSError:
            continue
        w, h = b["width"], b["height"]
        out += [im.crop((x, y, x + w, y + h)) for y in range(0, im.height - h + 1, h) for x in range(0, im.width - w + 1, w)]
    out = [p for p in out if max(e[1] - e[0] for e in p.getextrema()) > 24]     # empty places at the end of the last sheet
    n = min(n, int(1560 / (182 * b["width"] / b["height"] + 4)))        # as many as fit in one row
    return [out[int((i + .5) * len(out) / n)] for i in range(n)] if len(out) >= n else out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--words", default="")
    ap.add_argument("--top", type=int, default=12)
    a = ap.parse_args()
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    seen_file = os.path.join(OUT, "seen.json")
    seen = json.load(open(seen_file, encoding="utf-8")) if os.path.exists(seen_file) else {}
    month, year = "CAMSBggEEAEYAQ%253D%253D", "CAMSBggFEAEYAQ%253D%253D"
    jobs = [(e, w, month) for e, ws in WORDS.items() for w in ws] + [("2D", w, year) for w in WORDS["2D"]]     # few new 2D films a month, so 2D looks a year back
    jobs += [("own", w.strip(), sp) for w in a.words.split(",") if w.strip() for sp in (month, year)]
    with cf.ThreadPoolExecutor(8) as ex:
        raw = [d for r in ex.map(search, jobs) for d in r]
    cand = {}
    for d in raw:
        t = d.get("title") or ""
        if d["id"] in seen or NOT.search(t) or sum(ord(x) < 128 for x in t) < .85 * len(t) or not 5 <= (d.get("duration") or 0) <= 240 or (d.get("view_count") or 0) < 20000:
            continue
        cand.setdefault(d["id"], d)
    print(len(raw), "found,", len(cand), "left after sorting out")
    pick = []                                                      # the most watched of every search, so that no search word fills the list
    for w in dict.fromkeys(d["words"] for d in cand.values()):
        pick += sorted((d for d in cand.values() if d["words"] == w), key=lambda d: -d["view_count"])[:4]
    with cf.ThreadPoolExecutor(6) as ex:
        full = [v for v in ex.map(details, pick) if v]
        best, chan = [], set()
        for v in sorted(full, key=lambda v: -v["times"]):
            if v["channel"] not in chan and v["times"] >= 2:
                chan.add(v["channel"]); best.append(v)
        two = [v for v in best if v["engine"] == "2D"][:a.top // 2]    # both engines get their share
        best = sorted(two + [v for v in best if v["engine"] != "2D"][:a.top - len(two)], key=lambda v: -v["times"])
        shots = list(ex.map(pictures, best))
    if not best:
        print("nothing unusual this time"); return 1
    H, W, L = 190, 1900, 330
    sheet = Image.new("RGB", (W, H * len(best)), (14, 14, 18)); dr = ImageDraw.Draw(sheet)
    big, small = ImageFont.truetype("arialbd.ttf", 20), ImageFont.truetype("arial.ttf", 16)
    for i, (v, ps) in enumerate(zip(best, shots)):
        y = i * H
        dr.text((8, y + 8), f"{i + 1}. {v['engine']}  {v['times']:g} x followers", font=big, fill=(255, 214, 60))
        for k, line in enumerate([v["title"][:36], v["title"][36:72], f"{v['views']:,} views, {v['seconds']} s", f"{v['followers']:,} followers", v["words"][:38]]):
            dr.text((8, y + 38 + 24 * k), line, font=small, fill=(230, 230, 230))
        x = L
        for p in ps:
            p = p.resize((max(1, round(p.width * (H - 8) / p.height)), H - 8))
            if x + p.width > W: break
            sheet.paste(p, (x, y + 4)); x += p.width + 4
        v.pop("board", None)
        seen[v["id"]] = time.strftime("%Y-%m-%d")
    sheet.save(os.path.join(OUT, "found.jpg"), quality=86)
    json.dump({"date": time.strftime("%Y-%m-%d"), "videos": best}, open(os.path.join(OUT, "found.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(seen, open(seen_file, "w", encoding="utf-8"))
    for i, v in enumerate(best): print(f"{i + 1}. {v['engine']} {v['times']:g} x | {v['views']:,} views | {v['title'][:70]} | {v['url']}")
    print(f"{time.time() - t0:.0f} s -> {OUT}\\found.jpg")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
