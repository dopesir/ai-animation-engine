// Paper theatre kit: cut-card people from separate pieces. Every function returns SVG text; every pose is a number you can animate.
const EDGE = '#F6E8CF', CORE = '#A98A66', E = 5;
const C = { ink: '#2A1B22', mouth: '#571B22', tongue: '#D9635B', teeth: '#FFF7E6', white: '#FFFAF0' };
const r1 = v => Math.round(v * 10) / 10;
const r3 = v => Math.round(v * 1000) / 1000;   // for SIZES (scale). Never r1: it drew 0.54 as 0.5, so feet floated over their shadow and hands missed
const clampV = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const mixV = (a, b, t) => a + (b - a) * clampV(t, 0, 1);

// smooth closed (or open) line through points
function curve(p, closed = true, k = 0.5) {
  const n = p.length, at = i => closed ? p[(i + n) % n] : p[Math.max(0, Math.min(n - 1, i))];
  let d = `M${r1(p[0][0])} ${r1(p[0][1])}`;
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const a = at(i - 1), b = at(i), c = at(i + 1), e = at(i + 2), s = k / 3;
    d += `C${r1(b[0] + (c[0] - a[0]) * s)} ${r1(b[1] + (c[1] - a[1]) * s)} ${r1(c[0] - (e[0] - b[0]) * s)} ${r1(c[1] - (e[1] - b[1]) * s)} ${r1(c[0])} ${r1(c[1])}`;
  }
  return d + (closed ? 'Z' : '');
}
const poly = p => 'M' + p.map(q => q.map(r1).join(' ')).join('L') + 'Z';
// one piece of card: dark core (thickness), light cut edge, coloured face, soft inner light
let uid = 0;
function card(d, fill, o = {}) {
  const w = o.edge ?? E, th = o.thick ?? 4, id = 'c' + (++uid);
  return `<g ${o.shadow === false ? '' : `filter="url(#${o.shadow || 'sh'})"`}${o.t ? ` transform="${o.t}"` : ''}>
<path d="${d}" fill="${CORE}" stroke="${CORE}" stroke-width="${w * 2}" stroke-linejoin="round" transform="translate(0 ${th})"/>
<path d="${d}" fill="${EDGE}" stroke="${EDGE}" stroke-width="${w * 2}" stroke-linejoin="round"/>
<clipPath id="${id}"><path d="${d}"/></clipPath><path d="${d}" fill="${fill}"/><g clip-path="url(#${id})">${o.inside || ''}</g></g>`;
}
const line = (d, c, w, x = '') => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" ${x}/>`;
// tube of card (arms, fingers): edges stay equally wide, no lumps at the joints
function tube(ds, w, fill, o = {}) {
  const l = (c, ww, t = '') => ds.map((d, i) => line(d, c, (Array.isArray(w) ? w[i] : w) + ww, t)).join('');
  const q = ds.join(' ').match(/-?[\d.]+/g).map(Number), X = q.filter((_, i) => i % 2 === 0), Y = q.filter((_, i) => i % 2), m = Math.max(...[].concat(w)) / 2 + 16;
  const box = `<rect x="${Math.min(...X) - m}" y="${Math.min(...Y) - m}" width="${Math.max(...X) - Math.min(...X) + 2 * m}" height="${Math.max(...Y) - Math.min(...Y) + 2 * m}" fill="none"/>`;
  return `<g filter="url(#${o.shadow || 'sh'})">${box}${l(CORE, 2 * E, 'transform="translate(0 4)"')}${l(EDGE, 2 * E)}${l(fill, 0)}${o.inside || ''}</g>`;
}

// ---------- eight mouths, 1 = natural size, about 100 wide ----------
const MOUTHS = ['closed', 'small', 'wide', 'round', 'teeth', 'tongue', 'smile', 'tight'];
function mouth(kind, x, y, s = 1, lip = '#B4574A', tilt = 0, sy = 1, sx = 1) {
  const inn = (d, inside) => `<path d="${d}" fill="${lip}" stroke="${lip}" stroke-width="11" stroke-linejoin="round"/>${(id => `<clipPath id="${id}"><path d="${d}"/></clipPath><path d="${d}" fill="${C.mouth}"/><g clip-path="url(#${id})">${inside}</g>`)('m' + (++uid))}`;
  const top = (h, w = 60) => `<path d="M-${w} -60H${w}V${h}Q0 ${h + 7} -${w} ${h}Z" fill="${C.teeth}"/>`;
  const tng = (cy, rx = 30, ry = 20) => `<ellipse cx="2" cy="${cy}" rx="${rx}" ry="${ry}" fill="${C.tongue}"/>`;
  const S = {
    closed: line('M-34 1Q0 9 34 0', lip, 10),
    tight: line('M-30 3Q-10 -5 6 3T32 1', lip, 11) + line('M-14 20Q0 25 14 19', lip, 4, 'opacity=".45"'),
    smile: line('M-46 -9Q0 32 46 -11', lip, 10) + line('M-52 -14l9 9M52 -16l-9 9', lip, 6),
    small: inn('M-24 -5Q0 -17 24 -6Q22 15 0 17Q-22 15 -24 -5Z', tng(17, 17, 9)),
    wide: inn('M-47 -22Q0 -38 48 -23Q46 38 0 46Q-46 38 -47 -22Z', top(-15) + tng(38, 31, 20)),
    round: inn('M0 -31C23 -31 28 -14 27 4C26 24 15 35 0 35C-15 35 -26 24 -27 4C-28 -14 -23 -31 0 -31Z', tng(33, 18, 12)),
    teeth: inn('M-45 -17Q0 -27 45 -18Q43 16 0 20Q-43 16 -45 -17Z', top(-1) + `<path d="M-60 40V9Q0 15 60 9V40Z" fill="${C.teeth}"/>`),
    tongue: inn('M-39 -19Q0 -31 39 -20Q37 24 0 29Q-37 24 -39 -19Z', top(-13) + `<path d="M-24 40Q-20 -7 1 -9Q22 -7 25 40Z" fill="${C.tongue}"/>`),
  };
  return `<g transform="translate(${r1(x)} ${r1(y)}) rotate(${tilt}) scale(${r3(s * sx)} ${r3(s * sy)})">${S[kind]}</g>`;
}

// ---------- six hands. The wrist is at 0,0 and the hand points up ----------
const HANDS = {
  open: { f: ['M-22 -46L-44 -94', 'M-8 -55L-16 -116', 'M8 -55L16 -115', 'M22 -46L42 -95'], th: 'M-24 -14Q-54 -22 -70 -46' },
  point: { f: ['M-19 -46L-24 -118'], th: 'M-18 -20Q-37 -30 -36 -47', curl: 1 },
  fist: { f: [], th: 'M-25 -30Q-12 -46 12 -40', curl: 2 },
  palm: { f: ['M-18 -46Q-36 -74 -66 -86', 'M-4 -54Q-16 -92 -42 -112', 'M10 -54Q8 -94 -10 -118', 'M22 -45Q30 -82 22 -106'], th: 'M24 -14Q54 -22 68 -48' },
  hold: { f: ['M-25 -48Q-31 -74 -22 -96', 'M-8 -55Q-8 -84 -4 -108', 'M9 -54Q14 -82 16 -104', 'M25 -46Q35 -68 39 -88'], th: 'M-26 -16Q-62 -20 -74 -48', fw: 15 },
  chest: { f: ['M-20 -46L-36 -92', 'M-7 -55L-12 -110', 'M7 -55L12 -109', 'M20 -46L34 -90'], th: 'M-22 -14Q-48 -14 -64 -28' },
};
function hand(kind, x, y, rot, skin, shade, s = 1, flip = 1) {
  const h = HANDS[kind], fw = h.fw || 21, tw = h.fw ? 16 : 23, pal = 'M-22 -2Q-31 -38 -21 -56Q0 -67 23 -55Q33 -38 22 -2Q0 6 -22 -2Z';
  const L = (c, w, t = '') => h.f.map(d => line(d, c, fw + w, t)).join('') + line(h.th, c, tw + w, t) + `<path d="${pal}" fill="${c}" stroke="${c}" stroke-width="${w + 4}" stroke-linejoin="round" ${t}/>`;
  const gap = h.curl === 2 ? line('M-12 -61v17M2 -64v18M15 -62v16', shade, 4) + line('M-25 -30Q-12 -46 12 -40', shade, 27) + line('M-25 -30Q-12 -46 12 -40', skin, 21)
    : h.curl === 1 ? line('M-5 -62v19M9 -62v18M21 -58v15', shade, 4) + line('M-18 -20Q-6 -34 9 -30', shade, 4)
      : h.fw ? line('M-17 -53l-3 -17M0 -57v-18M17 -53l4 -16', shade, 4.5) + line('M-15 -22Q-2 -14 14 -24', shade, 4) + line('M-24 -26Q-28 -10 -14 -4', shade, 4)
        : line('M-15 -53l-4 -14M0 -57v-16M15 -53l4 -14', shade, 5) + line('M-13 -22Q0 -13 17 -24', shade, 4);
  // 27 Dec: fingers that lie together melted into one fan (reviewer, episode 2). Each finger (and the thumb on 'hold') now lies as its own strip.
  const split = h.curl ? '' : h.f.map(d => line(d, shade, fw + 4) + line(d, skin, fw - 2)).join('') + (h.fw ? line(h.th, shade, tw + 4) + line(h.th, skin, tw - 2) : '') + `<path d="${pal}" fill="${skin}"/>`;
  return `<g filter="url(#sh)"><g data-part="hand" transform="translate(${r1(x)} ${r1(y)}) rotate(${rot}) scale(${s * flip} ${s})">${L(CORE, 10, 'transform="translate(0 4)"')}${L(EDGE, 10)}${L(skin, 0)}${split}${gap}</g></g>`;
}

// A hand that really HOLDS something: palm, then the thing, then four fingers and the thumb around it (27 Dec: in episode 2 the glasses floated in front of the hands).
// Use it in a pose: armR: { el, wr, hand: 'grip', item: heldGlass({fill: .7}), itemRot: -6, flip: -1 }. The thing's 0,0 is the place where it is held; it moves with the hand by itself.
function gripHand(x, y, item, rot, skin, shade, s = 1, flip = 1) {
  const F = [-28, -9, 10, 29].map((v, i) => `M-24 ${v}L${[19, 23, 21, 15][i]} ${v}`), pal = 'M-34 -34Q-10 -48 14 -34Q22 0 12 36Q-12 46 -34 34Q-44 0 -34 -34Z', th = 'M-30 -24Q-24 -68 20 -58';
  const back = [[CORE, 10, 'transform="translate(0 4)"'], [EDGE, 10], [skin, 0]].map(([c, w, t]) => `<path d="${pal}" fill="${c}" stroke="${c}" stroke-width="${w + 2}" stroke-linejoin="round" ${t || ''}/>`).join('');
  const front = [[EDGE, 7], [skin, 0]].map(([c, w]) => [...F, th].map(d => line(d, c, 14 + w)).join('')).join('') + line(th, shade, 19) + line(th, skin, 13.5) + line('M-19 -18.5H19M-19 0.5H20M-19 19.5H16', shade, 3.5) + line('M-24 -36H18', shade, 4);
  const g = `translate(${r1(x)} ${r1(y)}) rotate(${r1(rot)})`, f = `scale(${r3(s * flip)} ${r3(s)})`;
  return `<g data-part="grip" transform="${g}"><g transform="${f}" filter="url(#sh)">${back}</g><g transform="scale(${r3(s)})">${item || ''}</g><g transform="${f}" filter="url(#tiny)">${front}</g></g>`;
}
// A handkerchief held between thumb and fingers. Origin (0,0) sits inside the gripping fingers.
function heldHanky({ s = 1, droop = 0 } = {}) {
  const dr = r1(droop);
  return `<g data-soft="handkerchief" transform="scale(${r3(s)})" filter="url(#tiny)">
${card(`M-22 -16L-8 -38L10 -24L22 -34L26 -8L34 ${r1(56 + dr)}L8 ${r1(78 + dr)}L-6 ${r1(52 + dr)}L-26 ${r1(74 + dr)}L-32 ${r1(18)}Z`, '#FFFDF5', { edge: 2.5, thick: 2.5, inside: line(`M-12 -14L-18 ${r1(62 + dr)}M2 -10L6 ${r1(68 + dr)}M14 -12L22 ${r1(50 + dr)}`, '#DCD2C4', 3.5) + line(`M-24 ${r1(58 + dr)}Q-4 ${r1(44 + dr)} 28 ${r1(52 + dr)}`, '#E8DEC8', 2.5, 'stroke-dasharray="4 6"') })}</g>`;
}
// A brass oil lantern held by its top handle. Origin (0,0) is the apex of the handle wire so it hangs below the fist.
function heldLamp({ glow = 1, s = 0.92, rot = -90 } = {}) {
  return `<g transform="rotate(${r1(rot)})">${handLamp(0, 122 * s, 0, s, glow)}</g>`;
}
// A wine glass that is held at its stem. fill 0..1, dark = something is in it (0..1)
function heldGlass({ fill = .65, dark = 0, tilt = 0 } = {}) {
  const top = -44 - fill * 52, slope = -Math.tan(tilt * Math.PI / 180) * 26, a = r1(top + slope), b = r1(top - slope);
  return `<g filter="url(#tiny)"><path d="M-27 44Q0 34 27 44L20 52H-20Z" fill="#E8F1F6" stroke="#5A6E7D" stroke-width="2.5"/><path d="M-4 -36H4V42H-4Z" fill="#F2F7FA" stroke="#5A6E7D" stroke-width="2"/>
<path d="M-33 -112Q-37 -50 0 -34Q37 -50 33 -112Z" fill="#EEF6FA" opacity=".5" stroke="#7A8F9E" stroke-width="3"/><path d="M-30 ${a}Q-30 -50 0 -38Q30 -50 30 ${b}Q0 ${r1(top + 7)} -30 ${a}Z" fill="${dark > .2 ? '#4D1228' : '#8C1D35'}" opacity=".94"/>
<path d="M-22 -102Q-25 -70 -8 -50" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".65"/><ellipse cx="0" cy="-112" rx="33" ry="6" fill="none" stroke="#fff" stroke-width="2.5" opacity=".82"/></g>`;
}

