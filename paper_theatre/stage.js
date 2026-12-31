// The Alderwick study as a paper stage, 1080x1920. scene({owen, clara, rain, cam}) returns a complete SVG.
const W = 1080, H = 1920;
const rect = (x, y, w, h) => `M${x} ${y}H${x + w}V${y + h}H${x}Z`;
const rnd = (seed => () => (seed = (seed * 16807) % 2147483647) / 2147483647);
function wall() {
  let h = `<rect width="${W}" height="${H}" fill="#2C5A5C"/>`;
  for (let x = 40; x < W; x += 90) for (let y = 60, k = 0; y < 1000; y += 110, k++) h += `<path d="M${x + (k % 2) * 45} ${y}q16 24 0 48q-16 -24 0 -48Z" fill="#3A6E6E"/>`;
  h += card(rect(-20, 985, W + 40, 520), '#6B3B2A', { thick: 7, inside: [0, 1, 2, 3, 4, 5].map(i => `<rect x="${20 + i * 180}" y="1035" width="140" height="400" rx="6" fill="#5A2F22"/><path d="M${20 + i * 180} 1435V1035H${160 + i * 180}" stroke="#8A5138" stroke-width="6" fill="none"/>`).join('') });
  return h + card(rect(-20, 968, W + 40, 26), '#8A5138');
}
function windowPiece(x, y, rain, lightning = 0) {
  const r = rnd(77); let drops = '';
  for (let i = 0; i < 46; i++) { const a = r() * 300, s = 260 + r() * 260, b = (r() * 520 + rain * s) % 560 - 20; drops += `<path d="M${a} ${b}l-9 34" stroke="#D5ECF5" stroke-width="${3 + r() * 2}" stroke-linecap="round" opacity="${.35 + r() * .5}"/>`; }
  const skyCol = lightning > 0.1 ? '#B8DAF5' : '#3F6FA3';
  const bolt = lightning > 0.25 ? `<path d="M126 10L98 110H136L108 210L168 96H130Z" fill="#FFFDF2" opacity="${lightning}"/>` : '';
  // Flooded stone bridge silhouette in the window valley
  const bridge = `<path d="M0 440H300V520H0Z" fill="#1E3F66"/><path d="M10 430Q75 390 140 430M160 430Q225 390 290 430" stroke="#2D4B70" stroke-width="14" fill="none"/>`;
  const sky = `<rect width="300" height="520" fill="${skyCol}"/><circle cx="214" cy="96" r="44" fill="#F3EBCB"/><path d="M-10 150q60 -50 120 -10q50 -46 110 0q60 -20 100 20V230H-10Z" fill="#5B8ABB"/><path d="M0 520V400l40 -30v-46l26 -26l26 26v40l50 24v-70h36v70l52 -34l70 40V520Z" fill="#26456F"/>${bridge}${bolt}<path d="M60 344h12v18H60zM166 352h12v18h-12zM246 420h14v20h-14z" fill="#F2C14E"/>`;
  const bars = [[-16, -16, 332, 24], [-16, 512, 332, 24], [-16, -16, 24, 552], [292, -16, 24, 552], [140, 0, 18, 520], [0, 170, 300, 16], [0, 345, 300, 16]].map(b => card(rect(...b), '#8A5138', { edge: 3, thick: 3, shadow: 'tiny' })).join('');
  const cloth = f => card(f < 0 ? curve([[-90, -50], [10, -50], [30, 120], [-8, 330], [-30, 420], [-34, 590], [-96, 600], [-84, 300]], true, .7) : curve([[290, -50], [390, -50], [386, 300], [396, 600], [334, 590], [330, 420], [308, 330], [270, 120]], true, .7), '#A8382F', { thick: 6, inside: line(f < 0 ? 'M-54 -40Q-40 200 -66 590M-18 -40Q0 180 -46 420' : 'M354 -40Q340 200 366 590M318 -40Q300 180 346 420', '#7E2620', 9) });
  return `<g transform="translate(${x} ${y})"><g filter="url(#sh)"><clipPath id="win"><rect width="300" height="520"/></clipPath><g clip-path="url(#win)">${sky}${drops}</g></g>${bars}${cloth(-1)}${cloth(1)}${card(rect(-110, -78, 520, 26), '#D9A441', { edge: 3 })}</g>`;
}
function shelf(x, y) {
  const r = rnd(31), cols = ['#C5452D', '#DDA02B', '#2F7280', '#7D2F52', '#E8D3A6', '#4C7A57', '#A8382F', '#3B2C4D']; let b = '';
  [0, 1, 2].forEach(k => { let a = 24; const base = 200 + k * 196; while (a < 370) { const w = 24 + r() * 24, h = 104 + r() * 52, c = cols[Math.floor(r() * 8)]; if (r() > .1 && a + w < 384) b += card(rect(a, base - h, w, h), c, { edge: 2.5, thick: 2, shadow: 'tiny', inside: `<path d="M${a} ${base - h + 18}h${w}M${a} ${base - 24}h${w}" stroke="#F6E8CF" stroke-width="5" opacity=".55"/>` }); a += w + 9; } b += card(rect(4, base, 400, 18), '#8A5138', { edge: 3, thick: 5, shadow: 'tiny' }); });
  return `<g transform="translate(${x} ${y})">${card(rect(-6, -16, 420, 640), '#3E2119', { thick: 7 })}${b}</g>`;
}
const clock = (x, y, hAng = 245, mAng = 30, s = 1) => `<g transform="translate(${x} ${y}) scale(${s})">${card(curve([[-62, 0], [0, -62], [62, 0], [0, 62]], true, 1.66), '#D9A441')}<circle r="47" fill="#FFF7E6"/>${[...Array(12)].map((_, i) => `<path d="M0 -42V-34" transform="rotate(${i * 30})" stroke="${C.ink}" stroke-width="5"/>`).join('')}<path d="M0 5V-24" transform="rotate(${hAng})" stroke="${C.ink}" stroke-width="8" stroke-linecap="round"/><path d="M0 7V-35" transform="rotate(${mAng})" stroke="${C.ink}" stroke-width="5" stroke-linecap="round"/><circle r="6" fill="#C5452D"/></g>`;
function will(x, y, s, t = '') {
  const l = (yy, w) => `<path d="M-150 ${yy}H${-150 + w}" stroke="#B9A98C" stroke-width="7" stroke-linecap="round"/>`;
  return `<g transform="translate(${x} ${y}) ${t} scale(${s})">${card('M-190 -250L186 -254L192 246L-186 252Z', '#FFF9EA', { thick: 3, inside: `<text x="0" y="-178" text-anchor="middle" font-family="Georgia" font-weight="700" font-size="46" fill="${C.ink}">Last Will</text><path d="M-90 -158H90" stroke="#C5452D" stroke-width="5"/>${l(-112, 300)}${l(-84, 280)}${l(-56, 296)}<text x="0" y="0" text-anchor="middle" font-family="Georgia" font-weight="700" font-size="42" fill="${C.ink}">£4,150,000</text><text x="0" y="44" text-anchor="middle" font-family="Georgia" font-size="32" fill="${C.ink}">to Owen Hale</text>${l(84, 220)}<path d="M-150 190H110" stroke="${C.ink}" stroke-width="3"/><text x="-146" y="174" font-family="Segoe Script" font-size="38" fill="#24408E">E. Alderwick</text>` })}<g filter="url(#tiny)"><circle cx="138" cy="118" r="33" fill="#A8382F"/><circle cx="138" cy="118" r="23" fill="#C5452D"/><text x="138" y="130" text-anchor="middle" font-family="Georgia" font-weight="700" font-size="34" fill="#8E2420">A</text></g></g>`;
}
const lamp = (x, y) => `<g transform="translate(${x} ${y})">${card(rect(-9, -150, 18, 150), '#D9A441', { edge: 3 })}${card(curve([[-66, 0], [-50, -24], [50, -24], [66, 0], [40, 12], [-40, 12]], true, .7), '#D9A441', { edge: 3 })}${card('M-52 -262L52 -262L98 -138L-98 -138Z', '#FFD978', { edge: 4, inside: '<path d="M-60 -262L-98 -138H-50L-28 -262ZM16 -262L30 -138H70L42 -262Z" fill="#FFEBB0"/><rect x="-100" y="-156" width="200" height="10" fill="#E08A2E"/>' })}</g>`;
function desk() {
  const legs = [70, 890].map(x => card(rect(x, 1420, 120, 330), '#5A2F22', { thick: 7, inside: line(`M${x + 24} 1430V1740M${x + 96} 1430V1740`, '#7A4531', 7) })).join('');
  return `<ellipse cx="540" cy="1752" rx="560" ry="42" fill="#140A12" opacity=".45"/>${legs}${card(rect(96, 1340, 888, 396), '#7A4531', { thick: 7, shadow: 'deep', inside: `<rect x="130" y="1580" width="820" height="122" rx="8" fill="#693826"/><path d="M130 1702V1580H950" stroke="#9A5E42" stroke-width="7" fill="none"/>` + [130, 420, 710].map(x => `<rect x="${x}" y="1372" width="240" height="178" rx="8" fill="#693826"/><path d="M${x} 1550V1372H${x + 240}" stroke="#9A5E42" stroke-width="7" fill="none"/><circle cx="${x + 120}" cy="1461" r="15" fill="#D9A441"/>`).join('') })}
${card('M118 1196L962 1196L1052 1332L28 1332Z', '#8F5238', { thick: 13, shadow: 'deep', inside: '<path d="M190 1212H890L954 1314H126Z" fill="#2F6B52"/><path d="M190 1212H890L954 1314H126Z" fill="none" stroke="#D9A441" stroke-width="5"/>' })}`;
}
const floor = () => `${card(rect(-20, 1490, W + 40, 460), '#A8653F', { inside: [0, 1, 2, 3, 4, 5, 6].map(i => `<path d="M${540 + (i - 3) * 190} 1490L${540 + (i - 3) * 330} 1930" stroke="#7E4529" stroke-width="7"/>`).join('') + '<path d="M250 1610H830L1010 1850H70Z" fill="#7D2F52"/><path d="M280 1632H800L942 1828H138Z" fill="none" stroke="#F2C14E" stroke-width="9"/>' })}`;
function frame() {
  const side = f => `M${f ? W + 30 : -30} -30H${f ? W - 34 : 34}Q${f ? W - 62 : 62} 480 ${f ? W - 30 : 30} 960T${f ? W - 38 : 38} 1950H${f ? W + 30 : -30}Z`;
  const val = 'M-30 -30H1110V96' + [...Array(6)].map((_, i) => `Q${1020 - i * 190} 196 ${930 - i * 190} 96`).join('') + 'H-30Z';
  return card(side(0), '#8E2D2A', { shadow: 'deep', thick: 8, inside: line('M8 -30V1950', '#6A1F20', 12) }) + card(side(1), '#8E2D2A', { shadow: 'deep', thick: 8, inside: line('M1072 -30V1950', '#6A1F20', 12) })
    + card(val, '#A8382F', { shadow: 'deep', thick: 8, inside: '<path d="M-30 28H1110" stroke="#F2C14E" stroke-width="12"/>' + [1, 2, 3, 4, 5].map(i => line(`M${i * 190 - 10} 34V120`, '#7E2620', 8)).join('') }) + card('M-30 1862H1110V1950H-30Z', '#5A2F22', { shadow: 'deep', thick: 0, inside: '<path d="M-30 1880H1110" stroke="#F2C14E" stroke-width="7"/>' });
}
const light = (x, y, k = 1, r = 1130, w = W) => `<defs><radialGradient id="warm" gradientUnits="userSpaceOnUse" cx="${x}" cy="${y}" r="${r}"><stop offset="0" stop-color="#FFF3D6"/><stop offset=".34" stop-color="#FFE2B4"/><stop offset=".62" stop-color="#C9A3A0"/><stop offset="1" stop-color="#5A5580"/></radialGradient><radialGradient id="glow" gradientUnits="userSpaceOnUse" cx="${x}" cy="${y}" r="${Math.round(r * 0.48)}"><stop offset="0" stop-color="#FFC35A" stop-opacity="${.62 * k}"/><stop offset=".35" stop-color="#FF9A3C" stop-opacity="${.2 * k}"/><stop offset="1" stop-color="#FF8A2C" stop-opacity="0"/></radialGradient><linearGradient id="cold" x1="0" y1="0" x2="1" y2=".55"><stop offset="0" stop-color="#6FB4FF" stop-opacity=".34"/><stop offset=".5" stop-color="#6FB4FF" stop-opacity="0"/></linearGradient></defs>
<g><rect width="${w}" height="${H + 400}" fill="url(#warm)" style="mix-blend-mode:multiply"/><rect width="${w}" height="${H + 400}" fill="url(#cold)" style="mix-blend-mode:screen"/><rect width="${w}" height="${H + 400}" fill="url(#glow)" style="mix-blend-mode:screen"/></g>`;
const caption = (words, hot, y = 1500) => { const n = words.join(' ').length * 33 + 70; return `<g filter="url(#sh)"><rect x="${540 - n / 2}" y="${y - 62}" width="${n}" height="96" rx="10" fill="#FFF9EA"/></g><text x="540" y="${y + 6}" text-anchor="middle" font-family="Archivo Black, Arial Black, Arial" font-weight="900" font-size="54" fill="${C.ink}">${words.map(w => w === hot ? `<tspan fill="#C5321F">${w}</tspan>` : w).join(' ')}</text>`; };
const svg = (inner, over = '', cam = [0, 0, W, H]) => `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${DEFS}<svg viewBox="${cam.join(' ')}" width="${W}" height="${H}" preserveAspectRatio="xMidYMid slice"><g filter="url(#paper)">${inner}</g></svg>${over}</svg>`;

