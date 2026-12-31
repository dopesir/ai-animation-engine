"""Second opinion from an agent that did not make the video.

    python shared/fresh_review.py --kind animation|clip|game VIDEO [--script FILE]

For a game, VIDEO is a recording of real play and --script is its _playtest.json. For a clip, the .srt next to it is used.

Makes a one-per-second sheet, three movement strips, large stills of every shot and the sound as a file, opens one new conversation that
follows guides/REVIEW.md, and waits for its answer in VIDEO_review.json (up to 10 minutes).
Exit 0 = PASS, 1 = FIX (notes are printed), 3 = no answer (treat it as not reviewed, never as a pass).
It is advice about quality. It is not the user's yes that new formats need.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quality_check  # noqa: E402

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True, creationflags=NO_WINDOW, timeout=300)


def large(video: str, out: str, dur: float) -> list:
    """Every shot big enough to see hands. 27 Dec 2026: glasses floated beside the hands in episode 2; in pictures 240 wide nobody saw it."""
    import editor_eye
    try:
        cuts = editor_eye.look(video)["cuts"]
    except Exception as e:  # a review with fewer pictures is better than none
        print("shots not found, large pictures every 3 s:", e)
        cuts = []
    edges = [0.0, *[c for c in cuts if .2 < c < dur - .2], dur]
    times = []
    for a, b in zip(edges, edges[1:]):
        if b - a >= .4:                                        # a long shot is looked at every 2.5 s: hands move
            k = max(1, round((b - a) / 2.5))
            times += [a + (b - a) * (i + .5) / k for i in range(k)]
    times = [times[round(i * (len(times) - 1) / 23)] for i in range(24)] if len(times) > 24 else times
    w, h = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", video], capture_output=True, text=True, creationflags=NO_WINDOW, timeout=60).stdout.strip().split("x")[:2])
    wide = w > h
    files = []
    for n in range(0, len(times), 3):
        three = times[n:n + 3]
        f = os.path.join(out, f"large_{n // 3 + 1}_at_" + "_".join(f"{t:.1f}s" for t in three) + ".jpg")
        put = "".join(f"[{i}:v]scale={'1000:-2' if wide else '-2:960'},setsar=1[p{i}];" for i in range(len(three)))
        ff(*[x for t in three for x in ("-ss", f"{t:.2f}", "-i", video)], "-filter_complex", put + "".join(f"[p{i}]" for i in range(len(three))) + (f"{'v' if wide else 'h'}stack={len(three)}" if len(three) > 1 else "null"),
           "-frames:v", "1", "-q:v", "3", f)
        files.append(f)
    return files


def pictures(video: str, out: str, kind: str = "animation") -> list:
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):                                  # pictures of an earlier version must not be judged again
        if f.startswith(("sheet_", "strip_", "large_")) and f.endswith(".jpg"):
            os.remove(os.path.join(out, f))
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                               capture_output=True, text=True, creationflags=NO_WINDOW, timeout=60).stdout)
    # Long videos: at most four sheets of 40 pictures, spread evenly
    every = max(1.0, dur / 160)
    files = []
    ff("-i", video, "-vf", f"fps=1/{every},scale=240:-2,tile=10x4", os.path.join(out, "sheet_%d.jpg"))
    files += sorted(os.path.join(out, f) for f in os.listdir(out) if f.startswith("sheet_"))
    for i, share in enumerate(((0.0,) if kind == "clip" else ()) + (0.15, 0.5, 0.82), 1):
        f = os.path.join(out, f"strip_{i}_at_{dur * share:.0f}s.jpg")
        ff("-ss", f"{dur * share:.2f}", "-t", "1.2", "-i", video, "-vf", "fps=7,scale=300:-2,tile=8x1", "-frames:v", "1", f)
        files.append(f)
    return files + (large(video, out, dur) if kind != "game" else [])


def sound(video: str, out: str) -> str:
    """The reviewer can really hear (tested 26 Dec 2026: named bells, voice, thunder and eight notes of an unknown file). First 90 s."""
    f = os.path.join(out, "sound.wav")
    try:
        ff("-i", video, "-t", "90", "-vn", "-ac", "1", "-ar", "24000", f)
    except (subprocess.SubprocessError, OSError):
        return ""                                              # a video without sound
    return (f" Also open {f} with your file viewing tool and listen to it, without any program (part 'Sound' of the guide). "
            f"If you cannot hear it, judge the pictures only and write hears: false.") if os.path.exists(f) and os.path.getsize(f) > 20000 else ""


def measured(video: str) -> str:
    """What a still picture cannot show. Only for exactly this file, and only the numbers, not whether it passed."""
    try:
        with open(os.path.splitext(video)[0] + "_engine_check.json", encoding="utf-8") as f:
            d = json.load(f)
        if d.get("sha256") != quality_check.fingerprint(video):
            return ""
        off = max(abs(float(x["off_s"])) for x in d["voice_sync"])
    except (OSError, ValueError, KeyError, TypeError):
        return ""
    return f" Measured against the original stream: voice and picture are at most {off:.2f} s apart (more than 0.10 s is a fault)."


from ask_llm import ROOT, ask  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--channel", default="review")
    ap.add_argument("--script")
    ap.add_argument("--kind", choices=["animation", "clip", "game"], default="animation")
    ap.add_argument("--wait", type=float, default=10, help="minutes")
    ap.add_argument("--pictures-only", action="store_true")
    a = ap.parse_args()
    video = os.path.abspath(a.video)
    out = os.path.join(__import__("os").environ.get("ENGINE_WORK", "C:/engine_work"), a.channel, "review_" + os.path.splitext(os.path.basename(video))[0])
    files = pictures(video, out, a.kind)
    srt = os.path.splitext(video)[0] + ".srt"
    if a.kind == "clip" and not a.script and os.path.exists(srt):
        a.script = srt
    heard = "" if a.kind == "game" else sound(video, out)
    if a.pictures_only:
        print("\n".join(files))
        return 0
    answer = os.path.splitext(video)[0] + "_review.json"
    script = f" {'The results of the automatic playtest' if a.kind == 'game' else 'The spoken words with their times'} are in {os.path.abspath(a.script)}." if a.script else ""
    facts = measured(video) if a.kind == "clip" else ""
    # 25 December: one round asked for his face over the full screen, the next for the opposite. A repair must be possible.
    earlier = ""
    log = os.path.join(out, "earlier_notes.json")
    try:
        with open(log, encoding="utf-8") as f:
            rounds = json.load(f)
    except (OSError, ValueError):
        rounds = []
    if rounds:
        earlier = (f" Other reviewers saw earlier versions: their notes are in {log}. First judge this version with your own eyes. Then check that "
                   f"their faults are gone; one that is still there stays a FIX. Do not ask for the opposite of an earlier note.")
    prompt = (f"You are the fresh-eyes reviewer. You did not make this {a.kind}. Read {ROOT}\\guides\\REVIEW.md and use the part for a {a.kind}, "
              f"then look at each of these pictures: {'; '.join(files)}.{heard}{script}{facts}{earlier} Do not read the maker's own scores or notes. "
              f"Write your answer as JSON to {answer} with exactly these keys: verdict (PASS or FIX), keep (one line), "
              f"notes (list of at most 5 lines, worst first, empty for PASS){', hears (true or false)' if heard else ''}. Change no other file, start no other agent, "
              f"render nothing, upload nothing. Then reply with only the word DONE.")
    d = ask(a.channel, "review " + quality_check.fingerprint(video)[:12], prompt, answer, a.wait)
    if d is None:
        return 3
    ok = str(d.get("verdict", "")).strip().upper() == "PASS"
    d.update(sha256=quality_check.fingerprint(video), reviewer="fresh conversation", at=time.strftime("%Y-%m-%dT%H:%M"))
    with open(answer, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
    if not ok:
        rounds.append({"at": d["at"], "notes": d.get("notes", [])})
        with open(log, "w", encoding="utf-8") as f:
            json.dump(rounds, f, indent=1, ensure_ascii=False)
    print("PASS" if ok else "FIX", "| keep:", d.get("keep", ""))
    for n in d.get("notes", []):
        print(" -", n)
    if not ok:
        print("Ask of every note: did the engine cause it, or could it have found it before the reviewer? Then: repair the engine too, not only this film (AGENTS.md, part 5)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