// ---------- eyes and brows ----------
function eye(x, y, s, look, down, lid, skin, iris, squash = 1) {
  if (squash <= 0.04) return '';
  const id = 'e' + (++uid), d = 'M-31 0C-29 -27 -13 -36 1 -36C17 -36 31 -26 32 0C30 25 16 33 0 33C-16 33 -30 25 -31 0Z', q = -38 + 74 * lid;
  return `<g data-part="eye" transform="translate(${r1(x)} ${r1(y)}) scale(${r3(s * squash)} ${s})"><path d="${d}" fill="#00000030" transform="translate(0 4)"/><clipPath id="${id}"><path d="${d}"/></clipPath><path d="${d}" fill="${C.white}"/>
<g clip-path="url(#${id})"><circle cx="${look * 13}" cy="${down * 12}" r="18" fill="${iris}"/><circle cx="${look * 14}" cy="${down * 12}" r="10.5" fill="${C.ink}"/><circle cx="${look * 13 + 6}" cy="${down * 12 - 7}" r="4.5" fill="#fff"/>
<path d="M-40 -60H40V${q}Q0 ${q + 9} -40 ${q}Z" fill="${skin}"/><path d="M-40 -60H40V${q}Q0 ${q + 9} -40 ${q}Z" fill="#4A2218" opacity=".16"/><path d="M-40 ${q}Q0 ${q + 9} 40 ${q}" fill="none" stroke="${C.ink}" stroke-width="7"/></g></g>`;
}
const brow = (x, y, rot, w, c, s = 1) => Math.abs(s) <= 0.04 ? '' : `<g transform="translate(${r1(x)} ${r1(y)}) rotate(${rot}) scale(${r3(s)} 1)" filter="url(#tiny)"><path d="M-${w} 5Q-${w * .3} -13 ${w} -3Q${w * .2} 5 -${w} 5Z" fill="${c}" stroke="${c}" stroke-width="7" stroke-linejoin="round"/></g>`;

// ---------- shared head helper: front, three-quarter, and true side view (|turn| >= 0.85) ----------
const face0 = { turn: 0, tilt: 0, look: 0, down: 0, lid: .16, browL: 0, browR: 0, browY: 0, mouth: 'closed', mouthTilt: 0, mouthSy: 1 };

function headGeom(t, eyeX = 49, noseLen = 28) {
  t = clampV(t, -1, 1);
  const at = Math.abs(t), s = t < 0 ? -1 : 1;
  const p = clampV((at - 0.62) / 0.38, 0, 1); // 0 = front..3/4, 1 = true side profile
  const dx = t * 40;
  const L34 = 1 - Math.max(0, -t) * .28, R34 = 1 - Math.max(0, t) * .28;
  // The eye on the side the head turns to slides over the edge and is gone; the near eye stays and becomes the side-view eye.
  const farVis = clampV(1 - p * 1.7, 0, 1);
  const L = t < 0 ? L34 * farVis : mixV(L34, 0.72, p);
  const R = t >= 0 ? R34 * farVis : mixV(R34, 0.72, p);
  const exL = t < 0 ? mixV(-eyeX + dx, s * 98, p) : mixV(-eyeX + dx, s * 46, p);
  const exR = t >= 0 ? mixV(eyeX + dx, s * 98, p) : mixV(eyeX + dx, s * 46, p);
  // The ear on the side the head turns to goes behind the head; the near ear stays at the edge behind the face card through 3/4 view (up to 0.60), then switches cleanly to on-top as it slides into the back half of the head toward true side view.
  const farEar = clampV(1 - at * 3.2, 0, 1);
  const earP = clampV((at - 0.60) / 0.35, 0, 1);
  const nearPos = mixV(102, 60, earP);
  const earL = t < 0 ? farEar : 1, earR = t > 0 ? farEar : 1;
  const earPosL = t < 0 ? -102 : -nearPos, earPosR = t > 0 ? 102 : nearPos;
  const earOnTop = at > 0.60;
  const nosePts = (nX, ny) => p < 0.02
    ? curve([[-104, -86], [-114, -10], [-108, 70], [-74 + t * 10, 136], [t * 24, 160], [74 + t * 10, 136], [108, 70], [114, -10], [104, -86], [60, -140], [0, -152], [-60, -140]])
    : (() => {
      // Morph smoothly into a true paper-cut side profile facing s (+1 right, -1 left)
      const fpts = [
        [0, -152], [s * 60, -140], [s * 104, -86], [s * 114, -10], [s * 108, 70],
        [s * 74 + t * 10, 136], [t * 24, 160], [-s * 74 + t * 10, 136], [-s * 108, 70], [-s * 114, -10], [-s * 104, -86], [-s * 60, -140]
      ];
      const spts = [
        [0, -152], [s * 68, -138], [s * 94, -76], [s * 86, -24], [s * (94 + noseLen), 34 + ny],
        [s * 84, 62], [s * 88, 128], [s * 42, 158], [-s * 52, 134], [-s * 96, 62], [-s * 102, -16], [-s * 68, -138]
      ];
      return curve(fpts.map((q, i) => [mixV(q[0], spts[i][0], p), mixV(q[1], spts[i][1], p)]));
    })();
  const mouthX = mixV(dx * 1.12, s * 76, p);
  const mouthSx = mixV(1, 0.56, p);
  return { t, at, s, p, dx, L, R, exL, exR, earL, earR, earPosL, earPosR, earOnTop, nosePts, mouthX, mouthSx };
}

// ---------- palettes ----------
const OWEN = { skin: '#EDB38A', shade: '#CF8660', cheek: '#E08A6C', hair: ['#5A2C22', '#7A3C2A', '#9A5236'], iris: '#4C7A57', lip: '#B2574A' };
const CLARA = { skin: '#D99468', shade: '#B56B45', cheek: '#C96C50', hair: ['#231A2E', '#362843', '#4C3A5A'], iris: '#7A4A24', lip: '#A63A44' };
const ARTHUR = { skin: '#E6B28D', shade: '#C4845E', cheek: '#D67C62', hair: ['#363B45', '#5C6472', '#A8B2BF'], iris: '#3B5E73', lip: '#A4554A' };
const BEATRICE = { skin: '#ECC4A4', shade: '#C99572', cheek: '#DF8E79', hair: ['#3E2218', '#5A3224', '#7A4733'], iris: '#2B6E5C', lip: '#A1464D' };
const THEO = { skin: '#E2AC89', shade: '#BF805C', cheek: '#D17B61', hair: ['#1D1720', '#2E2534', '#4A3D52'], iris: '#4A3B2C', lip: '#9E4C46' };
const BRIDE = { skin: '#F4C6AE', shade: '#D5987E', cheek: '#EA8885', hair: ['#1E1216', '#321D22', '#4D2D35'], iris: '#1E5C4E', lip: '#C82B3A' };
const FELIX = { skin: '#E8B898', shade: '#C48A69', cheek: '#D8846D', hair: ['#462A3E', '#623B54', '#855370'], iris: '#52498A', lip: '#A84E52' };
const HELEN = { skin: '#DFB599', shade: '#B9876B', cheek: '#C8806E', hair: ['#2E2633', '#493D52', '#70637A'], iris: '#4A4E5A', lip: '#914355' };
const BARNABY = { fur: '#B86B2B', dark: '#7D4214', cream: '#F5DFB5', nose: '#D97B76', eye: '#F5D469' };

function earPiece(P, sx, k, px, onTop = false) {
  if (k < .24) return '';
  const earD = curve([[0, -30], [22, -36], [36, -12], [28, 22], [6, 36], [-6, 10]]);
  if (onTop) {
    // True side view: ear blends seamlessly at its cheek root with rim shading on the outer edge (no sticker outline on the cheek).
    return `<g data-part="ear"><g transform="translate(${r1(px)} 6) scale(${r3(sx * k)} 1)"><path d="${earD}" fill="${P.skin}"/>${line('M2 -29Q22 -36 36 -12Q30 22 6 36', P.shade, 5)}${line('M8 -14Q24 -14 18 10', P.shade, 6)}</g></g>`;
  }
  return `<g data-part="ear">` + card(earD, P.skin, {
    t: `translate(${r1(px)} 6) scale(${r3(sx * k)} 1)`,
    inside: line('M8 -14Q24 -14 18 10', P.shade, 6)
  }) + '</g>';
}
function frontNose(P, g, topC = '#F4C19B', w = 19, yBot = 50) {
  if (g.p > 0.72) return '';
  const op = r1(1 - clampV((g.p - 0.35) / 0.35, 0, 1));
  g = { ...g, dx: g.dx + g.s * 34 * g.p };  // moves to the edge, where the side-view nose grows
  return `<g filter="url(#tiny)" opacity="${op}"><path d="${curve([[g.dx * 1.25 - 10, 8], [g.dx * 1.25 + 10, 8], [g.dx * 1.5 + w, yBot], [g.dx * 1.5 + 2, yBot + 16], [g.dx * 1.5 - w, yBot]])}" fill="${P.shade}"/><path d="${curve([[g.dx * 1.25 - 8, 6], [g.dx * 1.25 + 8, 6], [g.dx * 1.5 + w - 5, yBot - 5], [g.dx * 1.5, yBot + 8], [g.dx * 1.5 - w + 4, yBot - 5]])}" fill="${topC}"/></g>`;
}

// ---------- heads ----------
function headOwen(x, y, s, f) {
  f = { ...face0, ...f }; const P = OWEN, g = headGeom(f.turn, 49, 26), ey = -8;
  const gl = (cx, k) => k <= 0.04 ? '' : `<g transform="translate(${r1(cx)} ${ey}) scale(${r3(k)} 1)"><circle r="47" fill="#DFF3F2" opacity=".2"/><path d="M-27 -27L-5 -35M-35 -10L-20 -22" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity=".65"/><circle r="47" fill="none" stroke="#33222B" stroke-width="9"/><circle r="47" fill="none" stroke="#D9A441" stroke-width="4"/></g>`;
  const temple = g.p > 0.3 ? line(`M${r1((g.t >= 0 ? g.exL : g.exR) - g.s * 24)} ${ey}L${r1(-g.s * 50)} -4`, '#33222B', 6, `opacity="${r1(g.p)}"`) : '';
  const quiffShift = -g.s * 18 * g.p;
  // Back hair covers the back of the head cleanly in side view (only pull in the face-facing edge)
  const backL = g.t < 0 ? 44 * g.p : 0, backR = g.t > 0 ? -44 * g.p : 0;  // hair on the face side is pulled in, for both directions
  const ears = `${earPiece(P, -1, g.earL, g.earPosL, g.earOnTop)}${earPiece(P, 1, g.earR, g.earPosR, g.earOnTop)}`;
  return `<g transform="translate(${r1(x)} ${r1(y)}) rotate(${f.tilt}) scale(${s})">
${card(curve([[-122 + backL, -40], [-138 + backL, -96], [-112, -168], [-46, -206], [40, -210], [116, -170], [138 + backR, -92], [120 + backR, -34], [60, -70], [-60, -70]]), P.hair[0])}
${g.earOnTop ? '' : ears}${card(g.nosePts(0, 0), P.skin, { inside: `<ellipse cx="${r1(-62 + g.dx)}" cy="62" rx="30" ry="22" fill="${P.cheek}" opacity="${r1(0.55 * (1 - 0.35 * g.p))}"/><ellipse cx="${r1(62 + g.dx)}" cy="62" rx="30" ry="22" fill="${P.cheek}" opacity="${r1(0.55 * (1 - 0.35 * g.p))}"/><path d="${curve([[-120, 90], [-40 + g.dx, 146], [40 + g.dx, 146], [120, 90], [120, 200], [-120, 200]])}" fill="${P.shade}" opacity=".28"/>` })}${g.earOnTop ? ears : ''}
${eye(g.exL, ey, .98, f.look, f.down, f.lid, P.skin, P.iris, g.L)}${eye(g.exR, ey, .98, f.look, f.down, f.lid, P.skin, P.iris, g.R)}
${temple}${gl(g.exL, g.L)}${gl(g.exR, g.R)}${g.p < 0.6 ? line(`M${r1(-4 + (g.exL + g.exR) / 2)} ${ey - 5}Q${r1((g.exL + g.exR) / 2)} ${ey - 13} ${r1(4 + (g.exL + g.exR) / 2)} ${ey - 5}`, '#33222B', 9) : ''}
${frontNose(P, g)}
${brow(g.exL - 2 * g.L, -78 + f.browY, f.browL, 34, P.hair[0], g.L)}${brow(g.exR + 2 * g.R, -78 + f.browY, f.browR, 34, P.hair[0], -g.R)}
${mouth(f.mouth, g.mouthX, 104, 1.2, P.lip, f.mouthTilt, f.mouthSy, g.mouthSx)}
${card(curve([[-118 + (g.t < 0 ? 32 : 14) * g.p, -58], [-126 + (g.t < 0 ? 32 : 14) * g.p, -112], [-92, -172], [-24, -196], [58, -190], [112 - (g.t > 0 ? 32 : 14) * g.p, -146], [124 - (g.t > 0 ? 32 : 14) * g.p, -78], [100 - (g.t > 0 ? 32 : 14) * g.p, -112], [62, -136], [22, -120], [-20, -140], [-62, -114], [-98, -106]]), P.hair[1], { inside: line('M-88 -130Q-40 -176 34 -170M-60 -118Q-10 -154 60 -146', P.hair[2], 9) })}
${card(curve([[-58 + quiffShift, -166], [-40 + quiffShift, -204], [4 + quiffShift, -224], [58 + quiffShift, -238], [92 + quiffShift, -226], [66 + quiffShift, -206], [48 + quiffShift, -180], [4 + quiffShift, -160]]), P.hair[2])}</g>`;
}

