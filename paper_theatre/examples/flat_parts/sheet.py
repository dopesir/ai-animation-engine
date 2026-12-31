"""All parts of flat.js on one picture: python sheet.py [OUT.jpg]   (about 5 s)"""
import io, os, sys
from PIL import Image, ImageDraw
KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); sys.path.insert(0, KIT)
import render_scene as R
from playwright.sync_api import sync_playwright
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "sheet.jpg")
work = (__import__("os").environ.get("ENGINE_WORK", "C:/engine_work") + "/flat"); os.makedirs(work, exist_ok=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(channel=__import__("os").environ.get("ENGINE_BROWSER", "msedge")); g = b.new_page(viewport={"width": 1080, "height": 1920}); bad = []
    g.on("pageerror", lambda e: bad.append(str(e))); g.goto("file:///" + R.page(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scene.html"), work))
    n = g.evaluate("NAMES.length"); W, H, C = 300, 533, 7; sheet = Image.new("RGB", (W * C, (H + 26) * -(-n // C)), "#111"); d = ImageDraw.Draw(sheet)
    for i in range(n):
        name = g.evaluate("i => renderFrame(i)", i); im = Image.open(io.BytesIO(g.screenshot(type="jpeg", quality=92))).resize((W - 4, H)); x, y = i % C * W, i // C * (H + 26); sheet.paste(im, (x + 2, y + 24)); d.text((x + 6, y + 6), name, fill="#fff")
    b.close(); sheet.save(out, quality=88); print(bad or "no errors", n, out)
