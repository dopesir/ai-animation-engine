"""Negative & positive tests for clip_engine checks (proves bad clips fail cleanly)."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ENGINE_DIR = Path(__file__).resolve().parent
if str(ENGINE_DIR.parent) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR.parent))

sys.path.insert(1, str(Path(__file__).resolve().parents[2] / "shared"))          # moment_check lies there; every test must run alone too
from clip_engine.check import _check_audio_profanity, _is_beeped, check_clip
from clip_engine.common import SCRATCH_ROOT, find_font, is_swear, save_json, sync_error
from clip_engine.facecam import detect_faces_in_frame


def test_only_real_action_counts_as_action() -> None:
    """Calm picture, camera pan and a lively facecam are not action; things moving in the game are."""
    from clip_engine import picture as p
    rng = np.random.default_rng(3)
    big = cv2.resize(rng.integers(0, 255, (40, 80, 3), np.uint8), (800, 400), interpolation=cv2.INTER_CUBIC)
    cam = {"cam_box": [0, 0, 640, 480], "source_size": [1920, 1080]}
    n = p.FPS * 8

    def film(pan=0, face=False, fight=False):
        out = []
        for i in range(n):
            im = big[60:60 + p.H, 60 + pan * i:60 + pan * i + p.W].copy()
            if face:
                im[5:55, 5 + (i * 23) % 30:45 + (i * 23) % 30] = (i * 90) % 255
            if fight:
                for q in range(5):
                    cv2.circle(im, (int(rng.integers(20, p.W)), int(rng.integers(70, p.H))), 24, tuple(int(v) for v in rng.integers(0, 255, 3)), -1)
            out.append(im)
        return np.array(out)
    mid = {k: p.best_window(p.activity(film(**a), cam))[1] for k, a in {"calm": {}, "pan": {"pan": 3}, "face": {"face": True}, "fight": {"fight": True}}.items()}
    print("  picture:", mid)
    assert max(mid["calm"], mid["pan"], mid["face"]) < p.NEEDED < mid["fight"], mid


def test_hidden_camera_is_found_to_the_second() -> None:
    """24 Dec: the streamer's own video zoomed in for 4 s, the face half of our clip showed empty scenery and passed."""
    from clip_engine import picture as p
    rng = np.random.default_rng(5)
    cam = {"cam_box": [1440, 180, 420, 300], "source_size": [1920, 1080]}
    room = cv2.resize(rng.integers(0, 90, (4, 5, 3), np.uint8), (60, 44), interpolation=cv2.INTER_CUBIC)
    fr = []
    for i in range(p.FPS * 20):
        im = cv2.resize(rng.integers(0, 255, (9, 16, 3), np.uint8), (p.W, p.H))
        if not 32 <= i < 48:                              # second 8 to 12: no camera
            im[22:66, 190:250] = room
            cv2.circle(im, (220 + int(rng.integers(-5, 6)), 48), 11, (120, 150, 210), -1)
        fr.append(im)
    gone = p.cam_gone(np.array(fr), 100.0, cam)
    print("  camera hidden:", gone)
    assert gone == [[108.0, 112.0]], gone


def test_a_flash_behind_the_face_is_not_a_hidden_camera() -> None:
    """25 Dec: a camera without a frame; the blast behind the face was white and the best moment of the day was refused."""
    from clip_engine import picture as p
    cam = {"cam_box": [1440, 180, 420, 300], "source_size": [1920, 1080]}
    face = cv2.resize(_extract_sample_face(), (26, 32), interpolation=cv2.INTER_AREA)

    def film(empty: bool):
        out = []
        for i in range(p.FPS * 16):
            im = np.full((p.H, p.W, 3), 70, np.uint8)
            if 24 <= i < 40:                                  # second 6 to 10
                im[:] = 245                                   # white blast behind the face
            if not (empty and 24 <= i < 40):
                im[27:59, 207:233] = face
            out.append(im)
        return p.cam_gone(np.array(out), 0.0, cam)
    flash, empty = film(False), film(True)
    print("  flash behind the face:", flash, " no face at all:", empty)
    assert flash == [] and empty == [[6.0, 10.0]], (flash, empty)


def test_black_loading_screen_is_found() -> None:
    from clip_engine import picture as p
    cam = {"cam_box": [1440, 180, 420, 300], "source_size": [1920, 1080]}
    fr = np.random.default_rng(2).integers(0, 30, (p.FPS * 12, p.H, p.W, 3), np.uint8)     # a very dark game is allowed
    fr[16:28] = 16                                            # second 4 to 7: loading
    fr[:, 27:59, 207:233] = 180                               # the camera stays bright
    got = p.black_screen(fr, 0.0, cam)
    print("  black screen:", got)
    assert got == [[4.0, 7.0]], got


def test_face_at_the_edge_fails() -> None:
    """24 Dec: every film and meme clip had the face at 0.74 of the width, because the crop was tuned to one streamer."""
    from clip_engine.check import _check_faces_centered
    face = _extract_sample_face()
    work = SCRATCH_ROOT / "neg_face_tmp"
    work.mkdir(parents=True, exist_ok=True)
    got = {}
    for name, shift in (("middle", 0), ("edge", 330)):
        im = np.full((1920, 1080, 3), 40, np.uint8)
        part = cv2.resize(face, (1080, 780))
        im[90:870, shift:] = part[:, :1080 - shift]
        f = work / f"{name}.mp4"
        w = cv2.VideoWriter(str(f), cv2.VideoWriter_fourcc(*"mp4v"), 30, (1080, 1920))
        for _ in range(60):
            w.write(im)
        w.release()
        got[name] = _check_faces_centered(f, {"style": "film", "shots_out": [{"t": 0.0, "shot": "f"}]}, 2.0)
    shutil.rmtree(work, ignore_errors=True)
    print("  faces:", got)
    assert got["middle"]["passed"] and not got["edge"]["passed"], got


def test_stuck_listener_is_noticed() -> None:
    """24 Dec: over loud game noise the listener wrote "I'm gonna die" seven times; the swear check then passed on words nobody said."""
    from clip_engine.check import _is_loop, _quiet_pieces
    assert _is_loop(("I'm gonna die. " * 7).split())
    assert not _is_loop("We did it chat, we did it, oh my god bro, we really did it on the last boss".split())
    assert not _is_loop("go go go he is right there".split()) and not _is_loop([])
    arr = np.random.default_rng(1).normal(0, 0.2, 16000 * 27).astype(np.float32)
    parts = _quiet_pieces(arr)
    assert parts[0][0] == 0 and parts[-1][1] == len(arr) and all(a[1] == b[0] for a, b in zip(parts, parts[1:]))
    assert max(b - a for a, b in parts) <= 16000 * 9.1


