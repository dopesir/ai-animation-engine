"""The check every finished video must pass before upload, on every channel.

    python shared/quality_check.py VIDEO --captions FILE.ass|.srt [--script SCRIPT.txt]
    python shared/quality_check.py VIDEO --campaign-clip        (real footage with burned-in captions)

Writes VIDEO_quality.json beside the video. shared/youtube_api.py refuses to upload without a passed
report that belongs to exactly this file. It exists because on 2026-12-23 a slideshow passed all of a
channel's own checks: a slow zoom and drifting dots were counted as movement.

  acting      something inside the picture really moves (camera moves and the caption rows don't count)
  frozen      the picture never stops completely
  captions    fit the width, at most 5 words (12 in wide long-form), never join two sentences, no word that is not in the script
  sound       -14 LUFS +-1, true peak at or below -1
"""
import argparse
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
FPS = 6                   # frames compared per second
ACT_AREA = 1.5            # % of the picture that must change for "somebody moved"
ACT_GAP_S = 3.0           # longest allowed stretch without that
ACT_SHARE = 55.0          # % of the seconds that need it
FROZEN_S = 1.0
MAX_WIDTH = 0.86
MAX_WORDS = 5
FONTS = {"impact": "impact.ttf", "arial": "arialbd.ttf", "georgia": "georgiab.ttf", "segoe ui": "segoeuib.ttf"}