function scene({ o, c, rain = 0, cam, cap, people = true, showFrame, oShadow, oShadowProp = '', lampOn = 1, lightning = 0 }) {
  const back = wall() + windowPiece(150, 300, rain, lightning) + shelf(600, 372) + clock(806, 278);
  const sh = (oShadow && typeof truth === 'function') ? (OURS_DEFS + `<defs><radialGradient id="pool2"><stop offset="0" stop-color="#FFD894" stop-opacity=".82"/><stop offset="1" stop-color="#D98A4A" stop-opacity="0"/></radialGradient></defs><ellipse cx="185" cy="640" rx="260" ry="420" fill="url(#pool2)"/>` + truth(owen, 130, 830, .88, oShadow, oShadowProp, .76)) : '';
  const ppl = people ? `<g filter="url(#deep)">${owen(300, 860, .86, o)}</g><g filter="url(#deep)">${clara(790, 880, .84, c)}</g>` : '';
  const fr = (showFrame ?? !cam) ? frame() : '';
  return svg(back + floor() + sh + ppl + desk() + lamp(530, 1250) + will(700, 1262, .5, 'matrix(1 0 -.28 .36 0 0)') + light(545, 1070, lampOn) + fr, cap ? caption(...cap) : '', cam);
}
function insert(cap, opts = {}) {
  const top = `<rect width="${W}" height="${H}" fill="#2F6B52"/><path d="M40 -10V1930M1040 -10V1930" stroke="#D9A441" stroke-width="10"/>` + card('M-40 1500L250 1420L420 1960H-40Z', '#E8D3A6') + will(520, 640, 2.5, 'rotate(-4)') + card(curve([[790, 1640], [930, 1580], [1060, 1660], [1040, 1820], [880, 1870], [780, 1780]]), '#26304F', { inside: '<ellipse cx="915" cy="1722" rx="72" ry="66" fill="#141A33"/>' });
  const hp = opts.arm || { el: [900, 1640], wr: [700, 1420], hand: 'point' };
  const a = arm([1010, 1980], hp, 150, '#F3E6CB', '#D9C39A', OWEN, 2.1);
  return svg(top + a + light(330, 760, .5), cap ? caption(...cap) : '', opts.cam);
}