def _make_sample_audio(wav_path: Path, dur_s: float = 12.0, speech_freq: float = 220.0) -> None:
    sr = 48000
    n = int(dur_s * sr)
    t = np.arange(n, dtype=np.float32) / sr
    tone = 0.25 * np.sin(2.0 * np.pi * speech_freq * t) * (0.6 + 0.4 * np.sin(2.0 * np.pi * 2.5 * t))
    pcm = np.clip(tone * 32767.0, -32767, 32767).astype("<i2")
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(np.repeat(pcm[:, None], 2, axis=1).tobytes())


def _make_profanity_audio(wav_path: Path) -> None:
    """Synthesize spoken profanity via Windows SAPI so finished-MP4 Whisper check triggers authentically."""
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.Rate = -1; "
        f"$s.SetOutputToWaveFile('{str(wav_path).replace(chr(39), chr(39)*2)}'); "
        "$s.Speak('Oh my god, what the fuck is happening right now? That boss fight is total bullshit!'); "
        "$s.Dispose()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, timeout=30)


def _extract_sample_face() -> np.ndarray | None:
    return cv2.imread(str(ENGINE_DIR / "assets" / "test_face.jpg"))


def test_voice_off_the_mouth_is_measured() -> None:
    """God of War clips with the voice 3 and 12 s off passed, because nothing measured it."""
    rng = np.random.default_rng(1)
    x = np.convolve(rng.normal(size=8000 * 9), np.ones(4) / 4, "same").astype(np.float32)
    for off in (0.0, 0.05, 0.3, -0.5):
        got, match = sync_error(x[int((2 + off) * 8000):int((7 + off) * 8000)], x[8000:64000], 8000, 1.0)
        assert abs(got - off) < 0.01 and match > 0.9, f"made {off}, measured {got} ({match})"
    assert sync_error(x[:16000], x[32000:64000], 8000, 1.0)[1] < 0.6, "sound from another moment must not match"


def test_only_a_real_beep_excuses_a_starred_word() -> None:
    t = np.arange(16000) / 16000
    voice = (0.2 * np.sin(2 * np.pi * 180 * t) + 0.1 * np.sin(2 * np.pi * 900 * t)).astype(np.float32)
    beep = (0.1 * np.sin(2 * np.pi * 850 * t)).astype(np.float32)
    half = np.concatenate([beep[:8000], voice[8000:]])
    assert _is_beeped(beep, 0.1, 0.8) and not _is_beeped(voice, 0.1, 0.8) and not _is_beeped(half, 0.1, 0.9)


def test_only_judged_moments_are_cut() -> None:
    import hashlib
    from moment_check import why_not
    with tempfile.TemporaryDirectory() as t:
        w = Path(t)
        (w / "candidates.json").write_text("[]", encoding="utf-8")
        pick = {"id": "x", "candidate_id": "c01", "seg": [[10.0, 14.0], [20.0, 25.0]]}
        assert "nobody has judged" in why_not(t, pick)
        def judged(verdict, see, sha=hashlib.sha256(b"[]").hexdigest()):
            (w / "moments.json").write_text(json.dumps({"candidates_sha256": sha, "moments": [
                {"id": "c01", "verdict": verdict, "payoff_s": see, "why": "w"}]}), encoding="utf-8")
            return why_not(t, pick)
        assert judged("YES", 22) is None
        assert "judged NO" in judged("NO", 22)
        assert "not in the cut" in judged("YES", 17)
        assert "changed" in judged("YES", 22, "old")
        assert "was not judged" in why_not(t, dict(pick, candidate_id="c09")) or judged("YES", 22) is None
    print("PASS only judged moments are cut")


def test_dead_server_is_replaced() -> None:
    """25 Dec: YouTube gave a dead server, and the engine waited on it. It must ask again, and never accept sound with holes."""
    import yt_dlp
    from clip_engine import common
    real, answers, sleep = yt_dlp.YoutubeDL, common._host_answers, common.time.sleep
    asked: list[dict] = []

    class Fake:
        def __init__(self, opts): self.opts = opts
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def extract_info(self, src, download=False):
            asked.append(self.opts)
            return {"url": f"https://{'dead' if len(asked) < 3 else 'alive'}.example/v", "vcodec": "avc1"}
        def download(self, srcs):
            asked.append(self.opts)
            if len(asked) < 3:
                raise yt_dlp.utils.DownloadError("fragment 7 not found")
    try:
        yt_dlp.YoutubeDL, common.time.sleep = Fake, lambda s: None
        common._host_answers = lambda url, headers: "alive" in url
        assert common.pick_stream("x", "best")[0] == "https://alive.example/v" and len(asked) == 3
        asked.clear()
        common.download_sound("x", "best", "out")
        assert len(asked) == 3 and all(o["skip_unavailable_fragments"] is False for o in asked)
        common._host_answers = lambda url, headers: False
        try:
            common.pick_stream("x", "best", tries=2)
        except RuntimeError:
            pass
        else:
            raise AssertionError("a dead server was accepted")
    finally:
        yt_dlp.YoutubeDL, common._host_answers, common.time.sleep = real, answers, sleep
    print("[test] PASS: a dead video server is replaced, sound never has holes")


def test_streamer_twice_is_found_and_avoided() -> None:
    """25 Dec: camera at the bottom middle of the stream, so the clip showed the streamer big on top and small again below."""
    from clip_engine.check import _check_streamer_once
    from clip_engine.cut import _off_the_camera
    face = _extract_sample_face()
    work = SCRATCH_ROOT / "neg_twice_tmp"
    work.mkdir(parents=True, exist_ok=True)
    got = {}
    for name in ("once", "twice"):
        im = np.random.default_rng(3).integers(40, 90, (1920, 1080, 3), np.uint8)
        im[0:780] = cv2.resize(face, (1080, 780))
        if name == "twice":
            im[1500:1500 + 290, 340:740] = cv2.resize(face, (400, 290), interpolation=cv2.INTER_AREA)
        f = work / f"{name}.mp4"
        w = cv2.VideoWriter(str(f), cv2.VideoWriter_fourcc(*"mp4v"), 30, (1080, 1920))
        for _ in range(60):
            w.write(im)
        w.release()
        got[name] = _check_streamer_once(f, {"style": "split"})
    assert got["twice"]["twice_at"] and not got["once"]["twice_at"], got
    face_box = [877, 824, 80, 102]
    for cam in ([724, 750, 382, 276], [0, 780, 400, 300], [1500, 0, 420, 300]):
        fb = face_box if cam[0] == 724 else [cam[0] + 150, cam[1] + 80, 90, 110]
        for cx in (300, 700, 960, 1300, 1700):
            nx, ny, s = _off_the_camera(cx, 540, 875, 778, cam, fb, 1920, 1080)
            x0, y0 = min(max(0, nx - 437.5 * s), 1920 - 875 * s), min(max(0, ny - 389 * s), 1080 - 778 * s)
            wide, high = min(x0 + 875 * s, fb[0] + fb[2]) - max(x0, fb[0]), min(y0 + 778 * s, fb[1] + fb[3]) - max(y0, fb[1])
            assert wide <= 0.15 * fb[2] + 1 or high <= 0.15 * fb[3] + 1, (cam, cx, nx, ny, s)
    assert _off_the_camera(960, 540, 875, 778, [0, 780, 400, 300], [150, 860, 90, 110], 1920, 1080) == (960, 540, 1.0), "a good crop must stay"
    # 27 Dec: action right of the middle, camera at the bottom right: the old way pushed the head out of the picture
    cam, fb = [1240, 700, 680, 380], [1500, 780, 160, 200]
    for cx, cy in ((1250, 340), (1400, 340), (1100, 380)):
        nx, ny, s = _off_the_camera(cx, cy, 547, 972, cam, fb, 1920, 1080, keep=True)
        w, h = 547 * s, 972 * s
        assert abs(nx - cx) <= .3 * w, f"action at {cx} pushed out: {nx:.0f}, {w:.0f} wide"
        assert ny + h / 2 <= cam[1] or nx + w / 2 <= cam[0], "camera still in the picture"
    print("[test] PASS: the streamer is never shown twice")


