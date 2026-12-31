// Rich places for the paper theatre.
// A place is never one flat wall. Every place here has: 1. something far away that moves, 2. a middle with things that tell the story,
// 3. a floor with life on it, 4. dark shapes right in front of the camera, 5. air (dust, petals, spray), 6. at least two sources of light.
// richChurch() and richCliff() take the same options as cliffChurchInterior() and cliffEdgeScene(), plus t = seconds. People stand on the same spots.

// layers far away follow the camera a little, so a camera move shows depth. k = 0 stands still in the world, 1 = glued to the camera
const par = (cam, k, inner, kx = 540, ky = 960) => `<g transform="translate(${r1((cam[0] + cam[2] / 2 - kx) * k)} ${r1((cam[1] + cam[3] / 2 - ky) * k)})">${inner}</g>`;
const glowDot = (x, y, r, c = '#FFC766', o = .8) => `<circle cx="${r1(x)}" cy="${r1(y)}" r="${r}" fill="url(#gl${c === '#FFC766' ? 'W' : 'C'})" opacity="${r3(o)}"/>`;
const PLACE_DEFS = `<defs>
<radialGradient id="glW"><stop offset="0" stop-color="#FFE6A8" stop-opacity=".95"/><stop offset=".35" stop-color="#FFB95A" stop-opacity=".45"/><stop offset="1" stop-color="#FF9A3C" stop-opacity="0"/></radialGradient>
<radialGradient id="glC"><stop offset="0" stop-color="#FFFBEA" stop-opacity=".9"/><stop offset=".4" stop-color="#BFD9F5" stop-opacity=".32"/><stop offset="1" stop-color="#9FC4EC" stop-opacity="0"/></radialGradient>
<filter id="soft3" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3"/></filter>
<filter id="soft9" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="9"/></filter>
</defs>`;

