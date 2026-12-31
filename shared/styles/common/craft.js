// The craft of good 3D films, for EVERY 3D style. Loaded before every page by shared/any_style.py. Our own code (what professionals do was studied, nothing was copied: shared/styles/CRAFT.md).
//   CRAFT.softShadows(THREE)                          once, before the first material: shadows sharp where things touch, soft further away
//   CRAFT.surface(THREE, material, 'plaster', {...})  real grain instead of plastic: plaster wood stone cloth felt clay skin leaf paper. o: { size: metres of one grain (1), depth: 0..2 (1), tone: 0..2 (1) }
//   CRAFT.sculpt(THREE, parts, { fine: 60 })          ONE smooth body out of simple shapes that melt into each other (a face, an animal, a cup with its handle). Returns a geometry with painted colours: material needs vertexColors
//        parts: { ball: [x,y,z], r: .1 or [rx,ry,rz] } | { limb: [[x,y,z],[x,y,z]], r: [r1, r2] } | { box: [x,y,z], half: [hx,hy,hz], round: .02 }, each with color, melt: .04 (metres that flow together), turn: [degrees x, y, z],
//               mirror: true (the same on the other side of x = 0), cut: true (takes away), paint: true (only colours the surface, soft: .01)
//   CRAFT.shots([{ to: 2.1, eye: [[from],[to]], look: [[from],[to]], fov: 32, focus: [x,y,z] | metres, blur: 1 }, ...])      the shot list. One thing moves per shot, slowly, and it never stops dead. run(t) -> { eye, look, fov, focus, blur, i, u }
//   CRAFT.breathe(camera, t, metres, hit)             the hand that holds the camera: tiny, slow; hit 0..1 = a knock. NOT while somebody speaks in close-up (the mouth check needs a still camera)
//   CRAFT.lens(height, metres)                        lens angle at which something of that height fills the picture from that distance: change both together and the world opens up behind a figure that keeps its size
//   CRAFT.wind(t, x, z)                               -1..1, ONE wind for flags, trees, hair, smoke: neighbours move together, a gust travels through the picture
//   VOICE.hit(t, 'music' | name of a sound, fade)     0..1: just struck = 1, then fading. So every note and every sound moves something you can see
window.CRAFT = (() => {
  const mix = (a, b, k) => a + (b - a) * k, sat = (x) => Math.min(1, Math.max(0, x)), soft = (x) => { x = sat(x); return x * x * x * (x * (x * 6 - 15) + 10); };
  const NOISE = `float cfR(vec3 p){ p = fract(p * vec3(.1531, .1277, .1091)); p += dot(p, p.zxy + 27.17); return fract((p.x + p.z) * p.y); }
    float cfN(vec3 p){ vec3 i = floor(p), f = p - i; f *= f * (3. - 2. * f); vec2 o = vec2(0., 1.); vec4 q = mix(vec4(cfR(i + o.xxx), cfR(i + o.xyx), cfR(i + o.xxy), cfR(i + o.xyy)), vec4(cfR(i + o.yxx), cfR(i + o.yyx), cfR(i + o.yxy), cfR(i + o.yyy)), f.x); vec2 r = mix(q.xz, q.yw, f.y); return mix(r.x, r.y, f.z); }
    float cfF(vec3 p){ return cfN(p) * .55 + cfN(p * 2.1 + 5.3) * .28 + cfN(p * 4.3 + 9.1) * .17; }`;
  // each kind: v = value of the colour (1 = unchanged), h = height of the surface, g = change of the gloss
  const KINDS = {
    plaster: 'float b = cfF(p * 1.6), f = cfF(p * 22.); v = .80 + .34 * b + .06 * f; h = f * 1.1 + b * .7; g = .22;',
    wood: 'vec3 q = p * vec3(26., 1.8, 26.); float b = cfF(q), f = cfN(q * 3.1); v = .62 + .52 * b + .12 * f; h = b * 1.2 + f * .3; g = .12 * b;',
    stone: 'float b = cfF(p * 3.1), f = cfF(p * 31.), s = smoothstep(.70, .78, cfN(p * 46.)); v = .74 + .40 * b + .12 * f - .20 * s; h = f * 1.5 + b - s * .5; g = .25;',
    cloth: 'vec3 q = p * 520.; float w = .5 + .5 * sin(q.x + q.z) * sin(q.y), far = 1. - smoothstep(.6, 2.4, fwidth(q.y)); float b = cfF(p * 5.); v = .84 + .24 * b + (w - .5) * .22 * far; h = w * far * .5 + b * .5; g = .35;',
    felt: 'float b = cfF(p * 9.), f = cfN(p * vec3(190., 150., 170.)); v = .80 + .26 * b + .16 * f; h = f * 1.3 + b * .8; g = .45;',
    clay: 'float b = cfF(p * 7.), f = cfF(p * 38.); v = .90 + .14 * b + .04 * f; h = b * 1.6 + f * .35; g = .10 * b;',
    skin: 'float b = cfF(p * 11.), f = cfN(p * 210.); v = .94 + .10 * b; h = f * .05 + b * .10; g = .05 * b;',
    leaf: 'float b = cfF(p * 6.), f = cfN(p * 60.); v = .72 + .46 * b + .10 * f; h = b * 1.4 + f * .6; g = .15;',
    paper: 'float b = cfF(p * vec3(14., 90., 40.)), f = cfN(p * 260.); v = .92 + .10 * b + .05 * f; h = b * .7 + f * .4; g = .3;',
  };
  function surface(THREE, m, kind, o = {}) {
    if (!KINDS[kind]) throw new Error(`CRAFT.surface: no "${kind}". There are: ${Object.keys(KINDS).join(' ')}`);
    const { size = 1, depth = 1, tone = 1 } = o;
    m.onBeforeCompile = (s) => {
      s.uniforms.cfK = { value: new THREE.Vector3(1 / size, depth * .0032 * size, tone) };
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 cfP;').replace('#include <begin_vertex>', '#include <begin_vertex>\ncfP = position;\n#ifdef USE_INSTANCING\ncfP = (instanceMatrix * vec4(position, 1.)).xyz;\n#endif');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 cfP; uniform vec3 cfK;\n${NOISE}\nvoid cfGrain(vec3 p, out float v, out float h, out float g){ ${KINDS[kind]} }`)
        .replace('#include <color_fragment>', '#include <color_fragment>\nfloat cfV, cfH, cfG; cfGrain(cfP * cfK.x, cfV, cfH, cfG); diffuseColor.rgb *= mix(1., cfV, cfK.z);')
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = clamp(roughnessFactor + cfG * cfK.y / .0032, .04, 1.);')
        // the slope of the grain tilts the normal; far away it fades, so nothing flickers
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n{ vec3 a = dFdx(-vViewPosition), b = dFdy(-vViewPosition), u = cross(b, normal), w = cross(normal, a); float d = dot(a, u), far = clamp(1. - length(vViewPosition) * .035, 0., 1.); normal = normalize(abs(d) * normal - cfK.y * far * sign(d) * (dFdx(cfH) * u + dFdy(cfH) * w)); }`);
    };
    m.customProgramCacheKey = () => 'craft-' + kind; m.needsUpdate = true; return m;
  }
  function softShadows(THREE) {
    const C = THREE.ShaderChunk; if (C.cfDone) return; C.cfDone = '1';
    C.shadowmap_pars_fragment += `\n#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
    vec2 cfDisc(int i, float n, float a){ a += float(i) * 2.39996; return vec2(cos(a), sin(a)) * sqrt((float(i) + .5) / n); }
    float cfShadow(sampler2D map, vec2 size, float strength, float bias, float radius, vec4 c){
      vec3 q = c.xyz / c.w; q.z += bias; if (q.z > 1. || any(lessThan(q.xy, vec2(0.))) || any(greaterThan(q.xy, vec2(1.)))) return 1.;
      float a = fract(sin(dot(gl_FragCoord.xy, vec2(41.3, 289.1))) * 23758.5) * 6.2832, near = 0., n = 0., wide = radius * 5. / size.x;
      for (int i = 0; i < 10; i++) { float d = unpackRGBAToDepth(textureLod(map, q.xy + cfDisc(i, 10., a) * wide, 0.)); if (d < q.z - .0004) { near += d; n += 1.; } }
      if (n < .5) return 1.; float gap = q.z - near / n, r = clamp(gap * .16 * radius, 1.1 / size.x, wide), lit = 0.;
      for (int i = 0; i < 22; i++) lit += step(q.z, unpackRGBAToDepth(textureLod(map, q.xy + cfDisc(i, 22., a) * r, 0.)));
      return mix(1., lit / 22., strength); }\n#endif`;
    C.lights_fragment_begin = C.lights_fragment_begin.replaceAll('getShadow( directionalShadowMap[ i ]', 'cfShadow( directionalShadowMap[ i ]');
  }
  // ---- sculpting: distance to simple shapes, melted together, then a net is laid over the surface
  const V = Math.hypot, melt = (a, b, k) => { if (k <= 0) return Math.min(a, b); const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k / 4; };
  function shape(q) {
    let f;
    if (q.ball) { const [x0, y0, z0] = q.ball, [a, b, c] = Array.isArray(q.r) ? q.r : [q.r, q.r, q.r], s = Math.min(a, b, c); f = (x, y, z) => { x -= x0; y -= y0; z -= z0; const n = V(x / a, y / b, z / c), m = V(x / a / a, y / b / b, z / c / c); return m < 1e-6 ? -s : n * (n - 1) / m; }; }
    else if (q.limb) { const [A, B] = q.limb, d = B.map((v, i) => v - A[i]), l = d.reduce((s, v) => s + v * v, 1e-12), [r1, r2] = Array.isArray(q.r) ? q.r : [q.r, q.r]; f = (x, y, z) => { x -= A[0]; y -= A[1]; z -= A[2]; const k = sat((x * d[0] + y * d[1] + z * d[2]) / l); return V(x - d[0] * k, y - d[1] * k, z - d[2] * k) - mix(r1, r2, k); }; }
    else if (q.box) { const [x0, y0, z0] = q.box, [a, b, c] = q.half, r = q.round ?? .01; f = (x, y, z) => { const i = Math.abs(x - x0) - a + r, j = Math.abs(y - y0) - b + r, k = Math.abs(z - z0) - c + r; return V(Math.max(i, 0), Math.max(j, 0), Math.max(k, 0)) + Math.min(Math.max(i, j, k), 0) - r; }; }
    else throw new Error('CRAFT.sculpt: a part needs ball, limb or box');
    if (q.turn) { const [px, py, pz] = q.ball || q.box || q.limb[0], [a, b, c] = q.turn.map((v) => -v * Math.PI / 180), g = f; f = (x, y, z) => { x -= px; y -= py; z -= pz; let u = x * Math.cos(c) - y * Math.sin(c), v = x * Math.sin(c) + y * Math.cos(c); x = u; y = v; u = x * Math.cos(b) + z * Math.sin(b); v = z * Math.cos(b) - x * Math.sin(b); x = u; z = v; u = y * Math.cos(a) - z * Math.sin(a); v = y * Math.sin(a) + z * Math.cos(a); return g(x + px, u + py, v + pz); }; }
    if (q.mirror) { const g = f; f = (x, y, z) => g(Math.abs(x), y, z); }
    return f;
  }
  function sculpt(THREE, parts, { fine = 60, blend = .008 } = {}) {
    const S = parts.map((q) => ({ ...q, f: shape(q), c: new THREE.Color(q.color || '#ffffff') })), body = S.filter((q) => !q.cut && !q.paint), cuts = S.filter((q) => q.cut), paint = S.filter((q) => q.paint);
    const field = (x, y, z) => { let d = body[0].f(x, y, z); for (let i = 1; i < body.length; i++) d = melt(d, body[i].f(x, y, z), body[i].melt ?? .03); for (const q of cuts) d = -melt(-d, q.f(x, y, z), q.melt ?? .01); return d; };
    const lo = [9e9, 9e9, 9e9], hi = [-9e9, -9e9, -9e9];
    for (const q of body) for (const p of q.limb || [q.ball || q.box]) { const e = q.turn ? Math.max(...[q.half || q.r].flat()) * (q.half ? 1.75 : 1) : 0, r = q.half || (q.ball && Array.isArray(q.r) ? q.r : Array(3).fill(Math.max(...[q.r].flat()))); for (let i = 0; i < 3; i++) { const w = Math.max(r[i], e) + .01; lo[i] = Math.min(lo[i], p[i] - w); hi[i] = Math.max(hi[i], p[i] + w); if (i === 0 && q.mirror) { lo[0] = Math.min(lo[0], -p[0] - w); hi[0] = Math.max(hi[0], -p[0] + w); } } }
    const s = Math.max(...hi.map((v, i) => v - lo[i])) / fine, N = hi.map((v, i) => Math.ceil((v - lo[i]) / s) + 3), at = (i, a) => lo[a] + (i - 1) * s, id = (i, j, k) => i + N[0] * (j + N[1] * k), F = new Float32Array(N[0] * N[1] * N[2]);
    // blocks of 4: far from the surface one look is enough, so only the skin costs time
    for (let K = 0; K < N[2]; K += 4) for (let J = 0; J < N[1]; J += 4) for (let I0 = 0; I0 < N[0]; I0 += 4) { const d = field(at(I0 + 1.5, 0), at(J + 1.5, 1), at(K + 1.5, 2)), far = Math.abs(d) > s * 6;
      for (let k = K; k < Math.min(K + 4, N[2]); k++) for (let j = J; j < Math.min(J + 4, N[1]); j++) for (let i = I0; i < Math.min(I0 + 4, N[0]); i++) F[id(i, j, k)] = far ? d : field(at(i, 0), at(j, 1), at(k, 2)); }
    // one point in every cell the surface goes through, in the middle of its crossings
    const P = [], I = new Int32Array(F.length).fill(-1), T = [];
    for (let k = 0; k < N[2] - 1; k++) for (let j = 0; j < N[1] - 1; j++) for (let i = 0; i < N[0] - 1; i++) {
      let n = 0, sx = 0, sy = 0, sz = 0;
      for (let a = 0; a < 8; a++) for (const b of [1, 2, 4]) if (!(a & b)) { const c = a | b, u = F[id(i + (a & 1), j + (a >> 1 & 1), k + (a >> 2))], w = F[id(i + (c & 1), j + (c >> 1 & 1), k + (c >> 2))]; if (u < 0 !== w < 0) { const q = u / (u - w); n++; sx += (a & 1) + (b === 1 ? q : 0); sy += (a >> 1 & 1) + (b === 2 ? q : 0); sz += (a >> 2) + (b === 4 ? q : 0); } }
      if (n) { I[id(i, j, k)] = P.length / 3; P.push(at(i + sx / n, 0), at(j + sy / n, 1), at(k + sz / n, 2)); }
    }
    // every edge that goes through the surface joins its four cells
    for (let k = 1; k < N[2] - 1; k++) for (let j = 1; j < N[1] - 1; j++) for (let i = 1; i < N[0] - 1; i++) { const u = F[id(i, j, k)] < 0;
      [[1, 0, 0], [0, 1, 0], [0, 0, 1]].forEach(([a, b, c], e) => { if (u === F[id(i + a, j + b, k + c)] < 0) return; const q = e === 0 ? [[0, 1, 1], [0, 0, 1], [0, 0, 0], [0, 1, 0]] : e === 1 ? [[1, 0, 1], [1, 0, 0], [0, 0, 0], [0, 0, 1]] : [[1, 1, 0], [0, 1, 0], [0, 0, 0], [1, 0, 0]], [A, B, C, D] = q.map(([x, y, z]) => I[id(i - x, j - y, k - z)]); T.push(...(u ? [A, B, C, A, C, D] : [A, C, B, A, D, C])); }); }
    const n = P.length / 3, no = new Float32Array(n * 3), co = new Float32Array(n * 3), h = s * .35, t = new THREE.Color();
    for (let i = 0; i < n; i++) {
      let [x, y, z] = [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]], g; const slope = () => { const a = field(x + h, y - h, z - h), b = field(x - h, y - h, z + h), c = field(x - h, y + h, z - h), d = field(x + h, y + h, z + h), l = V(a - b - c + d, c + d - a - b, b + d - a - c) || 1; g = [(a - b - c + d) / l, (c + d - a - b) / l, (b + d - a - c) / l]; const m = l / 4 / h; return (a + b + c + d) / 4 / Math.max(m, .3); };
      { const d = Math.max(-s, Math.min(s, slope())); x -= g[0] * d; y -= g[1] * d; z -= g[2] * d; } slope(); P[i * 3] = x; P[i * 3 + 1] = y; P[i * 3 + 2] = z; no.set(g, i * 3);
      const D = body.map((q) => q.f(x, y, z)), m = Math.min(...D); let w = 0; t.setRGB(0, 0, 0); D.forEach((d, j) => { const e = Math.exp((m - d) / blend); w += e; t.r += body[j].c.r * e; t.g += body[j].c.g * e; t.b += body[j].c.b * e; }); t.multiplyScalar(1 / w);
      for (const q of paint) t.lerp(q.c, soft(.5 - q.f(x, y, z) / 2 / (q.soft ?? .008)) * (q.strong ?? 1)); co.set([t.r, t.g, t.b], i * 3);
    }
    // which way round? the first big triangle tells
    const G = new THREE.BufferGeometry(); let vote = 0; for (let i = 0; i < T.length; i += 3 * Math.max(1, Math.floor(T.length / 300))) { const [a, b, c] = [T[i] * 3, T[i + 1] * 3, T[i + 2] * 3], u = [0, 1, 2].map((e) => P[b + e] - P[a + e]), v = [0, 1, 2].map((e) => P[c + e] - P[a + e]); vote += Math.sign((u[1] * v[2] - u[2] * v[1]) * no[a] + (u[2] * v[0] - u[0] * v[2]) * no[a + 1] + (u[0] * v[1] - u[1] * v[0]) * no[a + 2]); }
    if (vote < 0) for (let i = 0; i < T.length; i += 3) [T[i + 1], T[i + 2]] = [T[i + 2], T[i + 1]];
    G.setIndex(T); G.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); G.setAttribute('normal', new THREE.BufferAttribute(no, 3)); G.setAttribute('color', new THREE.BufferAttribute(co, 3)); return G;
  }
  function shots(list) {
    let from = 0; const L = list.map((s, i) => { const q = { fov: 32, blur: 1, ...s, i, from }; if (!(q.to > from) && i < list.length - 1) throw new Error(`CRAFT.shots: shot ${i + 1} ends (${q.to}) before it begins (${from})`); from = q.to; return q; });
    const pair = (v) => Array.isArray(v[0]) ? v : [v, v], two = (v) => Array.isArray(v) ? v : [v, v];
    return (t) => { const s = L.find((q) => t < q.to) || L[L.length - 1], end = s.to ?? s.from + 4, u = sat((t - s.from) / (end - s.from)), k = s.straight ? u : mix(u, soft(u), .7), P = (v) => { const [a, b] = pair(v); return a.map((x, i) => mix(x, b[i], k)); }, eye = P(s.eye), look = P(s.look), f = Array.isArray(s.focus) ? P(s.focus) : null;
      return { eye, look, fov: mix(...two(s.fov), k), blur: mix(...two(s.blur), k), focus: f ? V(...eye.map((x, i) => x - f[i])) : s.focus || V(...eye.map((x, i) => x - look[i])), i: s.i, u, t: t - s.from }; };
  }
  function breathe(cam, t, m = .006, hit = 0) { cam.position.x += m * (Math.sin(t * 1.21) + .5 * Math.sin(t * 2.73 + 1.7)); cam.position.y += m * .7 * (Math.sin(t * 1.63 + 2.2) + .4 * Math.sin(t * 3.41)) - hit * .02; cam.rotation.z += m * .25 * Math.sin(t * .9 + .6) + hit * .004 * Math.sin(t * 60); cam.updateMatrixWorld(); }
  const wind = (t, x = 0, z = 0) => { const p = t * 1.5 - x * .45 - z * .3; return sat(.55 + .45 * Math.sin(t * .42 - x * .08)) * (.62 * Math.sin(p) + .26 * Math.sin(p * 2.3 + 1) + .12 * Math.sin(p * 5.1 + 2)); };
  return { surface, softShadows, sculpt, shots, breathe, wind, lens: (h, d) => 2 * Math.atan(h / 2 / d) * 180 / Math.PI, NOISE };
})();
