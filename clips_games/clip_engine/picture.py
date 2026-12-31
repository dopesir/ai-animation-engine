"""Does anything HAPPEN in the game picture? find.py picks by sound; this looks at the picture without the facecam.

For every second: how much of the game view changes after the camera's own movement is taken out ("act", 0-100).
A calm deck, a menu or a wall gives low numbers, a fight, an explosion or a new place gives high ones.
    python picture.py URL_or_FILE START END [--work DIR_WITH_facecam.json]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

ENGINE_DIR = Path(__file__).resolve().parent
if str(ENGINE_DIR.parent) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR.parent))
from clip_engine.common import SCRATCH_ROOT, hls_slice, is_url, pick_stream

W, H, FPS = 256, 144, 4
SMALL = "bestvideo[height<=240][protocol^=m3u8]/bestvideo[height<=240]/bestvideo[height<=360]/worstvideo/worst"


def small_stream(src: str):
    """The smallest picture stream: enough to see movement, almost no download."""
    if not is_url(src):
        return src, {}
    return pick_stream(src, SMALL)


def frames(stream: str, headers: dict, start: float, dur: float) -> np.ndarray:
    args = ["-headers", "".join(f"{k}: {v}\r\n" for k, v in headers.items())] if headers else []
    r = subprocess.run(["ffmpeg", "-v", "error", *args, "-ss", f"{max(0, start):.2f}", "-t", f"{dur:.2f}", "-i", stream, "-an",
                        "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, stdin=subprocess.DEVNULL, timeout=90)
    a = np.frombuffer(r.stdout, np.uint8)
    return a[:a.size // (W * H * 3) * W * H * 3].reshape(-1, H, W, 3)


def _mask(cam: dict | None) -> np.ndarray:
    m = np.ones((H, W), np.uint8)
    if cam and cam.get("cam_box"):
        sw, sh = cam.get("source_size") or (1920, 1080)
        x, y, w, h = cam["cam_box"]
        m[max(0, int((y - 20) * H / sh)):int((y + h + 20) * H / sh) + 1, max(0, int((x - 20) * W / sw)):int((x + w + 20) * W / sw) + 1] = 0
    return m


def activity(fr: np.ndarray, cam: dict | None = None) -> list[float]:
    """Per second, share of the game view (percent) that changes in half a second beyond the camera's own movement."""
    m = _mask(cam)
    g = [cv2.GaussianBlur(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (5, 5), 0) for f in fr]
    step, vals = FPS // 2, []
    for a, b in zip(g, g[step:]):
        pts = cv2.goodFeaturesToTrack(a, 120, .01, 7, mask=m)
        warp = np.eye(2, 3, dtype=np.float32)
        if pts is not None and len(pts) >= 8:
            q, ok, _ = cv2.calcOpticalFlowPyrLK(a, b, pts, None, winSize=(21, 21), maxLevel=3)
            ok = ok.ravel() == 1
            if ok.sum() >= 8:
                est, _ = cv2.estimateAffinePartial2D(pts[ok], q[ok], ransacReprojThreshold=2.0)
                warp = est.astype(np.float32) if est is not None else warp
        moved = cv2.warpAffine(a, warp, (W, H), borderMode=cv2.BORDER_REPLICATE)
        inside = cv2.warpAffine(m, warp, (W, H), flags=cv2.INTER_NEAREST) & m
        d = (cv2.absdiff(moved, b) > 22) & (inside == 1)
        vals.append(100.0 * d.sum() / max(1, int(inside.sum())))
    return [round(float(np.mean(vals[i:i + FPS])), 1) for i in range(0, max(1, len(vals) - 1), FPS)] if vals else []


