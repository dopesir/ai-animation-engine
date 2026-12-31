"""Stills-first sheet generator: render one small still per shot from a *_plan.json onto one contact sheet.

    python plan_stills.py PLAN.json SCENE.html TIMELINE.json OUT_SHEET.jpg

Saves minutes of full rendering by inspecting every planned shot on a single sheet first.
"""
import json
import os
import sys
import tempfile

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

KIT = os.path.dirname(os.path.abspath(__file__))
MOVES = os.path.abspath(os.path.join(KIT, "..", "..", "..", "engine", "moves", "moves.js"))


def build_html(scene_html: str, out_dir: str) -> str:
    s = open(scene_html, encoding="utf-8").read()
    for name in ("kit", "stage", "ours"):
        s = s.replace(
            f'<script id="{name}-js"></script>',
            "<script>\n" + open(os.path.join(KIT, name + ".js"), encoding="utf-8").read() + "\n</script>",
        )
    if '<script id="moves-js"></script>' in s and os.path.exists(MOVES):
        s = s.replace(
            '<script id="moves-js"></script>',
            "<script>\n" + open(MOVES, encoding="utf-8").read() + "\n</script>",
        )
    page_path = os.path.join(out_dir, "stills_page.html")
    with open(page_path, "w", encoding="utf-8") as f:
        f.write(s)
    return page_path


def main() -> int:
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    plan_path, scene_html, tl_path, out_sheet = sys.argv[1:5]
    plan = json.load(open(plan_path, encoding="utf-8"))
    tl = json.load(open(tl_path, encoding="utf-8"))
    sound_dir = os.path.dirname(os.path.abspath(tl_path))
    faces = {}
    for fn in os.listdir(sound_dir):
        if fn.endswith("_face.json"):
            faces[fn[:-10]] = json.load(open(os.path.join(sound_dir, fn), encoding="utf-8"))
    if faces:
        tl["faces"] = faces

    fps = tl.get("fps", 30)
    total_frames = tl.get("total_frames", int(tl.get("duration_s", 15) * fps))
    is_wide = plan.get("format") == "long"
    vw, vh = (1920, 1080) if is_wide else (1080, 1920)
    tw, th = (384, 216) if is_wide else (270, 480)

    samples = []
    for i, sh in enumerate(plan.get("shots", []), 1):
        t_mid = (float(sh["from"]) + float(sh["to"])) * 0.5
        f = max(0, min(total_frames - 1, int(round((0.0 if i == 1 else t_mid) * fps))))
        label = f"{i:02d} {sh['from']}s {sh.get('size', '')} {sh.get('place', '')}"[:34]
        samples.append((i, f, label))

    imgs = []
    with tempfile.TemporaryDirectory() as tmp:
        page_path = build_html(scene_html, tmp)
        with sync_playwright() as pw:
            b = pw.chromium.launch(channel=__import__("os").environ.get("ENGINE_BROWSER", "msedge"))
            g = b.new_page(viewport={"width": vw, "height": vh})
            errs = []
            g.on("pageerror", lambda e: errs.append(str(e)))
            g.goto("file:///" + page_path.replace("\\", "/"))
            g.evaluate("t => initTimeline(t)", tl)
            for idx, f, label in samples:
                g.evaluate("f => renderFrame(f)", f)
                p = os.path.join(tmp, f"{idx:02d}.jpg")
                g.screenshot(path=p, type="jpeg", quality=90)
                im = Image.open(p).resize((tw, th), Image.Resampling.LANCZOS)
                d = ImageDraw.Draw(im)
                d.rectangle([0, 0, tw, 26], fill=(20, 10, 18))
                d.text((6, 6), label, fill=(255, 249, 234))
                imgs.append(im)
            b.close()
            if errs:
                raise RuntimeError(errs[0])

    cols = 4
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), (24, 18, 22))
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    os.makedirs(os.path.dirname(os.path.abspath(out_sheet)), exist_ok=True)
    sheet.save(out_sheet, quality=92)
    print(f"OK {len(imgs)} shots -> {out_sheet}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