function headClara(x, y, s, f) {
  f = { ...face0, ...f }; const P = CLARA, g = headGeom(f.turn, 48, 22), ey = -6;
  const drop = (sx, px) => `<g filter="url(#tiny)"><circle cx="${r1(px)}" cy="62" r="11" fill="#F2C14E"/><circle cx="${r1(px)}" cy="84" r="8" fill="#2F8F86"/></g>`;
  const lash = (cx, k, o) => k <= 0.04 ? '' : line(`M${r1(cx + o * 28 * k)} ${ey - 14}l${o * 13} -11M${r1(cx + o * 30 * k)} ${ey - 3}l${o * 14} -5`, C.ink, 5);
  const backL = g.t < 0 ? 44 * g.p : 0, backR = g.t > 0 ? -44 * g.p : 0;  // hair on the face side is pulled in, for both directions
  const ears = `${earPiece(P, -1, g.earL, g.earPosL, g.earOnTop)}${earPiece(P, 1, g.earR, g.earPosR, g.earOnTop)}${g.earL >= .24 ? drop(-1, g.earPosL - 16 * g.earL) : ''}${g.earR >= .24 ? drop(1, g.earPosR + 16 * g.earR) : ''}`;
  return `<g transform="translate(${r1(x)} ${r1(y)}) rotate(${f.tilt}) scale(${s})">
${card(curve([[-52, -190], [-62, -242], [-20, -282], [40, -278], [70, -236], [54, -190], [0, -170]]), P.hair[1], { t: `translate(${r1(-g.dx * .85)} 0)`, inside: line('M-30 -206Q-34 -250 8 -256M-6 -200Q-4 -236 34 -238', P.hair[2], 9) })}
${card(curve([[-134 + backL, 40], [-146 + backL, -60], [-118, -150], [-44, -200], [44, -200], [118, -150], [146 + backR, -60], [134 + backR, 40], [90, 60], [-90, 60]]), P.hair[0])}
${g.earOnTop ? '' : ears}${card(g.nosePts(0, -2), P.skin, { inside: `<ellipse cx="${r1(-66 + g.dx)}" cy="54" rx="31" ry="22" fill="${P.cheek}" opacity="${r1(0.6 * (1 - 0.35 * g.p))}"/><ellipse cx="${r1(66 + g.dx)}" cy="54" rx="31" ry="22" fill="${P.cheek}" opacity="${r1(0.6 * (1 - 0.35 * g.p))}"/><path d="${curve([[-130, 76], [-40 + g.dx, 126], [40 + g.dx, 126], [130, 76], [130, 190], [-130, 190]])}" fill="${P.shade}" opacity=".3"/>` })}${g.earOnTop ? ears : ''}
${eye(g.exL, ey, 1.02, f.look, f.down, f.lid, P.skin, P.iris, g.L)}${eye(g.exR, ey, 1.02, f.look, f.down, f.lid, P.skin, P.iris, g.R)}${lash(g.exL, g.L, -1)}${lash(g.exR, g.R, 1)}
${frontNose(P, g, '#E6A67C', 17, 46)}
${brow(g.exL - 2 * g.L, -66 + f.browY, f.browL, 31, P.hair[0], g.L)}${brow(g.exR + 2 * g.R, -66 + f.browY, f.browR, 31, P.hair[0], -g.R)}
${mouth(f.mouth, g.mouthX, 93, 1.14, P.lip, f.mouthTilt, f.mouthSy, g.mouthSx)}
${(g.p > 0.5 && g.t < 0) ? '' : card(curve([[-132, 6], [-136, -86], [-92, -162], [-8, -190], [-4 + g.dx, -146], [-58, -104], [-104, -52]]), P.hair[1], { inside: line('M-110 -60Q-90 -136 -22 -160', P.hair[2], 9) })}
${(g.p > 0.5 && g.t > 0) ? '' : card(curve([[132, 6], [136, -86], [92, -162], [-14, -190], [-8 + g.dx, -146], [60, -108], [106, -54]]), P.hair[1], { inside: line('M112 -60Q94 -136 26 -166', P.hair[2], 9) + line('M70 -150Q104 -120 116 -70', '#B9AEC2', 7) })}</g>`;
}

function headArthur(x, y, s, f) {
  f = { ...face0, ...f }; const P = ARTHUR, g = headGeom(f.turn, 48, 32), ey = -10;
  // Brass pince-nez spectacles (no temple arm, sits on nose bridge with gold chain)
  const pz = (cx, k) => k <= 0.04 ? '' : `<g transform="translate(${r1(cx)} ${ey + 4}) scale(${r3(k)} 1)"><ellipse rx="42" ry="37" fill="#DFF3F2" opacity=".18"/><ellipse rx="42" ry="37" fill="none" stroke="#D9A441" stroke-width="6"/><ellipse rx="42" ry="37" fill="none" stroke="#33222B" stroke-width="3"/></g>`;
  const chainX = mixV(g.dx + 42, g.s * 46, g.p);
  const beard = `<g data-part="mirror" opacity=".95">${card(curve([[mixV(g.s * -26 + g.dx, g.s * 46, g.p), 124], [mixV(g.s * 26 + g.dx, g.s * 88, g.p), 124], [mixV(g.s * 18 + g.dx, g.s * 76, g.p), 164], [mixV(g.dx, g.s * 54, g.p), 174], [mixV(g.s * -18 + g.dx, g.s * 34, g.p), 164]]), P.hair[1], { edge: 3, thick: 2, shadow: 'tiny', inside: line(`M${r1(mixV(g.dx, g.s * 60, g.p))} 132v32`, P.hair[2], 6) })}</g>`;
  const backL = g.t < 0 ? 44 * g.p : 0, backR = g.t > 0 ? -44 * g.p : 0;  // hair on the face side is pulled in, for both directions
  const ears = `${earPiece(P, -1, g.earL, g.earPosL, g.earOnTop)}${earPiece(P, 1, g.earR, g.earPosR, g.earOnTop)}`;
  return `<g transform="translate(${r1(x)} ${r1(y)}) rotate(${f.tilt}) scale(${s})">
${card(curve([[-116 + backL, -44], [-134 + backL, -106], [-96, -182], [0, -210], [96, -182], [134 + backR, -106], [116 + backR, -44], [58, -76], [-58, -76]]), P.hair[0], { inside: line('M-118 -76L-114 -128M118 -76L114 -128', P.hair[2], 12) })}
${g.earOnTop ? '' : ears}${card(g.nosePts(0, 2), P.skin, { inside: `<path d="${curve([[-120, 82], [-40 + g.dx, 140], [40 + g.dx, 140], [120, 82], [120, 200], [-120, 200]])}" fill="${P.shade}" opacity=".32"/>` })}${g.earOnTop ? ears : ''}
${eye(g.exL, ey, .96, f.look, f.down, f.lid, P.skin, P.iris, g.L)}${eye(g.exR, ey, .96, f.look, f.down, f.lid, P.skin, P.iris, g.R)}
${pz(g.exL, g.L)}${pz(g.exR, g.R)}${line(`M${r1(chainX)} ${ey + 36}Q${r1(chainX + 22)} 106 ${r1(chainX + 8)} 190`, '#D9A441', 4)}
${frontNose(P, g, '#EDBF9C', 15, 52)}
${brow(g.exL - 2 * g.L, -74 + f.browY, f.browL, 36, P.hair[2], g.L)}${brow(g.exR + 2 * g.R, -74 + f.browY, f.browR, 36, P.hair[2], -g.R)}
${beard}
${mouth(f.mouth, g.mouthX, 100, 1.15, P.lip, f.mouthTilt, f.mouthSy, g.mouthSx)}
${card(curve([[-114 + (g.t < 0 ? 32 : 14) * g.p, -64], [-118 + (g.t < 0 ? 32 : 14) * g.p, -124], [-72, -188], [8, -214], [76, -196], [116 - (g.t > 0 ? 32 : 14) * g.p, -124], [110 - (g.t > 0 ? 32 : 14) * g.p, -74], [62, -128], [-10, -148], [-74, -122]]), P.hair[1], { inside: line('M-76 -144Q0 -194 74 -156M-104 -90L-86 -136M104 -90L86 -136', P.hair[2], 10) })}</g>`;
}

function headBeatrice(x, y, s, f) {
  f = { ...face0, ...f }; const P = BEATRICE, g = headGeom(f.turn, 48, 24), ey = -6;
  // Wide low braided side-chignon buns visible on BOTH sides in front and shadow!
  const chignon = (g.t < 0 && g.p > .3 ? '' : card(curve([[-146, 0], [-164, 52], [-116, 102], [-50, 94], [-50, 20]]), P.hair[0], { t: `translate(${r1(-g.dx * .5)} 18)`, inside: line('M-136 42Q-106 72 -76 42', P.hair[2], 7) }))
    + (g.t > 0 && g.p > .3 ? '' : card(curve([[146, 0], [164, 52], [116, 102], [50, 94], [50, 20]]), P.hair[0], { t: `translate(${r1(-g.dx * .5)} 18)`, inside: line('M136 42Q106 72 76 42', P.hair[2], 7) }));
  // Rectangular tortoiseshell glasses
  const rectGl = (cx, k) => k <= 0.04 ? '' : `<g transform="translate(${r1(cx)} ${ey}) scale(${r3(k)} 1)"><rect x="-41" y="-31" width="82" height="62" rx="14" fill="#DFF3F2" opacity=".16"/><rect x="-41" y="-31" width="82" height="62" rx="14" fill="none" stroke="#5A281A" stroke-width="8"/><rect x="-41" y="-31" width="82" height="62" rx="14" fill="none" stroke="#D98A4A" stroke-width="3" stroke-dasharray="14 10"/></g>`;
  const backL = g.t < 0 ? 44 * g.p : 0, backR = g.t > 0 ? -44 * g.p : 0;  // hair on the face side is pulled in, for both directions
  const ears = `${earPiece(P, -1, g.earL, g.earPosL, g.earOnTop)}${earPiece(P, 1, g.earR, g.earPosR, g.earOnTop)}`;
  return `<g transform="translate(${r1(x)} ${r1(y)}) rotate(${f.tilt}) scale(${s})">
${chignon}
${card(curve([[-124 + backL, 24], [-134 + backL, -68], [-104, -152], [0, -184], [104, -152], [134 + backR, -68], [124 + backR, 24]]), P.hair[0])}
${g.earOnTop ? '' : ears}${card(g.nosePts(0, -2), P.skin, { inside: `<ellipse cx="${r1(-62 + g.dx)}" cy="54" rx="28" ry="20" fill="${P.cheek}" opacity="${r1(0.5 * (1 - 0.35 * g.p))}"/><ellipse cx="${r1(62 + g.dx)}" cy="54" rx="28" ry="20" fill="${P.cheek}" opacity="${r1(0.5 * (1 - 0.35 * g.p))}"/><path d="${curve([[-120, 80], [-40 + g.dx, 130], [40 + g.dx, 130], [120, 80], [120, 190], [-120, 190]])}" fill="${P.shade}" opacity=".26"/>` })}${g.earOnTop ? ears : ''}
${eye(g.exL, ey, .98, f.look, f.down, f.lid, P.skin, P.iris, g.L)}${eye(g.exR, ey, .98, f.look, f.down, f.lid, P.skin, P.iris, g.R)}
${g.p > 0.3 ? line(`M${r1((g.t >= 0 ? g.exL : g.exR) - g.s * 24)} ${ey}L${r1(-g.s * 50)} -4`, '#5A281A', 7, `opacity="${r1(g.p)}"`) : ''}${rectGl(g.exL, g.L)}${rectGl(g.exR, g.R)}${g.p < 0.6 ? line(`M${r1(-6 + (g.exL + g.exR) / 2)} ${ey - 4}H${r1(6 + (g.exL + g.exR) / 2)}`, '#5A281A', 8) : ''}
${frontNose(P, g, '#F5CFB2', 15, 46)}
${brow(g.exL - 2 * g.L, -68 + f.browY, f.browL, 30, P.hair[0], g.L)}${brow(g.exR + 2 * g.R, -68 + f.browY, f.browR, 30, P.hair[0], -g.R)}
${mouth(f.mouth, g.mouthX, 94, 1.1, P.lip, f.mouthTilt, f.mouthSy, g.mouthSx)}
${card(curve([[-122 + (g.t < 0 ? 32 : 14) * g.p, -26], [-126 + (g.t < 0 ? 32 : 14) * g.p, -104], [-74, -172], [0, -184], [74, -172], [126 - (g.t > 0 ? 32 : 14) * g.p, -104], [122 - (g.t > 0 ? 32 : 14) * g.p, -26], [88, -90], [20, -138], [-20, -138], [-88, -90]]), P.hair[1], { inside: line('M-94 -84Q-42 -148 0 -152Q42 -148 94 -84', P.hair[2], 9) })}</g>`;
}

function headTheo(x, y, s, f) {
  f = { ...face0, ...f }; const P = THEO, g = headGeom(f.turn, 48, 30), ey = -8;
  // Tall sharp swept-up pompadour peak!
  const spike = card(curve([[-66, -150], [-38, -228], [26, -258], [84, -228], [58, -162], [0, -144]]), P.hair[1], { t: `translate(${r1(-g.s * 14 * g.p)} 0)`, inside: line('M-22 -184Q20 -230 64 -216', P.hair[2], 8) });
  const backL = g.t < 0 ? 44 * g.p : 0, backR = g.t > 0 ? -44 * g.p : 0;  // hair on the face side is pulled in, for both directions
  const ears = `${earPiece(P, -1, g.earL, g.earPosL, g.earOnTop)}${earPiece(P, 1, g.earR, g.earPosR, g.earOnTop)}`;
  return `<g transform="translate(${r1(x)} ${r1(y)}) rotate(${f.tilt}) scale(${s})">
${card(curve([[-114 + backL, -30], [-128 + backL, -100], [-88, -174], [0, -196], [88, -174], [128 + backR, -100], [114 + backR, -30]]), P.hair[0])}
${g.earOnTop ? '' : ears}${card(g.nosePts(0, 2), P.skin, { inside: `<path d="${curve([[-116, 86], [-36 + g.dx, 146], [36 + g.dx, 146], [116, 86], [116, 200], [-116, 200]])}" fill="${P.shade}" opacity=".32"/>` })}${g.earOnTop ? ears : ''}
${eye(g.exL, ey, .95, f.look, f.down, f.lid, P.skin, P.iris, g.L)}${eye(g.exR, ey, .95, f.look, f.down, f.lid, P.skin, P.iris, g.R)}
${frontNose(P, g, '#EDB99A', 16, 52)}
${brow(g.exL - 2 * g.L, -74 + f.browY, f.browL, 35, P.hair[0], g.L)}${brow(g.exR + 2 * g.R, -74 + f.browY, f.browR, 35, P.hair[0], -g.R)}
${mouth(f.mouth, g.mouthX, 102, 1.15, P.lip, f.mouthTilt, f.mouthSy, g.mouthSx)}
${spike}</g>`;
}

