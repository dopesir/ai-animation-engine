"""Living faces from the voice, for 2D and 3D: blinks, eyebrows, head and gaze for every picture of a scene. Half a second, no AI.

    python shared/face_motion.py --wav walter.wav --fps 30 -o walter_face.json              the one who speaks
    python shared/face_motion.py --wav walter.wav --fps 30 --listener -o slick_face.json    the one who listens
    add --seed 2 (3, 4 ...) for every further person, or all blink together

One WAV per speaker, as long as the scene, silent where he does not speak. Values per picture:
    blink 0-1 (1 = closed), brow 0-1 (raised), head_nod / head_turn / head_tilt and eye_x / eye_y in degrees.
Add them ON TOP of the pose you drew: this is the life in a face, not the acting. The big gesture, the look at the other person
and the reaction are still yours. The mouth stays with our own lip sync.
Uses OpenFaceFX (MIT, shared/vendor/openfacefx/LICENSE).
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

VENDOR = Path(__file__).resolve().parent / "vendor"
NAMES = {"blink_L": "blink", "browUp": "brow", "headPitch": "head_nod", "headYaw": "head_turn", "headRoll": "head_tilt", "eyeYaw": "eye_x", "eyePitch": "eye_y"}


def faces(wav: str, fps: float, seed: int = 0, listener: bool = False) -> dict:
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "t.json"
        code = f"import sys; sys.path.insert(0, {str(VENDOR)!r}); from openfacefx.__main__ import main; sys.exit(main())"
        r = subprocess.run([sys.executable, "-c", code, "energy", "--wav", str(Path(wav).resolve()), "--gestures", "--gesture-seed", str(seed), "--blink-rate", "24", "-o", str(out)],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if not out.exists():
            raise RuntimeError("no face track: " + (r.stderr or r.stdout)[-400:])
        t = json.loads(out.read_text(encoding="utf-8"))
    when = np.arange(int(round(t["duration"] * fps))) / fps
    v = {NAMES[c["name"]]: np.interp(when, *zip(*c["keys"])) for c in t["channels"] if c["name"] in NAMES and c["keys"]}
    for n in NAMES.values():
        v.setdefault(n, np.zeros(len(when)))
    if listener:  # he does not stress somebody else's words: half the movement, a little later, no eyebrow on every beat
        late = int(.35 * fps)
        for n in ("head_nod", "head_turn", "head_tilt", "brow"):
            v[n] = np.concatenate([np.full(late, v[n][0]), v[n]])[:len(when)] * (.25 if n == "brow" else .5)
    blinks, shut = [], v["blink"] >= .5
    for i in np.flatnonzero(shut & ~np.r_[False, shut[:-1]]):
        blinks.append(round(float(when[i]), 2))
    return {"fps": fps, "blinks": blinks, **{n: [round(float(x), 3) for x in a] for n, a in v.items()}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wav", required=True)
    ap.add_argument("--fps", type=float, default=30)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--listener", action="store_true")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    f = faces(a.wav, a.fps, a.seed, a.listener)
    Path(a.out).write_text(json.dumps(f), encoding="utf-8")
    print(f"{len(f['blink'])} pictures, {len(f['blinks'])} blinks at {f['blinks']}, head moves {min(f['head_nod']):.1f} to {max(f['head_nod']):.1f} degrees")
    return 0


if __name__ == "__main__":
    sys.exit(main())
