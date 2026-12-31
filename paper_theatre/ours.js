// What makes this theatre ours: 1. the shadow never lies  2. the quill wallpaper  3. the hidden moth  4. paper machine transitions
const OURS_DEFS = `<defs>
<filter id="shade" x="-20%" y="-20%" width="140%" height="140%"><feColorMatrix values="0 0 0 0 .07  0 0 0 0 .04  0 0 0 0 .14  0 0 0 1 0"/><feGaussianBlur stdDeviation="1.6"/></filter>
<filter id="warmRim" x="-30%" y="-30%" width="160%" height="160%"><feColorMatrix values="0 0 0 0 .98  0 0 0 0 .68  0 0 0 0 .28  0 0 0 .92 0"/><feGaussianBlur stdDeviation="5.5"/></filter>
<filter id="warmShade" x="-20%" y="-20%" width="140%" height="140%"><feColorMatrix values="0 0 0 0 .14  0 0 0 0 .07  0 0 0 0 .10  0 0 0 1 0"/><feGaussianBlur stdDeviation="1.4"/></filter>
</defs>`;
// a quill held in a hand: x,y = the grip, rot = direction of the feather (large sharp split nib!)
const quill = (x, y, rot, s = 1, c = '#FFF9EA') => `<g transform="translate(${x} ${y}) rotate(${rot}) scale(${s})">${card('M-4 8L-7 -34Q-34 -44 -48 -78L-26 -74Q-56 -98 -62 -136L-36 -124Q-62 -156 -56 -196L-32 -176Q-44 -226 4 -268Q34 -290 74 -286Q50 -262 52 -232L34 -238Q58 -196 46 -160L28 -172Q48 -130 34 -96L18 -108Q32 -66 6 -34L5 8Z', c, { edge: 3, thick: 2, inside: line('M0 6Q-10 -120 40 -262', '#B9A98C', 6) + line('M-4 -40L-34 -70M-3 -86L-36 -118M2 -130L-28 -164M4 -60L28 -96M8 -110L32 -146', '#D9CBB0', 5) })}${line('M0 6L2 104', '#2A1B22', 10)}<path d="M-13 96L17 96L12 132L2 184L-8 132Z" fill="#2A1B22"/><path d="M2 136V176" stroke="#FFF9EA" stroke-width="2.5"/></g>`;
// The shadow is a second performance of the same person: it may do something else than the body. body = owen or clara or ...
function truth(body, x, y, s, pose, prop = '', strength = .9) {
  return `<g opacity="${strength}"><g filter="url(#shade)">${body(x, y, s, pose)}${prop ? `<g transform="translate(${x} ${y}) scale(${s}) rotate(${pose.lean || 0} 0 460)">${prop}</g>` : ''}</g></g>`;
}
// Seventh shadow (Edith behind the thin wallpaper, lit by a candle). A shadow is only readable from the side:
// nose, lips, chin and bun each stick out, and the finger stands alone in front of the lips with light around it.
// face: -1 looks right (away) .. 1 looks left (towards the people). finger 0..1 lifts the hand to the lips.
function edithSilhouette(x, y, s, { face = 1, finger = 0, lean = 0, nod = 0, glow = 0 } = {}) {
  const f = clampV(finger, 0, 1.08), F = '#2A1B22';
  const hx = (face < 0 ? -1 : 1) * Math.max(.82, Math.abs(face));
  const head = `<g transform="translate(6 -40) rotate(${r1(nod)}) scale(${r1(hx * 100) / 100} 1) translate(-6 40)">
<path d="M-24 -306C54 -318 112 -262 110 -190C108 -138 88 -104 66 -84L70 -6H-34L-36 -58C-52 -54 -72 -52 -84 -60Q-98 -70 -94 -86Q-92 -94 -84 -98Q-101 -101 -101 -110Q-101 -117 -92 -119Q-106 -123 -104 -132Q-102 -140 -90 -145L-119 -154Q-129 -160 -121 -172L-96 -212Q-104 -226 -98 -240C-92 -280 -64 -302 -24 -306Z"/>
<circle cx="112" cy="-262" r="46"/><path d="M78 -306L160 -214" stroke="${F}" stroke-width="7" stroke-linecap="round"/></g>`;
  const torso = '<path d="M-36 -26C-60 6 -124 14 -146 78C-160 130 -158 210 -164 300L-176 490H176L164 300C158 210 160 130 146 78C124 14 92 6 66 -26Z"/>';
  // arm: shoulder, elbow, wrist. The hand is a fist under the chin, one finger straight up
  const ex = mixV(-150, -214, f), ey = mixV(230, 196, f), wx = mixV(-70, -133, f), wy = mixV(300, 22, f);
  const arm = `<path d="M-108 92L${r1(ex)} ${r1(ey)}L${r1(wx)} ${r1(wy)}" fill="none" stroke="${F}" stroke-width="58" stroke-linecap="round" stroke-linejoin="round"/>`
    + `<g transform="translate(${r1(wx)} ${r1(wy - 34)}) rotate(${r1(mixV(130, 3, f))})"><path d="M-36 22Q-44 -16 -20 -26Q18 -34 32 -12Q42 14 26 32Q-10 44 -36 22Z"/><path d="M-8 -14L-6 -146" stroke="${F}" stroke-width="25" stroke-linecap="round" fill="none"/><path d="M20 -8L34 -34" stroke="${F}" stroke-width="20" stroke-linecap="round" fill="none"/></g>`;
  const body = `<g transform="translate(${x} ${y}) scale(${s}) rotate(${lean} 0 460)" fill="${F}">${torso}${head}${arm}</g>`;
  const light = glow > 0 ? `<defs><radialGradient id="candle7"><stop offset="0" stop-color="#FFE3A6" stop-opacity=".95"/><stop offset=".55" stop-color="#F2AE5C" stop-opacity=".6"/><stop offset="1" stop-color="#D98A4A" stop-opacity="0"/></radialGradient></defs><ellipse cx="${x - 40 * s}" cy="${y - 90 * s}" rx="${430 * s}" ry="${560 * s}" fill="url(#candle7)" opacity="${r1(glow * 100) / 100}"/>` : '';
  return `${light}<g opacity="0.95"><g filter="url(#warmRim)">${body}</g><g filter="url(#warmShade)">${body}</g></g>`;
}
function featherWall() {
  let h = `<rect width="${W}" height="${H}" fill="#2C5A5C"/>`;
  for (let i = 0, x = 20; x < W + 60; x += 118, i++) for (let y = 40, k = 0; y < 1000; y += 150, k++) {
    const a = x + (k % 2) * 59, m = (i + k) % 2 ? 1 : -1;
    h += `<g transform="translate(${a} ${y}) scale(${m} 1) rotate(24)"><path d="M0 34Q-20 0 -10 -34Q-4 -50 8 -58Q18 -26 8 8Q5 22 0 34Z" fill="#3D7473"/><path d="M0 46V34Q-2 -10 6 -50" stroke="#23494C" stroke-width="3" fill="none"/></g><circle cx="${a}" cy="${y + 74}" r="5" fill="#4C8A86"/>`;
  }
  return h + card(rect(-20, 985, W + 40, 520), '#6B3B2A', { thick: 7, inside: [0, 1, 2, 3, 4, 5].map(i => `<rect x="${20 + i * 180}" y="1035" width="140" height="400" rx="6" fill="#5A2F22"/><path d="M${20 + i * 180} 1435V1035H${160 + i * 180}" stroke="#8A5138" stroke-width="6" fill="none"/>`).join('') }) + card(rect(-20, 968, W + 40, 26), '#8A5138');
}
// one paper moth sits somewhere in every episode. flap 0..1
const moth = (x, y, s, rot = 0, flap = 1) => `<g transform="translate(${x} ${y}) rotate(${rot}) scale(${s})">${[-1, 1].map(k => `<g transform="scale(${k * (0.35 + .65 * flap)} 1)">${card(curve([[4, -6], [40, -40], [66, -26], [54, 6], [16, 14]]), '#E8D3A6', { edge: 3, thick: 2, shadow: 'tiny', inside: '<circle cx="44" cy="-18" r="9" fill="#C5452D"/><circle cx="44" cy="-18" r="4" fill="#2A1B22"/>' })}${card(curve([[4, 8], [36, 10], [42, 34], [20, 42], [6, 26]]), '#D9B77E', { edge: 3, thick: 2, shadow: 'tiny' })}</g>`).join('')}${line('M0 -14V26', '#5A3A2A', 11)}${line('M-2 -18Q-8 -32 -18 -36M2 -18Q8 -32 18 -36', '#5A3A2A', 3)}</g>`;
// Paper theatre machine transition (pull-tab fold / string drop — never an ordinary fade!)
function paperWipe(u, mode = 'pull') {
  if (u <= 0 || u >= 1) return '';
  const k = Math.sin(u * Math.PI);
  if (mode === 'drop') {
    const y = -1920 + 1920 * k;
    return `<g transform="translate(0 ${r1(y)})">${line('M220 -800V100M860 -800V100', '#D9CBB0', 6)}${card(rect(-30, -30, 1140, 1940), '#8E2D2A', { shadow: 'deep', thick: 12, inside: '<path d="M40 40H1040V1840H40Z" fill="none" stroke="#F2C14E" stroke-width="10"/>' })}</g>`;
  }
  const w = Math.max(40, 1120 * k);
  return `<g filter="url(#deep)">${card(rect(-30, -30, w, 1980), '#23494C', { edge: 6, thick: 10 })}<circle cx="${r1(w - 50)}" cy="960" r="24" fill="#D9A441"/></g>`;
}
function shadowScene({ o, s, prop, cap, lampOn = 1, mothAt }) {
  const back = featherWall() + (mothAt ? moth(...mothAt) : '') + `<defs><radialGradient id="pool"><stop offset="0" stop-color="#FFD894" stop-opacity=".95"/><stop offset=".6" stop-color="#F0A95A" stop-opacity=".62"/><stop offset=".86" stop-color="#D98A4A" stop-opacity=".22"/><stop offset="1" stop-color="#D98A4A" stop-opacity="0"/></radialGradient></defs><ellipse cx="350" cy="600" rx="470" ry="560" fill="url(#pool)"/>` + truth(owen, 270, 742, .98, s, prop);
  return svg(OURS_DEFS + back + floor() + `<g filter="url(#deep)">${owen(730, 890, .84, o)}</g>` + desk() + lamp(948, 1262) + will(420, 1262, .5, 'matrix(1 0 .2 .36 0 0)') + light(948, 1070, lampOn) + frame(), cap ? caption(...cap) : '');
}