// ---------- Episode 1 (one story) stage builders ----------
// Edith Vane's framed portrait with black mourning ribbon
function portraitEdith(x, y, s = 1, { look = 0, blur = false } = {}) {
  const bf = blur ? 'filter="url(#softBlur)"' : 'filter="url(#sh)"';
  const bDef = blur ? '<defs><filter id="softBlur"><feGaussianBlur stdDeviation="5.5"/></filter></defs>' : '';
  return `${bDef}<g transform="translate(${x} ${y}) scale(${s})" ${bf}>
${card(rect(-190, -250, 380, 500), '#B88228', { edge: 4, thick: 8, inside: `<rect x="-166" y="-226" width="332" height="452" fill="#4C2B28"/>` })}
<g clip-path="url(#pClip)"><defs><clipPath id="pClip"><rect x="-156" y="-216" width="312" height="432"/></clipPath></defs>
<rect x="-156" y="-216" width="312" height="432" fill="#5A332E"/>
${card(curve([[-100, 220], [-88, 92], [-28, 72], [28, 72], [88, 92], [100, 220]]), '#34243B', { shadow: false })}
${card(curve([[-34, 48], [34, 48], [40, 96], [0, 122], [-40, 96]]), '#F5EAD6', { shadow: false })}
${card(curve([[-64, -70], [-74, -12], [-56, 48], [0, 78], [56, 48], [74, -12], [64, -70], [34, -110], [-34, -110]]), '#DFB89A', { shadow: false })}
${card(curve([[-72, -32], [-80, -96], [-42, -138], [0, -146], [42, -138], [80, -96], [72, -32], [38, -76], [0, -92], [-38, -76]]), '#D5CFC7', { shadow: false, inside: line('M-52 -74Q0 -122 52 -74', '#FFFDF7', 6) })}
<circle cx="${-26 + look * 4}" cy="-12" r="11" fill="#FFFDF2"/><circle cx="${-26 + look * 7}" cy="-12" r="5.5" fill="#2A1B22"/>
<circle cx="${26 + look * 4}" cy="-12" r="11" fill="#FFFDF2"/><circle cx="${26 + look * 7}" cy="-12" r="5.5" fill="#2A1B22"/>
${line('M-16 32Q0 40 18 30', '#A4554A', 5)}
</g>
${card('M-205 -160L-86 -265L-38 -265L-205 -112Z', '#1D181E', { edge: 2, thick: 2, shadow: 'tiny' })}
</g>`;
}

