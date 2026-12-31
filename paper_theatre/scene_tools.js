// What every paper theatre scene needs: soft movement, mouths from the voice, blinks, life in the face, data for the checks.
// In a scene: an empty script tag with id "scene_tools-js" after kit, stage, ours and places. Example: examples/first_scene/scene.html
//   keys(t, [[second, value, easing], ...])     moves anything (numbers or lists) from key to key
//   makePose(who, base, t, f, {...})            a pose with the right mouth and blink for picture f
//   faceLife(who, f, face)                      small head and eye movement out of the voice, on top of the planned face
//   metricsFor(who, inPicture, floorSeen, x, y, size, pose, cam)      what the check wants to know about a person
let TL = null;

function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
function lerp(a, b, t) { return a + (b - a) * clamp(t, 0, 1); }
function easeOutBack(t) { t = clamp(t, 0, 1); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); }
function easeInOut(t) { t = clamp(t, 0, 1); return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }
function lerpArr(a, b, t) { return a.map((v, i) => lerp(v, b[i], t)); }
function seg(t, t0, t1, a, b, fn = easeInOut) {
  if (t <= t0) return a;
  if (t >= t1) return b;
  const u = fn((t - t0) / (t1 - t0));
  return Array.isArray(a) ? lerpArr(a, b, u) : lerp(a, b, u);
}
function keys(t, kfs) {
  if (t <= kfs[0][0]) return kfs[0][1];
  for (let i = 1; i < kfs.length; i++) {
    if (t <= kfs[i][0]) return seg(t, kfs[i - 1][0], kfs[i][0], kfs[i - 1][1], kfs[i][1], kfs[i][2] || easeInOut);
  }
  return kfs[kfs.length - 1][1];
}

function pickMouth(speaker, f) {
  const v = TL.visemes[f] || { open: 0, speaker: '' };
  const open = (v.speaker === speaker) ? v.open : 0;
  if (open < 0.08) return { kind: 'closed', open: 0, sy: 1 };
  let w = null;
  for (const item of TL.words) {
    if (item.speaker === speaker && f >= item.f0 && f <= item.f1) { w = item; break; }
  }
  if (!w) {
    const k = open > 0.72 ? 'wide' : open > 0.45 ? 'round' : 'small';
    return { kind: k, open, sy: Math.min(k === 'wide' ? 0.84 : 1.05, 0.58 + 0.62 * open) };
  }
  const clean = w.t.toLowerCase().replace(/[^a-z]/g, '');
  if (!clean) return { kind: 'small', open, sy: 0.58 + 0.62 * open };
  const frac = clamp((f - w.f0) / Math.max(1, (w.f1 - w.f0 + 1)), 0, 0.999);
  const idx = Math.floor(frac * clean.length);
  const ch = clean[idx], pair = clean.slice(idx, idx + 2), prevPair = clean.slice(Math.max(0, idx - 1), idx + 1);
  let kind = 'small';
  if ((ch === 'm' || ch === 'b' || ch === 'p') && open < 0.30) kind = 'closed';
  else if (pair === 'th' || prevPair === 'th' || ch === 'l') kind = 'tongue';
  else if ('fvstzc'.includes(ch)) kind = 'teeth';
  else if ('ouw'.includes(ch)) kind = 'round';
  else if (ch === 'a' || open > 0.76) kind = 'wide';
  return {
    kind,
    open: kind === 'closed' ? 0 : Math.round(open * 1000) / 1000,
    sy: kind === 'closed' ? 1 : Math.min(kind === 'wide' ? 0.84 : 1.05, 0.58 + 0.62 * open)
  };
}

function blinkAmount(t, blinkTimes) {
  for (const bt of blinkTimes) {
    const dt = t - bt;
    if (dt >= 0 && dt < 0.17) return dt < 0.085 ? 0.88 : 0.42;
  }
  return 0;
}

const blinkRow = (a, k) => [...Array(24)].map((_, i) => Math.round((a + i * 2.35 + Math.sin(i * k) * .55) * 100) / 100);
const BLINKS = { arthur: blinkRow(1.1, 2.1), bride: blinkRow(.7, 1.7), theo: blinkRow(1.5, 2.9), helen: blinkRow(1.9, 1.3), clara: blinkRow(1.3, 2.5), owen: blinkRow(.9, 1.9) };
const blinkTimes = who => BLINKS[who];

const CHAR_SPEC = {
  arthur: { headY: -172, mouthY: 100, mouthS: 1.15, shL: [-108, 76], shR: [108, 76], h: 860, footY: 696 },
  bride:  { headY: -160, mouthY: 94,  mouthS: 0.98, shL: [-94, 78],  shR: [94, 78],  h: 820, footY: 556 },
  theo:   { headY: -168, mouthY: 102, mouthS: 1.15, shL: [-102, 74], shR: [102, 74], h: 840, footY: 694 },
  helen:  { headY: -166, mouthY: 94,  mouthS: 1.08, shL: [-88, 76],  shR: [88, 76],  h: 850, footY: 690 },
  clara:  { headY: -160, mouthY: 94,  mouthS: 1.08, shL: [-98, 84],  shR: [98, 84],  h: 830, footY: 556 },
  owen:   { headY: -168, mouthY: 100, mouthS: 1.15, shL: [-92, 74],  shR: [92, 74],  h: 860, footY: 696 }
};

