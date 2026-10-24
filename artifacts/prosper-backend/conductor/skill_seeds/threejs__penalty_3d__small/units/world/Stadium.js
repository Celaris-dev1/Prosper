// The stadium for the shootout logic (penalty/Penalty.js): a mown pitch with its box, six-yard box, spot and arc,
// a regulation goal with round posts and a cord net that billows where the ball hits it, scrolling LED ad boards,
// tiered stands on four sides filled with an instanced crowd that bobs, waves and leaps on a goal, four floodlight
// towers with glowing lamp banks, and the classic black-and-white ball.
import * as THREE from 'three';
import { PITCH } from '../penalty/Penalty.js';

let sd = 21; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
function tex(w, h, draw) { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d'), w, h); const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }

export function buildBall() {
  const t = tex(512, 256, (x, w, h) => {
    x.fillStyle = '#f4f4f0'; x.fillRect(0, 0, w, h);
    x.fillStyle = '#16171b';
    const patch = (cx, cy, r) => { x.beginPath(); for (let i = 0; i < 5; i++) { const a = i / 5 * Math.PI * 2 - Math.PI / 2; x.lineTo(cx + Math.cos(a) * r * 2, cy + Math.sin(a) * r); } x.closePath(); x.fill(); };
    for (let row = 0; row < 3; row++) for (let i = 0; i < 6; i++) patch((i + (row % 2) * 0.5) * w / 6, (row + 0.5) * h / 3, h * 0.085);
    x.strokeStyle = 'rgba(0,0,0,0.25)'; x.lineWidth = 2; for (let i = 0; i < 12; i++) { x.beginPath(); x.moveTo(i * w / 12, 0); x.lineTo(i * w / 12 + 20, h); x.stroke(); }
  });
  const m = new THREE.Mesh(new THREE.SphereGeometry(PITCH.ballR, 28, 18), new THREE.MeshStandardMaterial({ map: t, roughness: 0.5 }));
  m.castShadow = true; return m;
}

export class Stadium {
  constructor(game, { grass = '#2f8a3a', home = '#e8342a', away = '#2a5ae8', ads = ['SPOT KICK', 'PROSPER', 'SHOOTOUT', 'FINAL'] } = {}) {
    this.game = game; this.root = new THREE.Group(); game.scene.add(this.root); this.t = 0; this.cheer = 0; this.groan = 0;
    const o = PITCH, gz = o.goalZ, hw = o.goalW / 2;
    // pitch: 90 m x 70 m patch from behind the goal to past halfway, mown in stripes, with the markings
    const W = 90, D = 70, z0 = gz - 9, S = 2048, sx = S / W, sz = S / D;
    const X = (m) => (m + W / 2) * sx, Z = (m) => (m - z0) * sz;
    const pitchTex = tex(S, S, (x) => {
      const g0 = new THREE.Color(grass), g1 = g0.clone().offsetHSL(0, 0, 0.05);
      for (let i = 0; i * 5.5 < D; i++) { x.fillStyle = '#' + (i % 2 ? g0 : g1).getHexString(); x.fillRect(0, Z(gz + i * 5.5 - 5.5 * 2), S, 5.5 * sz + 1); }
      for (let k = 0; k < 60000; k++) { x.fillStyle = `rgba(${rnd() < 0.5 ? '0,0,0' : '255,255,200'},${rnd() * 0.06})`; x.fillRect(rnd() * S, rnd() * S, 2, 2); }
      x.strokeStyle = '#f2f4ee'; x.lineWidth = 0.12 * sx; x.fillStyle = '#f2f4ee';
      const rect = (ax, az, bx, bz) => { x.strokeRect(X(ax), Z(az), (bx - ax) * sx, (bz - az) * sz); };
      x.beginPath(); x.moveTo(X(-34), Z(gz)); x.lineTo(X(34), Z(gz)); x.stroke();                 // goal line
      x.beginPath(); x.moveTo(X(-34), Z(gz)); x.lineTo(X(-34), Z(gz + 52.5)); x.moveTo(X(34), Z(gz)); x.lineTo(X(34), Z(gz + 52.5)); x.stroke();
      x.beginPath(); x.moveTo(X(-34), Z(gz + 52.5)); x.lineTo(X(34), Z(gz + 52.5)); x.stroke();   // halfway
      rect(-20.16, gz, 20.16, gz + 16.5); rect(-9.16, gz, 9.16, gz + 5.5);
      x.beginPath(); x.ellipse(X(0), Z(0), 0.2 * sx, 0.2 * sz, 0, 0, Math.PI * 2); x.fill();       // spot
      const a = Math.acos((gz + 16.5) / 9.15); x.beginPath(); x.ellipse(X(0), Z(0), 9.15 * sx, 9.15 * sz, 0, Math.PI / 2 - a, Math.PI / 2 + a); x.stroke();
      x.beginPath(); x.ellipse(X(0), Z(gz + 52.5), 9.15 * sx, 9.15 * sz, 0, Math.PI, Math.PI * 2); x.stroke();
      for (const s of [-1, 1]) { x.beginPath(); x.ellipse(X(s * 34), Z(gz), 1 * sx, 1 * sz, 0, s < 0 ? 0 : Math.PI / 2, s < 0 ? Math.PI / 2 : Math.PI); x.stroke(); }
    });
    const pitch = new THREE.Mesh(new THREE.PlaneGeometry(W, D), new THREE.MeshStandardMaterial({ map: pitchTex, roughness: 0.92 }));
    pitch.rotation.x = -Math.PI / 2; pitch.position.set(0, 0, z0 + D / 2); pitch.receiveShadow = true; pitch.name = 'pitch'; this.root.add(pitch);
    const surround = new THREE.Mesh(new THREE.PlaneGeometry(220, 220), new THREE.MeshStandardMaterial({ color: 0x1d4a24, roughness: 1 })); surround.rotation.x = -Math.PI / 2; surround.position.set(0, -0.02, 20); this.root.add(surround);
    // goal: posts, bar, back stanchions
    const white = new THREE.MeshStandardMaterial({ color: 0xf8f8f4, roughness: 0.3, metalness: 0.1 });
    for (const s of [-1, 1]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(o.post, o.post, o.goalH + o.post, 16), white); p.position.set(s * hw, (o.goalH + o.post) / 2, gz); p.castShadow = true; this.root.add(p); }
    const bar = new THREE.Mesh(new THREE.CylinderGeometry(o.post, o.post, o.goalW + o.post * 2, 16), white); bar.rotation.z = Math.PI / 2; bar.position.set(0, o.goalH, gz); bar.castShadow = true; this.root.add(bar);
    const grey = new THREE.MeshStandardMaterial({ color: 0x9aa0a8, metalness: 0.6, roughness: 0.4 }), nd = o.netDepth;
    for (const s of [-1, 1]) { const st = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, Math.hypot(nd, o.goalH - 0.3), 6), grey); st.position.set(s * hw, (o.goalH + 0.3) / 2 - 0.15, gz - nd / 2); st.rotation.x = Math.atan2(nd, o.goalH - 0.3); this.root.add(st); }
    // net: a grid of cords over back, roof and sides; billows around the point the ball hits
    this.net = { pts: [], segs: [] }; const step = 0.16, P = this.net.pts, Sg = this.net.segs;
    const grid = (nu, nv, f) => { const base = P.length; for (let v = 0; v <= nv; v++) for (let u = 0; u <= nu; u++) P.push(f(u / nu, v / nv)); for (let v = 0; v <= nv; v++) for (let u = 0; u <= nu; u++) { const i = base + v * (nu + 1) + u; if (u < nu) Sg.push(i, i + 1); if (v < nv) Sg.push(i, i + nu + 1); } };
    const topY = o.goalH - 0.1, backY = 0.0;
    grid(Math.round(o.goalW / step), Math.round(o.goalH / step), (u, v) => ({ x: -hw + u * o.goalW, y: backY + v * (topY - backY), z: gz - nd, kind: 'back' }));
    grid(Math.round(o.goalW / step), Math.round(nd / step), (u, v) => ({ x: -hw + u * o.goalW, y: o.goalH - v * 0.1, z: gz - v * nd, kind: 'roof' }));
    for (const s of [-1, 1]) grid(Math.round(nd / step), Math.round(o.goalH / step), (u, v) => ({ x: s * hw, y: v * (o.goalH - 0.1 * u), z: gz - u * nd, kind: 'side' }));
    this.netPos = new Float32Array(Sg.length * 3); this.netGeo = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(this.netPos, 3));
    this.netLines = new THREE.LineSegments(this.netGeo, new THREE.LineBasicMaterial({ color: 0xeef0f2, transparent: true, opacity: 0.55 })); this.netLines.frustumCulled = false; this.root.add(this.netLines);
    this.bulge = { x: 0, y: 1, amp: 0 }; this._netDirty = true;
    // LED ad boards: behind the goal and along both touchlines, scrolling
    this.adTex = tex(4096, 128, (x, w, h) => { const cols = [home, '#101218', away, '#f0c040']; for (let i = 0; i < 8; i++) { x.fillStyle = cols[i % cols.length]; x.fillRect(i * w / 8, 0, w / 8 + 1, h); x.fillStyle = i % 4 === 3 ? '#101218' : '#f6f6f6'; x.font = 'italic bold 70px sans-serif'; x.textAlign = 'center'; x.fillText(ads[i % ads.length], (i + 0.5) * w / 8, 90, w / 8 - 40); } });
    this.adTex.wrapS = THREE.RepeatWrapping; this.adTex.repeat.set(2, 1);
    const adM = new THREE.MeshBasicMaterial({ map: this.adTex, toneMapped: false }), adBack = new THREE.MeshStandardMaterial({ color: 0x14161b });
    const board = (len, x, z, rot) => { const g = new THREE.Group(); const f = new THREE.Mesh(new THREE.PlaneGeometry(len, 0.9), adM); f.position.y = 0.55; const b = new THREE.Mesh(new THREE.BoxGeometry(len, 1.0, 0.25), adBack); b.position.set(0, 0.5, -0.13); g.add(b, f); g.position.set(x, 0, z); g.rotation.y = rot; this.root.add(g); };
    board(60, 0, gz - 4.5, 0); board(56, -38, gz + 26, Math.PI / 2); board(56, 38, gz + 26, -Math.PI / 2);
    // stands with the crowd: behind the goal, both sides, and the far end
    const standM = new THREE.MeshStandardMaterial({ color: 0x2a2e38, roughness: 0.9 }), seats = [];
    const tier = (cx, cz, w, rot, rows, step = 0.8, rise = 0.55, fill = 0.9) => {
      const g = new THREE.Group(); g.position.set(cx, 0, cz); g.rotation.y = rot; this.root.add(g);
      for (let k = 0; k < rows; k++) { const st = new THREE.Mesh(new THREE.BoxGeometry(w, rise, step), standM); st.position.set(0, 0.6 + k * rise, -k * step); st.receiveShadow = k === 0; g.add(st); for (let i = 0; i < w / 0.7; i++) if (rnd() < fill) seats.push({ g, x: -w / 2 + 0.35 + i * 0.7 + (rnd() - 0.5) * 0.1, y: 0.88 + k * rise, z: -k * step - 0.1, team: rnd() < 0.5 }); }
      const roof = new THREE.Mesh(new THREE.BoxGeometry(w + 2, 0.4, rows * step * 0.7), new THREE.MeshStandardMaterial({ color: 0x1a1d24, metalness: 0.4 })); roof.position.set(0, 0.6 + rows * rise + 4, -rows * step * 0.6); g.add(roof);
    };
    tier(0, gz - 7, 70, 0, 20); tier(-42, gz + 26, 66, Math.PI / 2, 16); tier(42, gz + 26, 66, -Math.PI / 2, 16); tier(0, gz + 62, 80, Math.PI, 14, 1.1, 0.75, 0.7);
    const fan = new THREE.BoxGeometry(0.46, 0.7, 0.3); fan.translate(0, 0.33, 0);
    this.crowd = new THREE.InstancedMesh(fan, new THREE.MeshStandardMaterial({ roughness: 0.85 }), seats.length); this.seats = seats;
    const c = new THREE.Color(), palH = [home, home, '#f6f6f6', '#202020'], palA = [away, away, '#f0c040', '#202020'];
    seats.forEach((s, i) => { const pal = s.team ? palH : palA; c.set(pal[Math.floor(rnd() * pal.length)]).offsetHSL(0, 0, (rnd() - 0.5) * 0.18); this.crowd.setColorAt(i, c); s.ph = rnd() * 6; });
    this.root.add(this.crowd); this._m = new THREE.Matrix4(); this._v = new THREE.Vector3(); this._q = new THREE.Quaternion(); this._one = new THREE.Vector3(1, 1, 1);
    // floodlight towers at the corners with lamp banks
    const lampM = new THREE.MeshBasicMaterial({ color: 0xfffbe8, toneMapped: false }), poleM = new THREE.MeshStandardMaterial({ color: 0x3a3e48, metalness: 0.6 });
    this.lamps = [];
    for (const [x, z] of [[-48, gz - 12], [48, gz - 12], [-48, gz + 64], [48, gz + 64]]) {
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.8, 36, 8), poleM); pole.position.set(x, 18, z); this.root.add(pole);
      const head = new THREE.Group(); head.position.set(x, 37, z); head.lookAt(0, 0, gz + 20); this.root.add(head);
      const frame = new THREE.Mesh(new THREE.BoxGeometry(7, 4, 0.4), poleM); head.add(frame);
      for (let i = 0; i < 4; i++) for (let j = 0; j < 3; j++) { const l = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 1.0), lampM); l.position.set(-2.55 + i * 1.7, -1.2 + j * 1.2, 0.22); head.add(l); }
      const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex(64, 64, (x2, w, h) => { const g = x2.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, 'rgba(255,250,230,0.9)'); g.addColorStop(1, 'rgba(255,250,230,0)'); x2.fillStyle = g; x2.fillRect(0, 0, w, h); }), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
      glow.scale.set(18, 14, 1); glow.position.set(x, 37, z); this.root.add(glow); this.lamps.push(glow);
    }
    // giant screen over the far stand for the score
    this.screenCv = document.createElement('canvas'); this.screenCv.width = 512; this.screenCv.height = 192; this.screenTex = new THREE.CanvasTexture(this.screenCv); this.screenTex.colorSpace = THREE.SRGBColorSpace;
    const scr = new THREE.Mesh(new THREE.PlaneGeometry(16, 6), new THREE.MeshBasicMaterial({ map: this.screenTex, toneMapped: false })); scr.position.set(0, 24, gz + 60); scr.rotation.y = Math.PI; this.root.add(scr);
    const scr2 = scr.clone(); scr2.position.set(-28, 21, gz - 18); scr2.rotation.y = 0.35; this.root.add(scr2);
    this.setScreen('YOU 0 - 0 RIVALS', '');
  }
  setScreen(line1, line2) {
    if (this._scr === line1 + line2) return; this._scr = line1 + line2;
    const x = this.screenCv.getContext('2d'), w = 512, h = 192; x.fillStyle = '#07080c'; x.fillRect(0, 0, w, h);
    x.fillStyle = '#f6f6f6'; x.font = 'bold 54px sans-serif'; x.textAlign = 'center'; x.fillText(line1, w / 2, 84);
    x.fillStyle = '#ffd23a'; x.font = 'bold 40px sans-serif'; x.fillText(line2, w / 2, 150); this.screenTex.needsUpdate = true;
  }
  /** The net billows around the point (x, y) on the back of the goal. */
  hitNet(x, y, amp = 1) { this.bulge = { x, y, amp }; }
  update(dt) {
    this.t += dt; this.cheer = Math.max(0, this.cheer - dt * 0.35); this.groan = Math.max(0, this.groan - dt * 0.5);
    this.adTex.offset.x = (this.adTex.offset.x + dt * 0.03) % 1;
    // net
    const b = this.bulge; b.amp = Math.max(0, b.amp - dt * 1.4);
    if (b.amp > 0 || this._netDirty) {
      this._netDirty = b.amp > 0; const P = this.net.pts, S = this.net.segs, a = this.netPos, wob = Math.sin(this.t * 18) * 0.25 + 0.75;
      const disp = (p) => { if (b.amp <= 0) return [p.x, p.y, p.z]; const d2 = (p.x - b.x) ** 2 + (p.y - b.y) ** 2, k = Math.exp(-d2 / 0.9) * b.amp * wob; return p.kind === 'back' ? [p.x, p.y, p.z - k * 0.7] : p.kind === 'roof' ? [p.x, p.y + k * 0.15, p.z - k * 0.3 * ((PITCH.goalZ - p.z) / PITCH.netDepth)] : [p.x + Math.sign(p.x) * k * 0.3, p.y, p.z]; };
      for (let i = 0; i < S.length; i++) { const q = disp(P[S[i]]); a[i * 3] = q[0]; a[i * 3 + 1] = q[1]; a[i * 3 + 2] = q[2]; }
      this.netGeo.attributes.position.needsUpdate = true;
    }
    for (const l of this.lamps) l.material.opacity = 0.85 + Math.sin(this.t * 3 + l.position.x) * 0.05;
    // crowd: idle bob, wave of scarves, leap on a goal; the away end sags on a groan
    const m = this._m, v = this._v, q = this._q, ch = this.cheer, gr = this.groan;
    this._f = (this._f || 0) + 1; if (ch <= 0 && gr <= 0 && this._f % 3) return;   // idle crowd only needs a refresh every third frame
    for (let i = 0; i < this.seats.length; i++) { const s = this.seats[i], j = ch > 0 ? Math.max(0, Math.sin(this.t * 10 + s.ph)) * 0.35 * ch : Math.sin(this.t * 1.6 + s.ph) * 0.025; v.set(s.x, s.y + j - gr * 0.08, s.z).applyMatrix4(s.g.matrixWorld); q.copy(s.g.quaternion); m.compose(v, q, this._one); this.crowd.setMatrixAt(i, m); }
    this.crowd.instanceMatrix.needsUpdate = true;
  }
}
