// The cake: a tool test in style 11 (three lines, two people who speak). Seconds come only from the voice.
const TOM = { cols: PAL.red, hair: 'spiky', hairCol: '#8a5a2c', belt: false }, MUM = { cols: PAL.purple, hair: 'bun', hairCol: '#5a3324', belt: false, blush: true };
const SHOTS = [], ASK = VOICE.line(0), WHAT = VOICE.line(1), NOSE = VOICE.at('nose');
const breathe = (t, k = 0) => Math.sin(t * 3 + k) * .006, handheld = (t, a = 4) => shake(t * .35, a, 1, 2);
function kitchen(ctx, t) {
  ctx.fillStyle = '#ffd98a'; ctx.fillRect(-300, -300, 1700, 1750); ctx.fillStyle = '#ffcf70'; for (let i = 0; i < 9; i++) ctx.fillRect(-300 + i * 200, -300, 100, 1750);
  ctx.fillStyle = '#c97b4a'; ctx.fillRect(-300, 1440, 1700, 800); ctx.fillStyle = '#b56a3c'; for (let i = 0; i < 6; i++) ctx.fillRect(-300, 1500 + i * i * 14, 1700, 6);
  rrect(ctx, 130, 330, 330, 380, 18); fillStroke(ctx, '#8fd3f2', 14, '#fff7e6'); drawCloud(ctx, 230 + t * 7, 500, 60, 2); line(ctx, 295, 330, 295, 710, 12, '#fff7e6');
  rrect(ctx, 640, 420, 330, 36, 8); fillStroke(ctx, '#a8623a', 8); for (const [x, c] of [[690, '#e0392f'], [780, '#3fa35b'], [870, '#2f63c9']]) { rrect(ctx, x, 330, 62, 88, 12); fillStroke(ctx, c, 8); }
}
function cream(ctx, x, y, r) { circle(ctx, x, y, r); fillStroke(ctx, '#fff', r * .35); circle(ctx, x + r * .1, y - r * .9, r * .42); fillStroke(ctx, '#e0392f', r * .25); }
function table(ctx) { rrect(ctx, 250, 1290, 560, 46, 14); fillStroke(ctx, '#e8f1f5', 10); line(ctx, 310, 1340, 290, 1620, 26, '#8a4a2a'); line(ctx, 750, 1340, 770, 1620, 26, '#8a4a2a');
  ellipse(ctx, 530, 1284, 130, 22); fillStroke(ctx, '#fff', 8); for (const [x, y] of [[470, 1276], [510, 1284], [570, 1278], [600, 1286], [540, 1272]]) { circle(ctx, x, y, 9); fillStroke(ctx, '#7a4326', 4); } }
SHOTS.push({ start: 0, end: WHAT.start - .16, tr: 'whip', draw(ctx, lt, t) {
  const inn = backOut(clamp(lt / .4)), ask = clamp((t - VOICE.at('cake')) / .22);
  applyCam(ctx, { x: 540, y: 1010, z: 1.03 }, 1); kitchen(ctx, t);
  actor(ctx, t, 'mum', { walking: lt < .45, x: lerp(1500, 800, inn), y: 1600, squash: 1 + breathe(t) + .03 * Math.sin(lt * 9) * (lt < .6), s: 900, flip: -1, ...MUM, lean: .05 + .06 * ask, arms: { L: [.9, -2.2], R: ask > .02 ? [lerp(.9, 1.5, backOut(ask)), lerp(-2.2, .1, ask)] : [.9, -2.2] }, face: { eyes: 'half', look: [.9, .3], turn: .5, browAng: .35, mouth: 'flat' } });
  actor(ctx, t, 'tom', { walking: lt < .5, x: 250, y: 1630 - 26 * Math.abs(Math.sin(clamp((lt - .15) / .3) * Math.PI)), s: 720, ...TOM, arms: { L: [.5, -2], R: [.5, -2] }, face: { eyes: 'wide', look: [lt > .3 ? .9 : 0, -.4], turn: .4, browUp: 1, mouth: 'o' } });
  cream(ctx, 262, 1630 - 720 * .735, 17); table(ctx);
} });
SHOTS.push({ start: WHAT.start - .16, end: VOICE.line(2).start - .12, tr: 'cut', draw(ctx, lt, t) {
  const sly = clamp((t - WHAT.end - .1) / .15);
  applyCam(ctx, { x: 540, y: 1000, z: 1.0 }, 1); kitchen(ctx, t);
  actor(ctx, t, 'tom', { x: 540, y: 2060, s: 1500, ...TOM, squash: 1 + breathe(t), lean: Math.sin(t * 2.4) * .02, headTilt: -.08 + .16 * backOut(clamp(lt / .3)), arms: { L: [2.1 - .2 * sly, .9], R: [lerp(.8, 2.1, backOut(clamp((lt - .1) / .3))) - .2 * sly, .9] }, face: { eyes: sly > .5 ? 'normal' : 'wide', look: [sly ? Math.sin(t * 9) > 0 ? .9 : -.9 : 0, -.1], browUp: 1.4 - sly, mouth: sly > .5 ? 'smile' : 'flat', blush: true } });
  cream(ctx, 540 + 22 * Math.sin(t * 2.4), 2060 - 1500 * .735 + breathe(t) * 1500, 36);
} });
SHOTS.push({ start: VOICE.line(2).start - .12, end: VOICE.total, tr: 'cut', draw(ctx, lt, t) {
  const p = backOut(clamp((t - NOSE + .2) / .22)), hit = t > NOSE ? Math.exp(-(t - NOSE) * 7) : 0;
  applyCam(ctx, { x: 540, y: 960, z: 1.06 }, 1); kitchen(ctx, t);
  const tom = { x: 290, y: 1790 }, nose = [tom.x + 14, tom.y - 900 * .735], mum = { x: 850, y: 1790, squash: 1 + breathe(t), s: 1080, lean: .03 + .1 * p };
  actor(ctx, t, 'tom', { ...tom, s: 900, ...TOM, lean: -.07 * p, headTilt: -.1 * hit, arms: { L: [.4, -.2], R: [.4, -.2] }, face: { eyes: 'wide', look: [p > .5 ? .5 : .9, p > .5 ? .9 : -.1], turn: .3, browUp: 1.2, mouth: t > NOSE + .35 ? 'teeth' : 'o' } });
  cream(ctx, nose[0] - 20 * hit, nose[1], 23);
  const c = Math.cos(mum.lean), q = Math.sin(mum.lean), dx = (nose[0] + 40 - mum.x) / -mum.s, dy = (nose[1] + 6 - mum.y) / mum.s, tip = [dx * c + dy * q, dy * c - dx * q];     // the place of his nose, seen from mum's feet
  actor(ctx, t, 'mum', { ...mum, flip: -1, ...MUM, arms: { L: [.9, -2.2], R: { ik: [lerp(.22, tip[0], p), lerp(-.48, tip[1], p)], bend: -1, hand: 'point' } }, armLen: 1.75, face: { eyes: t > NOSE + .35 ? 'happy' : 'half', look: [.9, .1], turn: .6, browAng: .25 * (1 - clamp((t - NOSE - .3) / .2)), mouth: 'smirk' } });
} });