def fingerprint(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def report_path(video: str) -> str:
    return os.path.splitext(video)[0] + "_quality.json"


def rights_problem(video: str) -> str | None:
    """Why the footage of a clip-engine clip may not be used, or None (2026-12-24: two clips were scheduled although our own
    record said the game's maker gives no clear yes). Needs storage/sources/<id>.json and a "yes" in storage/game_rules.json."""
    try:
        with open(os.path.splitext(video)[0] + "_meta.json", encoding="utf-8") as f:
            source = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", str(json.load(f).get("source_url")))
        if not source:
            return "the clip does not say which stream it comes from (source_url in _meta.json)"
        storage = next((d for d in (os.path.join(str(p), "storage") for p in Path(video).resolve().parents)
                        if os.path.isdir(os.path.join(d, "sources"))), None)
        if not storage:
            return "no storage/sources folder with the proof for this stream"
        with open(os.path.join(storage, "sources", source[1] + ".json"), encoding="utf-8-sig") as f:
            record = json.load(f)
        with open(os.path.join(storage, "game_rules.json"), encoding="utf-8-sig") as f:
            rules = json.load(f)["games"]
    except (OSError, ValueError, KeyError) as err:
        return f"footage proof missing or unreadable ({err}). See the runbook, \"The game's rule comes first\""
    if "creative commons attribution" not in str(record.get("license", "")).lower():
        return "the stream's licence is not Creative Commons Attribution"
    game = str(record.get("game") or "").strip().lower()
    hit = [r for name, r in rules.items() if game and (game.startswith(name.lower()) or re.search(r"(?<!\w)" + re.escape(game) + r"(?!\w)", name.lower()))]
    if not hit:
        return f"no rule of the game's maker for \"{record.get('game')}\" in storage/game_rules.json"
    if any(r.get("monetization_status") != "yes" for r in hit):
        return f"the maker of \"{record.get('game')}\" gives no clear yes for videos that earn money. Do not upload; use another game"
    return None


def upload_problem(video: str) -> str | None:
    """Why this file may not be uploaded, or None. Used by shared/youtube_api.py."""
    try:
        with open(report_path(video), encoding="utf-8") as f:
            r = json.load(f)
    except (OSError, ValueError):
        return f"no quality report. Run: python shared/quality_check.py \"{video}\" --captions <file>"
    if os.path.splitext(video)[0].lower().endswith("_10s") or "look_test" in os.path.abspath(video).lower():
        return "this is a look test, never a video for viewers"
    if r.get("sha256") != fingerprint(video):
        return "the quality report belongs to another version of this video. Run quality_check.py again"
    if not r.get("passed"):
        return "quality check failed: " + ", ".join(k for k, ok in r.get("checks", {}).items() if not ok)
    # A clip from the clip engine also needs the engine's own check of this exact file: voice on the mouth, captions,
    # swearing (2026-12-23, after two clips had the voice seconds off).
    stem = os.path.splitext(video)[0]
    if os.path.isfile(stem + "_meta.json"):
        try:
            with open(stem + "_engine_check.json", encoding="utf-8") as f:
                e = json.load(f)
        except (OSError, ValueError):
            return "the clip engine has not checked it. Run clip_engine/check.py on it"
        if e.get("sha256") != r["sha256"]:
            return "the clip engine checked another version of this clip. Run clip_engine/check.py again"
        # An edit (music leads, no voice) is checked by clip_engine/edit_mode/check_edit.py: hits on the beat, at most 3 flashes a second.
        with open(stem + "_meta.json", encoding="utf-8") as f:
            m = json.load(f)
        # A free edit (clip_engine/free_edit.py) needs no face and no voice: its story and its sound are checked instead.
        need = (("hits_on_beat", "flashes_in_a_second", "music_licence") if m.get("kind") == "edit" else
                ("tells_a_story", "sound_matches_picture", "voice_is_written_down") if m.get("style") == "free" else ("voice_matches_mouth",))
        if not e.get("passed") or not all(e.get("checks", {}).get(k) for k in need):
            return "clip engine check failed: " + ", ".join(k for k, ok in e.get("checks", {}).items() if not ok)
        if problem := rights_problem(video):
            return problem
    # Second pair of eyes: an agent that did not make it must have looked at exactly this file (2026-12-23).
    try:
        with open(os.path.splitext(video)[0] + "_review.json", encoding="utf-8-sig") as f:
            v = json.load(f)
    except (OSError, ValueError):
        return f"nobody else has looked at it. Run: python shared/fresh_review.py --kind <animation|clip> \"{video}\""
    if v.get("sha256") != r["sha256"]:
        return "the fresh-eyes review belongs to another version of this video. Run fresh_review.py again"
    # "keep it strict". His yes does not replace a PASS.
    if str(v.get("verdict", "")).strip().upper() != "PASS":
        return "the fresh-eyes review says FIX: " + "; ".join(map(str, v.get("notes", [])))[:300]
    return None


# ---------- movement ----------
def movement(video: str) -> dict:
    import cv2
    import numpy as np
    cap = cv2.VideoCapture(video)
    src = cap.get(cv2.CAP_PROP_FPS) or 30
    step = max(1, round(src / FPS))
    prev = None
    act, raw, n = [], [], 0
    while cap.grab():
        if n % step == 0:
            ok, fr = cap.retrieve()
            if not ok:
                break
            h, w = fr.shape[:2]
            s = 360 / min(h, w)
            g = cv2.GaussianBlur(cv2.cvtColor(cv2.resize(fr, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA),
                                              cv2.COLOR_BGR2GRAY), (5, 5), 0)
            if prev is not None:
                d0 = cv2.absdiff(prev, g)
                raw.append(float(d0.mean()))
                act.append(_changed_area(cv2, np, prev, g))
            prev = g
        n += 1
    cap.release()
    per = src / step
    secs = [max(act[int(i * per):int((i + 1) * per)] or [0]) for i in range(int(len(act) / per))]
    # The frozen test uses the raw difference, so even a zoom counts there.
    frozen = longest([x < 0.05 for x in raw]) / per
    still = longest([x < ACT_AREA for x in act]) / per
    at = first_long([x < ACT_AREA for x in act], int((ACT_GAP_S + (w > h)) * per))
    return {"wide": w > h, "longest_without_acting_s": round(still, 1), "starts_at_s": None if at is None else round(at / per, 1),
            "seconds_with_acting_pct": round(100 * sum(x >= ACT_AREA for x in secs) / max(1, len(secs)), 1),
            "frozen_s": round(frozen, 1), "per_second_pct": [round(x, 1) for x in secs]}


def _changed_area(cv2, np, a, b) -> float:
    """% of the picture that changed after taking out camera movement. A cut counts as 0, not as acting."""
    h, w = a.shape
    pts = cv2.goodFeaturesToTrack(a, 300, 0.01, 8)
    if pts is not None and len(pts) >= 12:
        q, st, _ = cv2.calcOpticalFlowPyrLK(a, b, pts, None)
        p, q = pts[st.ravel() == 1], q[st.ravel() == 1]
        if len(p) >= 12:
            m, inl = cv2.estimateAffinePartial2D(p, q, ransacReprojThreshold=1.5)
            if m is not None and inl is not None and inl.mean() > 0.3:
                a = cv2.warpAffine(a, m, (w, h), borderMode=cv2.BORDER_REPLICATE)
    d = (cv2.absdiff(a, b) > 22).astype(np.uint8)
    d = cv2.morphologyEx(d, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))  # dust, grain and edge shimmer
    if h > w:
        d[int(h * 0.68):int(h * 0.86)] = 0                              # caption rows
    m = int(w * 0.03)
    area = 100.0 * d[m:h - m, m:w - m].mean()
    return 0.0 if area > 30 else float(area)