// ---------- small things ----------
function waveRow(y, step, h, shift, fill, crest = '#DDF0F6', x0 = -160, x1 = 1640) {
  const s = ((shift % step) + step) % step; let d = `M${x0 - step} ${y + 520}V${y}`, c = '';
  for (let x = x0 - step + s; x < x1; x += step) {
    d += `Q${r1(x + step * .62)} ${r1(y + 6)} ${r1(x + step * .56)} ${r1(y - h)}Q${r1(x + step * .98)} ${r1(y - h * .72)} ${r1(x + step)} ${y}`;
    c += `M${r1(x + step * .2)} ${r1(y + 3)}Q${r1(x + step * .6)} ${r1(y - 2)} ${r1(x + step * .57)} ${r1(y - h + 7)}`;
  }
  return card(d + `V${y + 520}Z`, fill, { edge: 3, thick: 4, inside: line(c, crest, 5, 'opacity=".55"') });
}
const cloudCard = (x, y, s, fill, rim = '#8FA8CC') => `<g transform="translate(${r1(x)} ${y}) scale(${s})">${card('M-210 52C-250 4 -190 -44 -140 -24C-128 -96 -34 -112 0 -58C40 -116 142 -92 136 -30C196 -50 246 6 212 52Z', fill, { edge: 3, thick: 4, inside: line('M-186 22C-190 -10 -150 -18 -122 0M-104 -40C-84 -84 -30 -80 -6 -36M34 -52C64 -88 118 -70 116 -20', rim, 7, 'opacity=".6"') })}</g>`;
const gull = (x, y, s, fl) => line(`M${r1(x - 26 * s)} ${r1(y - 12 * s * fl)}Q${r1(x - 10 * s)} ${r1(y - 14 * s * fl - 4)} ${r1(x)} ${y}Q${r1(x + 10 * s)} ${r1(y - 14 * s * fl - 4)} ${r1(x + 26 * s)} ${r1(y - 12 * s * fl)}`, '#F6EBD8', r1(6 * s));
function candle(x, y, h, t, i = 0) {
  const f = .85 + .15 * Math.sin(t * 13 + i * 2.1) + .08 * Math.sin(t * 23 + i), l = 3 * Math.sin(t * 5 + i * 1.7);
  return glowDot(x, y - h - 14, 74, '#FFC766', .62 * f) + card(rect(x - 9, y - h, 18, h), '#FBF1DC', { edge: 2, thick: 2, shadow: 'tiny' })
    + `<path d="M${x} ${y - h - 2}Q${x - 11} ${y - h - 16} ${r1(x + l)} ${r1(y - h - 40 * f)}Q${x + 11} ${y - h - 16} ${x} ${y - h - 2}Z" fill="#FFB63E"/><path d="M${x} ${y - h - 4}Q${x - 5} ${y - h - 13} ${r1(x + l * .5)} ${r1(y - h - 24 * f)}Q${x + 5} ${y - h - 13} ${x} ${y - h - 4}Z" fill="#FFF6D2"/>`;
}
const rose = (x, y, r, c, d = '#00000026') => `<circle cx="${r1(x)}" cy="${r1(y)}" r="${r}" fill="${c}" stroke="#F6E8CF" stroke-width="2.5"/><path d="M${r1(x - r * .5)} ${r1(y)}Q${r1(x)} ${r1(y - r * .8)} ${r1(x + r * .5)} ${r1(y)}Q${r1(x)} ${r1(y + r * .6)} ${r1(x - r * .2)} ${r1(y + r * .1)}" fill="none" stroke="${d}" stroke-width="3"/>`;
// flowers along a line: pts = [[x,y],...]
function garland(pts, seed = 5, big = 1) {
  const r = rnd(seed), L = ['#2C5B46', '#3C7257', '#244C3B']; let g = '', fl = '';
  pts.forEach(([x, y], i) => { for (let k = 0; k < 3; k++) { const a = r() * 360; g += `<path d="M0 0Q14 -13 36 0Q14 13 0 0Z" fill="${L[(i + k) % 3]}" transform="translate(${r1(x)} ${r1(y)}) rotate(${r1(a)}) scale(${big})"/>`; } if (i % 2 === 0) fl += rose(x + r() * 8 - 4, y + r() * 8 - 4, (11 + r() * 6) * big, ['#FFFDF5', '#B3202F', '#F3C9C0', '#FFFDF5'][i / 2 % 4]); });
  return `<g filter="url(#tiny)">${g}${fl}</g>`;
}
const swag = (x0, y0, x1, y1, sag, n) => [...Array(n + 1)].map((_, i) => { const u = i / n; return [x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + sag * 4 * u * (1 - u)]; });
function lancet(x, y, w, h, seed) {          // coloured church window with a pointed top
  const d = `M${x} ${y + h}V${y + w * .8}Q${x + w * .06} ${y + w * .2} ${x + w / 2} ${y}Q${x + w * .94} ${y + w * .2} ${x + w} ${y + w * .8}V${y + h}Z`;
  const r = rnd(seed), P = ['#3C6E9E', '#C5452D', '#E0A63A', '#2F7F74', '#7B3F74', '#5C94C4']; let g = '';
  for (let j = 0; j * 58 < h; j++) for (let i = 0; i < 3; i++) g += `<path d="M${x + i * w / 3} ${y + j * 58}h${w / 3}l${(j % 2 ? 1 : -1) * 12} 58h${-w / 3}Z" fill="${P[Math.floor(r() * 6)]}" stroke="#2A1B22" stroke-width="5"/>`;
  return card(d, '#3C6E9E', { edge: 10, thick: 6, inside: g + `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#FFE7B0" opacity=".16"/>` });
}
// guests seen from behind, dark, right in front of the camera. cry 0..1 lifts a handkerchief
function guestBack(x, y, s, kind, cry = 0, sway = 0) {
  const K = { bun: ['#4A2338', '#2B1A22'], hat: ['#2B3350', '#1E1B26'], bald: ['#3A3230', '#9C6F58'], lady: ['#5B2B2E', '#3B2420'] }[kind], rim = { edge: 3, thick: 3, shadow: 'deep' };
  const head = kind === 'bald' ? card(curve([[-58, 10], [-62, -50], [0, -104], [62, -50], [58, 10], [0, 34]]), K[1], { ...rim, inside: '<path d="M-70 -14Q0 20 70 -14V60H-70Z" fill="#4A3A34"/>' })
    : card(curve([[-66, 24], [-74, -44], [0, -112], [74, -44], [66, 24], [0, 48]]), K[1], { ...rim, inside: line('M-40 -70Q-52 0 -34 40M0 -96V44M40 -70Q52 0 34 40', '#ffffff18', 7) });
  const top = kind === 'bun' ? card(curve([[-40, -118], [0, -160], [40, -118], [0, -92]]), K[1], rim) : kind === 'hat' ? card('M-118 -52Q0 -20 118 -52Q104 -78 62 -80V-150Q0 -168 -62 -150V-80Q-104 -78 -118 -52Z', '#1B1822', { ...rim, inside: '<path d="M-80 -96H80V-76H-80Z" fill="#8E2D2A"/>' })
    : kind === 'lady' ? card('M-112 -60Q-60 -146 30 -138Q120 -120 112 -56Q0 -26 -112 -60Z', '#6E2236', { ...rim, inside: line('M-90 -66Q0 -44 94 -64', '#F2C14E', 7) }) + `<g filter="url(#tiny)">${rose(66, -96, 20, '#FFFDF5')}${rose(38, -112, 14, '#B3202F')}</g>` : '';
  const hanky = cry > 0 ? `<g transform="translate(${r1(104 - 26 * cry)} ${r1(150 - 150 * cry)}) rotate(${r1(-20 + 10 * sway)})">${line('M44 150L10 40', K[0], 56)}${card('M-34 -26L30 -40L44 24L6 14L-26 34Z', '#FFFDF5', { edge: 2, thick: 2, shadow: 'tiny' })}<circle cx="12" cy="26" r="24" fill="#C98F73"/></g>` : '';
  return `<g transform="translate(${x} ${y}) scale(${s}) rotate(${r1(sway * 2)})">${card(curve([[-52, 26], [-156, 96], [-184, 420], [184, 420], [156, 96], [52, 26]], true, .6), K[0], { ...rim, inside: line('M0 60V400', '#00000030', 8) })}${hanky}${head}${top}</g>`;
}
// the dead wife's picture: the same face as the bride. That is the whole story in one look
function mourningPicture(x, y, s, t) {
  const E2 = (a, b) => `M${-a} 0A${a} ${b} 0 0 1 ${a} 0A${a} ${b} 0 0 1 ${-a} 0Z`, oval = E2(112, 148), f = { turn: .18, look: .1, tilt: -3, lid: .12, mouth: 'smile', browL: -4, browR: 4, plain: true };
  return `<g transform="translate(${x} ${y}) scale(${s})">${line('M-92 420L-20 -170M92 420L20 -170M0 -150V400M-66 210H66', '#4A2A1E', 20)}
${card(E2(142, 180), '#C9953C', { edge: 4, thick: 8, shadow: 'deep', inside: `<path d="${oval}" fill="none" stroke="#8E6216" stroke-width="16"/>` })}
<clipPath id="mpic"><path d="${oval}"/></clipPath><g clip-path="url(#mpic)"><rect x="-120" y="-160" width="240" height="320" fill="#7FA3A0"/><path d="M-130 170Q-90 70 0 72Q90 70 130 170Z" fill="#2F7A5F"/>${headBride(0, 6, .64, f)}</g>
${card('M58 -176L176 -66L150 -36L30 -150Z', '#17131A', { edge: 2, thick: 3, shadow: 'tiny' })}
${card('M-168 156H168V232H-168Z', '#FFF9EA', { edge: 3, thick: 4, inside: `<text x="0" y="190" text-anchor="middle" font-family="Georgia" font-weight="700" font-size="36" fill="${C.ink}">Beatrice</text><text x="0" y="220" text-anchor="middle" font-family="Georgia" font-style="italic" font-size="25" fill="#8E2D2A">lost to the sea</text>` })}
${garland([[-134, 110], [-112, 140], [-84, 158], [84, 158], [112, 140], [134, 110], [146, 78]], 9, 1.1)}</g>${candle(x - 150 * s, y + 400 * s, 70, t, 3)}${candle(x + 150 * s, y + 400 * s, 96, t, 5)}`;
}
// what really happened, as a shadow: he pushes, she goes over the edge. t: 0 = before, .3 = push, 1 = gone. s = size of the figures
// swap = true: the woman pushes the man (richChurch turns it round, so she comes from the right)
function shoveShadow(x0, y0, s, t, strength = .95, swap = false) {
  const q = s / .43, H0 = 840 * s, a = mv('shove', .83 + t * .95, 'a', SHT), push = clampV((t - .28) / .12, 0, 1), fall = clampV((t - .4) / .6, 0, 1);
  const ax = x0 + (a.x - .1) * H0, bx = x0 + mixV(.5, .66, push) * H0 * 1.05 + fall * 60 * q, by = y0 + 34 * q + fall * fall * 640 * q;
  const him = { legs: true, lean: a.lean + (push >= 1 ? 6 : 0) + 13 * clampV((t - .72) / .18, 0, 1) * (1 - clampV((t - 1.12) / .13, 0, 1)), armL: { ...a.far, hand: 'open' }, armR: { ...a.near, hand: 'open', flip: -1 }, face: { turn: .95, mouth: 'closed' } };
  const her = { legs: true, veilSway: -24, lean: 18 * push + 70 * fall, armL: { el: [-170, 60], wr: [-215, -60 + fall * 20], hand: 'open' }, armR: { el: [165, 50], wr: [190, -75], hand: 'open', flip: -1 }, face: { turn: -.9, mouth: 'round' } };
  if (push <= 0) { her.armL = { el: [-150, 215], wr: [-60, 300], hand: 'fist' }; her.armR = { el: [150, 215], wr: [60, 300], hand: 'fist', flip: -1 }; }
  const ed = x0 + 205 * q, gy = y0 + 292 * q, sea = gy + 330 * q, sp = clampV((t - .92) / .3, 0, 1), u = Math.sin(sp * Math.PI);
  return `<g opacity="${strength}" filter="url(#shade)"><path d="M${x0 - 460 * q} ${gy}H${ed}L${ed + 20 * q} ${gy + 44 * q}L${ed - 24 * q} ${gy + 170 * q}L${ed + 6 * q} ${gy + 300 * q}L${ed - 30 * q} ${gy + 520 * q}H${x0 - 460 * q}Z"/>
<path d="M${ed - 60 * q} ${sea}q40 -26 80 0t80 0t80 0t80 0t80 0V${sea + 260 * q}H${ed - 60 * q}Z" opacity=".8"/>${u > 0 ? `<path d="M${bx - 90 * q} ${sea}Q${bx - 50 * q} ${sea - 170 * q * u} ${bx - 20 * q} ${sea - 40 * q}Q${bx} ${sea - 230 * q * u} ${bx + 24 * q} ${sea - 40 * q}Q${bx + 60 * q} ${sea - 150 * q * u} ${bx + 90 * q} ${sea}Z"/>` : ''}</g>
${truth(swap ? bride : theo, ax, y0 + (swap ? 58 * q : 0), s, him, '', strength)}${sp < .2 ? truth(swap ? theo : bride, bx, by - (swap ? 58 * q : 0), s, swap ? { ...her, face: { turn: -.9, mouth: 'wide' } } : her, '', strength) : ''}`;
}