def slice_offset(piece: str, stream: str, headers: dict, start: float, dur: float) -> dict:
    """Does the downloaded piece really begin at `start`? Compares its pictures with the original stream, 15 a second.
    24 Dec: a piece began 0.5 s late, the sound was right, the picture was not, and the voice check could not see it."""
    fps, w, h = 15, 64, 36

    def read(src: str, hd: dict, s: float, d: float) -> np.ndarray:
        at, args, tmp_ts = s, (["-headers", "".join(f"{k}: {v}\r\n" for k, v in hd.items())] if hd else []), None
        if hd and (".m3u8" in src or "/hls_playlist/" in src):
            import threading
            SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
            tmp_ts = SCRATCH_ROOT / f"off_{threading.get_ident()}_{int(s * 100)}.ts"
            try:
                at, src, args = hls_slice(src, hd, s, d, tmp_ts), str(tmp_ts), []
            except ValueError:
                tmp_ts = None
        try:
            take = (["-i", src, "-vf", f"trim=start={at:.3f}:duration={d:.3f},setpts=PTS-STARTPTS,fps={fps},scale={w}:{h}"]
                    if tmp_ts is not None else
                    [*args, "-ss", f"{at:.3f}", "-t", f"{d:.3f}", "-i", src, "-vf", f"fps={fps},scale={w}:{h}"])
            r = subprocess.run(["ffmpeg", "-v", "error", *take, "-an", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                               capture_output=True, stdin=subprocess.DEVNULL, timeout=90)
        finally:
            if tmp_ts is not None:
                tmp_ts.unlink(missing_ok=True)
        a = np.frombuffer(r.stdout, np.uint8)
        return a[:a.size // (w * h) * w * h].reshape(-1, h * w).astype(np.float32)

    back = min(3.0, start)
    take = min(4.0, dur)
    mine, real = read(piece, {}, 0.0, take), read(stream, headers, start - back, take + back + 3.0)
    n = len(mine)
    if n < fps or len(real) < n + fps:
        return {"off_s": None, "why": "too few pictures to compare"}
    miss = [float(np.abs(real[i:i + n] - mine).mean()) for i in range(len(real) - n + 1)]
    i = int(np.argmin(miss))
    return {"off_s": round(i / fps - back, 3), "miss": round(miss[i], 1), "usual_miss": round(float(np.median(miss)), 1)}


CAM_GONE = 14.0  # measured 24 Dec: camera there 2 to 7, camera gone 16 to 30


def cam_change(fr: np.ndarray, cam: dict | None) -> list[float]:
    """Per frame: how different the edge of the streamer's camera picture is from its usual look (0 = the same).
    The person moves in the middle, the room behind stays. A high value = the camera is not there: menu, zoom, black, other layout."""
    if not cam or not cam.get("cam_box") or len(fr) < 3:
        return []
    sw, sh = cam.get("source_size") or (1920, 1080)
    x, y, w, h = cam["cam_box"]
    x0, x1, y0, y1 = int(x * W / sw) + 1, int((x + w) * W / sw) - 1, int(y * H / sh) + 1, int((y + h) * H / sh) - 1
    box = np.array([cv2.resize(f[y0:y1, x0:x1], (12, 9), interpolation=cv2.INTER_AREA) for f in fr], np.float32)
    ring = np.ones((9, 12), bool)
    ring[1:, 3:9] = False
    usual = np.median(box, axis=0)
    return [round(float(np.median(np.abs(b - usual).mean(2)[ring])), 1) for b in box]


def _face_there(fr: np.ndarray, cam: dict, vals: list[float]) -> list[bool]:
    """Is the streamer's face still at its usual place and size? Asked only for frames whose edge looks different.
    25 Dec: cameras without a frame and rooms with moving lights change their edge all the time. A white blast behind the face
    counted as "camera gone", and the best moment of the day was thrown away. A zoom or a menu still has no face there."""
    from clip_engine.facecam import detect_faces_in_frame
    sw, sh = cam.get("source_size") or (1920, 1080)
    x, y, w, h = cam["cam_box"]
    x0, x1, y0, y1 = max(0, int(x * W / sw)), int((x + w) * W / sw), max(0, int(y * H / sh)), int((y + h) * H / sh)

    def face(i: int):
        crop = cv2.resize(fr[i][y0:y1, x0:x1], None, fx=6, fy=6, interpolation=cv2.INTER_CUBIC)
        found = detect_faces_in_frame(crop, 0.6)
        if not found:
            return None
        a, b, c, d, _ = max(found, key=lambda q: q[4])
        return a + c / 2, b + d / 2, c, crop.shape[1], crop.shape[0]

    calm = [i for i, v in enumerate(vals) if v <= CAM_GONE]
    usual = [f for f in (face(i) for i in calm[::max(1, len(calm) // 12)]) if f]
    if len(usual) < 3:                                       # face never readable: the edge alone decides, as before
        return [False] * len(vals)
    ux, uy, uw = (float(np.median([f[k] for f in usual])) for k in range(3))
    out = []
    for i, v in enumerate(vals):
        f = face(i) if v > CAM_GONE else None
        out.append(bool(f) and abs(f[0] - ux) < .28 * f[3] and abs(f[1] - uy) < .28 * f[4] and .6 < f[2] / uw < 1.6)
    return out


def cam_gone(fr: np.ndarray, start: float, cam: dict | None) -> list[list[float]]:
    """[[from, to], ...] in stream seconds where the streamer's camera is not on the picture for half a second or more."""
    out, run = [], None
    vals = cam_change(fr, cam)
    if any(v > CAM_GONE for v in vals):
        there = _face_there(fr, cam, vals)
        vals = [0.0 if t else v for v, t in zip(vals, there)]
    for i, v in enumerate(vals + [0.0]):
        if v > CAM_GONE and run is None:
            run = i
        elif v <= CAM_GONE and run is not None:
            if i - run >= 2:
                out.append([round(start + run / FPS, 2), round(start + i / FPS, 2)])
            run = None
    return out


BLACK, FLAT = 24, .90  # measured 25 Dec: loading screens are 1 to 17 dark and 94 to 99 % one flat colour, a very dark game at most 85 %


def black_screen(fr: np.ndarray, start: float, cam: dict | None) -> list[list[float]]:
    """[[from, to], ...] where the game view is black for 0.75 s or more: a loading screen. The camera there does not help the viewer."""
    m = _mask(cam) == 1
    dark = []
    for f in fr:
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)[m].astype(np.int16)
        mid = np.median(g)
        dark.append(mid < BLACK and float((np.abs(g - mid) <= 4).mean()) >= FLAT)
    out, run = [], None
    for i, d in enumerate(dark + [False]):
        if d and run is None:
            run = i
        elif not d and run is not None:
            if i - run >= 3:
                out.append([round(start + run / FPS, 2), round(start + i / FPS, 2)])
            run = None
    return out


NEEDED = 15.0      # measured 24 Dec 2026: good clips had a middle value of 19 to 50, all clips refused that day 0.9 to 10
BEST_S = 12


def best_window(act: list[float], n: int = BEST_S) -> tuple[int, float]:
    """Where the liveliest n seconds start, and their middle value."""
    if not act:
        return 0, 0.0
    k = min(n, len(act))
    m = [float(np.median(act[i:i + k])) for i in range(len(act) - k + 1)]
    i = int(np.argmax(m))
    return i, round(m[i], 1)


def strip(fr: np.ndarray, start: float, act: list[float], path: Path, every: int = 3) -> None:
    """Small pictures with their second and movement, so whoever picks SEES what happens and does not guess from the words."""
    cells = []
    for s in range(0, len(fr) // FPS, every):
        im = fr[s * FPS].copy()
        v = max(act[s:s + every], default=0)
        cv2.rectangle(im, (0, 0), (W, 17), (0, 0, 0), -1)
        cv2.putText(im, f"{start + s:.0f}s  move {v:.0f}", (4, 13), cv2.FONT_HERSHEY_SIMPLEX, .42, (90, 230, 90) if v >= NEEDED else (120, 120, 255), 1, cv2.LINE_AA)
        cells.append(im)
    if cells:
        cells += [np.zeros_like(cells[0])] * (-len(cells) % 7)
        cv2.imwrite(str(path), np.vstack([np.hstack(cells[i:i + 7]) for i in range(0, len(cells), 7)]), [cv2.IMWRITE_JPEG_QUALITY, 82])


def spectacle(fr: np.ndarray, cam: dict | None) -> float:
    """0 to about 3. How much there is to SEE: do the pictures differ from each other, are there flashes and explosions, is it bright.
    Somebody turning round on the same deck moves a lot, but it stays the same dull picture."""
    m = _mask(cam)
    keep = cv2.resize(m, (16, 9), interpolation=cv2.INTER_NEAREST).ravel() == 1
    tiny = np.array([cv2.resize(f, (16, 9), interpolation=cv2.INTER_AREA).reshape(-1, 3)[keep] for f in fr[::FPS]], np.float32)
    if len(tiny) < 3:
        return 0.0
    look_ = tiny.mean(1)                                    # the colour of each second as a whole
    change = float(np.linalg.norm(look_ - look_.mean(0), axis=1).mean())
    light = tiny.mean((1, 2))
    flash = float(np.clip(np.diff(light), 0, None).max())
    return round(min(1.0, change / 45) + min(1.0, flash / 70) + min(1.0, float(np.median(light)) / 110), 2)


def look(stream, headers, start: float, dur: float, cam: dict | None, path: Path | None = None) -> dict:
    fr = frames(stream, headers, start, dur)
    act = activity(fr, cam)
    i, mid = best_window(act)
    if path is not None and len(fr):
        strip(fr, start, act, path)
    return {"act": act, "best_from": round(start + i, 1), "middle": mid, "spectacle": spectacle(fr, cam), "cam_gone": cam_gone(fr, start, cam), "black": black_screen(fr, start, cam), "passed": mid >= NEEDED}


def clip_activity(files: list[tuple[str, float, float]], cam: dict | None) -> dict:
    """The finished cut: (file, start in it, length) for every piece."""
    act, all_fr = [], []
    for f, s, d in files:
        fr = frames(f, {}, s, d)
        all_fr.append(fr)
        act += activity(fr, cam)
    mid = round(float(np.median(act)), 1) if act else 0.0
    gone = cam_gone(np.concatenate(all_fr), 0.0, cam) if all_fr else []   # seconds of the finished clip
    black = black_screen(np.concatenate(all_fr), 0.0, cam) if all_fr else []
    return {"act": act, "middle": mid, "needed": NEEDED, "passed": mid >= NEEDED, "cam_gone": gone, "black": black}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("start", type=float)
    ap.add_argument("end", type=float)
    ap.add_argument("--work")
    a = ap.parse_args()
    cam = json.loads((Path(a.work) / "facecam.json").read_text(encoding="utf-8")) if a.work else None
    s, h = small_stream(a.source)
    act = activity(frames(s, h, a.start, a.end - a.start), cam)
    print(act)
    return 0


if __name__ == "__main__":
    sys.exit(main())
