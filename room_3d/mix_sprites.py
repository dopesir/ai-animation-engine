"""Pure-PIL 2D sprite, gift-card, and ABC sheet generator (no bpy dependency).

Generates:
  - Drawn 2D ink face sprites (eyes, closed/blink lids, brows, 5 mouth shapes, blush)
  - Plain $500 gift card texture (no shop name or logo)
  - mix_abc.jpg comparison sheet (A, B, C with only the letters)
"""
from __future__ import annotations

import os
from PIL import Image, ImageDraw, ImageFont

LIB_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(LIB_DIR, "textures", "drawn_faces")
PROP_TEX_DIR = os.path.join(LIB_DIR, "textures", "mix_props")

INK = (34, 21, 16, 255)
WHITE_CREAM = (250, 246, 236, 255)
CAVITY = (72, 18, 22, 255)
TONGUE = (214, 78, 76, 255)
TEETH = (252, 249, 240, 255)
CHEEK_PINK = (232, 112, 92, 110)

FACE_SPECS = [
    "walter_eye_open", "slick_eye_open", "eye_closed_proud", "eye_blink",
    "walter_brow", "slick_brow",
    "mouth_0_closed", "mouth_1_smirk", "mouth_2_small", "mouth_3_mid", "mouth_4_wide",
    "cheek_blush",
]


def _new_canvas(size: int = 512):
    s = size * 2
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img), s


def _save_canvas(img: Image.Image, path: str, out_size: int = 512):
    out = img.resize((out_size, out_size), Image.Resampling.LANCZOS)
    out.save(path, "PNG")


def ensure_drawn_face_textures(force: bool = False) -> dict[str, str]:
    os.makedirs(TEX_DIR, exist_ok=True)
    if not force and all(os.path.isfile(os.path.join(TEX_DIR, f"{k}.png")) for k in FACE_SPECS):
        return {k: os.path.join(TEX_DIR, f"{k}.png") for k in FACE_SPECS}

    paths: dict[str, str] = {}

    def _p(key: str) -> str:
        p = os.path.join(TEX_DIR, f"{key}.png")
        paths[key] = p
        return p

    for who, iris_col in [("walter", (74, 42, 22, 255)), ("slick", (36, 154, 68, 255))]:
        img, d, s = _new_canvas()
        cx, cy = s // 2, s // 2
        rx, ry = int(s * 0.34), int(s * 0.38)
        d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=WHITE_CREAM, outline=INK, width=int(s * 0.048))
        d.arc((cx - rx - 8, cy - ry - 10, cx + rx + 8, cy + ry), start=195, end=345, fill=INK, width=int(s * 0.068))
        ir = int(s * 0.21)
        iy = cy + int(s * 0.02)
        d.ellipse((cx - ir, iy - ir, cx + ir, iy + ir), fill=iris_col, outline=INK, width=int(s * 0.024))
        pr = int(s * 0.12)
        d.ellipse((cx - pr, iy - pr, cx + pr, iy + pr), fill=INK)
        c1 = int(s * 0.065)
        d.ellipse((cx - ir * 0.55 - c1, iy - ir * 0.55 - c1, cx - ir * 0.55 + c1, iy - ir * 0.55 + c1), fill=(255, 255, 255, 255))
        c2 = int(s * 0.032)
        d.ellipse((cx + ir * 0.35 - c2, iy + ir * 0.35 - c2, cx + ir * 0.35 + c2, iy + ir * 0.35 + c2), fill=(255, 255, 255, 255))
        _save_canvas(img, _p(f"{who}_eye_open"))

    # Eyes closed proud (upward happy curve for Slick rapping)
    img, d, s = _new_canvas()
    cx, cy = s // 2, s // 2
    rx, ry = int(s * 0.32), int(s * 0.18)
    d.arc((cx - rx, cy - ry + 30, cx + rx, cy + ry + 30), start=195, end=345, fill=INK, width=int(s * 0.066))
    d.arc((cx - int(rx * 0.72), cy - ry - 36, cx + int(rx * 0.72), cy + ry - 36), start=205, end=335, fill=(75, 48, 36, 170), width=int(s * 0.024))
    _save_canvas(img, _p("eye_closed_proud"))

    # Blink
    img, d, s = _new_canvas()
    cx, cy = s // 2, s // 2
    rx, ry = int(s * 0.32), int(s * 0.16)
    d.arc((cx - rx, cy - ry, cx + rx, cy + ry), start=15, end=165, fill=INK, width=int(s * 0.066))
    _save_canvas(img, _p("eye_blink"))

    # Brows
    for who, fill_col, outline_w in [("walter", (232, 232, 238, 255), int(512 * 2 * 0.030)),
                                     ("slick", (28, 30, 48, 255), int(512 * 2 * 0.022))]:
        img, d, s = _new_canvas()
        pts = [
            (int(s * 0.14), int(s * 0.62)),
            (int(s * 0.38), int(s * 0.40)),
            (int(s * 0.66), int(s * 0.38)),
            (int(s * 0.88), int(s * 0.56)),
            (int(s * 0.85), int(s * 0.66)),
            (int(s * 0.64), int(s * 0.54)),
            (int(s * 0.38), int(s * 0.56)),
            (int(s * 0.16), int(s * 0.70)),
        ]
        d.polygon(pts, fill=fill_col)
        d.line(pts + [pts[0]], fill=INK, width=outline_w, joint="curve")
        _save_canvas(img, _p(f"{who}_brow"))

    # Mouths
    img, d, s = _new_canvas()
    d.arc((int(s * 0.16), int(s * 0.24), int(s * 0.84), int(s * 0.72)), start=15, end=165, fill=INK, width=int(s * 0.058))
    _save_canvas(img, _p("mouth_0_closed"))

    img, d, s = _new_canvas()
    box = (int(s * 0.16), int(s * 0.28), int(s * 0.84), int(s * 0.76))
    d.chord(box, start=0, end=180, fill=TEETH, outline=INK, width=int(s * 0.050))
    _save_canvas(img, _p("mouth_1_smirk"))

    for key, h_frac, show_teeth, show_tongue in [
        ("mouth_2_small", 0.24, True, False),
        ("mouth_3_mid",   0.38, True, True),
        ("mouth_4_wide",  0.54, True, True),
    ]:
        img, d, s = _new_canvas()
        cx, cy = s // 2, s // 2
        rx = int(s * 0.34)
        ry = int(s * h_frac * 0.5)
        mx0, my0, mx1, my1 = cx - rx, cy - ry, cx + rx, cy + ry
        d.ellipse((mx0, my0, mx1, my1), fill=CAVITY)
        if show_tongue:
            d.chord((cx - int(rx * 0.65), cy - int(ry * 0.10), cx + int(rx * 0.65), my1 + int(ry * 0.35)),
                    start=180, end=360, fill=TONGUE)
        if show_teeth:
            d.chord((mx0 + 6, my0, mx1 - 6, my0 + int(ry * 0.72)), start=0, end=180, fill=TEETH)
        d.ellipse((mx0, my0, mx1, my1), outline=INK, width=int(s * 0.050))
        _save_canvas(img, _p(key))

    img, d, s = _new_canvas()
    d.ellipse((int(s * 0.18), int(s * 0.26), int(s * 0.82), int(s * 0.74)), fill=CHEEK_PINK)
    _save_canvas(img, _p("cheek_blush"))

    return paths