// ---------- the church over the sea ----------
function richChurch({ cast = [], arthurPose = null, arthurAt = [220, 1290, .48], brideShadowPhase = null, brideShadowAt = [905, 620, .94], shadowCast = [], shove = null, cat = null, stageW = 1700, t = 0, lampOn = 1, mothAt = null, cam = [0, 0, W, H], cap = null, extraFg = '', cry = 0, sad = 1 } = {}) {
  const A = 1480, r = rnd(41);
  // 1. far away: evening sky, clouds, lighthouse, moving sea
  const beam = Math.sin(t * .9);
  const far = `<defs><linearGradient id="chS" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#232B57"/><stop offset=".55" stop-color="#6B4A78"/><stop offset=".85" stop-color="#D97F5C"/><stop offset="1" stop-color="#F4B774"/></linearGradient></defs><rect x="-260" y="-60" width="900" height="1010" fill="url(#chS)"/>`
    + glowDot(140, 330, 190, '#CDE', .8) + `<circle cx="140" cy="330" r="56" fill="#FFF3D2"/><circle cx="124" cy="314" r="11" fill="#E6D6B0" opacity=".6"/>`
    + cloudCard(40 + t * 5, 520, .9, '#4B3E6B', '#C98FA0') + cloudCard(330 + t * 3, 640, .74, '#7C4E70', '#F0B090') + cloudCard(90 + t * 7, 760, .62, '#B5655F', '#FBD0A0')
    + card('M-120 950L-60 880L60 862L190 905L250 950Z', '#3A3350', { edge: 3, thick: 3 }) + `<path d="M70 742L${r1(70 + 520 * beam)} ${r1(700 - 40 * Math.abs(beam))}L${r1(70 + 520 * beam)} ${r1(800 + 20 * Math.abs(beam))}Z" fill="#FFF0BE" opacity=".22"/>`
    + card('M50 870L56 760H84L90 870Z', '#EADCC4', { edge: 3, thick: 3, shadow: 'tiny', inside: '<path d="M40 800H100V824H40Z" fill="#B3402F"/>' }) + card('M50 760V732H90V760Z', '#FFE28A', { edge: 3, thick: 2, shadow: 'tiny' }) + glowDot(70, 746, 60, '#FFC766', .8);
  const sea = waveRow(960, 150, 26, t * 16, '#3B4F7C', '#F6C9A0', -160, 560) + waveRow(1010, 180, 34, -t * 22, '#2F4672', '#E9C7B8', -160, 560) + waveRow(1072, 210, 40, t * 28, '#263C66', '#DDEBF2', -160, 560) + [0, 1, 2, 3].map(i => gull(60 + i * 86 + t * (14 + i * 3), 420 + i * 48 + Math.sin(t * 2 + i) * 10, .8 - i * .1, Math.sin(t * 7 + i * 1.4))).join('');
  // 2. the wall: old stones, and in the middle a bright arch. It is the screen for the shadows, so it stays calm
  let st = ''; const T = ['#BFA887', '#B79F7E', '#C7B190', '#AE9674'];
  for (let y = 60, k = 0; y < 1000; y += 86, k++) for (let x = 400 - (k % 2) * 70; x < stageW; x += 158) st += `<rect x="${x}" y="${y}" width="152" height="80" rx="7" fill="${T[Math.floor(r() * 4)]}"/>`;
  const gothic = (x0, x1, top, sp, bot) => `M${x0} ${bot}V${sp}Q${x0 + 6} ${top + (sp - top) * .34} ${(x0 + x1) / 2} ${top}Q${x1 - 6} ${top + (sp - top) * .34} ${x1} ${sp}V${bot}Z`;
  const wallBg = `<g filter="url(#sh)"><rect x="400" y="-40" width="${stageW}" height="1540" fill="#94805F"/>${st}</g>` + lancet(1330, 300, 128, 560, 77) + lancet(1520, 300, 128, 560, 23)
    + card(gothic(556, 1224, 70, 470, 1010), '#8B7566', { edge: 5, thick: 9, shadow: 'deep', inside: line('M590 1010V480Q596 230 890 108Q1184 230 1190 480V1010', '#A8927F', 9) })
    + card(gothic(612, 1168, 146, 490, 1010), '#EBD4A6', { edge: 4, thick: 5, inside: `<defs><radialGradient id="rcP" gradientUnits="userSpaceOnUse" cx="890" cy="600" r="520"><stop offset="0" stop-color="#FFF0C6"/><stop offset=".55" stop-color="#F5C987"/><stop offset="1" stop-color="#C98B57"/></radialGradient></defs><rect x="600" y="100" width="600" height="920" fill="url(#rcP)"/>` });
  const shaft = `<path d="M1340 420L1450 420L1080 1420L820 1420Z" fill="#F6B25E" opacity=".13"/><path d="M1530 420L1640 420L1340 1420L1120 1420Z" fill="#7FB4E0" opacity=".13"/>`;
  const col = (x, s2) => card(rect(x - 36, 130, 72, 1290), '#A8927A', { edge: 4, thick: 7, shadow: 'deep', inside: `<rect x="${x + 8}" y="100" width="30" height="1340" fill="#00000026"/>` + line(`M${x - 18} 140V1420`, '#C7B498', 8) }) + card(`M${x - 62} 90H${x + 62}L${x + 40} 156H${x - 40}Z`, '#C2AC90', { edge: 3, thick: 5 }) + card(rect(x - 54, 1380, 108, 46), '#C2AC90', { edge: 3, thick: 5 })
    + garland([...Array(17)].map((_, i) => [x + Math.sin(i * .95) * 40, 180 + i * 62]), s2, .92);
  const beams = card(rect(380, -40, stageW, 110), '#4A2A1E', { thick: 9, shadow: 'deep', inside: line('M380 26H2100', '#6B4030', 9) }) + [470, 1262].map(x => card(`M${x - 24} 60L${x + 150} 60L${x + 24} 214H${x - 24}Z`, '#5A3425', { edge: 3, thick: 5 })).join('');
  const cloths = garland(swag(500, 150, 890, 92, 58, 17), 13) + garland(swag(890, 92, 1262, 150, 58, 17), 14) + garland(swag(1262, 150, 1700, 110, 90, 17), 15);
  // 3. panels, candles, altar, the picture of the dead wife
  const panel = card(rect(400, 1000, stageW, 420), '#5E3829', { thick: 6, inside: [...Array(9)].map((_, i) => `<rect x="${438 + i * 152}" y="1040" width="118" height="330" rx="8" fill="#4B2B20"/><path d="M${438 + i * 152} 1370V1040h118" stroke="#8A5540" stroke-width="6" fill="none"/>`).join('') }) + card(rect(390, 984, stageW, 30), '#7E4D38', { edge: 3, thick: 6 });
  const cnd = [[540, 74], [590, 52], [1210, 66], [1290, 92], [1340, 58], [1390, 78]].map(([x, h], i) => candle(x, 984, h, t, i)).join('');
  const altar = card(rect(640, 1180, 430, 230), '#F4EADB', { edge: 4, thick: 7, shadow: 'deep', inside: [...Array(9)].map((_, i) => line(`M${664 + i * 48} 1190Q${656 + i * 48} 1300 ${668 + i * 48} 1410`, '#D9C9B4', 6)).join('') + '<path d="M640 1240H1070" stroke="#C9953C" stroke-width="10"/>' }) + card(rect(612, 1158, 486, 32), '#FFFDF5', { edge: 3, thick: 5 }) + garland(swag(630, 1200, 1080, 1200, 46, 15), 21);
  const pic = sad ? mourningPicture(1226, 1010, .92, t) : '';
  // 4. floor: steps, red carpet with a pattern, rose petals
  let pet = ''; for (let i = 0; i < 46; i++) { const x = 480 + r() * 900, y = 1440 + r() * 560; pet += `<ellipse cx="${r1(x)}" cy="${r1(y)}" rx="${r1(9 + r() * 7)}" ry="${r1(5 + r() * 4)}" fill="${['#F3C9C0', '#FFFDF5', '#D9465A'][i % 3]}" transform="rotate(${r1(r() * 180)} ${r1(x)} ${r1(y)})"/>`; }
  const floorSvg = card(rect(-160, 1490, stageW + 400, 900), '#6E4130', { inside: [...Array(13)].map((_, i) => `<path d="M${-60 + i * 150} 1490L${-420 + i * 230} 2390" stroke="#50291E" stroke-width="8"/>`).join('') + line('M-160 1600H2200M-160 1760H2200M-160 1980H2200', '#50291E', 5, 'opacity=".5"') + `<path d="M560 1490H1220L1440 2390H340Z" fill="#8E1F33"/><path d="M592 1490L384 2390M1188 1490L1396 2390" stroke="#E0A63A" stroke-width="13"/>` + [0, 1, 2, 3, 4].map(i => `<path d="M890 ${1540 + i * 150}l${46 + i * 8} 44l${-46 - i * 8} 44l${-46 - i * 8} -44Z" fill="none" stroke="#C9953C" stroke-width="7" opacity=".7"/>`).join('') });
  const dais = card(rect(470, 1448, 1180, 62), '#7E6B5A', { edge: 4, thick: 7, inside: line('M470 1466H1700', '#A08C78', 7) }) + card(rect(510, 1392, 1120, 60), '#A3907B', { edge: 4, thick: 6, inside: line('M510 1410H1700', '#C7B49C', 7) }) + `<path d="M640 1396H1150L1180 1506H600Z" fill="#8E1F33" stroke="#E0A63A" stroke-width="7"/>`;
  // the open side: pillar, low wall, white cloth in the wind
  const blow = Math.sin(t * 1.7) * 26 + Math.sin(t * 2.9) * 12;
  const side = card('M-260 -40H470V1500H396V540Q396 176 196 176Q-6 176 -6 540V1500H-260Z', '#6B5866', { edge: 6, thick: 11, shadow: 'deep', inside: line('M14 1500V540Q14 196 196 196Q378 196 378 540V1500', '#93798A', 10) + [...Array(8)].map((_, i) => line(`M400 ${300 + i * 150}H470`, '#4C3D4A', 6)).join('') })
    + card(rect(-260, 1140, 700, 380), '#6B5866', { edge: 5, thick: 8, inside: line('M-200 1166H430', '#A08898', 9) + line('M-200 1290H430M-200 1410H430M60 1180V1290M210 1290V1410M330 1180V1290', '#4C3D4A', 6) })
    + card(curve([[18, 300], [96, 214], [110 + blow * .3, 520], [70 + blow, 860], [120 + blow * 1.6, 1130], [22 + blow * .8, 1120], [28, 760]], true, .7), '#F6EDE4', { edge: 3, thick: 4, inside: line(`M60 300Q${66 + blow * .4} 700 ${70 + blow} 1120`, '#D6C6C4', 8) }) + garland(swag(10, 1140, 420, 1140, 40, 13), 31) + candle(300, 1140, 70, t, 8) + candle(352, 1140, 100, t, 9);
  // 5. people
  const sh = shadowCast.map(q => truth(q.fn, q.sx ?? (q.x + 120), q.sy ?? (q.y - 120), q.ss ?? q.s, q.shadowPose || q.pose, q.shadowProp || '', .82)).join('') + (shove ? `<clipPath id="shvC"><path d="${gothic(612, 1168, 146, 490, 1010)}"/></clipPath><g clip-path="url(#shvC)">${shove[5] ? `<g transform="translate(1850 0) scale(-1 1)">${shoveShadow(...shove)}</g>` : shoveShadow(...shove)}</g>` : '')
    + (brideShadowPhase !== null ? cliffClimbShadow(...brideShadowAt, brideShadowPhase, { veilSway: Math.sin(t * 6) * 14 }) : '');
  const foot = (x, y, s, fn) => `<ellipse cx="${r1(x)}" cy="${r1(y + (fn === bride ? 562 : 702) * s)}" rx="${r1(128 * s)}" ry="${r1(24 * s)}" fill="#140A12" opacity=".5"/>`;
  const all = [...cast.map(q => [q.fn, q.x, q.y, q.s, q.pose]), ...(arthurPose ? [[arthur, ...arthurAt, arthurPose]] : [])];
  const people = all.map(q => foot(q[1], q[2], q[3], q[0])).join('') + all.map(q => `<g filter="url(#deep)">${q[0](q[1], q[2], q[3], q[4])}</g>`).join('');
  const rail = garland([...Array(27)].map((_, i) => [500 + i * 34, 1530 + Math.sin(i * .9) * 9]), 51, 1.05);
  // 6. right in front of the camera: benches and guests, nearer things move more
  const guests = par(cam, -.10, card(rect(-160, 1960, 700, 460), '#3E211B', { edge: 5, thick: 9, shadow: 'deep', inside: line('M-160 1990H540', '#6B4030', 9) }) + card(rect(1190, 1960, 700, 460), '#3E211B', { edge: 5, thick: 9, shadow: 'deep', inside: line('M1190 1990H1890', '#6B4030', 9) })
    + guestBack(120, 1846, .82, 'hat', 0, Math.sin(t * 1.1) * .8) + guestBack(400, 1868, .74, 'bun', cry, Math.sin(t * 1.4 + 1)) + guestBack(1300, 1850, .8, 'lady', cry * .9, Math.sin(t * 1.2 + 2)) + guestBack(1520, 1846, .82, 'bald', 0, Math.sin(t + 3) * .8), 540, 1100);
  let dust = ''; const r2 = rnd(97); for (let i = 0; i < 40; i++) { const x = r2() * 1500, y0 = r2() * 1500, v = 8 + r2() * 16; dust += `<circle cx="${r1(x + Math.sin(t * .8 + i) * 22)}" cy="${r1((y0 + t * v) % 1500)}" r="${r1(2 + r2() * 3)}" fill="#FFE9B8" opacity="${r3(.25 + .3 * Math.abs(Math.sin(t * 1.3 + i)))}"/>`; }
  for (let i = 0; i < 12; i++) { const x = 460 + r2() * 860, y0 = r2() * 1700, a = t * 60 + i * 40; dust += `<ellipse cx="${r1(x + Math.sin(t * 1.6 + i) * 46)}" cy="${r1((y0 + t * 95) % 1700)}" rx="12" ry="6" fill="${i % 2 ? '#F3C9C0' : '#FFFDF5'}" transform="rotate(${r1(a)} ${r1(x + Math.sin(t * 1.6 + i) * 46)} ${r1((y0 + t * 95) % 1700)})"/>`; }
  const back = PLACE_DEFS + OURS_DEFS + par(cam, .35, far) + par(cam, .2, sea) + wallBg + beams + sh + (mothAt ? moth(...mothAt) : '') + col(506, 61) + col(1262, 62) + cloths + panel + cnd + altar + pic + side + floorSvg + dais + pet;
  return svg(back + light(arthurAt[0] + 120, arthurAt[1] + 90, lampOn, 2300, stageW + 200) + shaft + people + extraFg + rail + (cat ? `<g filter="url(#deep)">${barnaby(cat.x, cat.y, cat.s, cat.pose)}</g>` : '') + dust + guests, cap ? caption(...cap) : '', cam);
}

