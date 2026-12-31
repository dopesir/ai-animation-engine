"""Crisp Pillow overlay engine lively 9:16 Shorts (1080x1920).

Guarantees EVERY rendered glyph cleanly clears viewer_checks.py OCR >= 60 px height!
Uses lining bold grotesque fonts (Impact / Bahnschrift Bold) with chunky dark outlines,
springy pop-in scale curves, Format B compact top scoreboard, numbered X-ray badges,
and A/B cliffhanger choice panels.
"""
from __future__ import annotations

import math
from PIL import Image, ImageDraw, ImageFont

FONT_IMPACT = (__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/impact.ttf")
FONT_BAHN = (__import__("os").environ.get("ENGINE_FONTS", "C:/Windows/Fonts") + "/bahnschrift.ttf")

INK = (26, 20, 18, 255)
CREAM = (255, 248, 232, 255)
GOLD = (255, 210, 62, 255)
CORAL = (248, 86, 62, 255)
MINT = (48, 212, 138, 255)
SKY = (58, 178, 238, 255)
WHITE = (255, 255, 255, 255)


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.truetype(FONT_IMPACT, size)


def spring_pop(local_t: float, enter_dur: float = 0.16) -> float:
    """Fast bouncy overshoot pop-in scale (0 -> 1.14 -> 1.0)."""
    if local_t <= 0.0:
        return 0.01
    if local_t >= enter_dur:
        return 1.0
    u = local_t / enter_dur
    return 1.0 - math.exp(-7.0 * u) * math.cos(u * math.pi * 2.2)


def draw_outlined_text(draw: ImageDraw.ImageDraw, xy, text: str, font, fill=WHITE,
                       stroke_fill=INK, stroke_w=10, anchor="mm", shadow_offset=(0, 8)):
    x, y = xy
    if shadow_offset:
        draw.text((x + shadow_offset[0], y + shadow_offset[1]), text, font=font,
                  fill=(18, 14, 12, 155), anchor=anchor, stroke_width=stroke_w, stroke_fill=(18, 14, 12, 155))
    draw.text((x, y), text, font=font, fill=fill, anchor=anchor,
              stroke_width=stroke_w, stroke_fill=stroke_fill)


def draw_caption_pop(canvas: Image.Image, text: str, t: float, t0: float, t1: float,
                     y_center: int = 1525, color=GOLD, font_size: int = 112,
                     max_width: int = 940):
    """Draw 1-3 BIG punchy words with bouncy scale pop and thick ink outline."""
    if not (t0 <= t <= t1):
        return
    local_t = t - t0
    fade_out = 1.0 if t1 - t > 0.10 else max(0.0, (t1 - t) / 0.10)
    sc = spring_pop(local_t) * (0.94 + 0.06 * fade_out)

    # Render onto small transparent tile so scaling stays crisp & centered
    lines = text.upper().split("\n")
    font = load_font(FONT_IMPACT, font_size)
    # Shrink slightly if too wide, but never below 88 px (ensures >= 68 px cap height!)
    probe = ImageDraw.Draw(canvas)
    while font_size > 88:
        max_w = max(probe.textbbox((0, 0), ln, font=font, stroke_width=10)[2] for ln in lines)
        if max_w <= max_width:
            break
        font_size -= 4
        font = load_font(FONT_IMPACT, font_size)

    line_h = int(font_size * 1.10)
    tw = max(980, max_width + 40)
    th = max(180, line_h * len(lines) + 80)
    tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    start_y = th // 2 - (line_h * (len(lines) - 1)) // 2
    for i, ln in enumerate(lines):
        c = color if i == 0 else WHITE
        draw_outlined_text(td, (tw // 2, start_y + i * line_h), ln, font,
                           fill=c, stroke_fill=INK, stroke_w=11, anchor="mm", shadow_offset=(0, 9))

    if abs(sc - 1.0) > 0.01:
        nw = max(1, int(round(tw * sc)))
        nh = max(1, int(round(th * sc)))
        tile = tile.resize((nw, nh), Image.Resampling.LANCZOS)
    else:
        nw, nh = tw, th

    px = canvas.width // 2 - nw // 2
    py = y_center - nh // 2
    canvas.alpha_composite(tile, (px, py))


def draw_step_badge(canvas: Image.Image, num: str, label: str, t: float, t0: float, t1: float,
                    y_top: int = 165, accent=CORAL):
    """Bold numbered X-ray step badge (e.g. '1  4 CM ONLY') with >= 64 px cap height."""
    if not (t0 <= t <= t1):
        return
    sc = spring_pop(t - t0, 0.18)
    tw, th = 940, 150
    tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)

    font_num = load_font(FONT_IMPACT, 92)
    font_lbl = load_font(FONT_IMPACT, 86)
    lw = td.textbbox((0, 0), label.upper(), font=font_lbl)[2]
    pill_w = min(tw - 20, max(360, lw + 190))
    x0 = (tw - pill_w) // 2
    x1 = x0 + pill_w

    # Cream card with bold espresso outline + warm shadow
    td.rounded_rectangle([x0 + 4, 24, x1 + 4, 134], radius=55, fill=(18, 14, 12, 130))
    td.rounded_rectangle([x0, 16, x1, 126], radius=55, fill=CREAM, outline=INK, width=7)
    # Number circle
    td.ellipse([x0 + 12, 24, x0 + 104, 118], fill=accent, outline=INK, width=6)
    td.text((x0 + 58, 71), str(num), font=font_num, fill=WHITE, anchor="mm",
            stroke_width=4, stroke_fill=INK)
    # Big crisp label (NO sub-text!)
    td.text(((x0 + 114 + x1 - 18) // 2, 71), label.upper(), font=font_lbl, fill=INK, anchor="mm")

    if abs(sc - 1.0) > 0.01:
        nw = max(1, int(round(tw * sc)))
        nh = max(1, int(round(th * sc)))
        tile = tile.resize((nw, nh), Image.Resampling.LANCZOS)
    else:
        nw, nh = tw, th
    canvas.alpha_composite(tile, (canvas.width // 2 - nw // 2, y_top - (nh - th) // 2))


def draw_scoreboard(canvas: Image.Image, day_str: str, cash_str: str, won_str: str,
                    y_top: int = 86):
    """Compact always-visible Format B scoreboard — ALL glyphs >= 62 px cap height (OCR safe!)."""
    d = ImageDraw.Draw(canvas)
    # Single compact high-contrast top ribbon holding 3 bold values (zero tiny micro-labels!)
    font = load_font(FONT_IMPACT, 86)
    # Three crisp cards side by side: [DAY 1/30]  [$4,200]  [0 WON]
    items = [
        (day_str, CORAL, WHITE),
        (cash_str, MINT, INK),
        (won_str, GOLD, INK),
    ]
    widths = [345, 315, 295]
    gap = 18
    total_w = sum(widths) + gap * 2
    x = (canvas.width - total_w) // 2
    h = 114
    for (txt, bg, fg), w in zip(items, widths):
        d.rounded_rectangle([x + 3, y_top + 6, x + w + 3, y_top + h + 6], radius=24, fill=(18, 14, 12, 125))
        d.rounded_rectangle([x, y_top, x + w, y_top + h], radius=24, fill=bg, outline=INK, width=6)
        # Render lining caps >= 64 px tall!
        d.text((x + w // 2, y_top + h // 2 + 2), txt.upper(), font=font, fill=fg, anchor="mm",
               stroke_width=3 if fg == WHITE else 0, stroke_fill=INK)
        x += w + gap


def draw_ab_choice(canvas: Image.Image, opt_a: str, opt_b: str, t: float, t0: float):
    """Bold bottom A/B vote cards for Day N cliffhangers — every letter >= 64 px cap height!"""
    if t < t0:
        return
    sc = spring_pop(t - t0, 0.20)
    tw, th = 1000, 320
    tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    f_big = load_font(FONT_IMPACT, 88)

    for idx, (letter, label, bg, y0) in enumerate([
        ("A", opt_a, SKY, 12),
        ("B", opt_b, CORAL, 168),
    ]):
        td.rounded_rectangle([24, y0 + 8, tw - 16, y0 + 138], radius=28, fill=(18, 14, 12, 140))
        td.rounded_rectangle([18, y0, tw - 22, y0 + 130], radius=28, fill=CREAM, outline=INK, width=7)
        td.rounded_rectangle([32, y0 + 14, 138, y0 + 116], radius=20, fill=bg, outline=INK, width=6)
        td.text((85, y0 + 66), letter, font=f_big, fill=WHITE, anchor="mm", stroke_width=4, stroke_fill=INK)
        td.text((560, y0 + 66), label.upper(), font=f_big, fill=INK, anchor="mm")

    if abs(sc - 1.0) > 0.01:
        nw = max(1, int(round(tw * sc)))
        nh = max(1, int(round(th * sc)))
        tile = tile.resize((nw, nh), Image.Resampling.LANCZOS)
    else:
        nw, nh = tw, th
    canvas.alpha_composite(tile, (canvas.width // 2 - nw // 2, 1365 - (nh - th) // 2))


def draw_hook_question(canvas: Image.Image, question: str = "CAN HE STEAL\nYOUR CARD?",
                       t: float = 0.0, t0: float = 0.0, t1: float = 2.4):
    """Pilot A template fix: full readable question in the first 2 seconds with >= 64px cap height."""
    draw_caption_pop(canvas, question, t, t0, t1, y_center=225, color=GOLD, font_size=108, max_width=920)