// one story ("cliffClimbShadow"): As big as the wall behind the altar.
// phase 0..0.32: veiled bride shadow stands on cliff lip -> tips & falls;
// 0.32..0.46: plunges down & splashes into sea water below;
// 0.46..0.58: one beat of nothing (empty cliff edge + fading ripples);
// 0.58..1.00: a hand grips over the cliff edge, then the veiled shadow climbs back up as big as the wall!
function cliffClimbShadow(x, y, s, phase = 0, { veilSway = 0, wallMinX = 385, wallMaxY = 1220 } = {}) {
  const F = '#2A1B22';
  const climbSil = (armReach = 1) => {
    const r = clampV(armReach, 0, 1);
    const ex1 = mixV(-78, -118, r), ey1 = mixV(24, -46, r), wx1 = mixV(-118, -158, r), wy1 = mixV(-52, -158, r);
    const arm1 = `M-42 54Q${r1(ex1)} ${r1(ey1)} ${r1(wx1)} ${r1(wy1)}`;
    const hand1 = `<g transform="translate(${r1(wx1)} ${r1(wy1)}) rotate(${r1(mixV(-20, -34, r))})" fill="${F}"><path d="M-17 12Q-20 -10 0 -14Q20 -10 17 12Q8 22 -8 22Z"/><path d="M-12 -4L-21 -27M-3 -8L-6 -37M7 -8L11 -36M14 0L25 -23M14 10L31 0" stroke="${F}" stroke-width="9" stroke-linecap="round" fill="none"/></g>`;
    const arm2 = `M32 68Q96 ${r1(mixV(30, -35, r))} 132 ${r1(mixV(65, -90, r))}`;
    const veil = `M14 -258Q126 -218 192 -35Q216 155 166 325Q72 350 20 325L18 -130Z`;
    const head = `M-42 -260C8 -276 58 -244 60 -190C60 -145 36 -114 20 -95V-26H-46L-48 -72C-68 -70 -84 -78 -86 -94L-78 -114L-106 -128Q-114 -136 -102 -148L-76 -178Q-88 -232 -42 -260Z`;
    const crown = `M-52 -256Q-10 -296 42 -264L24 -244H-42Z`;
    const gown = `M-46 -26L44 -26Q86 64 118 280L138 430H-118L-92 270Q-72 64 -46 -26Z`;
    return `<g fill="${F}"><path d="${veil}"/><path d="${gown}"/><path d="${head}"/><path d="${crown}"/>`
      + `<path d="${arm1}" fill="none" stroke="${F}" stroke-width="30" stroke-linecap="round"/>${hand1}`
      + `<path d="${arm2}" fill="none" stroke="${F}" stroke-width="28" stroke-linecap="round"/></g>`;
  };
  // Jagged rocky cliff promontory sloping down from left arch edge to sheer drop at (-125, 55), sea waves below at y=430
  const cliff = `<path d="M-760 660V245Q-560 220 -420 140Q-290 68 -190 52L-125 60L-90 128L-122 245L-82 390L-112 660Z" fill="${F}"/>`;
  const waterLine = `<path d="M-112 435Q60 402 220 436T540 424V660H-112Z" fill="${F}" opacity=".74"/>`;
  let fig = '';
  if (phase < 0.34) {
    const fall = clampV((phase - 0.08) / 0.26, 0, 1);
    const fx = mixV(-195, 115, fall), fy = mixV(-170, 465, fall * fall), frot = fall * 74;
    fig = `<g transform="translate(${r1(fx)} ${r1(fy)}) rotate(${r1(frot)}) scale(${mixV(0.72, 0.68, fall)})">${climbSil(0.3 + fall * 0.7)}</g>`;
  } else if (phase < 0.46) {
    const u = (phase - 0.34) / 0.12;
    const h1 = Math.sin(u * Math.PI) * 200;
    fig = `<g fill="${F}"><path d="M-20 435Q35 ${r1(402 - h1)} 95 380Q125 ${r1(338 - h1 * 1.1)} 165 410Q210 ${r1(358 - h1 * 0.9)} 250 435Z"/>`
      + `<circle cx="45" cy="${r1(364 - h1 * 0.85)}" r="${r1(18 * (1 - u * 0.5))}"/><circle cx="185" cy="${r1(344 - h1)}" r="${r1(15 * (1 - u * 0.5))}"/></g>`;
  } else if (phase < 0.58) {
    fig = '';
  } else {
    const u = clampV((phase - 0.58) / 0.42, 0, 1);
    const grip = clampV(u / 0.24, 0, 1);
    const climb = clampV((u - 0.16) / 0.84, 0, 1);
    const easeClimb = climb * climb * (3 - 2 * climb);
    const handAlpha = climb < 0.62 ? 1 : clampV(1 - (climb - 0.62) / 0.38, 0, 1);
    const hx = -132, hy = mixV(155, 52, grip);
    const gripHand = `<g transform="translate(${hx} ${r1(hy)})" opacity="${r1(handAlpha)}" fill="${F}">
<path d="M-34 -8Q-34 -34 0 -36Q36 -34 38 -6Q40 34 16 60H-22Q-34 30 -34 -8Z"/>
<path d="M-25 -14Q-34 -48 -42 -66M-7 -20Q-8 -62 -12 -88M12 -20Q18 -60 22 -84M29 -12Q42 -44 50 -60M28 28Q52 18 66 -8" stroke="${F}" stroke-width="16" stroke-linecap="round" fill="none"/>
<path d="M-24 42L-68 118" stroke="${F}" stroke-width="36" stroke-linecap="round"/></g>`;
    const cy = mixV(365, -205, easeClimb);
    const cx = mixV(25, -180, easeClimb);
    const cScale = mixV(0.72, 1.06, easeClimb);
    const climbBody = climb > 0.02 ? `<g transform="translate(${r1(cx)} ${r1(cy)}) rotate(${r1(mixV(18, -5, easeClimb))}) scale(${r3(cScale)})">${climbSil(1 - easeClimb * 0.45)}</g>` : '';
    fig = climbBody + gripHand;
  }
  return `<g opacity=".86"><defs><clipPath id="cliffShClip"><rect x="${wallMinX}" y="0" width="1200" height="${wallMaxY}"/></clipPath></defs>
<g clip-path="url(#cliffShClip)"><g transform="translate(${x} ${y}) scale(${s})" filter="url(#shade)">${cliff}${waterLine}${fig}</g></g></g>`;
}