function charTransform(baseX, baseY, charScale, lean, lx, ly) {
  const rad = lean * Math.PI / 180;
  const dx = lx, dy = ly - 460;
  return [baseX + charScale * (dx * Math.cos(rad) - dy * Math.sin(rad)),
          baseY + charScale * (dx * Math.sin(rad) + dy * Math.cos(rad) + 460)];
}
function headLocalToChar(headY, tilt, hx, hy) {
  const rad = tilt * Math.PI / 180;
  return [hx * Math.cos(rad) - hy * Math.sin(rad), headY + hx * Math.sin(rad) + hy * Math.cos(rad)];
}
function toScreen(cam, sx, sy) {
  const [cx, cy, cw, ch] = cam;
  return [Math.round((sx - cx) * (1080 / cw) * 10) / 10, Math.round((sy - cy) * (1920 / ch) * 10) / 10];
}
function armTipChar(sh, a) {
  const k = Math.atan2(a.wr[1] - a.el[1], a.wr[0] - a.el[0]);
  const r = (a.rot ?? (k * 180 / Math.PI + 90)) - 90;
  const rad = r * Math.PI / 180;
  return [a.wr[0] + Math.cos(rad) * 35, a.wr[1] + Math.sin(rad) * 35];
}
function metricsFor(who, present, floorIn, bx, by, bs, pose, cam) {
  if (!present) return { mouth: null, mouth_box: null, footL: null, footR: null, head: null, hand_left: null, hand_right: null, hip: null };
  const sp = CHAR_SPEC[who], zoom = 1080 / cam[2], f = pose.face;
  const [mxChar, myChar] = headLocalToChar(sp.headY, f.tilt || 0, (f.turn || 0) * 40 * 1.12, sp.mouthY);
  const [mxS, myS] = charTransform(bx, by, bs, pose.lean || 0, mxChar, myChar);
  const [mxScr, myScr] = toScreen(cam, mxS, myS);
  const mw = Math.round(115 * sp.mouthS * bs * zoom), mh = Math.round(92 * sp.mouthS * bs * zoom);
  const [hxS, hyS] = charTransform(bx, by, bs, pose.lean || 0, 0, sp.headY);
  const [hipX, hipY] = charTransform(bx, by, bs, pose.lean || 0, 0, 420);
  const [hlx, hly] = armTipChar(sp.shL, pose.armL);
  const [hrx, hry] = armTipChar(sp.shR, pose.armR);
  const [hlSX, hlSY] = charTransform(bx, by, bs, pose.lean || 0, hlx, hly);
  const [hrSX, hrSY] = charTransform(bx, by, bs, pose.lean || 0, hrx, hry);
  let footL = null, footR = null;
  if (floorIn) {
    const fy = pose.legs ? sp.footY : 510;
    const fl = toScreen(cam, bx - 55 * bs, by + fy * bs), fr = toScreen(cam, bx + 55 * bs, by + fy * bs);
    footL = [fl[0], fl[1], 1]; footR = [fr[0], fr[1], 1];
  }
  return {
    mouth: pose._mouthOpen,
    mouth_box: [Math.round(mxScr - mw / 2), Math.round(myScr - mh / 2), mw, mh],
    footL, footR,
    head: toScreen(cam, hxS, hyS),
    hand_left: toScreen(cam, hlSX, hlSY),
    hand_right: toScreen(cam, hrSX, hrSY),
    hip: toScreen(cam, hipX, hipY)
  };
}

function capArr(real, y = 1680) {
  const c = TL.captions.find(q => real >= q.start - 0.02 && real < q.end);
  return c ? [c.text.split(' '), c.hot, y] : null;
}

// Add voice-driven micro-motion from shared/face_motion.py on top of planned pose
function faceLife(who, f, faceIn = {}, shock = false) {
  const fm = (TL.faces && TL.faces[who]) || null;
  if (!fm) return faceIn;
  const f12 = Math.floor(Math.floor(f / 2.5) * 2.5);
  const i = Math.min(f12, (fm.blink || []).length - 1);
  if (i < 0) return faceIn;
  const out = { ...faceIn };
  out.turn = clamp((out.turn || 0) + (fm.head_turn[i] || 0) * 0.010, -1, 1);
  out.tilt = (out.tilt || 0) + (fm.head_tilt[i] || 0) * 0.35;
  out.look = clamp((out.look || 0) + (fm.eye_x[i] || 0) * 0.012, -1, 1);
  out.down = clamp((out.down || 0) + (fm.eye_y[i] || 0) * 0.012, -1, 1);
  if (!shock && fm.blink[i] > 0.45) out.lid = Math.max(out.lid ?? 0.14, 0.85);
  return out;
}

function makePose(who, base, tp, f, over = {}) {
  const m = pickMouth(who, f);
  const lid = Math.max(over.lid ?? (over.face && over.face.lid) ?? base.face.lid ?? 0.14, blinkAmount(tp, BLINKS[who] || []));
  const mouthKind = (over.face && over.face.mouth && m.open === 0) ? over.face.mouth : m.kind;
  return {
    ...base,
    ...over,
    armL: over.armL || base.armL,
    armR: over.armR || base.armR,
    face: { ...base.face, ...(over.face || {}), lid, mouth: mouthKind, mouthSy: m.sy, mouthTilt: 0 },
    _mouthOpen: m.open
  };
}