// Close-up on wet signature "Edith Vane" with running ink tear + smoking candle + uncapped pen + Arthur's 5-fingered hand smearing ink
function wetWillScene({ inkDrop = 0.4, smear = 0, thumbLift = 0, blueThumb = 0, smoke = 0, rain = 0.3, lampOn = 1, cam = [0, 0, W, H], cap = null }) {
  const back = `<rect width="${W}" height="${H}" fill="#2C4E52"/>` + windowPiece(-80, -80, rain) + portraitEdith(680, 420, 1.12, { blur: true, look: 0 });
  const deskTop = card('M-40 990L1120 960L1140 1960H-40Z', '#7A4531', { thick: 10, inside: '<path d="M20 1030H1060L1100 1880H-20Z" fill="#2F6B52"/><path d="M48 1054H1032" stroke="#D9A441" stroke-width="6"/>' });
  // Snuffed smoking brass candlestick on left (visual clue of recent death!)
  const smY = (smoke * 90) % 70;
  const candle = `<g transform="translate(155 835)">
${card('M-54 170Q0 142 54 170L68 206H-68Z', '#D9A441', { edge: 3, thick: 4 })}
${card(rect(-22, 20, 44, 148), '#FFF4DA', { edge: 3, thick: 3, inside: line('M-6 24V86M10 24V58', '#E8D3A6', 6) })}
${line('M0 20V-4', '#2A1B22', 6)}
<path d="M0 -8Q${r1(16 * Math.sin(smoke * 5))} ${r1(-48 - smY * 0.4)} ${r1(-14 * Math.cos(smoke * 4))} ${r1(-100 - smY)}" fill="none" stroke="#DDE4EA" stroke-width="9" stroke-linecap="round" opacity="${r1(0.55 - 0.25 * Math.sin(smoke * 3))}"/></g>`;
  // Uncapped ink fountain pen resting cleanly at top-right margin (never overlapping "Edith Vane")
  const pen = `<g transform="translate(895 905) rotate(-32)" filter="url(#sh)">
${card('M-14 -120H14L18 110H-18Z', '#1F242C', { edge: 2, thick: 3 })}
${card('M-10 -120L0 -182L10 -120Z', '#D9A441', { edge: 2, thick: 2 })}
<circle cx="0" cy="-182" r="5" fill="#1E3A8A"/>
${card('M-16 140H16L14 225H-14Z', '#1F242C', { edge: 2, thick: 3 })}</g>`;
  const tearLen = 22 + inkDrop * 96;
  const smearStr = smear > 0.05 ? `<ellipse cx="${728 + smear * 84}" cy="1256" rx="${14 + smear * 72}" ry="${14 + smear * 14}" fill="#1E3A8A" opacity="${0.78 * Math.min(1, smear * 1.4)}" transform="rotate(8 ${728 + smear * 84} 1256)"/>` : '';
  const paper = card('M70 725L956 685L998 1525L52 1565Z', '#FFF9EA', {
    thick: 8,
    inside: `<text x="485" y="852" text-anchor="middle" font-family="Georgia" font-weight="700" font-size="52" fill="${C.ink}">Last Will &amp; Testament</text>
<path d="M210 878H760" stroke="#C5452D" stroke-width="7"/>
<path d="M150 968H860M150 1018H810M150 1068H760" stroke="#C4B598" stroke-width="11" stroke-linecap="round"/>
<path d="M150 1288H810" stroke="${C.ink}" stroke-width="5"/>
<text x="176" y="1258" font-family="Georgia, serif" font-style="italic" font-size="90" font-weight="700" fill="#1E3A8A">Edith Vane</text>
<path d="M210 1244Q360 1226 520 1244M595 1236Q670 1220 742 1238" stroke="#93C5FD" stroke-width="4" fill="none" opacity=".75"/>
<path d="M750 1236Q756 ${1236 + tearLen * 0.6} 748 ${1236 + tearLen}Q738 ${1236 + tearLen + 16} 732 ${1236 + tearLen}Q730 ${1236 + tearLen * 0.6} 738 1236Z" fill="#1E3A8A"/>
<circle cx="740" cy="${1236 + tearLen + 6}" r="${9 + inkDrop * 4}" fill="#1E3A8A"/>
${smearStr}
<circle cx="852" cy="1385" r="54" fill="#A8382F"/><circle cx="852" cy="1385" r="38" fill="#C5452D"/><text x="852" y="1403" text-anchor="middle" font-family="Georgia" font-weight="700" font-size="52" fill="#7E1E1B">M</text>`
  });
  // Full 5-fingered Arthur hand anchored off the bottom-right edge, blue ink aligned exactly on the pointing fingertip!
  let handSvg = '';
  if (smear > 0 || thumbLift > 0) {
    const wx = mixV(980, 825, Math.min(1, smear)) + thumbLift * 65;
    const wy = mixV(1880, 1445, Math.min(1, smear)) - thumbLift * 145;
    const el = [wx + 185, wy + 290];
    const rot = -26 + thumbLift * 14;
    const rad = rot * Math.PI / 180;
    const tipX = wx + (-24 * Math.cos(rad) - (-116) * Math.sin(rad)) * 1.55;
    const tipY = wy + (-24 * Math.sin(rad) + (-116) * Math.cos(rad)) * 1.55;
    const blueTip = blueThumb > 0.05 ? `<circle cx="${r1(tipX)}" cy="${r1(tipY)}" r="15" fill="#1E3A8A" opacity="${0.9 * blueThumb}"/>` : '';
    handSvg = `<g filter="url(#deep)">${arm([1240, 2140], { el, wr: [wx, wy], hand: 'point', rot }, 120, '#2F3640', '#FFF6E2', ARTHUR, 1.55)}${blueTip}</g>`;
  }
  return svg(back + deskTop + candle + paper + pen + handSvg + light(380, 760, lampOn, 1300), cap ? caption(...cap) : '', cam);
}

// Letter prop for Arthur in Shot 4: EXACT same paper from the opening ("Last Will & Testament", "Edith Vane", M seal)
function edithLetterProp(x, y, s, t = '') {
  const l = (yy, w) => `<path d="M-150 ${yy}H${-150 + w}" stroke="#B9A98C" stroke-width="7" stroke-linecap="round"/>`;
  return `<g transform="translate(${x} ${y}) ${t} scale(${s})">${card('M-190 -250L186 -254L192 246L-186 252Z', '#FFF9EA', { thick: 3, inside: `<text x="0" y="-176" text-anchor="middle" font-family="Georgia" font-weight="700" font-size="34" fill="${C.ink}">Last Will &amp; Testament</text><path d="M-110 -158H110" stroke="#C5452D" stroke-width="5"/>${l(-112, 300)}${l(-82, 280)}${l(-52, 296)}${l(-12, 260)}${l(34, 290)}<path d="M-150 184H110" stroke="${C.ink}" stroke-width="4"/><text x="-146" y="168" font-family="Georgia, serif" font-style="italic" font-weight="700" font-size="38" fill="#1E3A8A">Edith Vane</text><ellipse cx="106" cy="156" rx="34" ry="12" fill="#1E3A8A" opacity=".55"/>` })}<g filter="url(#tiny)"><circle cx="138" cy="118" r="33" fill="#A8382F"/><circle cx="138" cy="118" r="23" fill="#C5452D"/><text x="138" y="130" text-anchor="middle" font-family="Georgia" font-weight="700" font-size="34" fill="#7E1E1B">M</text></g></g>`;
}

// Letter turned toward viewer with Edith's words writing themselves + £4,200,000 reveal + portrait behind looking at us
function letterScene({ writeFrac = 1, amountFrac = 0, portraitLook = 0.2, handHold = true, rain = 0.4, lampOn = 1, cam = [0, 0, W, H], cap = null }) {
  const back = `<rect width="${W}" height="${H + 200}" fill="#2C5A5C"/>` + portraitEdith(540, 390, 0.96, { look: portraitLook, blur: false });
  const lines = [
    ['One of you', 730],
    ['poisoned my tea.', 800],
    ['Prove who,', 890],
    ['before midnight,', 960],
    ['and everything I own', 1030],
    ['is yours.', 1100]
  ];
  const totalChars = lines.reduce((a, b) => a + b[0].length, 0);
  let shown = Math.floor(clampV(writeFrac, 0, 1) * totalChars);
  let tipX = 540, tipY = 730;
  const textSvg = lines.map(([str, yy]) => {
    const take = Math.max(0, Math.min(str.length, shown));
    shown -= take;
    if (take > 0) {
      tipX = 540 - str.length * 11 + take * 22;
      tipY = yy - 8;
      return `<text x="540" y="${yy}" text-anchor="middle" font-family="Georgia" font-style="italic" font-weight="700" font-size="45" fill="#2A1B22">${str.slice(0, take).replace(/&/g, '&amp;')}</text>`;
    }
    return '';
  }).join('');
  const amtStr = '£4,200,000';
  const amtTake = Math.floor(clampV(amountFrac, 0, 1) * amtStr.length);
  const amtSvg = amtTake > 0 ? `<text x="540" y="1192" text-anchor="middle" font-family="Georgia" font-weight="700" font-size="56" fill="#A62639">${amtStr.slice(0, amtTake)}</text>` : '';
  const nibGlow = (writeFrac > 0.02 && writeFrac < 0.99 && amtTake === 0)
    ? `<circle cx="${r1(tipX + 18)}" cy="${r1(tipY)}" r="10" fill="#C5452D" opacity=".6"/><circle cx="${r1(tipX + 18)}" cy="${r1(tipY)}" r="4" fill="#FFF9EA"/>` : '';
  const letter = card('M130 605L950 592L966 1380L114 1392Z', '#FFF9EA', {
    thick: 10, shadow: 'deep',
    inside: `<path d="M210 654H870" stroke="#C5452D" stroke-width="6"/>${textSvg}${amtSvg}${nibGlow}<circle cx="540" cy="1290" r="44" fill="#A8382F"/><circle cx="540" cy="1290" r="30" fill="#C5452D"/><text x="540" y="1306" text-anchor="middle" font-family="Georgia" font-weight="700" font-size="42" fill="#7E1E1B">M</text>`
  });
  const hands = handHold ? hand('hold', 142, 1080, 74, ARTHUR.skin, ARTHUR.shade, 1.35, 1) + hand('hold', 938, 1070, -74, ARTHUR.skin, ARTHUR.shade, 1.35, -1) : '';
  return svg(back + letter + hands + light(540, 880, lampOn, 1300), cap ? caption(...cap) : '', cam);
}