// Cut-card marriage register / prayer book held by Arthur in church (openFrac: 1 = open, 0 = shut)
function marriageBook(x, y, rot = -12, openFrac = 1, s = 0.56) {
  const f = clampV(openFrac, 0, 1);
  if (f > 0.25) {
    const spread = mixV(18, 66, f);
    return `<g transform="translate(${r1(x)} ${r1(y)}) rotate(${r1(rot)}) scale(${s})" filter="url(#sh)">
${card(`M${-spread - 12} -56L0 -44L${spread + 12} -56L${spread + 16} 58L0 68L${-spread - 16} 58Z`, '#5C2424', { edge: 3, thick: 4 })}
${card(`M${-spread} -48L0 -38L${spread} -48L${spread + 2} 50L0 58L${-spread - 2} 50Z`, '#FFF9EA', { edge: 2, thick: 2, shadow: 'tiny', inside: line(`M0 -38V58M${-spread * .75} -22H-10M${-spread * .75} -2H-12M10 -22H${spread * .75}M12 -2H${spread * .75}`, '#B9A98C', 4) })}
<path d="M2 46L10 92L22 76L26 94" stroke="#9E1D2C" stroke-width="6" fill="none" stroke-linecap="round"/></g>`;
  }
  return `<g transform="translate(${r1(x)} ${r1(y)}) rotate(${r1(rot)}) scale(${s})" filter="url(#sh)">
${card('M-46 -56H46L50 56H-50Z', '#5C2424', { edge: 3, thick: 5, inside: line('M0 -28V28M-22 -6H22', '#D9A441', 7) + line('M-34 -46V46', '#3A1414', 6) })}
<rect x="34" y="-10" width="20" height="20" rx="4" fill="#D9A441"/></g>`;
}

if (typeof module !== 'undefined') module.exports = { OURS_DEFS, quill, truth, edithSilhouette, featherWall, moth, paperWipe, shadowScene, cliffClimbShadow, marriageBook };