function headFelix(x, y, s, f) {
  f = { ...face0, ...f }; const P = FELIX, g = headGeom(f.turn, 49, 28), ey = -8;
  // Wavy actor's mane + dramatic curled handlebar mustache!
  const stache = `<g data-part="mirror" filter="url(#tiny)"><path d="${curve([[mixV(g.s * -74 + g.dx, g.s * 14, g.p), 72], [mixV(g.s * -24 + g.dx, g.s * 54, g.p), 66], [mixV(g.dx, g.s * 84, g.p), 78], [mixV(g.s * 24 + g.dx, g.s * 102, g.p), 66], [mixV(g.s * 74 + g.dx, g.s * 110, g.p), 72], [mixV(g.s * 56 + g.dx, g.s * 96, g.p), 86], [mixV(g.dx, g.s * 76, g.p), 88], [mixV(g.s * -56 + g.dx, g.s * 34, g.p), 86]])}" fill="${P.hair[0]}"/></g>`;
  const backL = g.t < 0 ? 44 * g.p : 0, backR = g.t > 0 ? -44 * g.p : 0;  // hair on the face side is pulled in, for both directions
  const ears = `${earPiece(P, -1, g.earL, g.earPosL, g.earOnTop)}${earPiece(P, 1, g.earR, g.earPosR, g.earOnTop)}`;
  return `<g transform="translate(${r1(x)} ${r1(y)}) rotate(${f.tilt}) scale(${s})">
${card(curve([[-146 + backL, 12], [-156 + backL, -78], [-118, -172], [0, -210], [118, -172], [156 + backR, -78], [146 + backR, 12], [90, 44], [-90, 44]]), P.hair[0])}
${g.earOnTop ? '' : ears}${card(g.nosePts(0, 0), P.skin, { inside: `<ellipse cx="${r1(-62 + g.dx)}" cy="54" rx="28" ry="20" fill="${P.cheek}" opacity="${r1(0.55 * (1 - 0.35 * g.p))}"/><ellipse cx="${r1(62 + g.dx)}" cy="54" rx="28" ry="20" fill="${P.cheek}" opacity="${r1(0.55 * (1 - 0.35 * g.p))}"/><path d="${curve([[-120, 84], [-40 + g.dx, 140], [40 + g.dx, 140], [120, 84], [120, 200], [-120, 200]])}" fill="${P.shade}" opacity=".28"/>` })}${g.earOnTop ? ears : ''}
${eye(g.exL, ey, 1.0, f.look, f.down, f.lid, P.skin, P.iris, g.L)}${eye(g.exR, ey, 1.0, f.look, f.down, f.lid, P.skin, P.iris, g.R)}
${frontNose(P, g, '#F3C7A9', 18, 48)}
${brow(g.exL - 2 * g.L, -74 + f.browY, f.browL, 36, P.hair[0], g.L)}${brow(g.exR + 2 * g.R, -74 + f.browY, f.browR, 36, P.hair[0], -g.R)}
${mouth(f.mouth, g.mouthX, 106, 1.15, P.lip, f.mouthTilt, f.mouthSy, g.mouthSx)}
${stache}
${card(curve([[-140 + (g.t < 0 ? 32 : 14) * g.p, -48], [-148 + (g.t < 0 ? 32 : 14) * g.p, -126], [-86, -198], [0, -212], [88, -198], [148 - (g.t > 0 ? 32 : 14) * g.p, -126], [140 - (g.t > 0 ? 32 : 14) * g.p, -48], [94, -108], [26, -138], [-24, -124], [-92, -108]]), P.hair[1], { inside: line('M-110 -100Q-40 -186 44 -176M-60 -132Q20 -164 106 -110', P.hair[2], 9) })}</g>`;
}

function headHelen(x, y, s, f) {
  f = { ...face0, ...f }; const P = HELEN, g = headGeom(f.turn, 48, 25), ey = -6;
  // Tall stiff Gibson-girl hair crown (narrow & tall, distinct from Clara's round bun and Beatrice's low chignon!)
  const crown = card(curve([[-76, -130], [-92, -210], [-42, -264], [42, -264], [92, -210], [76, -130], [0, -110]]), P.hair[1], { t: `translate(${r1(-g.s * 12 * g.p)} 0)`, inside: line('M-46 -170Q0 -238 46 -170M-26 -150Q0 -210 26 -150', P.hair[2], 8) });
  const backL = g.t < 0 ? 44 * g.p : 0, backR = g.t > 0 ? -44 * g.p : 0;  // hair on the face side is pulled in, for both directions
  const ears = `${earPiece(P, -1, g.earL, g.earPosL, g.earOnTop)}${earPiece(P, 1, g.earR, g.earPosR, g.earOnTop)}`;
  return `<g transform="translate(${r1(x)} ${r1(y)}) rotate(${f.tilt}) scale(${s})">
${crown}
${card(curve([[-114 + backL, 0], [-122 + backL, -82], [-86, -162], [0, -182], [86, -162], [122 + backR, -82], [114 + backR, 0]]), P.hair[0])}
${g.earOnTop ? '' : ears}${card(g.nosePts(0, 0), P.skin, { inside: `<path d="${curve([[-120, 82], [-40 + g.dx, 134], [40 + g.dx, 134], [120, 82], [120, 190], [-120, 190]])}" fill="${P.shade}" opacity=".28"/>` })}${g.earOnTop ? ears : ''}
${eye(g.exL, ey, .95, f.look, f.down, f.lid, P.skin, P.iris, g.L)}${eye(g.exR, ey, .95, f.look, f.down, f.lid, P.skin, P.iris, g.R)}
${frontNose(P, g, '#EBC4AA', 14, 48)}
${brow(g.exL - 2 * g.L, -68 + f.browY, f.browL, 33, P.hair[0], g.L)}${brow(g.exR + 2 * g.R, -68 + f.browY, f.browR, 33, P.hair[0], -g.R)}
${mouth(f.mouth, g.mouthX, 94, 1.08, P.lip, f.mouthTilt, f.mouthSy, g.mouthSx)}
${card(curve([[-116 + (g.t < 0 ? 32 : 14) * g.p, -44], [-120 + (g.t < 0 ? 32 : 14) * g.p, -108], [-64, -172], [0, -180], [64, -172], [120 - (g.t > 0 ? 32 : 14) * g.p, -108], [116 - (g.t > 0 ? 32 : 14) * g.p, -44], [64, -104], [0, -138], [-64, -104]]), P.hair[1], { inside: line('M-76 -110Q0 -158 76 -110', P.hair[2], 8) })}</g>`;
}

// Vera Moore (the veiled bride): warm rosy beauty, dark hair in front of ears, open sheer blue-white veil behind
function headBride(x, y, s, f) {
  f = { ...face0, ...f }; const P = BRIDE, g = headGeom(f.turn, 48, 24), ey = -6;
  const veilShift = clampV(f.veilSway || 0, -28, 28);
  const lidClamped = clampV(f.lid, 0, 1);
  const lidY = ey + (-38 + 74 * lidClamped) * 0.98;
  const lashOp = r1(1 - clampV((lidClamped - 0.58) / 0.36, 0, 1));
  const lashUp = 1 - lidClamped * 0.8;
  const lash = (cx, k, o) => (k <= 0.04 || lashOp <= 0.04) ? '' : line(
    `M${r1(cx + o * 26 * k)} ${r1(lidY + 4)}l${r1(o * 15)} ${r1(-11 * lashUp)}M${r1(cx + o * 29 * k)} ${r1(lidY + 12)}l${r1(o * 15)} ${r1(-4 * lashUp)}`,
    C.ink, 5, `opacity="${lashOp}"`
  );
  const crown = `<g transform="translate(${r1(-g.dx * .22)} -168)">
${card(curve([[-82, 14], [-58, -28], [0, -44], [58, -28], [82, 14], [44, 24], [-44, 24]]), '#FFFDF8', { edge: 3, thick: 2, shadow: 'tiny', inside: line('M-54 2Q0 -28 54 2', '#D9B26F', 5) })}
<path d="M-40 4L-24 -8M40 4L24 -8" stroke="#265C4B" stroke-width="5" stroke-linecap="round"/>
<circle cx="-48" cy="-4" r="12" fill="#FFFDF9" stroke="#C5D9EB" stroke-width="2.5"/><circle cx="0" cy="-22" r="15" fill="#FFFDF9" stroke="#C5D9EB" stroke-width="2.5"/><circle cx="48" cy="-4" r="12" fill="#FFFDF9" stroke="#C5D9EB" stroke-width="2.5"/>
<circle cx="-24" cy="-14" r="8.5" fill="#9E1D2C"/><circle cx="24" cy="-14" r="8.5" fill="#9E1D2C"/><circle cx="0" cy="-22" r="5.5" fill="#D9B26F"/></g>`;
  // Open sheer blue-white veil swept back from crown (clearly lighter than warm skin, never crossing over face or eyes)
  const backVeil = `<g opacity="0.90">${card(curve([[-132, -108], [-178 + veilShift, 70], [-162 + veilShift * 1.4, 250], [0 + veilShift * .7, 272], [162 + veilShift * 1.4, 250], [178 + veilShift, 70], [132, -108], [64, -176], [-64, -176]]), '#EEF7FF', { edge: 4, thick: 3, inside: line('M-136 -54Q-162 96 -140 242M136 -54Q162 96 140 242', '#BDD8F0', 6) + line('M-148 214Q0 246 148 214', '#C4DDF4', 5, 'stroke-dasharray="5 9"') })}</g>`;
  const sideVeilL = g.L > 0.12 ? `<path d="${curve([[-120, -118], [-160 + veilShift * .5, -10], [-164 + veilShift * .8, 144], [-132 + veilShift * .6, 186], [-122, 68], [-116, -54]])}" fill="#F2F9FF" stroke="#C4DDF4" stroke-width="3.5" opacity=".88"/>` : '';
  const sideVeilR = g.R > 0.12 ? `<path d="${curve([[120, -118], [160 + veilShift * .5, -10], [164 + veilShift * .8, 144], [132 + veilShift * .6, 186], [122, 68], [116, -54]])}" fill="#F2F9FF" stroke="#C4DDF4" stroke-width="3.5" opacity=".88"/>` : '';
  const backL = g.t < 0 ? 44 * g.p : 0, backR = g.t > 0 ? -44 * g.p : 0;  // hair on the face side is pulled in, for both directions
  const mouthEl = f.mouth === 'tinySmile'
    ? `<g transform="translate(${r1(g.mouthX)} 94) scale(${r3(0.95 * g.mouthSx)} 0.95)">${line('M-30 2Q0 16 30 -2', P.lip, 9)}${line('M-16 10Q0 16 16 9', P.lip, 4.5)}${line('M24 -5l10 -4', P.lip, 5.5)}</g>`
    : mouth(f.mouth, g.mouthX, 94, 0.98, P.lip, f.mouthTilt, f.mouthSy, g.mouthSx);
  // the closed veil: hangs from the crown over the whole face, one can only guess the eyes. veilDown 1 = closed, 0 = thrown back
  const vd = clampV(f.veilDown || 0, 0, 1), vb = mixV(-150, 214, vd), vm = mixV(-120, 90, vd);
  const faceVeil = vd > .02 ? `<g opacity=".8">${card(curve([[-96, -166], [-138, -60], [-150 + veilShift * .5, vm], [-122 + veilShift, vb - 14], [-40 + veilShift, vb + 12], [40 + veilShift, vb - 6], [122 + veilShift, vb + 8], [150 + veilShift * .5, vm], [138, -60], [96, -166], [0, -190]]), '#EAF3FC', { edge: 4, thick: 3, inside: line(`M-70 -150Q-104 0 ${r1(-84 + veilShift)} ${r1(vb)}M0 -170Q-8 20 ${r1(veilShift)} ${r1(vb)}M70 -150Q104 0 ${r1(84 + veilShift)} ${r1(vb)}`, '#C3D8EC', 6) + line(`M${r1(-140 + veilShift)} ${r1(vb - 26)}Q0 ${r1(vb - 2)} ${r1(140 + veilShift)} ${r1(vb - 26)}`, '#B9D2EA', 6, 'stroke-dasharray="4 11"') })}</g>` : '';
  // Dark hair waves sweeping clearly in front of the ears so they frame the face
  const lockL = g.t >= 0 || g.p < .5 ? card(curve([[-98, -114], [-124, -44], [-126, 48], [-102, 78], [-92, 16], [-86, -72]]), P.hair[1], { edge: 2.5, thick: 2, shadow: 'tiny', inside: line('M-114 -56Q-116 8 -106 58', P.hair[2], 6) }) : '';
  const lockR = g.t <= 0 || g.p < .5 ? card(curve([[98, -114], [124, -44], [126, 48], [102, 78], [92, 16], [86, -72]]), P.hair[1], { edge: 2.5, thick: 2, shadow: 'tiny', inside: line('M114 -56Q116 8 106 58', P.hair[2], 6) }) : '';
  const ears = `${earPiece(P, -1, g.earL, g.earPosL, g.earOnTop)}${earPiece(P, 1, g.earR, g.earPosR, g.earOnTop)}`;
  return `<g transform="translate(${r1(x)} ${r1(y)}) rotate(${f.tilt}) scale(${s})">
${f.plain ? '' : backVeil}
${card(curve([[-124 + backL, 28], [-134 + backL, -68], [-100, -152], [0, -180], [100, -152], [134 + backR, -68], [124 + backR, 28]]), P.hair[0])}
${g.earOnTop ? '' : ears}${card(g.nosePts(0, -2), P.skin, { inside: `<ellipse cx="${r1(-60 + g.dx)}" cy="54" rx="24" ry="16" fill="${P.cheek}" opacity="${r1(0.42 * (1 - 0.35 * g.p))}"/><ellipse cx="${r1(60 + g.dx)}" cy="54" rx="24" ry="16" fill="${P.cheek}" opacity="${r1(0.42 * (1 - 0.35 * g.p))}"/><path d="${curve([[-120, 82], [-40 + g.dx, 134], [40 + g.dx, 134], [120, 82], [120, 190], [-120, 190]])}" fill="${P.shade}" opacity=".24"/>` })}${g.earOnTop ? ears : ''}
${lockL}${lockR}
${eye(g.exL, ey, .98, f.look, f.down, f.lid, P.skin, P.iris, g.L)}${eye(g.exR, ey, .98, f.look, f.down, f.lid, P.skin, P.iris, g.R)}${lash(g.exL, g.L, -1)}${lash(g.exR, g.R, 1)}
${frontNose(P, g, '#FAE0D2', 13, 46)}
${brow(g.exL - 2 * g.L, -68 + f.browY, f.browL, 31, P.hair[0], g.L)}${brow(g.exR + 2 * g.R, -68 + f.browY, f.browR, 31, P.hair[0], -g.R)}
${mouthEl}
${card(curve([[-118 + (g.t < 0 ? 32 : 14) * g.p, -34], [-122 + (g.t < 0 ? 32 : 14) * g.p, -104], [-70, -168], [0, -180], [70, -168], [122 - (g.t > 0 ? 32 : 14) * g.p, -104], [118 - (g.t > 0 ? 32 : 14) * g.p, -34], [82, -96], [16, -138], [-16, -138], [-82, -96]]), P.hair[1], { inside: line('M-88 -88Q-38 -144 0 -148Q38 -144 88 -88', P.hair[2], 8) })}
${f.plain ? `<g filter="url(#tiny)"><path d="M70 -150Q104 -168 118 -132Q92 -122 70 -150Z" fill="#265C4B"/><circle cx="72" cy="-142" r="21" fill="#FFFDF5" stroke="#E3D2B6" stroke-width="3"/><circle cx="72" cy="-142" r="7" fill="#D9A441"/></g>` : sideVeilL + sideVeilR + faceVeil + crown}</g>`;
}

