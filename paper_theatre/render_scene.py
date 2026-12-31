"""Any paper theatre scene to a video, with the acting data for the checks.

    python render_scene.py SCENE.html SOUND_FOLDER OUT.mp4            whole video
    python render_scene.py SCENE.html SOUND_FOLDER OUT.mp4 90-140     draw only these pictures again, keep the others (after a small repair)
    python render_scene.py SCENE.html SOUND_FOLDER --acts             numbers only, no film, about a minute: in which shots does nobody act? BEFORE every render

SOUND_FOLDER is what make_sound.py wrote. The scene has initTimeline(t) and renderFrame(f). A person who speaks but is not in the picture counts as "offscreen" by itself.
If the scene has blinkTimes(who), it gives the seconds of the blinks. Pictures go to C:/engine_work, never into OneDrive.
"""
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

KIT = os.path.dirname(os.path.abspath(__file__))
MOVES = os.path.join(KIT, "moves.js")
HEIGHTS = {"arthur": 860, "bride": 820, "theo": 840, "helen": 850, "clara": 830, "owen": 860}
WORKERS = 4

# 27 Dec: in episode 2 the wine glasses lay on top of open hands and beside them. Nothing noticed, because only people were measured.
# This looks at the drawn picture itself: which solid thing outside a person is near a hand, and where are both, without the camera.
BY_HANDS = """() => {
  const one = document.querySelector('[data-person]');
  if (!one) return [];
  const svg = one.ownerSVGElement;                                            // the inner svg carries the camera
  const back = svg.getScreenCTM().inverse(), out = [];
  const at = (el, x, y) => { const m = back.multiply(el.getScreenCTM()); return [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f, Math.hypot(m.b, m.d)]; };
  const hands = [...svg.querySelectorAll('[data-person] [data-part=hand], [data-person] [data-part=grip]')].map(h => {
    const p = h.closest('[data-person]'), all = [...p.querySelectorAll('[data-part=hand], [data-part=grip]')];
    return [p.dataset.person + (all.indexOf(h) ? '_2' : '_1'), ...at(h, 0, h.dataset.part === 'hand' ? -45 : 0)];
  });
  if (!hands.length) return [];
  const near = (g, b, d, whose) => {
    let [x, y] = at(g, b.x + b.width / 2, b.y + b.height / 2);
    // Inside a figure we measure against the body: a flower on the lapel leans with him but never moves on him, a lantern follows the arm.
    const body = whose && whose.getScreenCTM().inverse().multiply(svg.getScreenCTM()), on = (u, v) => body ? [body.a * u + body.c * v + body.e, body.b * u + body.d * v + body.f] : [u, v];
    [x, y] = on(x, y);
    for (let [who, hx, hy, s] of hands) if (([hx, hy] = on(hx, hy), s *= body ? Math.hypot(body.b, body.d) : 1, !whose || who.startsWith(whose.dataset.person + '_')) && Math.hypot(x - hx, y - hy) < 170 * s)
      out.push([(g.dataset.thing ? '!' + g.dataset.thing : d.getAttribute('d')).slice(0, 40), Math.round(x * 10) / 10, Math.round(y * 10) / 10, who, Math.round(hx * 10) / 10, Math.round(hy * 10) / 10, Math.round(s * 100) / 100]);
  };
  const walk = el => {
    for (const g of el.children) {
      if (g.tagName !== 'g' || g.dataset.person || g.dataset.soft) continue;     // data-soft="handkerchief": cloth may lie over a hand
      if (g.querySelector('[data-person]') || !g.hasAttribute('transform')) { walk(g); continue; }
      const f = g.getAttribute('filter') || '', d = g.querySelector('path');
      if (!d || f.includes('shade')) continue;
      if (!(f || g.querySelector('[filter], [stroke]'))) continue;           // light, dust and sparks are not things
      const b = g.getBBox();
      if (b.width > 420 || b.height > 420) { walk(g); continue; }
      near(g, b, d);
    }
  };
  walk(svg);
  // A thing drawn inside the figure itself (the butler's lantern, 27 Dec): it is no part of the body, so it belongs into the grip too.
  for (const p of svg.querySelectorAll('[data-person]')) for (const g of p.children) {
    if (g.tagName !== 'g' || !g.hasAttribute('transform') || g.dataset.soft || g.querySelector('[data-part]') || g.dataset.part) continue;
    const d = g.querySelector('path'), b = g.getBBox();
    if (d && b.width < 420 && b.height < 420) near(g, b, d, p);
  }
  return out;
}"""

