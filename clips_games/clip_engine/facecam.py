"""YuNet face detector + static corner facecam locator for the clip_engine.

Facecam clustering/boxing logic adapted from MIT-licensed gta6-stream-clipper
(see MIT_LICENSE_gta6_stream_clipper.txt).
"""
from __future__ import annotations

import math
import urllib.request
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from .common import MODELS_DIR

YUNET_ONNX = MODELS_DIR / "face_detection_yunet_2023mar.onnx"
YUNET_URL = (
    "https://github.com/opencv/opencv_zoo/raw/main/models/"
    "face_detection_yunet/face_detection_yunet_2023mar.onnx"
)


def ensure_yunet() -> Path:
    if not YUNET_ONNX.is_file():
        YUNET_ONNX.parent.mkdir(parents=True, exist_ok=True)
        import os
        part = YUNET_ONNX.with_name(f"{YUNET_ONNX.name}.{os.getpid()}.part")      # whole or not at all: a half file finds no face and says nothing
        urllib.request.urlretrieve(YUNET_URL, part)
        if part.stat().st_size < 200_000:
            part.unlink()
            raise OSError("the face model did not arrive whole, try again")
        try:
            os.replace(part, YUNET_ONNX)
        except PermissionError:                                                   # another run was faster and is reading it
            part.unlink()
    return YUNET_ONNX


def detect_faces_in_frame(img_bgr: np.ndarray, score_thresh: float = 0.72) -> list[tuple[int, int, int, int, float]]:
    """Return [(x, y, w, h, conf), ...] in pixel coords of img_bgr using YuNet (Haar fallback)."""
    if img_bgr is None or img_bgr.size == 0:
        return []
    h, w = img_bgr.shape[:2]
    try:
        det = cv2.FaceDetectorYN.create(str(ensure_yunet()), "", (w, h), score_thresh, 0.3, 50)
        det.setInputSize((w, h))
        _, raw = det.detect(img_bgr)
        out = []
        if raw is not None:
            for row in raw:
                fx, fy, fw, fh, conf = int(row[0]), int(row[1]), int(row[2]), int(row[3]), float(row[-1])
                if fw >= 18 and fh >= 18:
                    out.append((fx, fy, fw, fh, conf))
        if out:
            return out
    except Exception:
        pass

    # Fallback Haar check when ONNX fails
    try:
        cas = cv2.CascadeClassifier(getattr(cv2.data, "haarcascades", "") + "haarcascade_frontalface_default.xml")
        if not cas.empty():
            gray = cv2.equalizeHist(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY))
            rects = cas.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=6, minSize=(24, 24))
            return [(int(x), int(y), int(rw), int(rh), 0.75) for (x, y, rw, rh) in rects]
    except Exception:
        pass
    return []


def locate_facecam_from_frames(
    frames_bgr: list[np.ndarray],
    out_aspect: float = 1080.0 / 780.0,
    scale: float = 3.2,
    min_width_share: float = 0.20,
) -> dict[str, Any] | None:
    """Cluster stable small streamer faces across sampled frames and compute a clean crop box."""
    valid = [im for im in frames_bgr if im is not None and im.size > 0]
    if not valid:
        return None
    fh, fw = valid[0].shape[:2]

    per_frame: list[list[tuple[int, int, int, int, float]]] = []
    for im in valid:
        faces = [f for f in detect_faces_in_frame(im) if f[2] < fw * 0.28]
        per_frame.append(faces)

    flat = [(fi, d) for fi, fs in enumerate(per_frame) for d in fs]
    if not flat:
        return None

    tol_x = 0.07 * fw
    tol_y = 0.08 * fh
    best_members: list[tuple[int, tuple[int, int, int, int, float]]] = []
    best_count = 0
    for _, d in flat:
        cx, cy = d[0] + d[2] / 2.0, d[1] + d[3] / 2.0
        members = [
            (fi, e)
            for fi, e in flat
            if abs((e[0] + e[2] / 2.0) - cx) < tol_x and abs((e[1] + e[3] / 2.0) - cy) < tol_y
        ]
        n_frames = len({fi for fi, _ in members})
        if n_frames > best_count:
            best_count = n_frames
            best_members = members

    min_req = max(2, math.ceil(0.35 * len(valid)))
    if best_count < min_req:
        return None

    med = np.median(np.array([m[1][:4] for m in best_members], dtype=np.float32), axis=0)
    fx, fy, face_w, face_h = float(med[0]), float(med[1]), float(med[2]), float(med[3])

    cw = min(fw, max(int(face_w * scale), int(fw * min_width_share)))
    ch = min(fh, int(cw / out_aspect))
    cw = int(ch * out_aspect)

    fcx, fcy = fx + face_w / 2.0, fy + face_h / 2.0
    bx = int(min(max(0, fcx - cw / 2.0), fw - cw))
    by = int(min(max(0, fcy - ch * 0.45), fh - ch))
    bx -= bx % 2
    by -= by % 2
    cw -= cw % 2
    ch -= ch % 2

    # Pick safe gameplay horizontal focus opposite corner overlay
    if fcx > fw * 0.5:
        game_cx = int(min(fw * 0.47, max(240, bx - 40)))
    else:
        game_cx = int(max(fw * 0.53, min(fw - 240, bx + cw + 40)))

    return {
        "source_size": [int(fw), int(fh)],
        "face_median": [round(fx, 1), round(fy, 1), round(face_w, 1), round(face_h, 1)],
        "cam_box": [bx, by, cw, ch],
        "cam_center": [bx + cw // 2, by + ch // 2],
        "game_center": [game_cx, fh // 2],
        "hits": best_count,
        "sampled": len(valid),
    }