// ---------- bodies. 0,0 = neck. softer wrists with rounded cuff & skin wrist bridge ----------
function arm(sh, a, w, sleeve, cuff, P, s = 1, inside = '', extra = '') {
  if (!a) return '';
  const d = `M${sh[0]} ${sh[1]}Q${a.el[0]} ${a.el[1]} ${a.wr[0]} ${a.wr[1]}`;
  const k = Math.atan2(a.wr[1] - a.el[1], a.wr[0] - a.el[0]), u = [Math.cos(k), Math.sin(k)];
  const foreDeg = k * 180 / Math.PI + 90;
  let rot = a.rot ?? foreDeg;
  if (!a.freeRot && a.rot != null) {
    const diff = ((rot - foreDeg + 540) % 360) - 180;
    rot = foreDeg + clampV(diff, -58, 58);
  }
  // Tapered soft skin wrist bridge inside the cuff so hand never looks stiff or detached
  const wristBridge = tube([`M${r1(a.wr[0] - u[0] * 8)} ${r1(a.wr[1] - u[1] * 8)}L${r1(a.wr[0] + u[0] * 10)} ${r1(a.wr[1] + u[1] * 10)}`], Math.min(34, w * 0.62), P.skin, { shadow: 'tiny' });
  const h = a.hand === 'grip' ? gripHand(a.wr[0] + u[0] * 30, a.wr[1] + u[1] * 30, a.item, a.itemRot || 0, P.skin, P.shade, 1.02 * s, a.flip || 1) : hand(a.hand, a.wr[0] + u[0] * 4, a.wr[1] + u[1] * 4, rot, P.skin, P.shade, 1.02 * s, a.flip || 1);
  const c = [a.wr[0] - u[0] * 5, a.wr[1] - u[1] * 5];
  const cuffPts = [[-15, -0.96], [0, -1.04], [13, -0.96], [15, 0], [13, 0.96], [0, 1.04], [-15, 0.96], [-17, 0]].map(([m, n]) => [c[0] + u[0] * m - u[1] * n * (w / 2 + 6), c[1] + u[1] * m + u[0] * n * (w / 2 + 6)]);
  const sleeveEl = tube([d], w, sleeve, { inside });
  const cuffEl = card(curve(cuffPts, true, 0.45), cuff, { inside: line(`M${r1(c[0] + u[0] * 5 - u[1] * w)} ${r1(c[1] + u[1] * 5 + u[0] * w)}L${r1(c[0] + u[0] * 5 + u[1] * w)} ${r1(c[1] + u[1] * 5 - u[0] * w)}`, '#00000022', 4) });
  return a.hand === 'grip' ? sleeveEl + wristBridge + cuffEl + extra + h : wristBridge + h + extra + sleeveEl + cuffEl;
}

// Handheld brass oil lamp for Arthur Hale
function handLamp(x, y, rot = 0, s = 1, glow = 1) {
  return `<g data-thing="lantern" transform="translate(${r1(x)} ${r1(y)}) rotate(${rot}) scale(${s})">
${card('M-22 -90Q0 -132 22 -90', '#D9A441', { edge: 2, thick: 2, shadow: 'tiny' })}
${card('M-34 -88L34 -88L46 -56L-46 -56Z', '#B88228', { edge: 3, thick: 2 })}
${card('M-28 -56H28L24 14H-24Z', '#FFEBB0', { edge: 3, thick: 2, inside: `<ellipse cx="0" cy="-18" rx="14" ry="20" fill="#FFAE38" opacity="${r1(0.85 * glow)}"/><ellipse cx="0" cy="-14" rx="7" ry="12" fill="#FFFDF2"/>` })}
${card('M-36 14H36L46 44H-46Z', '#D9A441', { edge: 3, thick: 3 })}</g>`;
}

function arthur(x, y, s, p) {
  const b = p.lean || 0, P = ARTHUR, sL = [-108, 76], sR = [108, 76];
  const torso = curve([[-48, 16], [-118, 44], [-136, 114], [-116, 310], [-136, 510], [0, 530], [136, 510], [116, 310], [136, 114], [118, 44], [48, 16], [0, 32]], true, .8);
  const lapel = side => card(curve([[side * 12, 230], [side * 44, 72], [side * 96, 46], [side * 122, 114], [side * 74, 152], [side * 92, 174], [side * 24, 240]]), '#1F242C', { inside: line(`M${side * 22} 220L${side * 86} 70`, '#4C5666', 6) });
  // Arthur's hand lamp: ALWAYS held by its top handle as the item of a grip hand (left or right), hanging plumb below the fist.
  let armL = p.armL, armR = p.armR, lampSvg = '';
  if (p.lamp !== false) {
    const glow = p.lampGlow ?? 1;
    if (Array.isArray(p.lamp)) lampSvg = handLamp(p.lamp[0], p.lamp[1], -b * 0.5, 0.92, glow);
    else {
      const lampItem = heldLamp({ glow, s: 0.92, rot: -b - 90 });
      const useL = p.lamp === 'L' && armL;
      if (useL) armL = (armL.hand === 'grip' && armL.item) ? armL : { ...armL, hand: 'grip', item: lampItem, itemRot: 90, flip: 1 };
      else if (armR) armR = (armR.hand === 'grip' && armR.item) ? armR : { ...armR, hand: 'grip', item: lampItem, itemRot: 90, flip: -1 };
      else if (armL) armL = (armL.hand === 'grip' && armL.item) ? armL : { ...armL, hand: 'grip', item: lampItem, itemRot: 90, flip: 1 };
      else armR = { el: [188, 225], wr: [164, 150], hand: 'grip', item: lampItem, itemRot: 90, flip: -1 };
    }
  }
  const sq = p.squash || 1, sx = r3(s / sq), sy = r3(s * sq);
  const legsSvg = p.legs ? `${card('M-84 480L-92 672H-18L-12 496Z', '#242932', { edge: 4, thick: 4 })}${card('M12 496L18 672H92L84 480Z', '#242932', { edge: 4, thick: 4 })}${card('M-104 664H-12L-14 706Q-64 716 -116 698Z', '#171A20', { edge: 3, thick: 3 })}${card('M12 664H104L116 698Q64 716 14 706Z', '#171A20', { edge: 3, thick: 3 })}` : '';
  const swallowEl = p.swallow ? `<ellipse cx="0" cy="${r1(18 - Math.sin(p.swallow * Math.PI) * 14)}" rx="14" ry="8" fill="${P.shade}" opacity=".65"/>` : '';
  return `<g data-person="arthur" transform="translate(${x} ${y}) scale(${sx} ${sy}) rotate(${b} 0 460)">${p.back ? arm(sL, armL, 58, '#2F3640', '#FFF6E2', P) : ''}${legsSvg}
${card(torso, '#2F3640', { inside: `<path d="M-42 20L0 236L42 20Z" fill="#FFF6E2"/><path d="M-16 64L0 218L16 64L0 44Z" fill="#3E5C6E"/>${line('M-56 322Q-18 338 6 364', '#D9A441', 6)}<circle cx="8" cy="368" r="13" fill="#F2C14E" stroke="#8E6216" stroke-width="3"/>` })}
${card(poly([[-38, -32], [38, -32], [42, 40], [0, 60], [-42, 40]]), P.shade, { inside: swallowEl })}
${lapel(-1)}${lapel(1)}
${card(poly([[-46, 20], [-8, 52], [-42, 86], [-72, 48]]), '#FFF6E2')}${card(poly([[46, 20], [8, 52], [42, 86], [72, 48]]), '#FFF6E2')}
${headArthur(0, -172, 1, p.face)}${p.back ? '' : arm(sL, armL, 58, '#2F3640', '#FFF6E2', P)}${arm(sR, armR, 58, '#2F3640', '#FFF6E2', P)}${lampSvg}</g>`;
}

function owen(x, y, s, p) {
  const b = p.lean || 0, P = OWEN, sL = [-92, 74], sR = [92, 74];
  const torso = curve([[-46, 18], [-104, 42], [-122, 104], [-104, 300], [-104, 470], [0, 486], [104, 470], [104, 300], [122, 104], [104, 42], [46, 18], [0, 30]], true, .8);
  const vest = side => card(curve([[side * 6, 214], [side * 40, 84], [side * 62, 60], [side * 100, 84], [side * 104, 200], [side * 98, 420], [side * 60, 452], [side * 5, 420]], true, .7), '#C5452D', { inside: `<path d="M${side * 30} 300H${side * 84}V350H${side * 30}Z" fill="#00000022"/>` + line(`M${side * 30} 298H${side * 84}`, '#8E2D1F', 7) + line(`M${side * 16} 214L${side * 50} 66`, '#E0664A', 7) });
  const [wx, wy] = p.watch || [64, 326];
  const legsSvg = p.legs ? `${card('M-84 445L-92 670H-18L-12 465Z', '#3A2E2B', { edge: 4, thick: 4 })}${card('M12 465L18 670H92L84 445Z', '#3A2E2B', { edge: 4, thick: 4 })}${card('M-104 662H-12L-14 704Q-64 714 -116 696Z', '#1D181E', { edge: 3, thick: 3 })}${card('M12 662H104L116 696Q64 714 14 704Z', '#1D181E', { edge: 3, thick: 3 })}` : '';
  const pockets = p.pocketsOut ? `${card(curve([[-98, 290], [-146, 336], [-132, 396], [-86, 376]]), '#FFF9EA', { edge: 3, thick: 2, shadow: 'tiny' })}${card(curve([[98, 290], [146, 336], [132, 396], [86, 376]]), '#FFF9EA', { edge: 3, thick: 2, shadow: 'tiny' })}` : '';
  const watchEl = `${line(`M0 304Q${r1(wx * 0.52)} ${r1(Math.max(304, wy) + 32)} ${r1(wx)} ${r1(wy)}`, '#F2C14E', 6)}<g filter="url(#tiny)"><circle cx="${r1(wx)}" cy="${r1(wy + 4)}" r="19" fill="#F2C14E" stroke="#8E6216" stroke-width="2"/><circle cx="${r1(wx)}" cy="${r1(wy + 4)}" r="12" fill="#FFF7E6"/>${line(`M${r1(wx)} ${r1(wy + 4)}V${r1(wy - 4)}M${r1(wx)} ${r1(wy + 4)}H${r1(wx + 6)}`, C.ink, 3)}</g>`;
  return `<g data-person="owen" transform="translate(${x} ${y}) scale(${s}) rotate(${b} 0 460)">${p.back ? arm(sL, p.armL, 54, '#F3E6CB', '#D9C39A', P) : ''}${legsSvg}
${card(torso, '#F3E6CB', { inside: `<path d="M-150 0H-70V500H-150Z" fill="#00000018"/>` })}${pockets}${card(poly([[-36, -30], [36, -30], [40, 42], [0, 62], [-40, 42]]), P.shade)}
${vest(-1)}${vest(1)}${[250, 304, 358].map(q => `<g filter="url(#tiny)"><circle cx="0" cy="${q}" r="10" fill="#F2C14E"/><circle cx="-2" cy="${q - 3}" r="4" fill="#FFE9A8"/></g>`).join('')}
${p.watch ? '' : watchEl}
${card(poly([[-44, 24], [-6, 52], [-38, 92], [-72, 54]]), '#FFF6E2')}${card(poly([[44, 24], [6, 52], [38, 92], [72, 54]]), '#FFF6E2')}
${card(curve([[-6, 62], [-50, 40], [-52, 92], [-6, 74]], true, .5), '#1F4E5A')}${card(curve([[6, 62], [50, 40], [52, 92], [6, 74]], true, .5), '#1F4E5A')}<circle cx="0" cy="68" r="12" fill="#2F7280"/>
${headOwen(0, -168, 1, p.face)}${p.back ? '' : arm(sL, p.armL, 54, '#F3E6CB', '#D9C39A', P)}${arm(sR, p.armR, 54, '#F3E6CB', '#D9C39A', P)}${p.watch ? watchEl : ''}</g>`;
}

