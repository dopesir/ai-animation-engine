"""Are all heads drawn right from every side?

  python check_heads.py [--sheet heads.jpg] [--kit kit.js]      exit 0 = right, 1 = faults (listed)

Every head* function in kit.js is drawn at 39 turns and measured in the browser, so a new character is checked by itself:
  1. ears: two from the front, exactly one once the head is turned, and always on the side turned away
  2. an ear never touches or nearly touches an eye
  3. two eyes from the front, one from the side, and the near eye is never the thinner one
  5. an ear grows out of the side of the head:
     up to a three-quarter turn (0.6) it is drawn BEHIND the face and at least 45% of the near ear sticks out past the
     face's edge; only in the side view may it lie on the head, in the back half; and it slides there without a jump
     and it never vanishes on the way: as long as it is behind the face, 30% of it is seen (27 Dec, 22:20: Theo without an ear at 0:01, 0:07, 0:09)
  4. facing left looks like facing right in a mirror (hair, ears, face stick out equally far)
New heads: draw ears with earPiece() and eyes with eye(), give beard and moustache data-part="mirror": they carry the marks this check looks for.
"""
import argparse, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
JS = """(names) => { const bad = [], T = [...Array(39)].map((_, i) => Math.round((i - 19) * 5) / 100);
  document.body.style.margin = 0; document.body.innerHTML = '<svg id="s" xmlns="http://www.w3.org/2000/svg" width="900" height="900"></svg>'; const S = document.getElementById('s');
  const F = t => ({ turn: t, look: t, lid: .1, mouth: 'closed' });
  for (const n of names) { const side = {}, seen = {}, say = (t, m) => bad.push([n.slice(4), t, m]);
    for (const t of T) {
      S.innerHTML = '<g id="h">' + eval(n)(450, 450, 1, F(t)) + '</g>';
      const box = e => { const b = e.getBoundingClientRect(); return [b.left - 450, b.right - 450]; };
      const ears = [...S.querySelectorAll('[data-part=ear]')].map(box), eyes = [...S.querySelectorAll('[data-part=eye]')].map(e => box(e.querySelector('path'))), at = Math.abs(t), mid = b => (b[0] + b[1]) / 2;
      if (!eyes.length) say(t, 'no eye');
      if (at <= .1 && ears.length !== 2) say(t, ears.length + ' ears from the front');
      if (at >= .35 && ears.length !== 1) say(t, ears.length + ' ears on a turned head');
      if (at >= .35 && ears.some(e => mid(e) * t > 0)) say(t, 'ear on the side the face looks to');
      if (ears.some(e => eyes.some(y => e[0] < y[1] + 5 && y[0] < e[1] + 5))) say(t, 'ear beside or on an eye');
      const E = [...S.querySelectorAll('[data-part=ear]')].map(g => { const p = [...g.querySelectorAll('path')].filter(q => (q.getAttribute('fill') || '')[0] === '#' && !q.closest('clipPath')).pop(), r = p.getBoundingClientRect(); return { p, a: r.left - 450, b: r.right - 450, y: r.top + r.height / 2 }; });
      const skin = E.length && E[0].p.getAttribute('fill'), area = q => { const r = q.getBoundingClientRect(); return r.width * r.height; };
      const face = skin && [...S.querySelectorAll('path')].filter(q => q.getAttribute('fill') === skin && !q.closest('[data-part]')).sort((a, b) => area(b) - area(a))[0];
      if (E.length && !face) say(t, 'no face found in the colour of the ear');
      if (face) { const m = face.getScreenCTM().inverse(), inFace = (x, y) => face.isPointInFill(new DOMPoint(x + 450, y).matrixTransform(m));
        for (const e of E) { const o = (e.a + e.b) / 2 < 0 ? -1 : 1, near = at < .05 || o * t < 0; let edge = 0; while (edge < 300 && inFace(o * edge, e.y)) edge++;
          const out = o > 0 ? e.b : -e.a, inn = o > 0 ? e.a : -e.b, share = Math.max(0, Math.min(1, (out - edge) / (out - inn)));
          if (at <= .6 && !(e.p.compareDocumentPosition(face) & 4)) say(t, 'ear lies on the face like a sticker: draw it behind the face, before the face card');
          if (at <= .6 && near && share < .45) say(t, 'ear sits too far into the face: only ' + Math.round(share * 100) + '% of it sticks out at the side, 45% or more is right');
          if (at > .6 && near && share < .3 && (e.p.compareDocumentPosition(face) & 4)) say(t, 'the ear vanishes behind the face: only ' + Math.round(share * 100) + '% of it is seen between the three-quarter turn and the side view');
          if (at >= .95 && ((out + inn) / 2 < edge * .4 || out > edge + 4)) say(t, 'ear is not in the back half of the head in the side view');
          if (near && at >= .05) { const k = t < 0 ? 'l' : 'r', was = seen[k]; if (was && Math.abs(Math.abs(was[0]) - at) < .06 && Math.abs(was[1] - inn) > 14) say(t, 'ear jumps by ' + Math.round(Math.abs(was[1] - inn)) + ' while the head turns'); seen[k] = [t, inn]; } } }
      const wide = y => y[1] - y[0], far = eyes.filter(y => mid(y) * t > 0).sort((a, b) => Math.abs(mid(b)) - Math.abs(mid(a)))[0];
      if (at >= .95 && eyes.length !== 1) say(t, eyes.length + ' eyes from the side');
      if (eyes.length === 2 && at >= .3 && eyes.some(y => y !== far && wide(y) < wide(far) - 1)) say(t, 'the near eye is thinner than the far one');
      const b = S.querySelector('#h').getBoundingClientRect(); side[t] = [450 - b.left, b.right - 450, [...S.querySelectorAll('[data-part=mirror]')].map(box)];
    }
    for (const t of T) if (t > .3) { const a = side[t], b = side[-t]; if (Math.abs(a[1] - b[0]) > 14 || Math.abs(a[0] - b[1]) > 14) say(t, 'left and right do not match: ' + Math.round(Math.max(Math.abs(a[1] - b[0]), Math.abs(a[0] - b[1]))) + ' too far out');
      a[2].forEach((e, i) => { const o = b[2][i]; if (!o || Math.abs(e[0] + o[1]) > 8 || Math.abs(e[1] + o[0]) > 8) say(t, 'beard or moustache differs when facing left'); }); }
  } return bad; }"""