// Wide Manor Stage: up to 6 suspects + Arthur holding lamp + 7 distinct shadows on featherWall + Barnaby the cat!
function wallShadowsScene({
  cast = [],
  arthurPose = null,
  arthurAt = [170, 955, 0.84],
  seventh = { x: 1850, y: 760, s: 0.80, headTurn: -0.35, finger: 0 },
  cat = { x: 1840, y: 1380, s: 0.95, pose: { look: 0, down: -0.6, tail: 0.2 } },
  stageW = 2060,
  rain = 0,
  lightning = 0,
  clockAng = [245, 30],
  lampOn = 1,
  mothAt = null,
  cam = [0, 0, W, H],
  cap = null,
  showFrame = false,
  wipe = 0
}) {
  // Extended feather wallpaper across stageW
  let wSvg = `<rect width="${stageW}" height="${H}" fill="#2C5A5C"/>`;
  for (let i = 0, x = 20; x < stageW + 60; x += 118, i++) for (let y = 40, k = 0; y < 1000; y += 150, k++) {
    const a = x + (k % 2) * 59, m = (i + k) % 2 ? 1 : -1;
    wSvg += `<g transform="translate(${a} ${y}) scale(${m} 1) rotate(24)"><path d="M0 34Q-20 0 -10 -34Q-4 -50 8 -58Q18 -26 8 8Q5 22 0 34Z" fill="#3D7473"/><path d="M0 46V34Q-2 -10 6 -50" stroke="#23494C" stroke-width="3" fill="none"/></g><circle cx="${a}" cy="${y + 74}" r="5" fill="#4C8A86"/>`;
  }
  wSvg += card(rect(-20, 985, stageW + 40, 520), '#6B3B2A', { thick: 7, inside: [...Array(12)].map((_, i) => `<rect x="${20 + i * 180}" y="1035" width="140" height="400" rx="6" fill="#5A2F22"/><path d="M${20 + i * 180} 1435V1035H${160 + i * 180}" stroke="#8A5138" stroke-width="6" fill="none"/>`).join('') }) + card(rect(-20, 968, stageW + 40, 26), '#8A5138');
  const flSvg = card(rect(-20, 1490, stageW + 40, 720), '#A8653F', { inside: [...Array(12)].map((_, i) => `<path d="M${120 + i * 175} 1490L${60 + i * 210} 2130" stroke="#7E4529" stroke-width="7"/>`).join('') });
  const win = windowPiece(150, 280, rain, lightning);
  const clk = clock(595, 250, clockAng[0], clockAng[1], 1.15);
  const mt = mothAt ? moth(...mothAt) : '';
  // Soft full-stage lamp-lit wall pool (zero hard straight edges!)
  const pools = `<defs><radialGradient id="wallPool"><stop offset="0" stop-color="#FFE0A3" stop-opacity=".86"/><stop offset=".65" stop-color="#E59B56" stop-opacity=".35"/><stop offset="1" stop-color="#E59B56" stop-opacity="0"/></radialGradient></defs>`
    + `<ellipse cx="${Math.round(stageW * 0.56)}" cy="670" rx="${Math.round(stageW * 0.52)}" ry="540" fill="url(#wallPool)"/>`;
  // Cast shadows on the wall (slightly offset away from Arthur's lamp on the left!)
  const shadowsSvg = cast.map(item => {
    const sx = item.sx ?? (item.x + 125);
    const sy = item.sy ?? (item.y - 125);
    const ss = item.ss ?? (item.s * 0.94);
    return truth(item.fn, sx, sy, ss, item.shadowPose || item.pose, item.shadowProp || '', 0.88);
  }).join('');
  // Seventh shadow on the far right (warmer candle edge, nobody stands there!)
  const sevSvg = seventh ? edithSilhouette(seventh.x, seventh.y, seventh.s, seventh) : '';
  // Physical people standing in front
  const pplSvg = cast.map(item => `<g filter="url(#deep)">${item.fn(item.x, item.y, item.s, item.pose)}</g>`).join('');
  const artSvg = arthurPose ? `<g filter="url(#deep)">${arthur(arthurAt[0], arthurAt[1], arthurAt[2], arthurPose)}</g>` : '';
  const catSvg = cat ? `<g filter="url(#deep)">${barnaby(cat.x, cat.y, cat.s, cat.pose)}</g>` : '';
  const fr = showFrame ? frame() : '';
  const lx = arthurAt[0] + 120, ly = arthurAt[1] + 90;
  const wp = wipe > 0 ? paperWipe(wipe, 'pull') : '';
  return svg(OURS_DEFS + wSvg + win + clk + flSvg + mt + pools + shadowsSvg + sevSvg + pplSvg + artSvg + catSvg + light(lx, ly, lampOn, 2100, stageW) + fr + wp, cap ? caption(...cap) : '', cam);
}

