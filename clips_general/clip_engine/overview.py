"""See the WHOLE video before choosing a moment, for a few MB (YouTube's own small preview pictures).

    python <channel>/clip_engine/overview.py <url> [--work <dir>] [--from 0 --to 5400]

Writes overview_1.jpg, overview_2.jpg ... (every picture has its time) and overview.json with the places where the
picture tells something by itself: black screens (death, loading, a new chapter), red flashes, a sudden new place.
Look at the pages and read the story: what does the player want, what stops him, where does it turn? Good moments are
often QUIET: the last healing drink, the wrong turn, the thing behind him. Sound can never find those.
Then give the times you chose to the finder:   find.py <url> --at 12:34,41:05
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ENGINE_DIR = Path(__file__).resolve().parent
if str(ENGINE_DIR.parent) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR.parent))
from clip_engine.common import SCRATCH_ROOT, fmt_ts, safe_slug, save_json, ydl_opts_base

COLS, ROWS, TILE = 8, 9, (240, 135)          # one page = 72 pictures, big enough to read a health bar


def _get(url: str, headers: dict) -> bytes | None:
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=30) as r:
                return r.read()
        except OSError:
            pass
    return None


def marks(tiles: list[tuple[float, Image.Image]]) -> list[dict]:
    """Places where the picture alone says that something happened. Hints, not proof: look at the page."""
    small = [np.asarray(im.convert("RGB").resize((32, 18)), np.float32) for _, im in tiles]
    if len(small) < 5:
        return []
    out, step = [], [0.0] + [float(np.abs(a - b).mean()) for a, b in zip(small, small[1:])]
    usual = float(np.median(step[1:])) + 1e-3
    red = [float((a[..., 0] - a[..., 1:].mean(axis=2)).mean()) for a in small]
    red_usual = float(np.median(red))
    red_rare = sum(x > red_usual + 45 for x in red) <= 0.06 * len(red)      # in a red game "it turns red" says nothing
    for i, (t, _) in enumerate(tiles):
        a, what = small[i], None
        if a.mean() < 14 and a.std() < 16:
            what = "black screen (death, loading or a new part): the seconds BEFORE it are worth a look"
        elif red_rare and red[i] > red_usual + 45:
            what = "the picture turns red (hit, danger, explosion)"
        elif step[i] > 60 and step[i] > 3 * usual:
            what = "a completely new picture (new place, menu, cutscene, result)"
        if what and not (out and out[-1]["what"] == what and t - out[-1]["t"] < 25):
            out.append({"t": t, "at": fmt_ts(t), "what": what})
    return out


def overview(url: str, work: Path | None = None, start: float = 0, end: float = 5400, info: dict | None = None) -> dict:
    import yt_dlp
    if not info:
        with yt_dlp.YoutubeDL(ydl_opts_base()) as ydl:
            info = ydl.extract_info(url, download=False)
    boards = [f for f in info.get("formats") or [] if f.get("format_note") == "storyboard" and f.get("fragments") and f.get("rows")]
    if not boards:
        raise RuntimeError("This video has no small preview pictures. Use find.py without --at.")
    sb = max(boards, key=lambda f: (f.get("width") or 0) * (f.get("height") or 0))
    work = Path(work) if work else SCRATCH_ROOT / safe_slug(str(info["id"]))
    work.mkdir(parents=True, exist_ok=True)
    per = sb["rows"] * sb["columns"]
    every = 1.0 / sb["fps"] if sb.get("fps") else (info["duration"] / max(1, per * len(sb["fragments"])))
    want = [(i, f["url"]) for i, f in enumerate(sb["fragments"]) if (i + 1) * per * every > start and i * per * every < end]
    with ThreadPoolExecutor(4) as pool:
        raw = list(pool.map(lambda w: _get(w[1], sb.get("http_headers")), want))
    got = sum(r is not None for r in raw)
    if got * 3 < len(want) * 2:
        raise RuntimeError(f"INTERNET TOO SLOW: only {got} of {len(want)} preview pages arrived. That says nothing about the video, try again later.")
    dur, tiles = float(info.get("duration") or 0), []
    for (i, _), data in zip(want, raw):
        if not data:
            continue
        page = Image.open(io.BytesIO(data)).convert("RGB")
        w, h = sb["width"], sb["height"]
        for k in range(per):
            t, (r, c) = (i * per + k) * every, divmod(k, sb["columns"])
            if t < start or t > min(end, dur) or (c + 1) * w > page.width or (r + 1) * h > page.height:
                continue
            tiles.append((t, page.crop((c * w, r * h, (c + 1) * w, (r + 1) * h))))
    found = marks(tiles)
    thin = max(1, round(6.0 / every)) if every < 5 else 1               # one picture about every 6 seconds is enough to read a story
    shown, pages = tiles[::thin], []
    font = ImageFont.load_default(16)
    hot = [m["t"] for m in found]
    for n in range(0, len(shown), COLS * ROWS):
        part = shown[n:n + COLS * ROWS]
        sheet = Image.new("RGB", (COLS * TILE[0], -(-len(part) // COLS) * TILE[1]), "black")
        d = ImageDraw.Draw(sheet)
        for k, (t, im) in enumerate(part):
            x, y = (k % COLS) * TILE[0], (k // COLS) * TILE[1]
            sheet.paste(im.resize((TILE[0] - 2, TILE[1] - 2), Image.LANCZOS), (x, y))
            near = any(t - 0.01 <= m < t + every * thin - 0.01 for m in hot)
            d.rectangle((x, y, x + 62, y + 18), fill="#C00000" if near else "black")
            d.text((x + 3, y), fmt_ts(t), fill="white", font=font)
        p = work / f"overview_{n // (COLS * ROWS) + 1}.jpg"
        sheet.save(p, quality=82)
        pages.append(str(p))
    res = {"url": url, "title": info.get("title"), "minutes": round(dur / 60, 1), "one_picture_every_s": round(every * thin, 1),
           "mb_loaded": round(sum(len(r) for r in raw if r) / 1e6, 1), "pages": pages, "picture_events": found}
    save_json(work / "overview.json", res)
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description="The whole video on a few pages, before a moment is chosen")
    ap.add_argument("url")
    ap.add_argument("--work", default=None)
    ap.add_argument("--from", dest="a", type=float, default=0, help="seconds")
    ap.add_argument("--to", dest="b", type=float, default=5400, help="seconds, usually 90 minutes")
    x = ap.parse_args()
    r = overview(x.url, x.work, x.a, x.b)
    print(f"{r['title']} ({r['minutes']} min), {r['mb_loaded']} MB, one picture every {r['one_picture_every_s']} s")
    for p in r["pages"]:
        print("LOOK AT:", p)
    for e in r["picture_events"][:40]:
        print(f"  {e['at']}  {e['what']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