function clara(x, y, s, p) {
  const P = CLARA, sL = [-98, 84], sR = [98, 84];
  const torso = curve([[-40, 20], [-108, 48], [-126, 120], [-88, 260], [-112, 400], [-140, 500], [0, 520], [140, 500], [112, 400], [88, 260], [126, 120], [108, 48], [40, 20], [0, 32]], true, .8);
  const shawl = side => card(curve([[side * 34, 26], [side * 104, 34], [side * 150, 110], [side * 140, 214], [side * 92, 196], [side * 40, 250], [side * -6, 296], [side * -10, 236], [side * 34, 140]], true, .7), side < 0 ? '#7D2F52' : '#8E3A60', { inside: line(`M${side * 40} 66Q${side * 110} 90 ${side * 118} 190M${side * 34} 120Q${side * 70} 150 ${side * 50} 220`, '#B25C82', 6) + line(`M${side * 146} 120L${side * 138} 210`, '#F2C14E', 8, 'stroke-dasharray="2 15"') });
  const armR = (p.handkerchief && p.armR && !(p.armR.hand === 'grip' && p.armR.item))
    ? { ...p.armR, hand: 'grip', item: heldHanky({ s: 0.92 }), itemRot: -(p.lean || 0) - 10, flip: -1 }
    : p.armR;
  return `<g data-person="clara" transform="translate(${x} ${y}) scale(${s}) rotate(${p.lean || 0} 0 460)">${p.back ? arm(sR, armR, 56, '#DDA02B', '#FFF1D0', P) : ''}
${card(torso, '#DDA02B', { inside: line('M-40 290Q-50 400 -74 510M40 290Q50 400 74 510M0 300V520', '#B67A17', 7) + `<path d="M-160 246Q0 276 160 246V278Q0 306 -160 278Z" fill="#7A4A1E"/>` })}
${card(poly([[-33, -40], [33, -40], [36, 40], [0, 56], [-36, 40]]), P.shade)}${card(curve([[-40, 0], [0, 12], [40, 0], [52, 44], [0, 66], [-52, 44]], true, .6), '#FFF1D0', { inside: line('M-30 16v30M-12 20v32M12 20v32M30 16v30', '#D9BE8C', 4) })}
${shawl(-1)}${shawl(1)}<g filter="url(#tiny)"><ellipse cx="0" cy="118" rx="25" ry="29" fill="#F2C14E"/><ellipse cx="0" cy="118" rx="16" ry="20" fill="#2F8F86"/><ellipse cx="-5" cy="110" rx="5" ry="6" fill="#BFEDE4"/></g>
${headClara(0, -160, 1, p.face)}${arm(sL, p.armL, 56, '#DDA02B', '#FFF1D0', P)}${p.back ? '' : arm(sR, armR, 56, '#DDA02B', '#FFF1D0', P)}</g>`;
}

function beatrice(x, y, s, p) {
  const P = BEATRICE, sL = [-94, 78], sR = [94, 78];
  const torso = curve([[-42, 20], [-104, 48], [-116, 120], [-74, 240], [-152, 360], [-138, 495], [0, 508], [138, 495], [152, 360], [74, 240], [116, 120], [104, 48], [42, 20], [0, 32]], true, .75);
  return `<g data-person="beatrice" transform="translate(${x} ${y}) scale(${s}) rotate(${p.lean || 0} 0 460)">${p.back ? arm(sR, p.armR, 50, '#1E6B52', '#FFF9EA', P) : ''}
${card(torso, '#1E6B52', { inside: line('M0 60V490M-74 240Q0 264 74 240', '#134937', 7) + '<path d="M-80 28L120 286L86 306L-110 46Z" fill="#8F5238"/>' })}
${card(poly([[-33, -38], [33, -38], [36, 36], [0, 54], [-36, 36]]), P.shade)}
${card(curve([[-52, -2], [0, 14], [52, -2], [74, 42], [0, 74], [-74, 42]], true, .55), '#FFF9EA', { inside: line('M-40 16v32M-16 20v36M16 20v36M40 16v32', '#D9CBB0', 4) })}
${card(curve([[88, 250], [176, 260], [172, 368], [82, 360]]), '#8F5238', { edge: 3, thick: 3, inside: '<rect x="118" y="294" width="20" height="24" rx="4" fill="#D9A441"/>' })}
${headBeatrice(0, -160, 1, p.face)}${arm(sL, p.armL, 50, '#1E6B52', '#FFF9EA', P)}${p.back ? '' : arm(sR, p.armR, 50, '#1E6B52', '#FFF9EA', P)}</g>`;
}

function theo(x, y, s, p) {
  const P = THEO, sL = [-102, 74], sR = [102, 74];
  const torso = curve([[-46, 16], [-116, 32], [-126, 108], [-96, 300], [-102, 480], [0, 496], [102, 480], [96, 300], [126, 108], [116, 32], [46, 16], [0, 30]], true, .7);
  // Sharp peaked high lapels extending past shoulders for unmistakable spiky shadow silhouette!
  const lapel = side => card(poly([[side * 10, 214], [side * 50, 44], [side * 158, -14], [side * 138, 108], [side * 66, 134], [side * 86, 160]]), '#A62639', { inside: line(`M${side * 22} 190L${side * 132} 12`, '#D95668', 6) });
  const ring = (p.armR && p.armR.hand !== 'fist') ? `<circle cx="${r1(p.armR.wr[0] + 10)}" cy="${r1(p.armR.wr[1] - 28)}" r="8" fill="#F2C14E" stroke="#8E6216" stroke-width="2"/>` : '';
  const flower = p.flower ? `<g transform="translate(-76 106)" filter="url(#tiny)"><path d="M-8 10L-20 26M8 10L20 24" stroke="#2D6A4F" stroke-width="8" stroke-linecap="round"/><circle cx="0" cy="0" r="20" fill="#FFFDF5" stroke="#D9CBB0" stroke-width="3"/><circle cx="-12" cy="-7" r="11" fill="#FFF9EA"/><circle cx="12" cy="-7" r="11" fill="#FFF9EA"/><circle cx="0" cy="11" r="11" fill="#FFF9EA"/><circle cx="0" cy="0" r="7" fill="#D9A441"/></g>` : '';
  const sq = p.squash || 1, sx = r3(s / sq), sy = r3(s * sq);
  const wp = p.walkPhase != null ? Math.sin(p.walkPhase) : 0;
  const legsSvg = p.legs ? `${card(`M-82 448L${r1(-86 + wp * 44)} 668H${r1(-16 + wp * 44)}L-12 465Z`, '#241B23', { edge: 4, thick: 4 })}${card(`M12 465L${r1(16 - wp * 44)} 668H${r1(86 - wp * 44)}L82 448Z`, '#241B23', { edge: 4, thick: 4 })}${card(`M${r1(-96 + wp * 44)} 660H${r1(-10 + wp * 44)}L${r1(-8 + wp * 44)} 702Q${r1(-54 + wp * 44)} 712 ${r1(-108 + wp * 44)} 694Z`, '#151015', { edge: 3, thick: 3 })}${card(`M${r1(10 - wp * 44)} 660H${r1(96 - wp * 44)}L${r1(108 - wp * 44)} 694Q${r1(54 - wp * 44)} 712 ${r1(8 - wp * 44)} 702Z`, '#151015', { edge: 3, thick: 3 })}` : '';
  return `<g data-person="theo" transform="translate(${x} ${y}) scale(${sx} ${sy}) rotate(${p.lean || 0} 0 460)">${p.back ? arm(sL, p.armL, 52, '#2A2029', '#FFF6E2', P) : ''}${legsSvg}
${card(torso, '#2A2029', { inside: '<path d="M-38 24L0 220L38 24Z" fill="#FFF6E2"/><path d="M-54 200L0 218L54 200L66 470H-66Z" fill="#A62639"/>' })}
${card(poly([[-36, -30], [36, -30], [38, 38], [0, 58], [-38, 38]]), P.shade)}
${lapel(-1)}${lapel(1)}${flower}
${headTheo(0, -168, 1, p.face)}${p.back ? '' : arm(sL, p.armL, 52, '#2A2029', '#FFF6E2', P)}${arm(sR, p.armR, 52, '#2A2029', '#FFF6E2', P, 1, '', ring)}</g>`;
}

function bride(x, y, s, p) {
  const P = BRIDE, sL = [-94, 78], sR = [94, 78], vs = clampV(p.veilSway || 0, -28, 28), DR = p.plain ? '#2F7A5F' : '#FFFDF7';
  const wp = p.walkPhase != null ? Math.sin(p.walkPhase) : 0;
  const torso = curve([[-40, 20], [-102, 48], [-112, 118], [-52, 236], [-174, 416], [-156, 514], [0, 530], [156, 514], [174, 416], [52, 236], [112, 118], [102, 48], [40, 20], [0, 32]], true, .75);
  const backVeil = `<g opacity="0.90">${card(curve([[-90, 0], [-196 + vs, 170], [-232 + vs * 1.5, 446], [0 + vs * .9, 474], [232 + vs * 1.5, 446], [196 + vs, 170], [90, 0]]), '#EEF7FF', { edge: 4, thick: 4, inside: line('M-142 80Q-184 260 -168 434M142 80Q184 260 168 434', '#BDD8F0', 6) + line('M-190 416Q0 456 190 416', '#C4DDF4', 5, 'stroke-dasharray="6 10"') })}</g>`;
  const shoesSvg = p.legs ? `${card(`M${r1(-52 + wp * 34)} 504L${r1(-18 + wp * 34)} 504L${r1(-16 + wp * 34)} 556Q${r1(-40 + wp * 34)} 564 ${r1(-66 + wp * 34)} 552Z`, '#FFFDF7', { edge: 3, thick: 3 })}${card(`M${r1(18 - wp * 34)} 504L${r1(52 - wp * 34)} 504L${r1(66 - wp * 34)} 552Q${r1(40 - wp * 34)} 564 ${r1(16 - wp * 34)} 556Z`, '#FFFDF7', { edge: 3, thick: 3 })}` : '';
  const ribbon = `<g filter="url(#tiny)"><path d="M-58 228Q0 250 58 228L62 254Q0 278 -62 254Z" fill="#9E1D2C" stroke="#6E111C" stroke-width="3"/><path d="M-24 252L-54 342L-30 348L-12 262Z" fill="#8A1725"/><path d="M-10 254L6 346L26 336L4 254Z" fill="#9E1D2C"/><ellipse cx="-30" cy="242" rx="18" ry="11" transform="rotate(-18 -30 242)" fill="#B52334" stroke="#6E111C" stroke-width="2.5"/><ellipse cx="-4" cy="242" rx="18" ry="11" transform="rotate(16 -4 242)" fill="#B52334" stroke="#6E111C" stroke-width="2.5"/><circle cx="-17" cy="244" r="8" fill="#7D1420"/></g>`;
  const bouq = p.bouquet ? `<g transform="translate(${p.armL ? r1(p.armL.wr[0] + 6) : -76} ${p.armL ? r1(p.armL.wr[1] - 32) : 285})" filter="url(#tiny)"><path d="M-38 -10L0 62L38 -10Z" fill="#235340"/><path d="M-24 26L0 74L24 26" fill="#9E1D2C" stroke="#6E111C" stroke-width="3"/><circle cx="-26" cy="-22" r="18" fill="#FFFDF5" stroke="#DFD0B5" stroke-width="2"/><circle cx="26" cy="-22" r="18" fill="#FFFDF5" stroke="#DFD0B5" stroke-width="2"/><circle cx="0" cy="-36" r="20" fill="#9E1D2C"/><circle cx="-10" cy="-12" r="16" fill="#B52334"/><circle cx="12" cy="-10" r="15" fill="#FFF9EA"/></g>` : '';
  const sq = p.squash || 1, sx = r3(s / sq), sy = r3(s * sq);
  return `<g data-person="bride" transform="translate(${x} ${y}) scale(${sx} ${sy}) rotate(${p.lean || 0} 0 460)">${p.plain ? '' : backVeil}${shoesSvg}${p.back ? arm(sR, p.armR, 48, DR, DR, P) : ''}
${card(torso, DR, { inside: line('M0 70V520M-56 238Q0 260 56 238', p.plain ? '#22513F' : '#E2D8CB', 7) + line('M-126 390Q-80 450 -106 514M126 390Q80 450 106 514', p.plain ? '#22513F' : '#E6DDD1', 6) })}
${ribbon}
${card(poly([[-33, -38], [33, -38], [36, 36], [0, 54], [-36, 36]]), P.shade)}
${card(curve([[-52, -2], [0, 14], [52, -2], [74, 42], [0, 74], [-74, 42]], true, .55), '#FFFDF9', { inside: line('M-40 16v32M-16 20v36M16 20v36M40 16v32', '#DFD5C7', 4) })}
${p.jewels ? `<g filter="url(#tiny)">${[...Array(9)].map((_, i) => `<circle cx="${-60 + i * 15}" cy="${r1(52 + 34 * Math.sin(i / 8 * Math.PI))}" r="9" fill="#FFF7E2" stroke="#C9953C" stroke-width="3"/>`).join('')}<path d="M0 92L20 114L0 142L-20 114Z" fill="#C0283A" stroke="#E0A63A" stroke-width="5"/></g>` : ''}${headBride(0, -160, 1, { ...p.face, veilSway: vs, plain: p.plain, veilDown: p.veilDown })}${arm(sL, p.armL, 48, DR, DR, P)}${p.back ? '' : arm(sR, p.armR, 48, DR, DR, P)}${bouq}</g>`;
}