def longest(flags) -> int:
    best = run = 0
    for f in flags:
        run = run + 1 if f else 0
        best = max(best, run)
    return best


def first_long(flags, n):
    run = 0
    for i, f in enumerate(flags):
        run = run + 1 if f else 0
        if run > n:
            return i - run + 1
    return None


# ---------- captions ----------
def _sec(t: str) -> float:
    h, m, s = t.strip().replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def read_captions(path: str):
    """[(start, end, text)] with word-by-word highlight repeats merged, plus ASS style facts."""
    raw = open(path, encoding="utf-8-sig", errors="replace").read()
    ev, style = [], {"w": 1080, "font": "arial", "size": None, "spacing": 0.0, "outline": 0.0}
    if path.lower().endswith(".ass"):
        for l in raw.splitlines():
            if l.startswith("PlayResX:"):
                style["w"] = int(float(l.split(":")[1]))
            elif l.startswith("Style:") and style["size"] is None:
                p = l.split(":", 1)[1].split(",")
                style.update(font=p[1].strip().lower(), size=float(p[2]), spacing=float(p[13]), outline=float(p[16]))
            elif l.startswith("Dialogue:"):
                p = l.split(",", 9)
                ev.append((_sec(p[1]), _sec(p[2]), re.sub(r"\{[^}]*\}", "", p[9]).replace("\\h", " ").strip()))
    else:
        for b in re.split(r"\n\s*\n", raw.replace("\r", "")):
            m = re.search(r"([\d:,.]+)\s*-->\s*([\d:,.]+)[^\n]*\n(.+)", b, re.S)
            if m:
                ev.append((_sec(m[1]), _sec(m[2]), re.sub(r"<[^>]+>", "", m[3]).strip().replace("\n", "\\N")))
    out = []
    for a, b, t in ev:
        if out and out[-1][2] == t and a - out[-1][1] < 0.3:
            out[-1] = (out[-1][0], b, t)
        elif t:
            out.append((a, b, t))
    return out, style