SHEET = """(names) => { const T = [-.95, -.7, -.45, -.2, 0, .2, .45, .7, .95]; let o = '';
  names.forEach((n, r) => T.forEach((t, c) => { o += eval(n)(c * 300 + 170, r * 480 + 290, .95, { turn: t, look: t, lid: .1, mouth: 'closed' }); }));
  document.body.style.margin = 0; document.body.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="2720" height="${names.length * 480}" style="background:#7aa">${DEFS}${o}</svg>`; }"""


def check(kit=None, sheet=None):
    from playwright.sync_api import sync_playwright
    code = open(kit or os.path.join(HERE, 'kit.js'), encoding='utf-8').read()
    names = re.findall(r'^function (head[A-Z]\w*)\(x, y, s, f\)', code, re.M)
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel=__import__("os").environ.get("ENGINE_BROWSER", "msedge"))
        g = b.new_page(viewport={'width': 2720, 'height': max(900, len(names) * 480)})
        g.set_content('<!doctype html><meta charset="utf-8"><body></body>')
        g.add_script_tag(content=code)
        bad = g.evaluate(JS, names)
        if sheet:
            g.evaluate(SHEET, names)
            g.screenshot(path=sheet, type='jpeg', quality=85)
        b.close()
    seen = {}
    for who, turn, what in bad:
        seen.setdefault((who, what.split(':')[0]), []).append((turn, what))
    faults = [f"{who}: {rows[0][1]} (at {len(rows)} of 39 turns, first {rows[0][0]})" for (who, _), rows in seen.items()]
    if not names:
        faults.append('no head functions found in kit.js')
    return {'passed': not faults, 'heads': [n[4:] for n in names], 'faults': faults}


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('--sheet')
    a.add_argument('--kit')
    a = a.parse_args()
    r = check(a.kit, a.sheet)
    print('PASS' if r['passed'] else 'FAIL', len(r['heads']), 'heads:', ', '.join(r['heads']))
    print('\n'.join(r['faults']))
    sys.exit(not r['passed'])