def test_bad_caption_over_face_fails() -> None:
    work = SCRATCH_ROOT / "neg_test_tmp"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)

    face_top = _extract_sample_face()
    if face_top is None:
        raise RuntimeError("Missing assets/test_face.jpg for realistic face negative test")

    mp4 = work / "bad_cap_over_face.mp4"
    wav = work / "bad_audio.wav"
    _make_sample_audio(wav, dur_s=12.0)

    faces = detect_faces_in_frame(face_top, score_thresh=0.6)
    assert faces, "No face found on reference frame"
    fx, fy, fbw, fbh, _ = faces[0]
    tx, ty = fx + fbw // 2, fy + int(fbh * 0.72)

    font = ImageFont.truetype(str(find_font()), 84)
    proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
            "-s", "1080x1920", "-r", "30", "-i", "-", "-i", str(wav),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-shortest", str(mp4),
        ],
        stdin=subprocess.PIPE,
    )
    assert proc.stdin is not None

    cap_box = [max(0, tx - 300), max(0, ty - 60), min(1080, tx + 300), min(1920, ty + 60)]
    for k in range(360):
        canvas = np.full((1920, 1080, 3), (45, 70, 95), dtype=np.uint8)
        canvas[0:780, 0:1080] = face_top
        # Intentionally draw white outlined caption directly OVER the detected face!
        pi = Image.fromarray(canvas[:, :, ::-1])
        d = ImageDraw.Draw(pi)
        dx = int(6 * np.sin(k * 0.25))
        d.text((tx + dx, ty), "OVER FACE CAPTION", font=font, fill=(255, 255, 255), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
        proc.stdin.write(np.asarray(pi)[:, :, ::-1].tobytes())
    proc.stdin.close()
    proc.wait(timeout=60)

    # First test WITH _meta.json caption_boxes
    save_json(mp4.with_name(f"{mp4.stem}_meta.json"), {
        "caption_boxes": [{"t": 0.0, "box": cap_box}],
        "min_dur": 10.0,
        "max_dur": 60.0,
    })
    rep_with_meta = check_clip(mp4)
    assert not rep_with_meta["passed"], "Expected failure on caption overlapping face"
    assert rep_with_meta["checks"]["no_caption_over_face"] is False

    # Second test WITHOUT _meta.json (proves visual YuNet+caption scan catches bad clip standalone!)
    mp4.with_name(f"{mp4.stem}_meta.json").unlink()
    rep_no_meta = check_clip(mp4)
    assert not rep_no_meta["passed"], "Expected visual fallback to fail caption over face without _meta.json"
    assert rep_no_meta["checks"]["no_caption_over_face"] is False

    # Third test: dark first frame + out-of-range duration
    bad_dark = work / "bad_dark_short.mp4"
    _make_sample_audio(wav, dur_s=5.0)
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=1080x1920:d=5:r=30",
            "-i", str(wav), "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", str(bad_dark),
        ],
        check=True,
        timeout=30,
    )
    rep_dark = check_clip(bad_dark, min_dur=10.0, max_dur=60.0)
    assert not rep_dark["passed"]
    assert rep_dark["checks"]["bright_first_frame"] is False
    assert rep_dark["checks"]["duration_in_rule"] is False

    # Fourth test: clipped edge HUD text + audible profanity
    bad_edge_prof = work / "bad_edge_profanity.mp4"
    prof_wav = work / "prof.wav"
    _make_profanity_audio(prof_wav)
    # Pad profanity audio to 12s so duration check passes and only edge/profanity trigger
    prof_pad = work / "prof_12s.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(prof_wav),
            "-af", "apad=whole_dur=12", "-ac", "2", "-ar", "48000", str(prof_pad),
        ],
        check=True,
        timeout=30,
    )
    canvas_edge = np.full((1920, 1080, 3), (75, 95, 115), dtype=np.uint8)
    pi_e = Image.fromarray(canvas_edge[:, :, ::-1])
    de = ImageDraw.Draw(pi_e)
    de.text((-30, 980), "CLIPPED SCORE: 999999 HUD", font=font, fill=(255, 255, 255), anchor="lm", stroke_width=8, stroke_fill=(0, 0, 0))
    de.text((-30, 1080), "HEALTH 100 / STAMINA 99", font=font, fill=(255, 255, 255), anchor="lm", stroke_width=8, stroke_fill=(0, 0, 0))
    edge_img = work / "edge_frame.png"
    pi_e.save(edge_img)
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", "12", "-r", "30", "-i", str(edge_img),
            "-i", str(prof_pad), "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", str(bad_edge_prof),
        ],
        check=True,
        timeout=30,
    )
    rep_ep = check_clip(bad_edge_prof, min_dur=10.0, max_dur=60.0)
    assert not rep_ep["passed"]
    assert rep_ep["checks"]["no_clipped_edge_text"] is False, f"Expected edge fail: {rep_ep['visual_details']}"
    assert rep_ep["checks"]["no_profanity_audible"] is False, f"Expected profanity fail: {rep_ep['profanity_details']}"

    # Fifth test (Point 6 audit): Whisper asterisk-masked swears ("f***ing", "f***", "s***") must fail BOTH steps!
    for masked in ("f***ing", "f***", "s***", "b****"):
        assert is_swear(masked), f"is_swear missed Whisper-masked token: {masked}"

    class _FakeWord:
        def __init__(self, w: str, s: float = 1.0):
            self.word = w
            self.start = s
            self.end = s + 0.5

    class _FakeSeg:
        def __init__(self, words):
            self.words = words

    class _FakeWhisperMasked:
        def transcribe(self, arr, word_timestamps=True, vad_filter=False, **kwargs):
            return [_FakeSeg([_FakeWord("I'm"), _FakeWord("not"), _FakeWord("f***ing"), _FakeWord("around")])], None

    masked_res = _check_audio_profanity(bad_edge_prof, _FakeWhisperMasked())
    assert masked_res["passed"] is False and len(masked_res["swears"]) == 1, f"Masked swear bypassed check: {masked_res}"

    # Sixth test (Round 2 Point 3): caption word swapped vs transcript fails caption_matches_speech
    bad_edge_prof.with_suffix(".srt").write_text("1\n00:00:00,000 --> 00:00:04,000\nIt sounds awesome I have coins\n", encoding="utf-8")
    rep_swap = check_clip(bad_edge_prof, min_dur=10.0, max_dur=60.0)
    assert rep_swap["checks"]["caption_matches_speech"] is False, f"Expected caption swap fail: {rep_swap['caption_sync_details']}"
    assert len(rep_swap["caption_sync_details"]["all_diffs"]) >= 1

    # Seventh test: jumping caption height, slow start (>2.3s), bad film pacing, disallowed hook game-name, and dead bottom band
    bad_struct = work / "bad_struct_clip.mp4"
    _make_sample_audio(wav, dur_s=11.0)
    # Mix slow-start speech after 4.5s silence
    slow_wav = work / "slow_11s.wav"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(prof_wav), "-af", "adelay=4500|4500,apad=whole_dur=11", "-ac", "2", "-ar", "48000", str(slow_wav)],
        check=True, timeout=30,
    )
    proc_b = subprocess.Popen(
        [
            "ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
            "-s", "1080x1920", "-r", "30", "-i", "-", "-i", str(slow_wav),
            "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-shortest", str(bad_struct),
        ],
        stdin=subprocess.PIPE,
    )
    assert proc_b.stdin is not None
    band_frame = np.zeros((1920, 1080, 3), dtype=np.uint8)
    band_frame[330:1110, :] = face_top
    band_frame[:330, :] = (222, 240, 247)
    band_frame[1380:, :] = (8, 8, 10)  # Dead flat black lower band under face
    raw_bytes = band_frame.tobytes()
    for _ in range(330):
        proc_b.stdin.write(raw_bytes)
    proc_b.stdin.close()
    proc_b.wait(timeout=60)
    save_json(bad_struct.with_name(f"{bad_struct.stem}_meta.json"), {
        "style": "film",
        "hook": "HE THINKS V2 IS FROM INDIE CROSS",
        "disallowed_hook_terms": ["V2", "Indie Cross", "ULTRAKILL"],
        "caption_boxes": [{"t": 0.5, "box": [200, 1500, 880, 1600]}, {"t": 5.0, "box": [200, 320, 880, 420]}],
        "shots_out": [{"t": 0.0, "shot": "f"}],  # 11s continuous face shot with 0% game!
        "min_dur": 10.0,
        "max_dur": 60.0,
    })
    rep_st = check_clip(bad_struct)
    assert rep_st["checks"]["caption_fixed_height"] is False
    assert rep_st["checks"]["fast_start"] is False
    assert rep_st["checks"]["no_dead_bottom_band"] is False
    assert rep_st["checks"]["film_shot_pacing"] is False
    assert rep_st["checks"]["hook_stranger_safe"] is False

    # Eighth test (Round 3 Point 1): broken wrapped .srt cue (end before start) fails srt_timestamps_valid
    bad_struct.with_suffix(".srt").write_text("1\n00:00:12,900 --> 00:00:00,240\nWait,\n", encoding="utf-8")
    rep_srt = check_clip(bad_struct)
    assert rep_srt["checks"]["voice_matches_mouth"] is False, "A clip whose sync was never measured must fail"
    assert rep_srt["checks"]["srt_timestamps_valid"] is False, "Expected wrapped SRT cue to fail srt_timestamps_valid"

    # Ninth test (Notes 4 #4): check_clip must be deterministic across repeated runs on the exact same clip
    rep_repeat = check_clip(bad_struct)
    assert rep_repeat["profanity_details"]["transcript"] == rep_srt["profanity_details"]["transcript"], "Whisper transcript must repeat identically"
    assert rep_repeat["checks"] == rep_srt["checks"], "Check verdicts must repeat identically"

    # Tenth test (Notes 5 #1): cut-off camera-corner HUD ("X2") and >3s meme/film layout run must fail
    bad_corner = work / "bad_corner_hud.mp4"
    corner_bg = Image.fromarray(band_frame[:, :, ::-1].copy())
    dc = ImageDraw.Draw(corner_bg)
    dc.text((1008, 324), "X2", font=font, fill=(255, 85, 20), stroke_width=6, stroke_fill=(0, 0, 0))
    corner_bytes = np.asarray(corner_bg)[:, :, ::-1].tobytes()
    proc_c = subprocess.Popen(
        [
            "ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
            "-s", "1080x1920", "-r", "30", "-i", "-", "-i", str(wav),
            "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-shortest", str(bad_corner),
        ],
        stdin=subprocess.PIPE,
    )
    assert proc_c.stdin is not None
    for _ in range(330):
        proc_c.stdin.write(corner_bytes)
    proc_c.stdin.close()
    proc_c.wait(timeout=60)
    save_json(bad_corner.with_name(f"{bad_corner.stem}_meta.json"), {
        "style": "meme",
        "shots_out": [{"t": 0.0, "shot": "F"}, {"t": 2.4, "shot": "f"}],  # 11s continuous face layout (>3s!)
        "min_dur": 10.0,
        "max_dur": 60.0,
    })
    rep_ch = check_clip(bad_corner)
    assert rep_ch["checks"]["no_cam_corner_hud"] is False, f"Expected camera corner HUD fail: {rep_ch['visual_details']}"
    assert rep_ch["checks"]["layout_max_3s"] is False, "Expected >3s merged face layout fail"

    # Eleventh test: split punch-in 'p' > 3.05s still fails layout_max_3s, while F -> p -> F -> p (each <= 3s) passes
    save_json(bad_corner.with_name(f"{bad_corner.stem}_meta.json"), {
        "style": "film",
        "shots_out": [{"t": 0.0, "shot": "g"}, {"t": 2.8, "shot": "F"}, {"t": 5.2, "shot": "p"}],
        "min_dur": 10.0,
        "max_dur": 60.0,
    })
    rep_p_long = check_clip(bad_corner)
    assert rep_p_long["checks"]["layout_max_3s"] is False and rep_p_long["checks"]["film_shot_pacing"] is False
    save_json(bad_corner.with_name(f"{bad_corner.stem}_meta.json"), {
        "style": "film",
        "shots_out": [{"t": 0.0, "shot": "g"}, {"t": 2.8, "shot": "F"}, {"t": 5.4, "shot": "p"}, {"t": 8.0, "shot": "F"}, {"t": 9.5, "shot": "p"}],
        "min_dur": 10.0,
        "max_dur": 60.0,
    })
    rep_p_ok = check_clip(bad_corner)
    assert rep_p_ok["checks"]["layout_max_3s"] is True and rep_p_ok["checks"]["film_shot_pacing"] is True

    shutil.rmtree(work, ignore_errors=True)
    print("[PASS] test_checks: all negative checks (including Round 1+2+3+4+5 audit rules) failed cleanly on bad inputs.")



