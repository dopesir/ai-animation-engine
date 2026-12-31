"""Where must the game picture be cut so that the viewer sees what matters? Uses no AI limit.

"from the next time make sure the game framing is good too". Before, every clip showed the fixed middle of the
game: the kicked squirrel and half a boss stood outside the picture. Now every moment is measured: faces of game figures, whatever
moves by itself (the camera's own movement is taken out), and what stands out. The crop holds still, glides when the action leaves,
and jumps only where the game itself cuts.
    python framing.py VIDEO CAMX CAMY CAMW CAMH [--sheet out.jpg]      camera box in 1920x1080 numbers, 0 0 0 0 = none
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

W, H, FPS = 640, 360, 10
N = 80                      # columns the picture is divided into
ROWS = 45


def read(src: str, start: float, dur: float) -> np.ndarray:
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, start):.3f}", "-t", f"{dur:.3f}", "-i", src, "-an", "-vf", f"fps={FPS},scale={W}:{H}",
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, stdin=subprocess.DEVNULL, timeout=120)
    a = np.frombuffer(r.stdout, np.uint8)
    return a[:a.size // (W * H * 3) * W * H * 3].reshape(-1, H, W, 3)


def _standout(gray: np.ndarray) -> np.ndarray:
    """What the eye goes to in a still picture (spectral residual, Hou and Zhang 2007)."""
    f = np.fft.fft2(cv2.resize(gray, (N, ROWS), interpolation=cv2.INTER_AREA).astype(np.float32))
    la = np.log(np.abs(f) + 1e-6).astype(np.float32)
    s = np.abs(np.fft.ifft2(np.exp(la - cv2.blur(la, (3, 3)) + 1j * np.angle(f)))) ** 2
    s = cv2.GaussianBlur(s.astype(np.float32), (0, 0), 2.0)
    return s / (s.sum() + 1e-9)


def weights(fr: np.ndarray, cam_box, source=(1920, 1080), faces=None):
    """For every picture a small map (ROWS x N) of what matters, the cuts of the game, and the faces of game figures."""
    if faces is None:
        from clip_engine.facecam import detect_faces_in_frame as faces
    mask = np.ones((H, W), np.uint8)
    if cam_box and cam_box[2] > 0:
        x, y, w, h = cam_box
        sx, sy = W / source[0], H / source[1]
        side = x < .12 * source[0] or x + w > .88 * source[0]    # a camera at the side: chat and goals stand above or below it
        mask[0 if side else max(0, int((y - 24) * sy)):H if side else int((y + h + 24) * sy) + 1, max(0, int((x - 24) * sx)):int((x + w + 24) * sx) + 1] = 0
    calm = np.ones((ROWS, N), np.float32)                       # maps, health bars, chat and buttons live in the corners and at the bottom edge
    calm[:int(.24 * ROWS), :int(.20 * N)] = calm[:int(.24 * ROWS), int(.80 * N):] = calm[int(.62 * ROWS):, :int(.22 * N)] = calm[int(.62 * ROWS):, int(.78 * N):] = .1
    calm[int(.88 * ROWS):] = .1
    small = cv2.resize(mask, (N, ROWS), interpolation=cv2.INTER_AREA).astype(np.float32)
    grays = [cv2.GaussianBlur(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (5, 5), 0) for f in fr]
    tiny = [cv2.resize(f, (32, 18), interpolation=cv2.INTER_AREA).astype(np.int16) for f in fr]
    cuts = [i for i in range(1, len(fr)) if np.abs(tiny[i] - tiny[i - 1]).mean() > 26 and (i < 2 or np.abs(tiny[i] - tiny[i - 1]).mean() > 2.2 * np.abs(tiny[i - 1] - tiny[i - 2]).mean())]
    maps, found = [], []
    last_faces = []
    for i, g in enumerate(grays):
        still = _standout(g) * small * calm
        move, amount = np.zeros((ROWS, N), np.float32), 0.0
        j = i + 1 if i + 1 < len(grays) and (i + 1) not in cuts else i - 1
        if 0 <= j < len(grays) and not (j < i and i in cuts):
            a, b = grays[j], g
            pts = cv2.goodFeaturesToTrack(a, 150, .01, 9, mask=mask)
            warp = np.eye(2, 3, dtype=np.float32)
            if pts is not None and len(pts) >= 8:
                q, ok, _ = cv2.calcOpticalFlowPyrLK(a, b, pts, None, winSize=(21, 21), maxLevel=3)
                ok = ok.ravel() == 1
                if ok.sum() >= 8:
                    est, _ = cv2.estimateAffinePartial2D(pts[ok], q[ok], ransacReprojThreshold=2.0)
                    warp = est.astype(np.float32) if est is not None else warp
            moved = cv2.warpAffine(a, warp, (W, H), borderMode=cv2.BORDER_REPLICATE)
            inside = cv2.warpAffine(mask, warp, (W, H), flags=cv2.INTER_NEAREST) & mask
            d = ((cv2.absdiff(moved, b) > 20) & (inside == 1)).astype(np.float32)
            d[:, :6] = d[:, -6:] = 0
            amount = float(d.mean())
            move = cv2.GaussianBlur(cv2.resize(d, (N, ROWS), interpolation=cv2.INTER_AREA), (0, 0), 1.5)
            move = move / (move.sum() + 1e-9) * calm
        if i % 3 == 0 or i in cuts:
            last_faces = []
            for fx, fy, fw, fh, conf in faces(cv2.resize(fr[i], None, fx=1.5, fy=1.5), 0.70):
                fx, fy, fw, fh = fx / 1.5, fy / 1.5, fw / 1.5, fh / 1.5
                small_one = fw < .09 * W and (fy + fh / 2 > .80 * H or fx < .08 * W or fx + fw > .92 * W or fy < .06 * H)   # a portrait of the game's own display
                if fw >= 16 and not small_one and mask[min(H - 1, int(fy + fh / 2)), min(W - 1, int(fx + fw / 2))]:
                    last_faces.append((fx, fy, fw, fh))
        face = np.zeros((ROWS, N), np.float32)
        for fx, fy, fw, fh in last_faces:                       # the bigger the face, the more it is the point of the picture
            x0, x1, y0, y1 = (fx - .25 * fw) * N / W, (fx + 1.25 * fw) * N / W, (fy - .35 * fh) * ROWS / H, (fy + 1.2 * fh) * ROWS / H
            face[max(0, int(y0)):int(y1) + 1, max(0, int(x0)):int(x1) + 1] += fw * fh
        if face.sum() > 0:
            face /= face.sum()
        spread = 1.0 / (1.0 + 14.0 * max(0.0, amount - .12))    # everything changes (a flash, a whirl): movement says little
        wm = 1.0 * min(1.0, amount / .012) * spread
        maps.append(.20 * still + wm * move + (1.6 if last_faces else 0.0) * face)
        found.append(list(last_faces))
    return np.array(maps), cuts, found


def path(col: np.ndarray, cuts: list[int], share: float, centre: float = .5, hold: float = .9, low: float = 0.0, high: float = 1.0) -> np.ndarray:
    """The best middle (0 to 1) of a crop that is `share` of the picture wide, for every picture. Holds still, moves only when it pays.
    low, high: the crop stays between them (so that the streamer's camera is not in it a second time)."""
    n, cells = col.shape
    k = 5                                                       # half a second of looking around, never across a cut
    col = np.array([
                    col[max(i - k, max([c for c in cuts if c <= i], default=0)):min(i + k + 1, min([c for c in cuts if c > i], default=n))].mean(0) for i in range(n)])
    a, b = max(share / 2, low + share / 2), min(1 - share / 2, high - share / 2)
    if b < a:                                                   # no room beside the camera: cut.py moves or shrinks the crop itself
        a, b = share / 2, 1 - share / 2
    pos = np.linspace(a, max(a + 1e-6, b), 49)
    edge = (np.arange(cells) + .5) / cells
    # a thing in the middle of the crop counts fully, at its very edge half: nothing important hangs on the border
    inside = np.array([np.clip((share / 2 - np.abs(edge - p)) / (.18 * share), 0, 1) for p in pos])   # 49 x N
    gain = col @ inside.T - .5 * np.abs(pos - centre)[None]        # nothing special to see: the middle, there stands the player's own figure
    step = np.abs(pos[:, None] - pos[None]) * hold / share
    step = step + (step > 0) * .05
    best, back = gain[0].copy(), np.zeros((n, len(pos)), int)
    for i in range(1, n):
        cost = best[None] - (0 if i in cuts else step)          # to p (row) from q (column)
        cost = np.broadcast_to(cost, (len(pos), len(pos)))
        back[i] = cost.argmax(1)
        best = cost.max(1) + gain[i]
    out = [int(best.argmax())]
    for i in range(n - 1, 0, -1):
        out.append(int(back[i][out[-1]]))
    p = pos[out[::-1]]
    lim = [0] + cuts + [n]
    for a, b in zip(lim, lim[1:]):                              # glide instead of a jerk, but not across a cut
        if b - a > 2:
            q = np.pad(p[a:b], 6, mode="edge")
            p[a:b] = np.convolve(q, np.hanning(9)[1:-1] / np.hanning(9)[1:-1].sum(), "same")[6:-6]
    return p


def seen(col: np.ndarray, p: np.ndarray, share: float) -> np.ndarray:
    """How much of what matters lies in the crop, per picture (0 to 1)."""
    edge = (np.arange(col.shape[1]) + .5) / col.shape[1]
    c = col / (col.sum(1, keepdims=True) + 1e-9)
    return np.array([(c[i] * (np.abs(edge - p[i]) <= share / 2)).sum() for i in range(len(p))])


def exact_cuts(src: str, start: float, dur: float) -> list[float]:
    """The cuts of the game in seconds, exact to the picture: the crop must jump with the cut, not three pictures later."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, start):.3f}", "-t", f"{dur:.3f}", "-i", src, "-an", "-vf", "fps=30,scale=32:18:flags=area",
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, stdin=subprocess.DEVNULL, timeout=120)
    a = np.frombuffer(r.stdout, np.uint8)
    a = a[:a.size // 1728 * 1728].reshape(-1, 1728).astype(np.int16)
    d = np.abs(np.diff(a, axis=0)).mean(1) if len(a) > 1 else np.zeros(0)
    out = []
    for i, v in enumerate(d):
        around = np.concatenate([d[max(0, i - 4):i], d[i + 1:i + 5]])
        if v > 24 and v > 3.0 * (float(np.median(around)) + 1.0) and (not out or (i + 1) / 30 - out[-1] > .15):
            out.append((i + 1) / 30)
    return out


class Follow:
    """Follows the action through the pieces of one clip. pieces: [(mp4, base_t, a, b)] in seconds of the stream."""

    def __init__(self, pieces, cam_box, source, faces=None, jumps=()):
        """jumps: seconds of the stream where a shot of the clip begins or ends. There the crop may stand somewhere else at once; without them
        it carried its place through seconds nobody sees and came too late into the next shot (28 Dec 2026)."""
        self.p, self.memo, self.source = [], {}, source
        for mp4, base, a, b in pieces:
            fr = read(str(mp4), a - base, b - a)
            m, _, found = weights(fr, cam_box, source, faces)
            cuts = [c for c in exact_cuts(str(mp4), a - base, b - a) if .1 < c < b - a - .05]
            for j in sorted({round(float(j) - a, 3) for j in jumps}):
                if .1 < j < b - a - .05 and all(abs(j - c) > .1 for c in cuts):
                    cuts.append(j)
            cuts.sort()
            self.p.append({"a": a, "b": b, "m": m, "cuts": cuts, "idx": sorted({min(len(m) - 1, max(1, int(np.ceil(c * FPS - 1e-6)))) for c in cuts}) if len(m) > 1 else []})
        self.low, self.high = 0.0, 1.0
        if cam_box and cam_box[2] > 0:
            x0, x1 = cam_box[0] / source[0], (cam_box[0] + cam_box[2]) / source[0]
            if x0 > .5:
                self.high = x0 + .08 * (x1 - x0)
            elif x1 < .5:
                self.low = x1 - .08 * (x1 - x0)

    def _track(self, i: int, share: float, axis: str):
        key = (i, round(share, 3), axis)
        if key not in self.memo:
            q = self.p[i]
            col = q["m"].sum(1) if axis == "x" else q["m"].sum(2)
            lim = {"low": self.low, "high": self.high} if axis == "x" else {}
            self.memo[key] = path(col, q["idx"], min(.98, share), **lim)
        return self.memo[key]

    def at(self, t: float, share: float, axis: str = "x") -> float | None:
        """Middle of the crop (0 to 1) at second t of the stream."""
        i = next((k for k, q in enumerate(self.p) if q["a"] - .1 <= t <= q["b"] + .1), None)
        if i is None or len(self.p[i]["m"]) < 3:
            return None
        q, u = self.p[i], t - self.p[i]["a"]
        tr = self._track(i, share, axis)
        n = sum(1 for c in q["cuts"] if c <= u + 1e-3)          # which shot of the game
        lim = [0] + q["idx"] + [len(tr)]
        n = min(n, len(lim) - 2)
        lo, hi = lim[n], max(lim[n], lim[n + 1] - 1)
        x = min(max(u * FPS, lo), hi)
        k = int(x)
        return float(tr[k] + (tr[min(k + 1, hi)] - tr[k]) * (x - k))

    def seen_at(self, t0: float, t1: float, share: float, middle: float | None = None) -> float | None:
        """Share of what matters that a crop shows between t0 and t1: the followed one, or one that stands at `middle`."""
        vals = []
        for i, q in enumerate(self.p):
            if len(q["m"]) < 3:
                continue
            col = q["m"].sum(1)
            tr = self._track(i, share, "x") if middle is None else np.full(len(col), middle)
            s = seen(col, tr, share)
            vals += [s[k] for k in range(len(s)) if t0 - .05 <= q["a"] + k / FPS <= t1 + .05]
        return round(float(np.mean(vals)), 3) if vals else None


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import time
    src, cam = sys.argv[1], [float(x) for x in sys.argv[2:6]]
    t = time.time()
    fr = read(src, 0, 60)
    m, cuts, fc = weights(fr, cam)
    col = m.sum(1)
    share = 660 / 1920
    p = path(col, cuts, share)
    a, b = seen(col, p, share), seen(col, np.full(len(p), .5), share)
    print(f"{len(fr)} pictures, {time.time() - t:.1f} s, cuts at {[c / FPS for c in cuts]}, seen new {a.mean():.2f} old {b.mean():.2f}, worst new {a.min():.2f} old {b.min():.2f}")
    if "--sheet" in sys.argv:
        cells = []
        for i in range(0, len(fr), max(1, len(fr) // 40)):
            im = fr[i].copy()
            heat = cv2.resize(m[i] / (m[i].max() + 1e-9), (W, H))
            im = np.clip(im * .7 + heat[..., None] * np.array([0, 60, 160]), 0, 255).astype(np.uint8)
            for q, c in ((.5, (150, 150, 150)), (p[i], (60, 255, 60))):
                cv2.rectangle(im, (int((q - share / 2) * W), 2), (int((q + share / 2) * W), H - 3), c, 5 if c[1] == 255 else 2)
            cv2.putText(im, f"{i / FPS:.1f}", (8, 34), 0, 1.1, (255, 255, 255), 3)
            cells.append(cv2.resize(im, (380, 214)))
        cells += [np.zeros_like(cells[0])] * (-len(cells) % 6)
        cv2.imwrite(sys.argv[sys.argv.index("--sheet") + 1], np.vstack([np.hstack(cells[i:i + 6]) for i in range(0, len(cells), 6)]))