# 28 Dec: in 7 of 15 shots of episode 2 nobody was written down, because only people with a line were. Two of them stood frozen and no check saw it.
# This looks at the drawing itself: every figure whose eyes are in the picture, its hands, eyes and body, without the camera; and shadows that act.
FIGURES = """() => {
  const out = {}, count = {};
  const to = (svg) => { const back = svg.getScreenCTM().inverse(); return (el, x, y) => { const m = back.multiply(el.getScreenCTM()); return [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f].map(v => Math.round(v * 10) / 10); }; };
  const dark = [];
  for (const g of document.querySelectorAll('[filter*="hade"]')) {
    if (g.closest('[data-person]') || g.getBoundingClientRect().height < 250) continue;
    const at = to(g.ownerSVGElement);
    for (const q of [...g.querySelectorAll('path')].slice(0, 30)) { const b = q.getBBox(); dark.push(at(q, b.x + b.width / 2, b.y + b.height / 2)); }
  }
  if (dark.length) out['~shadow'] = dark;
  for (const p of document.querySelectorAll('[data-person]')) {
    if (p.closest('[filter*="hade"]')) continue;
    const eyes = [...p.querySelectorAll('[data-part=eye]')].filter(e => { const r = e.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2; return x > 0 && x < innerWidth && y > 0 && y < innerHeight; });
    if (!eyes.length) continue;
    const at = to(p.ownerSVGElement), all = [...p.querySelectorAll('[data-part=eye]')].map(e => at(e, 0, 0)), top = at(p, 0, 0), low = at(p, 0, 460);
    const n = p.dataset.person, name = n + ((count[n] = (count[n] || 0) + 1) > 1 ? '_' + count[n] : '');
    out[name] = { size: Math.round(Math.hypot(low[0] - top[0], low[1] - top[1]) / 460 * 850), body: low, head: [0, 1].map(k => all.reduce((s, e) => s + e[k], 0) / all.length),
                  hands: [...p.querySelectorAll('[data-part=hand], [data-part=grip]')].map(h => at(h, 0, 0)) };
  }
  return out;
}"""


def page(scene, folder):
    s = open(scene, encoding="utf-8").read()
    here = os.path.dirname(os.path.abspath(scene))
    for name in re.findall(r'<script id="([a-z_0-9]+)-js"></script>', s):       # kit, stage, ours, places, moves, or any NAME.js of your own, in the kit or next to the scene
        s = s.replace(f'<script id="{name}-js"></script>', "<script>\n" + open(MOVES if name == "moves" else next(q for q in (os.path.join(here, name + ".js"), os.path.join(KIT, name + ".js")) if os.path.exists(q)), encoding="utf-8").read() + "\n</script>")
    p = os.path.join(folder, "page.html")
    open(p, "w", encoding="utf-8").write(s)
    return p


def timeline(sound):
    tl = json.load(open(os.path.join(sound, "timeline.json"), encoding="utf-8"))
    tl["faces"] = {f[:-10]: json.load(open(os.path.join(sound, f), encoding="utf-8")) for f in os.listdir(sound) if f.endswith("_face.json")}
    return tl


def draw(job):
    p, tl, frames, shoot, folder = job
    from playwright.sync_api import sync_playwright
    rows, bad = [], []
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel=__import__("os").environ.get("ENGINE_BROWSER", "msedge"))
        g = b.new_page(viewport={"width": 1080, "height": 1920})
        g.on("pageerror", lambda e: bad.append(str(e)))
        g.goto("file:///" + p.replace("\\", "/"))
        g.evaluate("t => initTimeline(t)", tl)
        for f in frames:
            rows.append((f, {**g.evaluate("f => renderFrame(f)", f), "by_hands": g.evaluate(BY_HANDS), "figures": g.evaluate(FIGURES)}))
            if f in shoot:
                g.screenshot(path=os.path.join(folder, f"{f:05d}.jpg"), type="jpeg", quality=95)
        blinks = g.evaluate("w => typeof blinkTimes === 'function' ? Object.fromEntries(w.map(x => [x, blinkTimes(x)])) : {}", list(HEIGHTS | {q["speaker"]: 0 for q in tl["lines"]}))
        b.close()
    if bad:
        raise RuntimeError(bad[0])
    return rows, blinks