function felix(x, y, s, p) {
  const P = FELIX, sL = [-108, 82], sR = [108, 82];
  // Broad dramatic actor's capelet flaring far out over shoulders — unmistakable wide shadow!
  const cape = card(curve([[-60, 22], [-198, 56], [-224, 240], [-134, 266], [-40, 214], [40, 214], [134, 266], [224, 240], [198, 56], [60, 22]]), '#2C2972', { inside: line('M-182 90L-198 232M182 90L198 232', '#5A58C4', 8) });
  const torso = curve([[-46, 18], [-112, 46], [-126, 120], [-108, 310], [-114, 486], [0, 502], [114, 486], [108, 310], [126, 120], [112, 46], [46, 18]], true, .8);
  return `<g data-person="felix" transform="translate(${x} ${y}) scale(${s}) rotate(${p.lean || 0} 0 460)">
${cape}
${p.back ? arm(sL, p.armL, 56, '#3F3D9E', '#FFF6E2', P) : ''}
${card(torso, '#3F3D9E', { inside: line('M0 140V490', '#252363', 7) + '<circle cx="0" cy="210" r="10" fill="#F2C14E"/><circle cx="0" cy="276" r="10" fill="#F2C14E"/>' })}
${card(poly([[-36, -30], [36, -30], [40, 42], [0, 62], [-40, 42]]), P.shade)}
${card(curve([[-48, 22], [0, 36], [48, 22], [68, 92], [14, 152], [-14, 152], [-68, 92]], true, .6), '#FFF6E2', { inside: line('M-14 54V136M14 54V136', '#D9CBB0', 5) })}
<circle cx="-54" cy="48" r="14" fill="#F2C14E"/><circle cx="54" cy="48" r="14" fill="#F2C14E"/>
${headFelix(0, -170, 1, p.face)}${p.back ? '' : arm(sL, p.armL, 56, '#3F3D9E', '#FFF6E2', P)}${arm(sR, p.armR, 56, '#3F3D9E', '#FFF6E2', P)}</g>`;
}

function helen(x, y, s, p) {
  const P = HELEN, sL = [-88, 76], sR = [88, 76];
  const torso = curve([[-36, 16], [-94, 42], [-104, 120], [-70, 260], [-88, 410], [-104, 514], [0, 526], [104, 514], [88, 410], [70, 260], [104, 120], [94, 42], [36, 16]], true, .75);
  // Heavy brass key ring hanging visibly at her hip
  const keys = `<g transform="translate(86 300)" filter="url(#tiny)"><circle cx="0" cy="0" r="24" fill="none" stroke="#D9A441" stroke-width="7"/>${[-12, 0, 14].map((dx, i) => `<path d="M${dx} 18v44l8 6M${dx} 48h8" stroke="#D9A441" stroke-width="6" stroke-linecap="round" fill="none" transform="rotate(${(i - 1) * 14} ${dx} 18)"/>`).join('')}</g>`;
  const legsSvg = p.legs ? `${card('M-94 490L-114 668H114L94 490Z', '#5A204E', { edge: 4, thick: 4, inside: line('M-40 500L-50 662M0 500V662M40 500L50 662', '#3F1436', 6) })}${card('M-64 660H-14L-16 698Q-44 706 -76 690Z', '#1B141A', { edge: 3, thick: 3 })}${card('M14 660H64L76 690Q44 706 16 698Z', '#1B141A', { edge: 3, thick: 3 })}` : '';
  return `<g data-person="helen" transform="translate(${x} ${y}) scale(${s}) rotate(${p.lean || 0} 0 460)">${p.back ? arm(sR, p.armR, 48, '#7A2E6A', '#FFF6E2', P) : ''}${legsSvg}
${card(torso, '#7A2E6A', { inside: line('M0 50V515', '#4E1A43', 7) + [120, 170, 220, 270].map(q => `<circle cx="0" cy="${q}" r="8" fill="#2A1B22"/>`).join('') })}
${card(poly([[-30, -40], [30, -40], [32, 34], [0, 52], [-32, 34]]), '#FFF6E2', { inside: line('M-22 -24V24M0 -24V34M22 -24V24', '#D9CBB0', 4) })}
${keys}
${headHelen(0, -166, 1, p.face)}${arm(sL, p.armL, 48, '#7A2E6A', '#FFF6E2', P)}${p.back ? '' : arm(sR, p.armR, 48, '#7A2E6A', '#FFF6E2', P)}</g>`;
}

function barnaby(x, y, s, p = {}) {
  const look = p.look || 0, down = p.down || 0, lid = p.lid || 0, tailWag = p.tail || 0, tilt = p.tilt || 0;
  const tailD = curve([[20, 78], [72, 84], [108 + tailWag * 20, 34 - tailWag * 16], [96 + tailWag * 28, -22 - tailWag * 10]]);
  const body = curve([[-46, 86], [-56, 20], [-30, -34], [26, -34], [54, 24], [48, 86]]);
  const head = curve([[-48, -32], [-56, -86], [-44, -124], [-18, -86], [18, -86], [44, -124], [56, -86], [48, -32], [0, -16]]);
  if (p.behind) {
    // Seen from behind looking up into the room: striped back, pointed ears, subtle cheek/eye peek when turning up
    const peek = clampV(look, -1, 1);
    const eyePeek = Math.abs(peek) > 0.25 ? `<ellipse cx="${r1(peek * 36)}" cy="-54" rx="7" ry="10" fill="${BARNABY.eye}"/><ellipse cx="${r1(peek * 38)}" cy="-54" rx="3" ry="6" fill="${C.ink}"/>` : '';
    return `<g transform="translate(${r1(x)} ${r1(y)}) scale(${s})">
${card(body, BARNABY.fur, { inside: line('M-26 -10Q0 -4 26 -10M-34 24Q0 30 34 24M-30 56Q0 62 30 56', BARNABY.dark, 7) })}
<g transform="translate(0 -12) rotate(${tilt})">${card(head, BARNABY.fur, { inside: line('M-22 -84L-8 -66M22 -84L8 -66M0 -84V-56', BARNABY.dark, 6) })}
${eyePeek}${line(`M${r1(peek * 26)} -36L${r1(peek * 64)} -42M${r1(peek * 26)} -30L${r1(peek * 66)} -28`, '#FFF7E6', 3)}</g>
${tube([tailD], 22, BARNABY.fur, { inside: line(tailD, BARNABY.dark, 8) })}</g>`;
  }
  const cEye = (cx) => {
    const q = -64 + 28 * lid, id = 'ce' + (++uid);
    return `<g transform="translate(${cx} -54)"><clipPath id="${id}"><ellipse rx="11" ry="13"/></clipPath><ellipse rx="11" ry="13" fill="${BARNABY.eye}"/><g clip-path="url(#${id})"><ellipse cx="${look * 5}" cy="${down * 5}" rx="4" ry="9" fill="${C.ink}"/><rect x="-14" y="-20" width="28" height="${r1(q + 20)}" fill="${BARNABY.fur}"/></g></g>`;
  };
  return `<g transform="translate(${r1(x)} ${r1(y)}) scale(${s})">
${tube([tailD], 22, BARNABY.fur, { inside: line(tailD, BARNABY.dark, 8) })}
${card(body, BARNABY.fur, { inside: `<ellipse cx="0" cy="30" rx="22" ry="44" fill="${BARNABY.cream}"/>` })}
<g transform="translate(0 -12) rotate(${tilt})">${card(head, BARNABY.fur, { inside: line('M-24 -78L-10 -66M24 -78L10 -66M0 -84V-68', BARNABY.dark, 5) })}
${cEye(-20)}${cEye(20)}
<path d="M-7 -38L7 -38L0 -29Z" fill="${BARNABY.nose}"/>
${line('M-26 -34L-62 -40M-26 -28L-64 -26M26 -34L62 -40M26 -28L64 -26', '#FFF7E6', 3)}</g></g>`;
}