// ---------- Season 2 (one story) Stage Builders: Cliffside Church ----------
// Exterior establishing paper-theatre stage: the small church perched on the sea cliff
function cliffChurchExterior({ seaPhase = 0, lampOn = 1, cam = [0, 0, W, H], cap = null, showFrame = true } = {}) {
  const sky = `<defs><linearGradient id="cSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1E364D"/><stop offset=".6" stop-color="#355B7A"/><stop offset="1" stop-color="#587C94"/></linearGradient></defs><rect width="${W}" height="${H}" fill="url(#cSky)"/>`;
  const moon = `<circle cx="220" cy="290" r="64" fill="#F6E8C8" opacity=".92"/>`;
  const clouds = card('M-40 370Q140 280 340 340Q520 260 720 330Q920 270 1120 350V490H-40Z', '#2B4C69', { edge: 3, thick: 4 })
    + card('M-40 440Q190 380 420 425Q690 360 940 420Q1040 400 1120 430V540H-40Z', '#3F6687', { edge: 3, thick: 3 });
  // Churning sea at the cliff foot
  const wx = Math.sin(seaPhase * 2.2) * 26;
  const sea = `<rect y="1140" width="${W}" height="800" fill="#1A3A54"/>`
    + card(`M-40 ${1230 + Math.sin(seaPhase * 2) * 14}Q240 ${1185 + wx} 540 1230T1120 1215V1940H-40Z`, '#234C6B', { edge: 4, thick: 5 })
    + card(`M-40 ${1360 - Math.sin(seaPhase * 1.7) * 16}Q270 ${1320 - wx} 560 1370T1120 1350V1940H-40Z`, '#2D5E80', { edge: 4, thick: 5 })
    + line(`M-20 ${1238 + Math.sin(seaPhase * 2) * 14}Q240 ${1194 + wx} 540 1238T1100 1222`, '#E8F2F6', 7, 'opacity=".7"')
    + line(`M40 ${1370 - Math.sin(seaPhase * 1.7) * 16}Q280 ${1332 - wx} 580 1380T1090 1362`, '#D8ECF4', 6, 'opacity=".55"');
  // Jagged dark cliff on the right half dropping sharply to the sea
  const cliff = card('M340 1940L390 1440L445 1090L495 965L1120 935V1940Z', '#3B303A', { thick: 9, shadow: 'deep', inside: line('M520 980L465 1390M640 1010L575 1560M820 970L790 1620', '#241D25', 8) })
    + card('M460 965Q760 915 1120 935L1120 1010L475 1020Z', '#355A4A', { edge: 4, thick: 4 });
  // Small cliffside church perched right by the drop
  const church = `<g transform="translate(740 725)">
${card('M-220 220L-215 18L0 -105L215 18L220 220Z', '#D9CBB2', { edge: 5, thick: 7, shadow: 'deep', inside: line('M-190 95H190M-190 155H190', '#BBA98B', 5) })}
${card('M-250 28L0 -128L250 28L232 48L0 -96L-232 48Z', '#4A3846', { edge: 4, thick: 6 })}
${card('M-56 -110V-310L0 -415L56 -310V-110Z', '#C7B69B', { edge: 4, thick: 6, inside: '<rect x="-24" y="-270" width="48" height="68" rx="22" fill="#2A1B22"/><ellipse cx="0" cy="-240" rx="14" ry="18" fill="#D9A441"/>' })}
${card('M-72 -306L0 -435L72 -306Z', '#3A2B38', { edge: 4, thick: 5 })}
${line('M0 -435V-485M-18 -462H18', '#D9A441', 7)}
${[-118, 118].map(wx0 => `<path d="M${wx0 - 26} 160V75Q${wx0} 36 ${wx0 + 26} 75V160Z" fill="#FFD678" stroke="#5A3A28" stroke-width="7"/>`).join('')}
${card('M-34 220V116Q0 76 34 116V220Z', '#5A3224', { edge: 3, thick: 3 })}</g>`;
  const fr = showFrame ? frame() : '';
  return svg(OURS_DEFS + sky + moon + clouds + sea + cliff + church + light(740, 820, lampOn, 1500, W) + fr, cap ? caption(...cap) : '', cam);
}

// Interior altar stage: open sea arch on left, tall pale shadow wall behind the altar on right, guests in Row 1
function cliffChurchInterior({
  cast = [],
  arthurPose = null,
  arthurAt = [220, 1290, 0.48],
  brideShadowPhase = null,
  brideShadowAt = [760, 740, 0.92],
  shadowCast = [],
  cat = { x: 430, y: 1715, s: 0.85, pose: { behind: true, look: 0.7, tail: 0.2 } },
  stageW = 1480,
  seaPhase = 0,
  lampOn = 1,
  mothAt = null,
  cam = [0, 0, W, H],
  cap = null,
  showFrame = false,
  extraFg = ''
} = {}) {
  // Open cliff-sea arch on the left (x=0..460), pale limestone plaster shadow wall on the right (x=420..stageW)
  const wx = Math.sin(seaPhase * 2.2) * 18;
  const openSea = `<rect width="500" height="${H}" fill="#224462"/>`
    + `<circle cx="140" cy="310" r="46" fill="#F3E8C8" opacity=".88"/>`
    + `<path d="M-20 ${930 + Math.sin(seaPhase * 2) * 10}Q140 ${900 + wx} 310 935T540 925V1520H-20Z" fill="#2A5878"/>`
    + `<path d="M-20 ${938 + Math.sin(seaPhase * 2) * 10}Q140 ${908 + wx} 310 943T540 933" stroke="#E8F4F8" stroke-width="6" fill="none" opacity=".75"/>`
    + `<path d="M0 1040L155 1030L205 1520H0Z" fill="#3B303A"/>`;
  // Stone arch opening frame + pale warm altar shadow wall
  const wallBg = card(`M400 -20H${stageW + 20}V1500H400Z`, '#D2C1A3', {
    edge: 5, thick: 6,
    inside: line('M420 280H1480M420 620H1480M740 0V980M1120 0V980', '#BCA988', 4, 'opacity=".45"')
      + card(rect(400, 995, stageW - 380, 505), '#5E3829', { thick: 6, inside: [...Array(6)].map((_, i) => `<rect x="${440 + i * 170}" y="1040" width="132" height="390" rx="8" fill="#4E2D21"/>`).join('') })
  });
  const arch = card('M-20 -20H460V1500H380V540Q380 180 190 180Q0 180 0 540V1500H-20Z', '#5A4A42', { edge: 6, thick: 10, shadow: 'deep', inside: line('M18 540Q18 198 190 198Q362 198 362 540', '#7B695E', 10) })
    + card(rect(-20, 1130, 440, 380), '#5A4A42', { edge: 5, thick: 7, inside: line('M0 1152H410', '#8A786B', 8) + line('M40 1200H380M40 1320H380', '#4A3C35', 5) });
  // Stone altar table & raised stone altar dais so couple is firmly grounded on the sanctuary floor!
  const dais = card(rect(470, 1410, 880, 96), '#8D7B65', { edge: 4, thick: 6, inside: line('M470 1445H1350', '#6E5E4B', 6) })
    + card(rect(510, 1380, 800, 34), '#B8A88E', { edge: 4, thick: 4 });
  const altar = card(rect(630, 1185, 420, 200), '#B8A88E', { edge: 4, thick: 7, shadow: 'deep', inside: '<rect x="665" y="1212" width="350" height="145" fill="#9E8E75"/><path d="M840 1232V1336M798 1274H882" stroke="#D9A441" stroke-width="10" stroke-linecap="round"/>' })
    + card(rect(600, 1158, 480, 34), '#DCD0B8', { edge: 4, thick: 5 });
  const floorSvg = card(rect(-20, 1490, stageW + 40, 620), '#7B4A32', { inside: [...Array(9)].map((_, i) => `<path d="M${120 + i * 175} 1490L${40 + i * 210} 2110" stroke="#5B3322" stroke-width="7"/>`).join('') + '<path d="M510 1560H1160L1280 1920H390Z" fill="#7D2F45"/><path d="M540 1580H1130L1230 1890H440Z" fill="none" stroke="#D9A441" stroke-width="8"/>' });
  const pools = `<defs><radialGradient id="churchPool"><stop offset="0" stop-color="#FFE6B0" stop-opacity=".9"/><stop offset=".6" stop-color="#E5A25A" stop-opacity=".4"/><stop offset="1" stop-color="#D98A4A" stop-opacity="0"/></radialGradient></defs><ellipse cx="890" cy="680" rx="540" ry="520" fill="url(#churchPool)"/>`;
  // Cast shadows on the church wall
  const shCast = shadowCast.map(item => truth(item.fn, item.sx ?? (item.x + 120), item.sy ?? (item.y - 120), item.ss ?? item.s, item.shadowPose || item.pose, item.shadowProp || '', 0.86)).join('');
  const brideSh = brideShadowPhase !== null ? cliffClimbShadow(brideShadowAt[0], brideShadowAt[1], brideShadowAt[2], brideShadowPhase, { veilSway: Math.sin(seaPhase * 3) * 14 }) : '';
  const mt = mothAt ? moth(...mothAt) : '';
  const footShadow = (x, y, s, pose, fn) => (pose && pose.legs)
    ? `<ellipse cx="${r1(x)}" cy="${r1(y + (fn === bride ? 556 : 694) * s)}" rx="${r1(112 * s)}" ry="${r1(24 * s)}" fill="#140A12" opacity=".46"/>`
    : '';
  const footShSvg = cast.map(item => footShadow(item.x, item.y, item.s, item.pose, item.fn)).join('')
    + (arthurPose ? footShadow(arthurAt[0], arthurAt[1], arthurAt[2], arthurPose, arthur) : '');
  const pplSvg = cast.map(item => `<g filter="url(#deep)">${item.fn(item.x, item.y, item.s, item.pose)}</g>`).join('');
  const artSvg = arthurPose ? `<g filter="url(#deep)">${arthur(arthurAt[0], arthurAt[1], arthurAt[2], arthurPose)}</g>` : '';
  const catSvg = cat ? `<g filter="url(#deep)">${barnaby(cat.x, cat.y, cat.s, cat.pose)}</g>` : '';
  const pew = card(rect(40, 1745, 510, 195), '#5E3829', { edge: 4, thick: 8, shadow: 'deep', inside: line('M60 1765H530', '#8A5138', 7) });
  // Foreground altar floral rail so the bottom fifth has rich paper-cut wedding depth
  const railFlowers = [620, 820, 1020, 1220].map((fx, i) => `<g transform="translate(${fx} ${1515 + (i % 2) * 14})"><path d="M-42 18Q0 -18 42 18Z" fill="#285240"/><circle cx="-18" cy="-4" r="14" fill="#FFFDF5"/><circle cx="18" cy="-4" r="14" fill="#FFFDF5"/><circle cx="0" cy="-14" r="15" fill="${i % 2 ? '#8E1E2B' : '#FFF9EA'}"/></g>`).join('');
  const altarRail = card(rect(510, 1525, 860, 46), '#DCD0B8', { edge: 3, thick: 5, shadow: 'deep', inside: line('M525 1546H1355', '#B8A88E', 6) }) + railFlowers;
  const fr = showFrame ? frame() : '';
  const lx = arthurAt[0] + 120, ly = arthurAt[1] + 90;
  // Light falls behind the people so characters remain 100% crisp, opaque cut-card pieces on the floor
  return svg(OURS_DEFS + openSea + wallBg + pools + shCast + brideSh + arch + floorSvg + dais + mt + altar + light(lx, ly, lampOn, 1950, stageW) + footShSvg + pplSvg + artSvg + extraFg + catSvg + altarRail + pew + fr, cap ? caption(...cap) : '', cam);
}

