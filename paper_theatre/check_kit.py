"""Automated checks for paper_theatre kit.js faults (lantern grip, hold hand, cuff order, held handkerchief).

  python check_kit.py [lantern|hold|all]     exit 0 = pass, 1 = fail
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "kit.js")


def _load_kit():
    from playwright.sync_api import sync_playwright
    code = open(KIT, encoding="utf-8").read()
    pw = sync_playwright().start()
    b = pw.chromium.launch(channel=__import__("os").environ.get("ENGINE_BROWSER", "msedge"))
    g = b.new_page(viewport={"width": 1200, "height": 1200})
    g.set_content('<!doctype html><meta charset="utf-8"><body><svg id="s" xmlns="http://www.w3.org/2000/svg" width="1200" height="1200"></svg></body>')
    g.add_script_tag(content=code)
    return pw, b, g


def test_lantern(g):
    res = g.evaluate("""() => {
      const S = document.getElementById('s');
      const cases = [
        ['default_R', { armL: { el: [-176, 230], wr: [-96, 330], hand: 'fist', rot: 65 }, armR: { el: [188, 225], wr: [164, 150], hand: 'hold', rot: 14, flip: -1 } }],
        ['left_L',    { lamp: 'L', armL: { el: [-188, 225], wr: [-164, 150], hand: 'hold', rot: -14 }, armR: { el: [176, 230], wr: [96, 330], hand: 'fist', rot: -65, flip: -1 } }],
        ['open_R',    { armL: { el: [-176, 230], wr: [-96, 330], hand: 'fist', rot: 65 }, armR: { el: [195, 200], wr: [180, 105], hand: 'open', rot: 8, flip: -1 } }],
      ];
      const bad = [];
      for (const [name, p] of cases) {
        S.innerHTML = DEFS + arthur(600, 600, 0.7, p);
        const lanterns = [...S.querySelectorAll('[data-thing=lantern]')];
        if (lanterns.length !== 1) { bad.push(name + ': expected 1 lantern, got ' + lanterns.length); continue; }
        const l = lanterns[0];
        const grip = l.closest('[data-part=grip]');
        if (!grip) { bad.push(name + ': lantern is NOT inside a grip hand'); continue; }
        // Lantern body must hang BELOW the fist (grip center)
        const gb = grip.getBoundingClientRect(), lb = l.getBoundingClientRect();
        const gMidY = gb.top + gb.height * 0.25, lMidY = lb.top + lb.height * 0.65;
        if (lMidY <= gMidY) bad.push(name + ': lantern does not hang below the fist');
        // No extra loose lantern sibling
        const loose = [...S.querySelectorAll('[data-person=arthur] > [data-thing=lantern]')];
        if (loose.length) bad.push(name + ': loose lantern drawn directly on arthur');
      }
      return bad;
    }""")
    return res


def test_hold(g):
    res = g.evaluate("""() => {
      const bad = [];
      // 1. Check HANDS.hold geometry directly: 4 countable fingers + separated thumb
      if (!HANDS || !HANDS.hold) return ['HANDS.hold missing'];
      if (HANDS.hold.f.length !== 4) bad.push('HANDS.hold must have 4 fingers');
      const tipX = d => {
        const nums = (d.match(/-?[\\d.]+/g) || []).map(Number);
        return [nums[nums.length - 2], nums[nums.length - 1]];
      };
      const baseX = d => {
        const nums = (d.match(/-?[\\d.]+/g) || []).map(Number);
        return [nums[0], nums[1]];
      };
      const fTips = HANDS.hold.f.map(tipX);
      const fBases = HANDS.hold.f.map(baseX);
      const thTip = tipX(HANDS.hold.th);
      const thBase = baseX(HANDS.hold.th);
      // Center-to-center spacing between adjacent fingers must exceed stroke width so they don't merge
      const fw = HANDS.hold.fw || 21;
      for (let i = 0; i < 3; i++) {
        const gapBase = Math.hypot(fBases[i + 1][0] - fBases[i][0], fBases[i + 1][1] - fBases[i][1]);
        const gapTip = Math.hypot(fTips[i + 1][0] - fTips[i][0], fTips[i + 1][1] - fTips[i][1]);
        if (gapBase < fw + 1 || gapTip < fw + 2) bad.push('fingers ' + i + '-' + (i + 1) + ' too close (' + gapBase.toFixed(1) + '/' + gapTip.toFixed(1) + ' vs fw ' + fw + ')');
      }
      // Thumb tip must stand clearly apart from index finger tip and base
      const thDistTip = Math.hypot(thTip[0] - fTips[0][0], thTip[1] - fTips[0][1]);
      const thDistBase = Math.hypot(thTip[0] - fBases[0][0], thTip[1] - fBases[0][1]);
      if (thDistTip < 48 || thDistBase < 38) bad.push('thumb too close to index finger (' + thDistTip.toFixed(1) + ', ' + thDistBase.toFixed(1) + ')');
      // 2. Check rendered hand('hold') SVG has thumb drawn in split pass (separate skin stroke, not just flat background blob)
      const svg = hand('hold', 400, 400, 0, '#F4C6AE', '#D5987E', 1, 1);
      const thPathCount = svg.split(HANDS.hold.th).length - 1;
      if (thPathCount < 5) bad.push('thumb not drawn with separate shade+skin layer in hand("hold") (count=' + thPathCount + ')');
      return bad;
    }""")
    return res


def test_cuff_and_hanky(g):
    res = g.evaluate("""() => {
      const S = document.getElementById('s');
      const bad = [];
      S.innerHTML = DEFS + clara(600, 600, 0.7, { handkerchief: true, armR: { el: [176, 216], wr: [88, 128], hand: 'hold', rot: -30, flip: -1 } });
      const h = S.querySelector('[data-soft=handkerchief]');
      if (!h) bad.push('clara handkerchief missing');
      else if (!h.closest('[data-part=grip]')) bad.push('clara handkerchief not held inside a grip hand');
      const grip = S.querySelector('[data-part=grip]');
      const person = S.querySelector('[data-person=clara]');
      if (grip && person) {
        const kids = [...person.children];
        const gi = kids.indexOf(grip);
        if (gi < kids.length - 1) bad.push('grip hand drawn before cuff/sleeve (index ' + gi + ' of ' + (kids.length - 1) + ')');
      }
      return bad;
    }""")
    return res


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    pw, b, g = _load_kit()
    try:
        faults = []
        if mode in ("lantern", "all"):
            faults += ["[lantern] " + x for x in test_lantern(g)]
        if mode in ("hold", "all"):
            faults += ["[hold] " + x for x in test_hold(g)]
        if mode in ("cuff", "all"):
            faults += ["[cuff] " + x for x in test_cuff_and_hanky(g)]
    finally:
        b.close()
        pw.stop()
    if faults:
        print("FAIL")
        for f in faults:
            print(" ", f)
        return 1
    print("PASS", mode)
    return 0


if __name__ == "__main__":
    sys.exit(main())