def test_the_crop_follows_the_action() -> None:
    """the game picture must show what happens, not always the middle."""
    import numpy as np
    from clip_engine import framing
    rng = np.random.default_rng(1)
    ground = cv2.resize(rng.integers(40, 90, (45, 80, 3), np.uint8), (framing.W, framing.H), interpolation=cv2.INTER_CUBIC)
    def scene(x: float | None, n: int = 30, hud: bool = False) -> list:
        out = []
        for i in range(n):
            im = ground.copy()
            if x is not None:
                cv2.circle(im, (int(x * framing.W + 12 * np.sin(i)), 190 + int(10 * np.cos(i * 1.7))), 34, (40, 60, 240), -1)
            if hud:                                            # chat in the lower left corner never stands still
                cv2.putText(im, str(rng.integers(1e8)), (6, 300), 0, .8, (255, 255, 255), 2)
            out.append(im)
        return out
    share, no_faces = 0.34, lambda im, s=0.7: []
    def middle(fr: list, cuts: list) -> np.ndarray:
        m, _, _ = framing.weights(np.array(fr), None, faces=no_faces)
        return framing.path(m.sum(1), cuts, share)
    right = middle(scene(.78), [])
    assert abs(right.mean() - .78) < .10, f"a figure on the right is not followed: {right.mean():.2f}"
    calm = middle(scene(None, hud=True), [])
    assert abs(calm.mean() - .5) < .06, f"the chat pulled the crop away: {calm.mean():.2f}"
    both = middle(scene(.25) + scene(.78), [30])
    assert both[28] < .40 and both[31] > .62, f"the crop does not jump with the cut of the game: {both[28]:.2f} {both[31]:.2f}"
    assert np.abs(np.diff(right)).max() < .05, "the crop jerks inside a shot"