// Outdoor cliffside path outside the church: night, big moon, moonlit sea, small lit church far behind, grass edge breaking off on the right
function cliffEdgeScene({
  cast = [],
  seaPhase = 0,
  lampOn = 1,
  cam = [0, 0, W, H],
  cap = null,
  showFrame = false
} = {}) {
  const sky = `<defs><linearGradient id="ceSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1A3550"/><stop offset=".58" stop-color="#2E5B7E"/><stop offset="1" stop-color="#5384A4"/></linearGradient><radialGradient id="moonHalo"><stop offset="0" stop-color="#FFF5D6" stop-opacity=".62"/><stop offset=".45" stop-color="#DCECF8" stop-opacity=".22"/><stop offset="1" stop-color="#5384A4" stop-opacity="0"/></radialGradient></defs><rect width="1480" height="${H}" fill="url(#ceSky)"/>`;
  const moon = `<circle cx="885" cy="360" r="240" fill="url(#moonHalo)"/><circle cx="885" cy="360" r="106" fill="#FAF0D2" stroke="#FFF9E6" stroke-width="4" opacity=".98"/><circle cx="858" cy="332" r="22" fill="#E6D6B0" opacity=".42"/><circle cx="916" cy="388" r="15" fill="#E6D6B0" opacity=".35"/>`;
  const mist = card('M-40 530Q240 465 560 515Q820 480 1120 530Q1320 500 1520 520V660H-40Z', '#274A68', { edge: 3, thick: 3 })
    + card('M-40 620Q340 565 720 605Q1120 555 1520 610V730H-40Z', '#356285', { edge: 3, thick: 2 });
  const wx = Math.sin(seaPhase * 2.4) * 28;
  // Shimmering moonlight column across the open ocean right of the cliff
  const moonReflect = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map(i => {
    const ry = 1045 + i * 78, rw = 48 + i * 15, rx = 910 + Math.sin(seaPhase * 3.1 + i * 1.3) * (10 + i * 3);
    return `<ellipse cx="${r1(rx)}" cy="${ry}" rx="${rw}" ry="9" fill="#FFF3CC" opacity="${r1(0.68 - i * 0.05)}"/>`;
  }).join('');
  const sea = `<rect y="980" width="1480" height="960" fill="#1A4263"/>`
    + card(`M-40 ${1100 + Math.sin(seaPhase * 2) * 14}Q340 ${1055 + wx} 760 1100T1520 1080V1940H-40Z`, '#23557A', { edge: 4, thick: 5 })
    + card(`M-40 ${1255 - Math.sin(seaPhase * 1.7) * 16}Q380 ${1210 - wx} 820 1260T1520 1240V1940H-40Z`, '#2E6A94', { edge: 4, thick: 5 })
    + card(`M580 ${1460 + Math.sin(seaPhase * 2.1) * 14}Q880 ${1420 + wx} 1180 1465T1520 1450V1940H580Z`, '#24577C', { edge: 4, thick: 5 })
    + moonReflect
    + line(`M-20 ${1110 + Math.sin(seaPhase * 2) * 14}Q340 ${1066 + wx} 760 1110T1500 1090`, '#EAF5FA', 7, 'opacity=".78"')
    + line(`M580 ${1470 + Math.sin(seaPhase * 2.1) * 14}Q880 ${1430 + wx} 1180 1475T1500 1460`, '#E0F2F8', 7, 'opacity=".72"');
  // Distant ridge & small lit church far behind on the left headland, winding down toward the cliff path
  const distantHeadland = card('M-40 1020Q160 950 360 975Q510 1005 630 1140V1360H-40Z', '#354F58', { edge: 3, thick: 4 });
  const churchFar = `<g transform="translate(275 885) scale(0.34)">
${card('M-220 220L-215 18L0 -105L215 18L220 220Z', '#E8DAC2', { edge: 5, thick: 7, shadow: 'deep' })}
${card('M-250 28L0 -128L250 28L232 48L0 -96L-232 48Z', '#4A3846', { edge: 4, thick: 6 })}
${card('M-56 -110V-310L0 -415L56 -310V-110Z', '#D8C8AE', { edge: 4, thick: 6, inside: '<ellipse cx="0" cy="-240" rx="16" ry="22" fill="#FFD978"/>' })}
${card('M-72 -306L0 -435L72 -306Z', '#3A2B38', { edge: 4, thick: 5 })}
${line('M0 -435V-485M-18 -462H18', '#F2C14E', 8)}
${[-118, 118].map(wx0 => `<path d="M${wx0 - 26} 160V75Q${wx0} 36 ${wx0 + 26} 75V160Z" fill="#FFE28A" stroke="#5A3A28" stroke-width="7"/>`).join('')}
${card('M-34 220V116Q0 76 34 116V220Z', '#5A3224', { edge: 3, thick: 3 })}</g>`;
  // White foaming surf & sea spray crashing at the base and along the sheer cliff drop on the right
  const sprayLift = Math.sin(seaPhase * 3.2) * 12;
  const foam = `<path d="M620 ${1780 + Math.sin(seaPhase * 3) * 14}Q840 ${1725 - wx * .6} 1060 1760Q1280 ${1720 + wx * .5} 1520 1765V1940H600Z" fill="#E6F5FA" opacity=".52"/>`
    + line(`M640 ${1788 + Math.sin(seaPhase * 3) * 14}Q840 ${1734 - wx * .6} 1060 1768T1500 1772`, '#FFFFFF', 8, 'opacity=".78"')
    + `<path d="M690 ${1690 + sprayLift}Q745 ${1615 + sprayLift} 810 ${1660 - sprayLift * .4}Q875 ${1585 + sprayLift} 945 ${1675}V1790H675Z" fill="#E9F6FA" opacity=".42"/>`
    + `<circle cx="775" cy="${r1(1605 + sprayLift)}" r="16" fill="#FFFFFF" opacity=".45"/><circle cx="835" cy="${r1(1570 - sprayLift * .5)}" r="12" fill="#FFFFFF" opacity=".38"/><circle cx="720" cy="${r1(1630 + sprayLift * .6)}" r="11" fill="#FFFFFF" opacity=".40"/>`;
  // Sheer coastal cliff headland from the left, breaking off sharply on the right around x=815 and dropping steeply down-left so open sea fills the lower-right
  const cliffRock = card('M-40 1940V1320L805 1310L852 1368L788 1530L738 1720L665 1940Z', '#5D4C54', {
    edge: 5, thick: 9, shadow: 'deep',
    inside: line('M140 1370L105 1700L135 1920M385 1365L350 1620L325 1920M595 1360L555 1660L510 1920', '#42353C', 7)
      + line('M-20 1510Q240 1485 520 1525L790 1495M-20 1715Q280 1690 560 1735L740 1695', '#78646D', 5, 'opacity=".52"')
  })
    + card('M740 1520L845 1365L805 1310L685 1335L645 1540L585 1785L665 1940L738 1720Z', '#473941', { edge: 3, thick: 5 })
    + card('M190 1645L360 1558L550 1595L670 1565L635 1710L410 1738L165 1715Z', '#4D3F47', { edge: 3, thick: 5, shadow: 'tiny', inside: line('M220 1605Q410 1575 645 1598', '#6B5A63', 5) })
    + card('M515 1675L640 1612L742 1648L705 1765L535 1780Z', '#3F333A', { edge: 3, thick: 4, shadow: 'tiny' });
  const grassTop = card('M-40 1310Q380 1275 805 1310L838 1352Q790 1384 745 1380L-40 1398Z', '#437A59', {
    edge: 4, thick: 5,
    inside: line('M10 1342Q390 1314 785 1342', '#5DA176', 9)
  })
    + card('M255 1566Q420 1538 618 1568L590 1594Q420 1572 275 1596Z', '#3A6A4E', { edge: 2.5, thick: 3, shadow: 'tiny' });
  // Wind-swept cut-paper sea-grass clumps along the grassy cliff rim, breaking right edge, and mid-cliff shelf
  const grassTufts = [
    [75, 1356], [195, 1364], [315, 1356], [765, 1364], [815, 1356],
    [325, 1580], [455, 1574], [580, 1582], [385, 1718], [520, 1726]
  ].map(([gx, base], i) => {
    const sw = 26 + Math.sin(seaPhase * 3.6 + i * 1.1) * 16;
    const h1 = 54 + (i % 3) * 14, h2 = 42 + ((i + 1) % 3) * 12;
    return `<g filter="url(#tiny)"><path d="M${gx - 10} ${base}Q${gx + sw * 0.4} ${base - h1 * 0.6} ${gx + sw} ${base - h1}Q${gx + sw * 0.55} ${base - h1 * 0.45} ${gx + 2} ${base}Z" fill="#56986E"/><path d="M${gx + 4} ${base}Q${gx + 10 + sw * 0.5} ${base - h2 * 0.6} ${gx + 18 + sw} ${base - h2}Q${gx + 14 + sw * 0.55} ${base - h2 * 0.45} ${gx + 14} ${base}Z" fill="#3E7254"/><path d="M${gx - 22} ${base + 4}Q${gx - 12 + sw * 0.35} ${base - 24} ${gx - 4 + sw * 0.7} ${base - 36}Q${gx - 8 + sw * 0.4} ${base - 18} ${gx - 12} ${base + 4}Z" fill="#4A8861"/></g>`;
  }).join('');
  const footShSvg = cast.map(item => (item.pose && item.pose.legs)
    ? `<ellipse cx="${r1(item.x)}" cy="${r1(item.y + (item.fn === bride ? 556 : 694) * item.s)}" rx="${r1(112 * item.s)}" ry="${r1(24 * item.s)}" fill="#140A12" opacity=".46"/>`
    : '').join('');
  const pplSvg = cast.map(item => `<g filter="url(#deep)">${item.fn(item.x, item.y, item.s, item.pose)}</g>`).join('');
  const fr = showFrame ? frame() : '';
  return svg(OURS_DEFS + sky + (globalThis.BIGMOON ? mist + BIGMOON : moon + mist) + sea + foam + distantHeadland + churchFar + cliffRock + grassTop + light(310, 920, lampOn, 1850, 1480) + footShSvg + pplSvg + grassTufts + fr, cap ? caption(...cap) : '', cam);
}

if (typeof module !== 'undefined') module.exports = {
  wall, windowPiece, shelf, clock, will, lamp, desk, floor, frame, light, caption, svg, scene, insert,
  portraitEdith, wetWillScene, edithLetterProp, letterScene, wallShadowsScene,
  cliffChurchExterior, cliffChurchInterior, cliffEdgeScene
};
