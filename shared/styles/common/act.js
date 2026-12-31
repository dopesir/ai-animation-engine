// Figures that really speak, in any style. Loaded before every page by shared/any_style.py. The scene draws, ACT writes down where mouth, hands and feet are, so acting_check.py can compare them with the voice.
// Canvas styles:  actor(ctx, t, 'mum', {...}) in 11_stick_figures/chars.js does all of it.
// 3D styles, once per picture after camera and pose are set:
//   ACT.three(THREE, camera, t, 'mum', { head, mouth, handL, handR, footL, footR, hip, top, mouthSize: [w, h] }, open)     every entry is an Object3D or [Object3D, x, y, z]; open = what the drawn mouth shows (0..1)
//   ACT.blink('mum', t)        0..1: eyelids, every 2 to 4 seconds, for everybody at another moment
window.ACT = {
  now: {}, W: innerWidth, H: innerHeight,
  begin() { this.now = {}; },
  seed: (s) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 9973, 7),
  blink(who, t) { let b = .6 + this.seed(who) % 17 / 10, i = 0; while (b < t - .2) { i++; b += 2.1 + (this.seed(who + i) % 19) / 10; } const d = Math.abs(t - b); return d < .09 ? 1 - d / .09 : 0; },
  put(who, rec) { this.now[who] = rec; },
  three(THREE, camera, t, who, o, open) {
    camera.updateMatrixWorld();
    const at = (q) => { if (!q) return null; const [ob, x = 0, y = 0, z = 0] = Array.isArray(q) ? q : [q]; ob.updateWorldMatrix(true, false); return ob.localToWorld(new THREE.Vector3(x, y, z)); };
    const px = (v) => { if (!v) return null; const p = v.clone().project(camera); return p.z > 1 ? null : [(p.x * .5 + .5) * this.W, (.5 - p.y * .5) * this.H]; };
    const m = at(o.mouth || o.head), [mw, mh] = o.mouthSize || [.4, .4], M = px(m), right = new THREE.Vector3(1, 0, 0).applyQuaternion(camera.quaternion), up = new THREE.Vector3(0, 1, 0).applyQuaternion(camera.quaternion);
    const inside = M && M[0] > 0 && M[0] < this.W && M[1] > 0 && M[1] < this.H;
    let box = null, h = 880;
    if (inside) { const a = px(m.clone().addScaledVector(right, mw / 2)), b = px(m.clone().addScaledVector(up, mh / 2)); box = [M[0] - Math.abs(a[0] - M[0]), M[1] - Math.abs(b[1] - M[1]), 2 * Math.abs(a[0] - M[0]), 2 * Math.abs(b[1] - M[1])]; }
    const T = px(at(o.top || o.head)), F = px(at(o.footL)); if (T && F) h = Math.max(200, Math.abs(F[1] - T[1]) * 1.1);
    const foot = (q, on) => { const p = px(at(q)); return p && [p[0], p[1], on === false ? 0 : 1]; };
    this.put(who, { mouth: inside ? open : null, mouth_box: box, height: h, head: px(at(o.head)), hand_left: px(at(o.handL)), hand_right: px(at(o.handR)), hip: px(at(o.hip)), footL: foot(o.footL, o.plantedL), footR: foot(o.footR, o.plantedR), blink: this.blink(who, t),
      cam: camera.matrixWorld.elements.map((v) => v.toFixed(3)).join() + camera.fov });
  },
};
window.ACTING = () => window.ACT.now;