// ---------- reusable pose & inventory library (Brief 15) ----------
const POSES = {
  arthur: {
    rest: { lean: 0, face: { turn: 0.25, look: 0.2, lid: 0.08 }, armL: { el: [-176, 230], wr: [-96, 330], hand: 'fist', rot: 65 }, armR: { el: [188, 225], wr: [164, 150], hand: 'hold', rot: 14, flip: -1 } },
    talk: { lean: 3, face: { turn: 0.2, look: 0.35, browL: -8, browR: 8, browY: -4, mouth: 'small' }, armL: { el: [-186, 210], wr: [-144, 120], hand: 'palm', rot: -18 }, armR: { el: [192, 215], wr: [174, 125], hand: 'hold', rot: 10, flip: -1 } },
    shock: { lean: -4, face: { turn: 0.15, browL: -18, browR: 18, browY: -12, lid: 0.0, mouth: 'round' }, armL: { el: [-200, 185], wr: [-175, 80], hand: 'open', rot: -20 }, armR: { el: [195, 200], wr: [180, 105], hand: 'hold', rot: 8, flip: -1 } },
    point: { lean: 5, face: { turn: 0.35, look: 0.6, browL: 16, browR: -16, browY: 8, mouth: 'teeth' }, armL: { el: [-195, 205], wr: [-210, 95], hand: 'point', rot: -28 }, armR: { el: [188, 225], wr: [164, 150], hand: 'hold', rot: 14, flip: -1 } },
    personal: { lean: 2, face: { turn: -0.1, look: -0.2, browL: -12, browR: 12, mouth: 'tight' }, armL: { el: [-176, 230], wr: [-96, 330], hand: 'fist', rot: 65 }, armR: { el: [204, 195], wr: [192, 92], hand: 'hold', rot: 6, flip: -1 } }
  },
  owen: {
    rest: { lean: -1, face: { turn: 0.25, look: 0.4, lid: 0.08 }, armL: { el: [-180, 230], wr: [-110, 340], hand: 'fist', rot: 70 }, armR: { el: [180, 230], wr: [110, 340], hand: 'fist', rot: -70, flip: -1 } },
    talk: { lean: 2, face: { turn: 0.3, look: 0.5, browL: -14, browR: 14, mouth: 'small' }, armL: { el: [-186, 225], wr: [-168, 125], hand: 'open', rot: -15 }, armR: { el: [180, 230], wr: [110, 340], hand: 'fist', rot: -70, flip: -1 } },
    shock: { lean: -4, face: { turn: 0.15, browL: -22, browR: 22, browY: -12, lid: 0.0, mouth: 'wide' }, armL: { el: [-190, 210], wr: [-178, 96], hand: 'open', rot: -18 }, armR: { el: [190, 210], wr: [178, 96], hand: 'open', rot: 18, flip: -1 } },
    point: { lean: 5, face: { turn: 0.45, look: 0.8, browL: 18, browR: -18, browY: 10, mouth: 'teeth' }, armL: { el: [-165, 240], wr: [-110, 385], hand: 'fist', rot: 80 }, armR: { el: [204, 210], wr: [174, 108], hand: 'point', rot: -8, flip: -1 } },
    personal: { lean: -2, face: { turn: 0.25, look: 0.6, browL: -18, browR: 18, browY: -8, mouth: 'tight' }, armL: { el: [-202, 16], wr: [-148, -145], hand: 'open', rot: -22 }, armR: { el: [180, 230], wr: [110, 340], hand: 'fist', rot: -70, flip: -1 } }
  },
  clara: {
    rest: { lean: 0, face: { turn: -0.35, look: -0.5, lid: 0.12 }, armL: { el: [-185, 220], wr: [-75, 330], hand: 'fist', rot: 72 }, armR: { el: [185, 225], wr: [75, 335], hand: 'fist', rot: -70, flip: -1 } },
    talk: { lean: -2, face: { turn: -0.35, look: -0.6, browL: -12, browR: 12, mouth: 'small' }, armL: { el: [-195, 165], wr: [-55, 130], hand: 'chest', rot: 60 }, armR: { el: [215, 175], wr: [175, 125], hand: 'palm', rot: 12, flip: -1 } },
    shock: { lean: 4, face: { turn: -0.2, browL: -18, browR: 18, browY: -10, lid: 0.0, mouth: 'round' }, armL: { el: [-195, 160], wr: [-45, 118], hand: 'chest', rot: 54 }, armR: { el: [205, 175], wr: [168, 100], hand: 'open', rot: 16, flip: -1 } },
    point: { lean: -5, face: { turn: -0.4, look: -0.4, browL: 10, browR: -10, mouth: 'teeth' }, armL: { el: [-185, 185], wr: [-75, 170], hand: 'chest', rot: 64 }, armR: { el: [195, 205], wr: [115, 265], hand: 'point', rot: 232, flip: -1 } },
    personal: { lean: 2, face: { turn: -0.55, look: -0.85, browL: -12, browR: 14, lid: 0.04, mouth: 'tight' }, armL: { el: [-195, 160], wr: [-26, 116], hand: 'chest', rot: 50 }, armR: { el: [196, 220], wr: [118, 298], hand: 'fist', rot: -40, flip: -1 } }
  },
  beatrice: {
    rest: { lean: 0, face: { turn: -0.2, look: -0.3, lid: 0.1 }, armL: { el: [-176, 220], wr: [-70, 325], hand: 'hold', rot: 66 }, armR: { el: [176, 220], wr: [70, 325], hand: 'fist', rot: -66, flip: -1 } },
    talk: { lean: -2, face: { turn: -0.25, look: -0.4, browL: -8, browR: 8, mouth: 'small' }, armL: { el: [-185, 195], wr: [-110, 145], hand: 'palm', rot: 20 }, armR: { el: [176, 220], wr: [70, 325], hand: 'fist', rot: -66, flip: -1 } },
    shock: { lean: 3, face: { turn: -0.1, browL: -16, browR: 16, browY: -10, lid: 0.0, mouth: 'round' }, armL: { el: [-190, 185], wr: [-155, 115], hand: 'open', rot: -15 }, armR: { el: [190, 185], wr: [155, 115], hand: 'open', rot: 15, flip: -1 } },
    point: { lean: -4, face: { turn: -0.35, browL: 14, browR: -14, mouth: 'teeth' }, armL: { el: [-195, 190], wr: [-185, 100], hand: 'point', rot: -22 }, armR: { el: [176, 220], wr: [70, 325], hand: 'fist', rot: -66, flip: -1 } },
    personal: { lean: -1, face: { turn: 0.15, look: 0.4, lid: 0.18, mouth: 'tight' }, armL: { el: [-180, 155], wr: [-52, 46], hand: 'open', rot: 45 }, armR: { el: [176, 220], wr: [70, 325], hand: 'fist', rot: -66, flip: -1 } }
  },
  theo: {
    rest: { lean: 1, face: { turn: 0.3, look: 0.4, lid: 0.1 }, armL: { el: [-182, 225], wr: [-96, 330], hand: 'fist', rot: 70 }, armR: { el: [182, 225], wr: [96, 330], hand: 'fist', rot: -70, flip: -1 } },
    talk: { lean: 3, face: { turn: 0.35, look: 0.55, browL: 12, browR: -12, mouth: 'small' }, armL: { el: [-182, 225], wr: [-96, 330], hand: 'fist', rot: 70 }, armR: { el: [204, 190], wr: [175, 100], hand: 'open', rot: -10, flip: -1 } },
    shock: { lean: -5, face: { turn: 0.1, browL: -20, browR: 20, browY: -12, lid: 0.0, mouth: 'wide' }, armL: { el: [-202, 185], wr: [-182, 85], hand: 'open', rot: -18 }, armR: { el: [202, 185], wr: [182, 85], hand: 'open', rot: 18, flip: -1 } },
    point: { lean: 6, face: { turn: 0.48, look: 0.8, browL: 22, browR: -22, browY: 12, mouth: 'wide' }, armL: { el: [-182, 225], wr: [-96, 330], hand: 'fist', rot: 70 }, armR: { el: [215, 175], wr: [220, 75], hand: 'point', rot: 6, flip: -1 } },
    personal: { lean: -2, face: { turn: -0.25, look: -0.6, browL: 8, browR: -8, mouth: 'tight' }, armL: { el: [-190, 145], wr: [-92, 65], hand: 'hold', rot: 40 }, armR: { el: [182, 225], wr: [96, 330], hand: 'fist', rot: -70, flip: -1 } }
  },
  felix: {
    rest: { lean: -1, face: { turn: -0.25, look: -0.3, lid: 0.14 }, armL: { el: [-192, 230], wr: [-100, 325], hand: 'fist', rot: 70 }, armR: { el: [192, 230], wr: [100, 325], hand: 'fist', rot: -70, flip: -1 } },
    talk: { lean: 2, face: { turn: -0.2, look: -0.4, browL: -12, browR: 12, mouth: 'round' }, armL: { el: [-204, 190], wr: [-185, 105], hand: 'palm', rot: -18 }, armR: { el: [192, 230], wr: [100, 325], hand: 'fist', rot: -70, flip: -1 } },
    shock: { lean: -6, face: { turn: 0.0, browL: -24, browR: 24, browY: -14, lid: 0.0, mouth: 'wide' }, armL: { el: [-210, 170], wr: [-190, 68], hand: 'open', rot: -22 }, armR: { el: [210, 170], wr: [190, 68], hand: 'open', rot: 22, flip: -1 } },
    point: { lean: 4, face: { turn: -0.45, look: -0.7, browL: 16, browR: -16, mouth: 'teeth' }, armL: { el: [-205, 175], wr: [-210, 75], hand: 'point', rot: -18 }, armR: { el: [192, 230], wr: [100, 325], hand: 'fist', rot: -70, flip: -1 } },
    personal: { lean: 5, face: { turn: 0.25, look: 0.4, lid: 0.25, mouth: 'smile' }, armL: { el: [-195, 170], wr: [-64, 130], hand: 'chest', rot: 56 }, armR: { el: [215, 200], wr: [220, 145], hand: 'palm', rot: 35, flip: -1 } }
  },
  helen: {
    rest: { lean: 0, face: { turn: 0.2, look: 0.3, lid: 0.14 }, armL: { el: [-168, 225], wr: [-68, 320], hand: 'fist', rot: 68 }, armR: { el: [168, 225], wr: [68, 320], hand: 'hold', rot: -68, flip: -1 } },
    talk: { lean: 2, face: { turn: 0.25, look: 0.4, browL: 10, browR: -10, mouth: 'small' }, armL: { el: [-184, 195], wr: [-140, 125], hand: 'open', rot: 14 }, armR: { el: [168, 225], wr: [68, 320], hand: 'hold', rot: -68, flip: -1 } },
    shock: { lean: -3, face: { turn: 0.1, browL: -18, browR: 18, browY: -10, lid: 0.0, mouth: 'round' }, armL: { el: [-188, 175], wr: [-162, 100], hand: 'open', rot: -14 }, armR: { el: [188, 175], wr: [162, 100], hand: 'open', rot: 14, flip: -1 } },
    point: { lean: 4, face: { turn: 0.4, look: 0.7, browL: 18, browR: -18, mouth: 'teeth' }, armL: { el: [-192, 185], wr: [-185, 88], hand: 'point', rot: -16 }, armR: { el: [168, 225], wr: [68, 320], hand: 'hold', rot: -68, flip: -1 } },
    personal: { lean: 1, face: { turn: -0.25, look: -0.6, lid: 0.22, mouth: 'tight' }, armL: { el: [-168, 225], wr: [-68, 320], hand: 'fist', rot: 68 }, armR: { el: [180, 215], wr: [88, 285], hand: 'hold', rot: -40, flip: -1 } }
  },
  bride: {
    rest: { lean: 0, face: { turn: -0.25, look: -0.35, lid: 0.18 }, armL: { el: [-166, 220], wr: [-76, 305], hand: 'hold', rot: 62 }, armR: { el: [166, 220], wr: [76, 305], hand: 'fist', rot: -62, flip: -1 } },
    talk: { lean: -1, face: { turn: -0.25, look: -0.45, lid: 0.22, mouth: 'small' }, armL: { el: [-166, 220], wr: [-76, 305], hand: 'hold', rot: 62 }, armR: { el: [182, 200], wr: [120, 150], hand: 'palm', rot: -16, flip: -1 } },
    shock: { lean: 2, face: { turn: -0.15, browL: -14, browR: 14, lid: 0.04, mouth: 'round' }, armL: { el: [-180, 205], wr: [-112, 165], hand: 'open', rot: 12 }, armR: { el: [180, 205], wr: [112, 165], hand: 'open', rot: -12, flip: -1 } },
    point: { lean: -3, face: { turn: -0.4, look: -0.7, browL: 12, browR: -12, mouth: 'teeth' }, armL: { el: [-166, 220], wr: [-76, 305], hand: 'hold', rot: 62 }, armR: { el: [195, 190], wr: [175, 100], hand: 'point', rot: -14, flip: -1 } },
    personal: { lean: -2, face: { turn: 0.18, look: 0.45, lid: 0.34, mouth: 'smile' }, armL: { el: [-166, 220], wr: [-76, 305], hand: 'hold', rot: 62 }, armR: { el: [175, 185], wr: [52, 130], hand: 'chest', rot: -52, flip: -1 } }
  }
};
const CAST_INVENTORY = {
  arthur: { role: 'Host & Lawyer', color: '#2F3640', silhouette: 'Tall frock coat + pince-nez + hand lamp', personal: 'lamp_lift', poses: Object.keys(POSES.arthur) },
  owen: { role: 'Clockmaker', color: '#C85A32', silhouette: 'Hair quiff + waistcoat + round glasses + watch', personal: 'glasses_touch', poses: Object.keys(POSES.owen) },
  clara: { role: 'Nurse', color: '#D99B16', silhouette: 'High top-bun + tasseled shawl + brooch', personal: 'brooch_turn', poses: Object.keys(POSES.clara) },
  beatrice: { role: 'Bookbinder', color: '#1E6B52', silhouette: 'Low chignon + rect glasses + satchel + ruffled collar', personal: 'collar_smooth', poses: Object.keys(POSES.beatrice) },
  bride: { role: 'Vera Moore (Veiled Bride)', color: '#F6EFE0', silhouette: 'Floral bridal crown + flowing tulle veil + wedding gown', personal: 'veil_whisper', poses: Object.keys(POSES.bride) },
  theo: { role: 'Nephew', color: '#A62639', silhouette: 'Tall hair peak + sharp upturned lapels + signet ring', personal: 'lapel_snap', poses: Object.keys(POSES.theo) },
  felix: { role: 'Failed Actor', color: '#3F3D9E', silhouette: 'Flared actor capelet + handlebar mustache + silk cravat', personal: 'dramatic_bow', poses: Object.keys(POSES.felix) },
  helen: { role: 'Housekeeper', color: '#7A2E6A', silhouette: 'Tall Gibson crown + stiff collar + brass key ring', personal: 'keys_grip', poses: Object.keys(POSES.helen) },
  barnaby: { role: 'House Cat', color: '#B86B2B', silhouette: 'Pointed ears + curled tail + amber stripes', personal: 'stare_at_shadow', poses: ['sit', 'stare', 'blink'] }
};

// Brief 15: Rest-to-acting cut with 3-4 frame squash (~0.13s at 30fps) as one reusable function
function restToActing(restPose, actPose, dt, dur = 0.133) {
  const u = clampV(dt / dur, 0, 1);
  if (u >= 1) return { ...actPose, squash: 1 };
  const s = u < 0.5 ? mixV(1, 0.93, u * 2) : mixV(0.93, 1.0, (u - 0.5) * 2);
  const k = u * u * (3 - 2 * u);
  const mA = (a, b) => a.map((v, i) => mixV(v, b[i], k));
  return {
    ...actPose,
    lean: mixV(restPose.lean || 0, actPose.lean || 0, k),
    squash: s,
    armL: { ...actPose.armL, el: mA(restPose.armL.el, actPose.armL.el), wr: mA(restPose.armL.wr, actPose.armL.wr) },
    armR: { ...actPose.armR, el: mA(restPose.armR.el, actPose.armR.el), wr: mA(restPose.armR.wr, actPose.armR.wr) },
    face: { ...actPose.face, turn: mixV(restPose.face?.turn ?? 0, actPose.face?.turn ?? 0, k), tilt: mixV(restPose.face?.tilt ?? 0, actPose.face?.tilt ?? 0, k) }
  };
}

// filters: shadow falls away from the lamp; `paper` gives fibre and tooth to everything
const DEFS = `<defs>
<filter id="sh" x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx="3" dy="9" stdDeviation="6" flood-color="#140A12" flood-opacity=".5"/></filter>
<filter id="tiny" x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx="1" dy="3" stdDeviation="1.6" flood-color="#140A12" flood-opacity=".45"/></filter>
<filter id="deep" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="22" stdDeviation="18" flood-color="#0B0610" flood-opacity=".62"/></filter>
<filter id="paper" x="-20" y="-20" width="4000" height="3000" filterUnits="userSpaceOnUse" primitiveUnits="userSpaceOnUse"><feTurbulence type="fractalNoise" baseFrequency=".035 .05" numOctaves="4" seed="4" result="n"/><feDiffuseLighting in="n" lighting-color="#fff" surfaceScale="1.5" diffuseConstant="1.05" result="l"><feDistantLight azimuth="250" elevation="62"/></feDiffuseLighting><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" seed="9" result="g"/><feColorMatrix in="g" values="0 0 0 0 .5  0 0 0 0 .5  0 0 0 0 .5  .35 0 0 0 -.08" result="gg"/><feBlend in="SourceGraphic" in2="l" mode="multiply" result="a"/><feBlend in="gg" in2="a" mode="overlay" result="b"/><feComposite in="b" in2="SourceGraphic" operator="in"/></filter></defs>`;

if (typeof module !== 'undefined') module.exports = {
  curve, card, line, tube, mouth, hand, gripHand, heldGlass, heldLamp, heldHanky, eye,
  headOwen, headClara, headArthur, headBeatrice, headTheo, headFelix, headHelen, headBride,
  owen, clara, arthur, beatrice, theo, felix, helen, bride, barnaby, handLamp,
  POSES, CAST_INVENTORY, MOUTHS, HANDS, DEFS, poly, restToActing
};

// Things that hang on a body move AFTER it: veil, hair, coat, tail, a lamp on a chain. (a spring, the way games do it)
//   Follow.swing(pos, t, {gain: .5})       pos = a function of time: where the body is. Returns how far the hanging part is left behind now:
//                                          drags while the body goes, swings past when it stops, then rests. Any picture, any order.
//   Follow.late(pos, t, {bounce: .3})      the same thing a moment later, with a soft overshoot: a hand after its elbow, a head after its body
//   Follow.wind(t, 1)                      soft uneven wind, never the same twice (instead of Math.sin, which looks like a machine)
// Example for the bride:  const bodyX = t => bxAt(t) + leanAt(t) * 6;
//                         veilSway: Follow.wind(real, 8) + Follow.swing(bodyX, real, {gain: .45, start: cut, max: 28})
// "start" = the time of the last cut: a new picture starts calm, not in the middle of a swing.
(function (g) {
  function late(pos, t, o = {}) {
    const f = o.freq || 2.2, z = 1 - (o.bounce ?? .55), back = 2.2, t0 = Math.max(o.start ?? -1e9, t - back), h = 1 / 120, w = 2 * Math.PI * f;
    let y = pos(t0), v = 0;
    for (let s = t0; s < t - 1e-9; s += h) { const d = Math.min(h, t - s); v += (w * w * (pos(s + d) - y) - 2 * z * w * v) * d; y += v * d; }
    return y;
  }
  function swing(pos, t, o = {}) { const m = o.max ?? 28, v = (late(pos, t, o) - pos(t)) * (o.gain ?? .5); return m * Math.tanh(v / m); }
  const wind = (t, k = 1) => k * (.55 * Math.sin(t * 2.1) + .3 * Math.sin(t * 3.7 + 1.3) + .15 * Math.sin(t * 7.9 + 4.1)) * (.75 + .25 * Math.sin(t * .83 + 2));
  g.Follow = { late, swing, wind };
})(typeof window !== 'undefined' ? window : globalThis);