def width_share(text: str, st: dict) -> float:
    from PIL import ImageFont
    name = next((f for k, f in FONTS.items() if k in st["font"]), "arialbd.ttf")
    font = ImageFont.truetype(os.path.join(__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts"), name), int(st["size"]))
    return max(font.getlength(x) + len(x) * st["spacing"] + 2 * st["outline"] for x in re.split(r"\\N", text)) / st["w"]


NUM = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
          "seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million "
          "billion percent dollars pounds point first second third thirtieth".split())


ABBR = re.compile(r"(?i)(mr|mrs|ms|dr|st|vs|u\.s|u\.k|no)\.")


def caption_faults(path: str, script: str | None, max_words: int = MAX_WORDS) -> dict:
    caps, st = read_captions(path)
    bad = {"too_wide": [], "too_many_words": [], "joins_two_sentences": [], "not_in_script": []}
    known = set(re.findall(r"[a-z']+", script.lower().replace("\u2019", "'"))) if script else None
    for a, _, t in caps:
        at, plain = f"{a:.1f}s {t}", t.replace("\\N", " ")
        words = plain.split()
        if st["size"] and width_share(t, st) > MAX_WIDTH:
            bad["too_wide"].append(at)
        if len(words) > max_words:
            bad["too_many_words"].append(at)
        if any(re.search(r"[.?!][\"']?$", w) and not ABBR.fullmatch(w) for w in words[:-1]):
            bad["joins_two_sentences"].append(at)
        if known:
            for w in re.findall(r"[a-z']+", plain.lower().replace("\u2019", "'")):
                if len(w) > 2 and w not in known and w not in NUM:
                    near = difflib.get_close_matches(w, known, 1, 0.6)
                    bad["not_in_script"].append(f"{at}: '{w}'" + (f" (script says '{near[0]}'?)" if near else ""))
    return {"count": len(caps), **bad}


# ---------- sound ----------
def loudness(video: str):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", video, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW, timeout=600)
    i, p = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr), re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    return (float(i[-1]) if i else None), (float(p[-1]) if p else None)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--captions")
    ap.add_argument("--script", help="text file with the exact spoken words")
    ap.add_argument("--campaign-clip", action="store_true", help="real footage: captions are burned in, acting is not judged")
    a = ap.parse_args()
    if not a.captions and not a.campaign_clip:
        ap.error("give --captions (or --campaign-clip for real footage)")
    mv = movement(a.video)
    lufs, peak = loudness(a.video)
    checks = {"not_frozen": mv["frozen_s"] <= FROZEN_S,
              "loudness": lufs is not None and abs(lufs + 14) <= 1.0, "true_peak": peak is not None and peak <= -1.0}
    caps = None
    if not a.campaign_clip:
        checks["acting"] = mv["longest_without_acting_s"] <= ACT_GAP_S + mv["wide"] and mv["seconds_with_acting_pct"] >= ACT_SHARE
        script = open(a.script, encoding="utf-8-sig").read() if a.script else None
        caps = caption_faults(a.captions, script, 12 if mv["wide"] else MAX_WORDS)
        checks["captions_found"] = caps["count"] > 0
        for k in ("too_wide", "too_many_words", "joins_two_sentences", "not_in_script"):
            checks["captions_" + k] = not caps[k]
    import editor_eye  # sound and picture faults a professional editor notices (Brief 18)
    eye = editor_eye.look(a.video)
    checks["editor_eye"] = eye["passed"]
    if not a.campaign_clip:  # drawn people: mouth on the voice, feet that stand, bodies that live (needs VIDEO_acting.json from the engine)
        import shot_plan  # the plan must have been good before it was drawn
        import cv2
        cap = cv2.VideoCapture(a.video)
        bad = shot_plan.of_video(a.video, cap.get(cv2.CAP_PROP_FRAME_COUNT) / (cap.get(cv2.CAP_PROP_FPS) or 30))
        cap.release()
        checks["plan_is_good"] = not bad
        eye["faults"] += [{"t": 0, "fault": "plan", "what": x} for x in bad]
        import acting_check
        act = acting_check.check(a.video)
        checks["mouth_feet_body"] = act["passed"]
        eye["faults"] += act["faults"]
        kit = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "paper_theatre")
        if os.path.exists(os.path.join(kit, "check_heads.py")):
            sys.path.insert(0, kit)  # ears, eyes and hair right from every side
            import check_heads
            heads = check_heads.check()
            checks["heads_from_every_side"] = heads["passed"]
            eye["faults"] += [{"t": 0, "fault": "heads", "what": x} for x in heads["faults"]]
    checks = {k: bool(v) for k, v in checks.items()}
    rep = {"video": os.path.basename(a.video), "sha256": fingerprint(a.video), "passed": all(checks.values()), "checks": checks,
           "movement": mv, "captions": caps, "lufs": lufs, "true_peak": peak, "campaign_clip": a.campaign_clip, "editor_faults": eye["faults"]}
    with open(report_path(a.video), "w", encoding="utf-8") as f:
        json.dump(rep, f, indent=1, ensure_ascii=False)
    print("PASSED" if rep["passed"] else "FAILED: " + ", ".join(k for k, ok in checks.items() if not ok))
    print(f"acting in {mv['seconds_with_acting_pct']}% of seconds, longest without {mv['longest_without_acting_s']} s"
          f" (from {mv['starts_at_s']} s), frozen {mv['frozen_s']} s, {lufs} LUFS, peak {peak}")
    for q in eye["faults"][:15]:
        print(f"  {q['t']} s  {q['fault']}: {q['what']}")
    for k, v in (caps or {}).items():
        if isinstance(v, list) and v:
            print(f"  {k}: {len(v)}  e.g. {v[:3]}")
    return 0 if rep["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