def acts(scene, sound):
    """Every third picture, only measured: which shots stand still? The same rule as in shared/acting_check.py."""
    up = [os.path.join(KIT, *[".."] * k, d) for k in range(1, 5) for d in ("shared", "tools", "checks", "")]      # in the studio and in the exported engine
    sys.path.insert(0, next(d for d in up if os.path.exists(os.path.join(d, "acting_check.py"))))
    from acting_check import nobody_acts
    folder = os.path.join((__import__("os").environ.get("ENGINE_WORK", "C:/engine_work") + "/render"), "acts_" + os.path.splitext(os.path.basename(scene))[0])
    os.makedirs(folder, exist_ok=True)
    tl, p = timeline(sound), page(scene, folder)
    with ProcessPoolExecutor(WORKERS) as ex:
        parts = list(ex.map(draw, [(p, tl, range(3 * k, tl["total_frames"], 3 * WORKERS), set(), folder) for k in range(WORKERS)]))
    rows = [m for _, m in sorted((q for r, _ in parts for q in r), key=lambda q: q[0])]
    weak = nobody_acts({"fps": tl["fps"] / 3, "people": {}, "lines": [], "shots": [m["shot"] for m in rows], "figures": [m["figures"] for m in rows]})
    for f in weak:
        print(f"{f['t']:6.1f} s  {f['what']}")
    print(f"{len(weak)} places where nobody acts" if weak else "GOOD: somebody acts in every shot")
    return 1 if weak else 0


def main():
    if sys.argv[3] == "--acts":
        sys.exit(acts(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])))
    scene, sound, out = (os.path.abspath(a) for a in sys.argv[1:4])
    folder = os.path.join((__import__("os").environ.get("ENGINE_WORK", "C:/engine_work") + "/render"), os.path.splitext(os.path.basename(out))[0])
    os.makedirs(folder, exist_ok=True)
    tl, p = timeline(sound), page(scene, folder)
    HEIGHTS.update({q["speaker"]: 880 for q in tl["lines"] if q["speaker"] not in HEIGHTS})   # figures of flat.js and new people
    n, fps = tl["total_frames"], tl["fps"]
    a, b = map(int, sys.argv[4].split("-")) if len(sys.argv) > 4 else (0, n - 1)
    shoot = {f for f in range(n) if a <= f <= b or not os.path.exists(os.path.join(folder, f"{f:05d}.jpg"))}
    with ProcessPoolExecutor(WORKERS) as ex:
        parts = list(ex.map(draw, [(p, tl, range(k, n, WORKERS), shoot, folder) for k in range(WORKERS)]))
    rows = [m for _, m in sorted((q for r, _ in parts for q in r), key=lambda q: q[0])]
    people = {}
    for w, h in HEIGHTS.items():
        if w in {q["speaker"] for q in tl["lines"]} and any(m.get(w) and m[w]["mouth"] is not None for m in rows):   # only people who speak can be checked against the voice
            people[w] = {"height": h, "mouth": [m[w]["mouth"] for m in rows], "mouth_box": [m[w]["mouth_box"] for m in rows],
                         "feet": {"left": [m[w]["footL"] for m in rows], "right": [m[w]["footR"] for m in rows]},
                         "points": {k: [m[w][k] for m in rows] for k in ("head", "hand_left", "hand_right", "hip")}, "blinks": parts[0][1].get(w, [])}
    lines = []
    for q in tl["lines"]:                                   # cut every line where the speaker enters or leaves the picture
        f0, f1 = int(q["start"] * fps), min(n - 1, int(q["end"] * fps))
        here = [rows[f].get(q["speaker"], {}).get("mouth") is not None for f in range(f0, f1 + 1)]
        i = 0
        while i < len(here):
            j = i
            while j < len(here) and here[j] == here[i]:
                j += 1
            e = {"who": q["speaker"], "start": round(max(q["start"], (f0 + i) / fps), 3), "end": round(min(q["end"], (f0 + j) / fps), 3)}
            lines.append(e if here[i] else {**e, "offscreen": True})
            i = j
    still = [i > 0 and rows[i]["shot"] == rows[i - 1]["shot"] and rows[i]["cam"] == rows[i - 1]["cam"] for i in range(n)]
    json.dump({"fps": fps, "people": people, "lines": lines, "camera_still": still, "shots": [m["shot"] for m in rows], "by_hands": [m["by_hands"] for m in rows], "figures": [m["figures"] for m in rows]}, open(os.path.splitext(out)[0] + "_acting.json", "w", encoding="utf-8"))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", os.path.join(folder, "%05d.jpg"), "-i", os.path.join(sound, "audio_mix.wav"), "-frames:v", str(n), "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True, stdin=subprocess.DEVNULL)
    print("DONE", out, n, "pictures,", len(shoot), "drawn")


if __name__ == "__main__":
    main() if len(sys.argv) > 3 else sys.exit(__doc__)