// ---------- the cliff at night ----------
function richCliff({ cast = [], t = 0, lampOn = 1, cam = [0, 0, W, H], cap = null, stone = true, extra = '' } = {}) {
  const r = rnd(19); let stars = '';
  for (let i = 0; i < 70; i++) stars += `<circle cx="${r1(r() * 1700 - 100)}" cy="${r1(r() * 760)}" r="${r1(1.6 + r() * 2.6)}" fill="#FFF6DC" opacity="${r3(.3 + .6 * Math.abs(Math.sin(t * (1 + r() * 2) + i)))}"/>`;
  const sky = `<defs><linearGradient id="rcS" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#121A40"/><stop offset=".42" stop-color="#2C4377"/><stop offset=".72" stop-color="#6F6096"/><stop offset="1" stop-color="#E09A7C"/></linearGradient></defs><rect x="-300" y="-200" width="2200" height="1300" fill="url(#rcS)"/>${stars}`;
  const moon = globalThis.BIGMOON ? '' : glowDot(885, 400, 420, '#CDE', .9) + `<circle cx="885" cy="400" r="112" fill="#FFF3D2" stroke="#FFFBEA" stroke-width="5"/><circle cx="856" cy="372" r="22" fill="#E3D2A8" opacity=".55"/><circle cx="922" cy="430" r="15" fill="#E3D2A8" opacity=".5"/><circle cx="902" cy="352" r="9" fill="#E3D2A8" opacity=".5"/>`;
  const clA = cloudCard(140 + t * 9, 330, 1.25, '#263765', '#7F9BD0') + cloudCard(1150 + t * 7, 560, 1.35, '#34467A', '#A9BCE4') + cloudCard(640 + t * 6, 640, .8, '#4B4F86', '#B9B6DC');
  const clB = cloudCard(-60 + t * 18, 610, 1.5, '#3F4B80', '#A6B4E0') + cloudCard(1010 + t * 15, 760, 1.25, '#665C92', '#E3B7B4') + cloudCard(430 + t * 13, 800, .9, '#8D6C92', '#F2C4A8');
  // lighthouse far out, its light comes round again and again
  const b = Math.sin(t * 1.1), lh = card('M980 1010L1030 930L1170 905L1330 950L1400 1010Z', '#2E335C', { edge: 3, thick: 4 }) + `<path d="M1146 770L${r1(1146 + 900 * b)} ${r1(690 - 60 * Math.abs(b))}L${r1(1146 + 900 * b)} ${r1(850 + 60 * Math.abs(b))}Z" fill="#FFF0BE" opacity=".09"/>` + card('M1116 912L1126 790H1166L1176 912Z', '#F1E4CC', { edge: 3, thick: 4, inside: '<path d="M1100 826H1190V852H1100ZM1100 878H1190V900H1100Z" fill="#B3402F"/>' }) + card('M1120 790V752H1172V790Z', '#FFE28A', { edge: 3, thick: 3 }) + card('M1112 754L1146 722L1180 754Z', '#B3402F', { edge: 3, thick: 3 }) + glowDot(1146, 772, 90, '#FFC766', .9);
  const C2 = ['#3E5C92', '#35558C', '#2E4E84', '#28477A', '#234070', '#1E3966', '#1A335D'];
  const seaY = i => 1010 + i * 46 + i * i * 13, path = i => `<ellipse cx="${r1(900 + Math.sin(t * 2.3 + i * 1.7) * 16)}" cy="${seaY(i) + 16}" rx="${54 + i * 17}" ry="${6 + i}" fill="#FFF1C4" opacity="${r3(.8 - i * .08)}"/>`;
  const rocks = i => i === 3 ? stack(1240, 1330, 1) : i === 5 ? stack(960, 1700, 1.25) : '';
  function stack(x, y, s) { const u = (t * .55 + x) % 1, h = Math.sin(Math.min(1, u * 1.6) * Math.PI) * 130; return `<g transform="translate(${x} ${y}) scale(${s})"><path d="M-110 40Q-90 ${r1(-h)} -50 ${r1(-20 - h * .5)}Q-20 ${r1(-60 - h * 1.2)} 10 ${r1(-20 - h * .4)}Q60 ${r1(-h)} 104 40Z" fill="#F2FAFC" opacity=".82"/>${[0, 1, 2, 3, 4].map(k => `<circle cx="${-80 + k * 42}" cy="${r1(-40 - h * (1 + (k % 3) * .3))}" r="${7 - k % 3}" fill="#fff" opacity="${r3(h / 150)}"/>`).join('')}${card('M-74 70L-52 -40L-14 -92L26 -60L48 -8L80 70Z', '#40395C', { edge: 4, thick: 6, shadow: 'deep', inside: '<path d="M-14 -92L6 70H80L48 -8L26 -60Z" fill="#2C2846"/>' })}</g>`; }
  const sea = C2.map((c, i) => waveRow(seaY(i), 130 + i * 34, 20 + i * 9, (i % 2 ? -1 : 1) * t * (18 + i * 9), c, i < 2 ? '#F6CDB4' : '#DDF0F6') + path(i) + rocks(i)).join('');
  // the headland on the left: the lit church, the path with lanterns he brings her along, dark trees
  const tree = (x, y, s) => card(`M${x} ${y - 190 * s}Q${x + 46 * s} ${y - 70 * s} ${x + 30 * s} ${y}H${x - 30 * s}Q${x - 46 * s} ${y - 70 * s} ${x} ${y - 190 * s}Z`, '#1F3A3C', { edge: 2.5, thick: 3, shadow: 'tiny' });
  const land = card('M-300 1040Q60 900 330 960Q520 1000 700 1180Q770 1250 900 1400H-300Z', '#2F5250', { edge: 3, thick: 5, inside: '<path d="M250 990Q420 1050 330 1130Q250 1190 420 1300L560 1300Q380 1180 470 1110Q520 1050 300 984Z" fill="#B89A72" opacity=".85"/>' }) + tree(70, 975, .9) + tree(120, 985, .7) + tree(452, 1040, .72) + tree(494, 1066, .55)
    + `<g transform="translate(265 880) scale(.4)">${card('M-220 220L-215 18L0 -105L215 18L220 220Z', '#E8DAC2', { edge: 5, thick: 7, shadow: 'deep', inside: '<path d="M0 -105L215 18L220 220H60Z" fill="#00000022"/>' })}${card('M-250 28L0 -128L250 28L232 48L0 -96L-232 48Z', '#5B3B4C', { edge: 4, thick: 6 })}${card('M-56 -110V-310L0 -415L56 -310V-110Z', '#D8C8AE', { edge: 4, thick: 6, inside: '<ellipse cx="0" cy="-240" rx="18" ry="24" fill="#FFD978"/>' })}${card('M-72 -306L0 -435L72 -306Z', '#3A2B38', { edge: 4, thick: 5 })}${line('M0 -435V-485M-18 -462H18', '#F2C14E', 9)}${[-118, 118].map(x => `<path d="M${x - 28} 160V75Q${x} 34 ${x + 28} 75V160Z" fill="#FFE28A" stroke="#5A3A28" stroke-width="7"/>`).join('')}${card('M-36 220V116Q0 76 36 116V220Z', '#FFC766', { edge: 3, thick: 3 })}</g>` + glowDot(265, 930, 190, '#FFC766', .6)
    + [[372, 1044], [356, 1108], [330, 1166], [404, 1222]].map(([x, y], i) => line(`M${x} ${y}V${y - 34 - i * 5}`, '#2A1B22', 5) + glowDot(x, y - 40 - i * 5, 40 + i * 5, '#FFC766', .85 + .1 * Math.sin(t * 9 + i)) + `<circle cx="${x}" cy="${y - 40 - i * 5}" r="${5 + i}" fill="#FFF1C0"/>`).join('');
  // the cliff itself: big cut stones, light on the left side, dark towards the drop
  // broken layers of rock: thin ledges, every one a little darker, many small stones, no big cells
  const cw = rnd(33); let ledges = ''; const RK = ['#8A6E78', '#7A6072', '#6B546C', '#5E4A66', '#51405C', '#463752', '#3B2F48'];
  for (let k = 0; k < 9; k++) {
    const y = 1392 + k * 92, right = 836 - k * 19 - (k % 2) * 26; let d = `M-300 ${y + 150}V${y + 8}`;
    for (let x = -240; x < right - 40; x += 62 + cw() * 74) d += `L${r1(x)} ${r1(y + cw() * 34 - 12)}L${r1(x + 24 + cw() * 20)} ${r1(y + cw() * 26 + 4)}`;
    d += `L${right} ${r1(y + 6)}L${right - 26} ${y + 62}L${right - 12} ${y + 150}Z`; let cr = '';
    for (let q = 0; q < 8; q++) { const x = -200 + cw() * (right + 160); cr += line(`M${r1(x)} ${y + 26}l${r1(cw() * 22 - 11)} ${r1(24 + cw() * 30)}l${r1(cw() * 20 - 10)} ${r1(14 + cw() * 20)}`, '#2A1F36', 4, 'opacity=".4"'); if (q % 2) cr += `<path d="M${r1(x + 40)} ${y + 34}l${r1(44 + cw() * 40)} -8l12 12l-${r1(50 + cw() * 30)} 10Z" fill="#fff" opacity=".07"/>`; }
    ledges += card(d, RK[Math.min(6, k)], { edge: 1.6, thick: 4, shadow: 'tiny', inside: cr + `<path d="M${right - 190} ${y - 20}H${right + 20}V${y + 170}H${right - 130}Z" fill="#160F22" opacity=".34"/>` });
  }
  const base = Math.sin(t * 1.5), cliff = ledges + `<g opacity=".95">${waveRow(2010, 150, 44, t * 46, '#2A4C80', '#F2FAFC', -300, 1500)}${waveRow(2085, 190, 52, -t * 40, '#1F3B69', '#F2FAFC', -300, 1500)}</g><path d="M560 2030Q610 ${r1(1880 - 50 * base)} 660 1930Q700 ${r1(1810 - 80 * base)} 740 1920Q800 ${r1(1850 - 40 * base)} 850 2030Z" fill="#F2FAFC" opacity=".7"/>`;
  const wind = Math.sin(t * 2.1) * 9 + Math.sin(t * 3.7) * 5;
  const tuft = (x, y, s, i) => { const q = (wind + Math.sin(t * 4 + i) * 4) * s, B = (dx, h, c) => `<path d="M${r1(x + dx - 6 * s)} ${y}Q${r1(x + dx)} ${r1(y - h * .6 * s)} ${r1(x + dx + 16 * s + q)} ${r1(y - h * s)}Q${r1(x + dx + 8 * s)} ${r1(y - h * .5 * s)} ${r1(x + dx + 7 * s)} ${y}Z" fill="${c}"/>`; return `<g filter="url(#tiny)">${B(-24, 52, '#2F6B52')}${B(-6, 82, '#4F9A6D')}${B(14, 66, '#3C8060')}${B(30, 44, '#5FAF7B')}</g>`; };
  const flw = (x, y, c, i) => line(`M${x} ${y}Q${r1(x + 2)} ${y - 22} ${r1(x + 7 + wind * .5)} ${y - 42}`, '#2F6B52', 5) + rose(x + 7 + wind * .5, y - 46 + Math.sin(t * 3 + i) * 1.5, 11, c);
  const grass = card('M-300 1330Q380 1282 805 1312L842 1356Q790 1394 700 1384Q620 1420 540 1388Q440 1424 350 1392Q240 1430 140 1394Q0 1430 -300 1404Z', '#3B7A5A', { edge: 4, thick: 7, shadow: 'deep', inside: line('M-300 1346Q390 1300 800 1334', '#69B485', 12) + '<path d="M-300 1372Q300 1330 560 1346Q700 1352 800 1346L790 1376Q600 1370 420 1376Q200 1384 -300 1420Z" fill="#B89A72" opacity=".5"/>' });
  // her own grave: she stands next to it
  const grave = stone ? `<g transform="translate(-46 0)"><ellipse cx="318" cy="1334" rx="96" ry="13" fill="#140A12" opacity=".45"/>` + card('M242 1334V1166Q244 1084 318 1080Q392 1084 394 1166V1334Z', '#C9C6D6', { edge: 4, thick: 8, shadow: 'deep', inside: `<path d="M350 1080H400V1340H350Z" fill="#00000022"/><text x="318" y="1176" text-anchor="middle" font-family="Georgia" font-weight="700" font-size="31" fill="#2F2A3E">Beatrice</text><path d="M270 1192H366" stroke="#5B566E" stroke-width="4"/><text x="318" y="1222" text-anchor="middle" font-family="Georgia" font-style="italic" font-size="18.5" font-weight="700" fill="#2A2438">my dear wife</text><text x="318" y="1250" text-anchor="middle" font-family="Georgia" font-style="italic" font-size="18.5" font-weight="700" fill="#2A2438">lost to the sea</text>${line('M250 1290l26 -14l10 20M384 1110l-20 16l8 20', '#7D7A90', 5)}` }) + garland([[250, 1330], [276, 1322], [302, 1330], [330, 1322], [360, 1330], [386, 1324]], 71, .95) + '</g>' : '';
  const post = (x, y, h, a) => `<g transform="rotate(${a} ${x} ${y})">${card(rect(x - 9, y - h, 18, h + 8), '#8A6650', { edge: 3, thick: 4 })}</g>`;
  const fence = post(52, 1350, 132, -4) + post(150, 1344, 126, 3) + card('M30 1246L172 1254L170 1272L30 1264Z', '#7A5743', { edge: 3, thick: 3 }) + card('M34 1294L168 1300L168 1316L34 1312Z', '#7A5743', { edge: 3, thick: 3 }) + post(806, 1342, 96, 13) + card('M806 1262L884 1300L878 1316L802 1278Z', '#7A5743', { edge: 3, thick: 3 });
  const plants = [[-60, 1392, 1.1], [30, 1398, .9], [220, 1396, 1], [410, 1396, .8], [560, 1392, .9], [772, 1372, 1.05], [826, 1356, .8], [120, 1622, .8], [470, 1512, .75], [700, 1476, .8], [360, 1764, .8]].map((q, i) => tuft(...q, i)).join('') + [[96, 1398, '#FFFDF5'], [262, 1402, '#E0A63A'], [470, 1400, '#F3C9C0'], [620, 1396, '#FFFDF5'], [742, 1384, '#B3202F'], [-20, 1402, '#B3202F']].map((q, i) => flw(...q, i)).join('');
  const foot = cast.map(q => `<ellipse cx="${r1(q.x)}" cy="${r1(q.y + (q.fn === bride ? 562 : 702) * q.s)}" rx="${r1(128 * q.s)}" ry="${r1(22 * q.s)}" fill="#0B1420" opacity=".55"/>`).join('');
  const people = foot + cast.map(q => `<g filter="url(#deep)">${q.fn(q.x, q.y, q.s, q.pose)}</g>`).join('');
  // air: petals in the wind, sea spray; and dark grass right in front of the camera
  let air = ''; const r2 = rnd(7); for (let i = 0; i < 16; i++) { const v = 150 + r2() * 160, x = (r2() * 1500 + t * v) % 1500 - 100, y = 760 + r2() * 760 + Math.sin(t * 2 + i) * 40; air += `<ellipse cx="${r1(x)}" cy="${r1(y)}" rx="${r1(8 + r2() * 5)}" ry="5" fill="${['#FFFDF5', '#F3C9C0', '#D9465A'][i % 3]}" opacity=".9" transform="rotate(${r1(t * 200 + i * 50)} ${r1(x)} ${r1(y)})"/>`; }
  for (let i = 0; i < 16; i++) { const u = (t * .5 + i / 16) % 1; air += `<circle cx="${r1(860 + i * 24 + u * 60)}" cy="${r1(1560 - u * 330)}" r="${r1(6 - 4 * u)}" fill="#fff" opacity="${r3(.6 * (1 - u))}"/>`; }
  const front = par(cam, -.22, `<g filter="url(#soft3)">${[-40, 60, 170, 300, 440, 590].map((x, i) => tuft(x, 1990 + (i % 2) * 24, 3.4, i)).join('').replace(/#(2F6B52|4F9A6D|3C8060|5FAF7B)/g, '#14262C')}</g>`, 540, 1100);
  const inner = PLACE_DEFS + OURS_DEFS + par(cam, .6, sky) + par(cam, .5, moon + clA) + par(cam, .34, clB) + (globalThis.BIGMOON || '') + par(cam, .26, lh) + par(cam, .12, sea) + par(cam, .06, land) + cliff + grass + fence + grave;
  return svg(inner + light(600, 900, lampOn * .5, 2700, 1800) + people + extra + plants + air + front, cap ? caption(...cap) : '', cam);
}