def ensure_gift_card_texture(force: bool = False) -> str:
    os.makedirs(PROP_TEX_DIR, exist_ok=True)
    out_p = os.path.join(PROP_TEX_DIR, "plain_gift_card_500.png")
    if not force and os.path.isfile(out_p):
        return out_p
    w, h = 640, 400
    img = Image.new("RGBA", (w, h), (242, 232, 210, 255))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((12, 12, w - 12, h - 12), radius=24, fill=(242, 232, 210, 255), outline=(24, 92, 98, 255), width=14)
    # Clean teal & gold card header bars (zero tiny text; huge bold $500 >= 60px on phone!)
    d.rectangle((20, 24, w - 20, 56), fill=(24, 92, 98, 255))
    d.rectangle((20, 56, w - 20, 72), fill=(230, 158, 28, 255))
    try:
        font_big = ImageFont.truetype((__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/bahnschrift.ttf"), 232)
    except Exception:
        font_big = ImageFont.load_default()
    cx_text = int(w * 0.56)
    d.text((cx_text, 232), "$500", fill=(28, 18, 14, 255), font=font_big, anchor="mm")
    img.save(out_p, "PNG")
    return out_p


def build_abc_sheet(out_dir: str) -> str:
    imgs = [(k.upper(), Image.open(os.path.join(out_dir, f"mix_{k}.png")).convert("RGB")) for k in ("a", "b", "c")]
    tw, th = 640, int(640 * 1920 / 1080)
    gap, pad = 24, 24
    sheet = Image.new("RGB", (pad * 2 + tw * 3 + gap * 2, pad * 2 + th), (242, 236, 224))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype((__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/bahnschrift.ttf"), 72)
    except Exception:
        font = ImageFont.load_default()
    for i, (ltr, im) in enumerate(imgs):
        x0 = pad + i * (tw + gap)
        y0 = pad
        sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x0, y0))
        d.rounded_rectangle((x0 + 18, y0 + 18, x0 + 102, y0 + 102), radius=14, fill=(28, 22, 18))
        d.text((x0 + 60, y0 + 62), ltr, fill=(250, 246, 236), font=font, anchor="mm")
    out_sheet = os.path.join(out_dir, "mix_abc.jpg")
    sheet.save(out_sheet, "JPEG", quality=93)
    return out_sheet


if __name__ == "__main__":
    import sys
    if "--sheet" in sys.argv:
        idx = sys.argv.index("--sheet")
        print(build_abc_sheet(sys.argv[idx + 1]))
    else:
        ensure_drawn_face_textures(force="--force" in sys.argv)
        ensure_gift_card_texture(force="--force" in sys.argv)
        print("OK sprites prepared")