def test_silence_is_refused_but_not_the_kick() -> None:
    """26 Dec 2026: 9 of 11 refused clips began late or had a dead gap. The squirrel clip was silent only while it was kicked: good."""
    from clip_engine.rhythm import silences
    assert silences([], None), "a clip without a word went through"
    assert silences([(1.9, 3.0), (3.2, 9.0)], None), "a late first word went through"
    assert silences([(0.1, 2.0), (4.0, 9.0)], None), "a dead gap went through"
    assert not silences([(0.1, 3.0), (6.4, 9.0)], (3.6, 6.1)), "the silence of the kick itself was refused"
    assert silences([(0.1, 3.0), (6.4, 9.0)], (7.0, 8.0)), "a gap beside the action went through"
    assert silences([(0.1, 3.0), (7.4, 9.0)], (3.6, 6.1)), "a gap of 4.4 s went through"
    assert not silences([(0.5, 3.0), (4.5, 9.0)], None), "a normal breath was refused"


def test_captions_leave_the_words_of_the_game_free() -> None:
    import tempfile
    from PIL import Image as PImage, ImageDraw as PDraw, ImageFont as PFont
    from clip_engine.rhythm import caption_height, read_words
    font = PFont.truetype((__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/georgia.ttf"), 58)
    with tempfile.TemporaryDirectory() as td:
        for i in range(4):
            im = PImage.new("RGB", (1080, 1920), (38, 52, 40))
            PDraw.Draw(im).text((250, 1570), "Blade of Miquella", font=font, fill=(225, 215, 190))
            im.save(Path(td) / f"{i / 3:07.2f}.png")
        seen = read_words(Path(td))
    assert seen and any("iquella" in w[0] for v in seen.values() for w in v), f"Windows did not read the name: {seen}"
    r = caption_height(seen, {}, 1600)
    assert r["covered_at_usual"] == 4 and r["covered_now"] == 0 and abs(r["y"] - 1600) >= 60, r
    face = {k: [(300, 1300, 800, 1500)] for k in seen}
    r = caption_height(seen, face, 1600)
    assert not 1225 < r["y"] < 1575, f"moved onto his face: {r}"
    assert caption_height({k: [] for k in seen}, {}, 1600)["y"] == 1600, "moved without a reason"


def test_cut_off_words_are_read_and_hair_is_not_a_word() -> None:
    import tempfile
    from PIL import Image as PImage, ImageDraw as PDraw, ImageFont as PFont
    from clip_engine.rhythm import read_words, words_cut
    font = PFont.truetype((__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/georgia.ttf"), 92)
    def look(x, hair, text="GREAT ENEMY FELLED"):
        with tempfile.TemporaryDirectory() as td:
            for i in range(3):
                im = PImage.new("RGB", (1080, 1920), (30, 34, 40))
                d = PDraw.Draw(im)
                if text:
                    d.text((x, 1000), text, font=font, fill=(222, 196, 60))
                if hair:                                 # bright strands on dark at both edges: this was called text before
                    for j in range(60):
                        d.line([(0, 500 + 7 * j), (60 + 3 * (j % 5), 520 + 7 * j)], fill=(235, 235, 240), width=2)
                        d.line([(1079, 500 + 7 * j), (1010, 515 + 7 * j)], fill=(235, 235, 240), width=2)
                im.save(Path(td) / f"{i / 3:07.2f}.png")
            return words_cut(read_words(Path(td)), None, Path(td))
    wide = PDraw.Draw(PImage.new("RGB", (9, 9))).textlength("GREAT ENEMY FELLED", font=font)
    assert look(1080 - wide + 45, False), "a banner without its last letter went through"
    assert all(look(x, False) for x in (-25, -45, -55)), "a banner without its first letter went through"
    small = wide - PDraw.Draw(PImage.new("RGB", (9, 9))).textlength("ELLED", font=font)
    assert look(1080 - small + 6, False), "a banner cut after the first letter of its last word went through"
    assert not look(30, False, "ENEMY FELLED"), "a whole banner was refused"
    assert not look(0, True, ""), "hair at the edge was called text"
    seen = {"0000.00": [["ewe're", 0, 1560, 300, 1640]], "0000.33": [["ewe're", 0, 1560, 300, 1640]]}
    assert words_cut(seen) and not words_cut(seen, {k: (1550, 1650) for k in seen}), "our own caption was called cut-off"


# ---------- free_edit.py: any edit, with or without a face or a voice ----------
def _free_plan(**change) -> dict:
    import copy
    p = {"id": "t", "source": "x.mp4", "voice": "none", "payoff": 17.0,
         "story": {"want": "Cross the bridge alive", "obstacle": "The bridge is falling apart", "turn": "The last plank breaks under him", "feeling": "Shock, then a laugh", "promise": "This bridge will not hold"},
         "shots": [{"from": 1, "to": 3.5, "why": "The bridge and how far it is to go"}, {"from": 8, "to": 11, "why": "The first plank breaks: now it is serious", "text": "Do not look down"},
                   {"from": 14, "to": 16.5, "why": "Nearly there, he slows down"}, {"from": 16.5, "to": 19, "why": "The plank breaks and he falls"}]}
    p = copy.deepcopy(p)
    p.update(change)
    return p


def test_free_plan_without_face_or_voice_is_fine_and_bad_plans_are_not() -> None:
    from clip_engine.free_edit import faults
    assert not faults(_free_plan()), faults(_free_plan())
    p = _free_plan(); p["shots"][2]["why"] = ""
    assert any("why" in f for f in faults(p)), "a shot without a reason went through"
    p = _free_plan(); p["story"]["turn"] = ""
    assert any("turn" in f for f in faults(p)), "a plan without a turn went through"
    assert any("in no shot" in f for f in faults(_free_plan(payoff=12.5))), "the turn is not shown and nobody noticed"
    assert any("nothing builds up" in f for f in faults(_free_plan(payoff=1.2))), "a clip that begins with its turn went through"
    p = _free_plan(); p["shots"][0]["to"] = 7
    assert any("nothing new" in f for f in faults(p)), "six seconds of nothing new went through"
    p["shots"][0]["hold"] = "the bridge sways and nobody dares to breathe"
    assert not any("nothing new" in f for f in faults(p)), "a wanted wait was refused"
    p = _free_plan(); p["shots"][1].update(text="one two three four five six seven eight", to=9.5)
    assert any("to be read" in f for f in faults(p)), "eight words in 1.5 s went through"
    p = _free_plan(); p["shots"][0]["frame"] = "whole"
    assert any("empty" in f for f in faults(p)), "a small picture in an empty phone went through"
    p["shots"][0]["frame"] = [{"show": "whole", "h": .32}, {"show": "follow"}]
    assert not faults(p), faults(p)
    p = _free_plan(); p["shots"][1]["zooom"] = 2
    assert any("unknown field" in f for f in faults(p)), "a misspelled field was ignored"


def test_free_time_runs_right_through_slow_motion_and_freeze() -> None:
    from clip_engine.free_edit import lengths, out_at, src_at
    s = {"from": 10.0, "to": 12.0, "speed": [1.0, 0.5], "freeze": 0.4}
    d, fr = lengths(s)
    assert abs(d - 2.0 / .75) < 1e-6 and fr == .4
    assert abs(src_at(s, d) - 12) < 1e-6 and abs(src_at(s, 0) - 10) < 1e-6 and src_at(s, d + .3) == 12.0
    at = [src_at(s, d * k / 50) for k in range(51)]
    assert all(b > a for a, b in zip(at, at[1:])), "time ran backwards"
    p = {"shots": [{"from": 1, "to": 3}, s, {"from": 20, "to": 22}]}
    assert abs(out_at(p, 11.0) - 2 - next(d * k / 5000 for k in range(5001) if src_at(s, d * k / 5000) >= 11)) < .01
    assert abs(out_at(p, 21.0) - (2 + d + .4 + 1)) < .01 and out_at(p, 15.0) is None


def test_free_sound_sits_on_the_picture() -> None:
    """A click at a known second of the source must sound when that second is seen, also in slow motion and with early sound."""
    from clip_engine.free_edit import SR, out_at, sound_of
    p = {"shots": [{"from": 1, "to": 3}, {"from": 10, "to": 12, "speed": 0.5, "sound_lead": 0.3}, {"from": 20, "to": 22, "sound_lead": -0.3}]}
    pcm = {}
    for i, (base, clicks) in enumerate([(0, [2.0]), (7, [11.0]), (17, [21.0])]):
        a = np.zeros((SR * 8, 2), np.float32)
        for c in clicks:
            a[int((c - base) * SR):int((c - base) * SR) + 200] = .8
        pcm[i] = (float(base), a)
    y = np.abs(sound_of(p, pcm)).max(1)
    assert len(y) == SR * 8
    for c in (2.0, 11.0, 21.0):
        w = int(out_at(p, c) * SR)
        assert y[max(0, w - 200):w + 700].max() > .3, f"no click where second {c} is seen"
        y[max(0, w - 400):w + 1200] = 0
    assert y.max() < .05, "a click is heard where nothing is seen"


def test_free_lines_break_evenly() -> None:
    from clip_engine.free_edit import break_lines
    assert break_lines("One healing drink left", lambda x: len(x) * 10, 230) == ["One healing drink left"]
    assert break_lines("One healing drink left", lambda x: len(x) * 10, 210) == ["One healing", "drink left"]


def test_free_check_finds_missing_sound() -> None:
    from clip_engine.free_check import quiet_places
    a = np.random.default_rng(0).normal(0, .1, 16000 * 6).astype(np.float32)
    assert not quiet_places(a)
    a[32000:32000 + 12800] = 0
    assert not quiet_places(a), "0.8 s of silence is a tool, not a fault"
    a[32000:32000 + 32000] = 0
    assert quiet_places(a), "2 s without any sound went through"


def test_a_cut_off_subtitle_low_down_is_found_and_a_low_button_is_not() -> None:
    from clip_engine.rhythm import words_cut
    line = [["ems", 4, 1810, 74, 1833], ["claimed", 201, 1800, 339, 1833], ["the", 349, 1800, 403, 1833], ["squirrel's", 413, 1800, 572, 1842], ["territory", 584, 1800, 730, 1842]]
    assert words_cut({"0003.00": line, "0003.33": line}), "a cut-off subtitle at the bottom went through"
    button = [["Inventory", 0, 1810, 150, 1840], ["Map", 400, 1810, 460, 1840]]
    assert not words_cut({"0003.00": button, "0003.33": button}), "a button under YouTube's own text was called a fault"


def test_slow_motion_glides():
    import tempfile
    from clip_engine import free_edit
    reader = next(v for v in vars(free_edit).values() if isinstance(v, type) and hasattr(v, "between"))
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "ball.mp4"
        w = cv2.VideoWriter(str(f), cv2.VideoWriter_fourcc(*"mp4v"), 30, (640, 360))
        back = cv2.GaussianBlur(np.random.default_rng(1).integers(40, 120, (360, 640, 3), np.uint8), (9, 9), 0)
        for i in range(30):
            im = back.copy()
            cv2.circle(im, (100 + 12 * i, 180), 30, (240, 240, 240), -1)
            w.write(im)
        w.release()
        film = reader([{"mp4": f, "a": 0.0, "b": 1.0, "base": 0.0}])
        xs = [float(np.nonzero(film.between(np.float64(t))[:, :, 0] > 190)[1].mean()) for t in np.arange(.2, .5, .4 / 30)]
        for c in film.c:
            c.release()
    step = np.diff(xs)                                    # at 0.4 of the speed the ball goes 4.8 points a picture, not 0, 12, 0, 12
    assert step.min() > 2 and step.max() < 8, f"slow motion does not glide: {np.round(step, 1)}"


def test_the_overview_marks_what_the_picture_tells():
    from PIL import Image
    from clip_engine.overview import marks
    def film(special):
        return [(i * 10.0, Image.new("RGB", (160, 90), special.get(i, (60, 90 + i % 3, 70)))) for i in range(40)]
    m = marks(film({12: (0, 0, 0), 25: (220, 20, 20)}))
    assert any(e["t"] == 120 and "black" in e["what"] for e in m) and any(e["t"] == 250 and "red" in e["what"] for e in m), m
    assert not marks(film({})), "a calm video got marks"
    red = marks([(i * 10.0, Image.new("RGB", (160, 90), (210, 30, 30) if i % 3 == 0 else (120, 60, 50))) for i in range(60)])
    assert not any("red" in e["what"] for e in red), "in a red game red says nothing"


def test_free_eye_scales_480p_facecam_to_1080p() -> None:
    """27 Dec: find.py measures facecam.json on 480p streams, while free_edit cuts 1080p video."""
    from clip_engine.free_edit import Eye
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "hd.mp4"
        w = cv2.VideoWriter(str(f), cv2.VideoWriter_fourcc(*"mp4v"), 30, (1920, 1080))
        w.write(np.zeros((1080, 1920, 3), np.uint8))
        w.release()
        cam480 = {"source_size": [854, 480], "cam_box": [18, 338, 168, 122], "face_median": [87.0, 372.0, 30.0, 42.0]}
        eye = Eye({"id": "t"}, [{"mp4": f, "base": 0.0, "a": 0.0, "b": 0.1}], cam480)
        assert eye.size == (1920, 1080)
        assert eye.cam["source_size"] == [1920, 1080]
        assert eye.cam["cam_box"][2] > 300 and eye.cam["cam_box"][1] > 700, eye.cam


def test_every_second_clip_is_an_own_story():
    from clip_engine import style_book as sb
    b = {"styles": {k: {"what": v, "added": "2026-12-24", "resting": None} for k, v in sb.START.items()}, "clips": [{"id": "x", "style": "split", "date": "2026-12-25", "views": None}]}
    b["styles"]["free"] = {"what": sb.FREE, "added": "2026-12-24", "resting": None}
    p = sb.plan(b, 6)
    assert p[0::2] == ["free"] * 3 and "free" not in p[1::2] and p[1] != "split" and p[1] != p[3] != p[5], p


def test_a_crop_set_by_eye_beside_the_action_is_found() -> None:
    """28 Dec 2026: 'at' stood beside the villager and beside the killing blow, and every check passed."""
    import tempfile
    from clip_engine import free_edit
    d = Path(tempfile.mkdtemp())
    rng = np.random.default_rng(3)
    back = cv2.resize(rng.integers(60, 120, (45, 80, 3), np.uint8), (1280, 720), interpolation=cv2.INTER_CUBIC)
    out = cv2.VideoWriter(str(d / "g.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 30, (1280, 720))
    for k in range(180):                                    # 0 to 4 s on the left, from then on at the right; seconds 2 to 4 are not in the clip
        im, x = back.copy(), (230 if k < 120 else 1000) + int(40 * np.sin(k * .5))
        cv2.rectangle(im, (x - 45, 250), (x + 45, 480), (40, 220, 250), -1)
        cv2.circle(im, (x, 220), 40, (30, 30, 240), -1)
        out.write(im)
    out.release()

    def lost(**change) -> list[float]:
        shots = [{"from": .2, "to": 2.0, "frame": "follow"}, {"from": 4.0, "to": 5.8, "frame": {"show": "follow", "at": [.2, .5]}, **change}]
        eye = free_edit.Eye({"shots": shots}, [{"mp4": d / "g.mp4", "base": 0.0, "a": .2, "b": 5.8}], None)
        assert abs(eye.f.at(4.05, .32) - 1000 / 1280) < .12, f"the crop comes too late into the second shot: {eye.f.at(4.05, .32):.2f}"
        return [x["lost"] for x in eye.left_out(shots)]

    assert lost()[0] > free_edit.LOST, "a crop beside the action was not found"
    assert lost(frame={"show": "follow", "at": [.78, .5]})[0] <= free_edit.LOST, "a crop on the action was refused"
    assert not lost(frame="follow") and not lost(mark={"at": [.2, .5]}), "following, or a mark on purpose, was refused"
    assert not lost(frame=[{"show": "close", "at": [.2, .5], "h": .6}, {"show": "whole", "h": .4}]), "the whole picture stands below and it was refused"
    print("[test] PASS: a crop set by eye beside the action is found, and the crop is there when the shot begins")


def test_no_false_caption_over_face_in_uncaptioned_gap() -> None:
    """28 Dec: check.py must not carry a previous caption_box across an uncaptioned SRT gap onto a reaction face."""
    from clip_engine.check import _check_brightness_and_edges_and_faces
    face_top = _extract_sample_face()
    if face_top is None:
        raise RuntimeError("Missing assets/test_face.jpg")
    faces = detect_faces_in_frame(face_top, score_thresh=0.6)
    assert faces
    fx, fy, fbw, fbh, _ = faces[0]
    with tempfile.TemporaryDirectory() as td:
        mp4 = Path(td) / "gap_test.mp4"
        srt = Path(td) / "gap_test.srt"
        w = cv2.VideoWriter(str(mp4), cv2.VideoWriter_fourcc(*"mp4v"), 30, (1080, 1920))
        canvas = np.zeros((1920, 1080, 3), np.uint8)
        canvas[:face_top.shape[0], :face_top.shape[1]] = face_top
        for _ in range(180):  # 6.0 s
            w.write(canvas)
        w.release()
        srt.write_text("1\n00:00:00,000 --> 00:00:01,500\nHello.\n\n2\n00:00:04,500 --> 00:00:05,900\nBye.\n", encoding="utf-8")
        meta = {"style": "free", "shots_out": [], "caption_boxes": [{"t": 0.0, "box": [fx, fy, fx + fbw, fy + fbh]}]}
        # Uncaptioned middle gap (1.5-4.5s) still overlaps if old box sticks, wait: test ONLY gap by placing face frames ONLY in 2.0-4.0s
        blank = np.full((1920, 1080, 3), 90, np.uint8)
        w2 = cv2.VideoWriter(str(mp4), cv2.VideoWriter_fourcc(*"mp4v"), 30, (1080, 1920))
        for i in range(180):
            w2.write(canvas if 60 <= i < 120 else blank)
        w2.release()
        res_gap = _check_brightness_and_edges_and_faces(mp4, meta)
        assert not res_gap["face_caption_overlaps"], f"false overlap during uncaptioned gap: {res_gap['face_caption_overlaps']}"
        # Now move SRT cue over 2.0-4.0s: real overlap MUST still fail
        srt.write_text("1\n00:00:01,900 --> 00:00:04,100\nOver face.\n", encoding="utf-8")
        res_hit = _check_brightness_and_edges_and_faces(mp4, meta)
        assert res_hit["face_caption_overlaps"], "missed real caption overlapping face during active cue"


def test_sync_picks_longest_shot_in_part() -> None:
    """28 Dec: free_edit must measure voice sync on the longest shot in each joined part, not a short opening hook."""
    from clip_engine.free_edit import _sync_shot_for_part
    shots = [
        {"from": 289.98, "to": 290.96},  # 0.98 s (< 1.0 s -> sync_error returns 99.0)
        {"from": 293.02, "to": 294.22},  # 1.20 s (should be picked)
        {"from": 305.75, "to": 306.22},  # 0.47 s
        {"from": 310.88, "to": 313.46},  # 2.58 s (should be picked)
    ]
    assert _sync_shot_for_part(shots, 289.98, 294.22) == 1
    assert _sync_shot_for_part(shots, 305.75, 313.46) == 3
    assert _sync_shot_for_part(shots, 500.0, 505.0) is None


def test_fmt_srt_time_carries_ms() -> None:
    """28 Dec: free_edit stamp() must carry 999.9 ms into the next second instead of wrapping to :03,000."""
    from clip_engine.free_edit import _fmt_srt_time
    assert _fmt_srt_time(3.9999) == "00:00:04,000"
    assert _fmt_srt_time(59.9996) == "00:01:00,000"
    assert _fmt_srt_time(0.0) == "00:00:00,000"


def test_heard_on_the_spot_splits_gaps() -> None:
    """29 Dec: _heard_on_the_spot must listen to each cue separately across a >1.2s gap, not one merged window."""
    from types import SimpleNamespace
    from clip_engine.check import _heard_on_the_spot

    class _FakeWhisper:
        def __init__(self, fail_long: bool = True, drop_second: bool = False):
            self.fail_long = fail_long
            self.drop_second = drop_second

        def transcribe(self, arr, **_kw):
            dur = len(arr) / 16000.0
            if self.fail_long and dur > 5.0:
                txt = "Huh victory lap"
            elif self.drop_second and dur > 2.2:
                txt = "wrong words"
            elif dur <= 2.9:
                txt = "Oh"
            else:
                txt = "victory lap"
            ws = [SimpleNamespace(start=0.0, end=0.5, word=w) for w in txt.split()]
            return [SimpleNamespace(words=ws)], None

    with tempfile.TemporaryDirectory() as td:
        mp4 = Path(td) / "gap_audio.mp4"
        srt = Path(td) / "gap_audio.srt"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-t", "12.5",
                        "-c:a", "aac", str(mp4)], check=True, stdin=subprocess.DEVNULL)
        srt.write_text("1\n00:00:05,500 --> 00:00:06,300\nOh.\n\n2\n00:00:09,800 --> 00:00:12,200\nvictory lap\n", encoding="utf-8")
        # Positive: separated cues heard cleanly in their own short windows MUST pass (old merged 7s window fails).
        ok_res = _heard_on_the_spot(mp4, srt, 0, 3, _FakeWhisper(fail_long=True), set())
        assert ok_res["ok"], f"merged gap false alarm: {ok_res}"
        # Negative: real wrong words in second cue MUST still fail.
        bad_res = _heard_on_the_spot(mp4, srt, 0, 3, _FakeWhisper(fail_long=True, drop_second=True), set())
        assert not bad_res["ok"], f"missed wrong caption in second span: {bad_res}"


def _needs_face(f):
    """These tests need a photo of a real face (sculpted ones are not found). None is delivered: put one of yourself at assets/test_face.jpg, 1080 x 780, as a camera picture of a stream looks."""
    return lambda: f() if (ENGINE_DIR / "assets" / "test_face.jpg").exists() else print("[test] SKIPPED, needs your own assets/test_face.jpg:", f.__name__)


for _n in ['test_a_flash_behind_the_face_is_not_a_hidden_camera', 'test_face_at_the_edge_fails', 'test_streamer_twice_is_found_and_avoided', 'test_bad_caption_over_face_fails', 'test_no_false_caption_over_face_in_uncaptioned_gap']:
    globals()[_n] = _needs_face(globals()[_n])

if __name__ == "__main__":
    test_a_crop_set_by_eye_beside_the_action_is_found()
    test_free_eye_scales_480p_facecam_to_1080p()
    test_slow_motion_glides()
    test_the_overview_marks_what_the_picture_tells()
    test_every_second_clip_is_an_own_story()
    test_free_plan_without_face_or_voice_is_fine_and_bad_plans_are_not()
    test_free_time_runs_right_through_slow_motion_and_freeze()
    test_free_sound_sits_on_the_picture()
    test_free_lines_break_evenly()
    test_free_check_finds_missing_sound()
    test_a_cut_off_subtitle_low_down_is_found_and_a_low_button_is_not()
    test_cut_off_words_are_read_and_hair_is_not_a_word()
    test_silence_is_refused_but_not_the_kick()
    test_captions_leave_the_words_of_the_game_free()
    test_the_crop_follows_the_action()
    test_streamer_twice_is_found_and_avoided()
    test_only_judged_moments_are_cut()
    test_dead_server_is_replaced()
    test_only_real_action_counts_as_action()
    test_hidden_camera_is_found_to_the_second()
    test_a_flash_behind_the_face_is_not_a_hidden_camera()
    test_black_loading_screen_is_found()
    test_face_at_the_edge_fails()
    test_stuck_listener_is_noticed()
    test_voice_off_the_mouth_is_measured()
    test_only_a_real_beep_excuses_a_starred_word()
    test_bad_caption_over_face_fails()
    test_no_false_caption_over_face_in_uncaptioned_gap()
    test_sync_picks_longest_shot_in_part()
    test_fmt_srt_time_carries_ms()
    test_heard_on_the_spot_splits_gaps()
