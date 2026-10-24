// The pool hall drawn around the table logic (pool/Pool.js), all procedural: a felt bed with a soft nap texture,
// rubber cushions, a walnut frame with pearl diamond sights, leather-lined pockets, turned legs, a three-shade lamp
// pooling warm light on the felt, a plank floor, a brick wall with a neon sign, numbered balls (solids, stripes, the
// 8) that roll properly, a turned cue that draws back with the power, and the aim line with a ghost ball.
import * as THREE from 'three';
import { TABLE, pockets } from '../pool/Pool.js';

const COLORS = { 1: '#f2c21b', 2: '#1d4fc4', 3: '#d42a22', 4: '#5b2a8c', 5: '#f07a1a', 6: '#16804a', 7: '#7a2416', 8: '#111111' };
const colorOf = (n) => COLORS[n > 8 ? n - 8 : n] || '#fff';
let seed = 3; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

function tex(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
function ballTex(n) {
  return tex(512, 256, (g, w, h) => {
    const col = n === 0 ? '#f6f3ea' : colorOf(n);
    if (n > 8) { g.fillStyle = '#f6f3ea'; g.fillRect(0, 0, w, h); g.fillStyle = col; g.fillRect(0, h * 0.28, w, h * 0.44); } else { g.fillStyle = col; g.fillRect(0, 0, w, h); }
    if (n === 0) { g.fillStyle = '#c22'; for (const x of [w * 0.25, w * 0.75]) { g.beginPath(); g.arc(x, h / 2, 7, 0, 7); g.fill(); } return; }
    for (const x of [w * 0.25, w * 0.75]) {   // the number on both faces
      g.fillStyle = '#f6f3ea'; g.beginPath(); g.ellipse(x, h / 2, 34, 46, 0, 0, 7); g.fill();
      g.fillStyle = '#111'; g.font = 'bold 44px Georgia, serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(String(n), x, h / 2 + 2);
      if (n === 6 || n === 9) { g.fillRect(x - 10, h / 2 + 22, 20, 3); }
    }
  });
}
function cueGeo() {
  const pts = [[0, 0], [0.0062, 0], [0.0062, 0.012], [0.0065, 0.035], [0.0066, 0.04], [0.0105, 0.75], [0.0118, 0.9], [0.0135, 1.15], [0.0145, 1.42], [0.0148, 1.47], [0.012, 1.475], [0, 1.475]].map(([r, y]) => new THREE.Vector2(r, y));
  const g = new THREE.LatheGeometry(pts, 20), pos = g.attributes.position, col = new Float32Array(pos.count * 3);
  for (let i = 0; i < pos.count; i++) {
    const y = pos.getY(i); let c;
    if (y < 0.013) c = [0.2, 0.35, 0.75];          // chalked tip
    else if (y < 0.04) c = [0.95, 0.94, 0.9];       // ferrule
    else if (y < 0.88) c = [0.86, 0.72, 0.5];       // maple shaft
    else if (y < 0.9) c = [0.95, 0.9, 0.8];
    else if (y > 1.1 && y < 1.38) c = [0.1, 0.1, 0.12];  // wrap
    else c = [0.32, 0.14, 0.07];                    // rosewood butt
    col.set(c, i * 3);
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.computeVertexNormals(); return g;
}

export class Hall {
  constructor(game, { felt = '#1f7a4a', wood = '#5a2f17', neon = '#ff4fa0', name = 'CUE CLUB' } = {}) {
    this.game = game; this.root = new THREE.Group(); game.scene.add(this.root); this.t = 0;
    const o = TABLE, L = o.L, W = o.W, rail = 0.05, frame = 0.13, H = 0.79;
    this.root.position.y = 0; this.H = H;
    game.scene.background = new THREE.Color(0x120d0a);
    // felt
    const feltMap = tex(512, 256, (g, w, h) => { g.fillStyle = felt; g.fillRect(0, 0, w, h); for (let k = 0; k < 9000; k++) { g.fillStyle = `rgba(${rnd() < 0.5 ? '0,0,0' : '255,255,255'},${rnd() * 0.05})`; g.fillRect(rnd() * w, rnd() * h, 1.5, 1.5); } });
    const feltMat = new THREE.MeshStandardMaterial({ map: feltMap, roughness: 0.95 });
    const bed = new THREE.Mesh(new THREE.BoxGeometry(L + rail * 2, 0.04, W + rail * 2), feltMat); bed.position.y = H - 0.02; bed.receiveShadow = true; this.root.add(bed);
    // head string and foot spot
    const mark = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.35 });
    const spot = new THREE.Mesh(new THREE.CircleGeometry(0.008, 12), mark); spot.rotation.x = -Math.PI / 2; spot.position.set(L / 4, H + 0.0005, 0); this.root.add(spot);
    const head = new THREE.Mesh(new THREE.PlaneGeometry(0.004, W), mark); head.rotation.x = -Math.PI / 2; head.position.set(-L / 4, H + 0.0005, 0); this.root.add(head);
    // cushions (split at the pockets) and the wooden frame with diamonds
    const cushMat = new THREE.MeshStandardMaterial({ color: new THREE.Color(felt).multiplyScalar(0.85), roughness: 0.9 });
    const woodMat = new THREE.MeshPhysicalMaterial({ color: wood, roughness: 0.35, clearcoat: 0.8, clearcoatRoughness: 0.2 });
    const segs = [[-L / 4 - 0.005, -W / 2 - rail / 2, L / 2 - o.mouthCorner - o.mouthSide, true], [L / 4 + 0.005, -W / 2 - rail / 2, L / 2 - o.mouthCorner - o.mouthSide, true], [-L / 4 - 0.005, W / 2 + rail / 2, L / 2 - o.mouthCorner - o.mouthSide, true], [L / 4 + 0.005, W / 2 + rail / 2, L / 2 - o.mouthCorner - o.mouthSide, true], [-L / 2 - rail / 2, 0, W - o.mouthCorner * 2, false], [L / 2 + rail / 2, 0, W - o.mouthCorner * 2, false]];
    for (const [x, z, len, along] of segs) { const c = new THREE.Mesh(new THREE.BoxGeometry(along ? len : rail, 0.045, along ? rail : len), cushMat); c.position.set(x, H + 0.02, z); c.castShadow = true; this.root.add(c); }
    const fw = L + rail * 2 + frame * 2, fd = W + rail * 2 + frame * 2;
    for (const [x, z, w, d] of [[0, -(W / 2 + rail + frame / 2), fw, frame], [0, W / 2 + rail + frame / 2, fw, frame], [-(L / 2 + rail + frame / 2), 0, frame, fd], [L / 2 + rail + frame / 2, 0, frame, fd]]) { const b = new THREE.Mesh(new THREE.BoxGeometry(w, 0.07, d), woodMat); b.position.set(x, H + 0.012, z); b.castShadow = b.receiveShadow = true; this.root.add(b); }
    const apron = new THREE.Mesh(new THREE.BoxGeometry(fw - 0.02, 0.2, fd - 0.02), woodMat); apron.position.y = H - 0.13; apron.castShadow = true; this.root.add(apron);
    const pearl = new THREE.MeshStandardMaterial({ color: 0xf2efe6, roughness: 0.3, metalness: 0.2 });
    for (let k = 1; k < 8; k++) { if (k === 4) continue; for (const s of [-1, 1]) { const d = new THREE.Mesh(new THREE.CircleGeometry(0.009, 4), pearl); d.rotation.x = -Math.PI / 2; d.position.set(-L / 2 + k * L / 8, H + 0.048, s * (W / 2 + rail + frame / 2)); this.root.add(d); } }
    for (let k = 1; k < 4; k++) for (const s of [-1, 1]) { const d = new THREE.Mesh(new THREE.CircleGeometry(0.009, 4), pearl); d.rotation.x = -Math.PI / 2; d.position.set(s * (L / 2 + rail + frame / 2), H + 0.048, -W / 2 + k * W / 4); this.root.add(d); }
    // pockets: dark holes with leather-wrapped irons
    const holeMat = new THREE.MeshBasicMaterial({ color: 0x050403 }), leather = new THREE.MeshStandardMaterial({ color: 0x2a1a10, roughness: 0.6 });
    for (const p of pockets()) { const hole = new THREE.Mesh(new THREE.CylinderGeometry(p.r + 0.01, p.r + 0.01, 0.06, 20), holeMat); hole.position.set(p.x, H + 0.0, p.z); this.root.add(hole); const iron = new THREE.Mesh(new THREE.TorusGeometry(p.r + 0.015, 0.012, 8, 20, Math.PI * 1.3), leather); iron.rotation.x = -Math.PI / 2; iron.rotation.z = Math.atan2(p.z, p.x) - Math.PI * 0.65 + Math.PI; iron.position.set(p.x, H + 0.045, p.z); this.root.add(iron); }
    // legs
    const legGeo = new THREE.LatheGeometry([[0, 0], [0.07, 0], [0.07, 0.04], [0.045, 0.1], [0.06, 0.3], [0.05, 0.5], [0.075, 0.6], [0.075, 0.66], [0, 0.66]].map(([r, y]) => new THREE.Vector2(r, y)), 16);
    for (const [x, z] of [[-1, -1], [1, -1], [-1, 1], [1, 1], [0, -1], [0, 1]]) { if (x === 0) continue; const leg = new THREE.Mesh(legGeo, woodMat); leg.position.set(x * (L / 2 + 0.05), 0, z * (W / 2 + 0.03)); leg.castShadow = true; this.root.add(leg); }
    // room: plank floor, brick wall, neon sign, the lamp
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(14, 10), new THREE.MeshStandardMaterial({ map: tex(512, 512, (g, w, h) => { g.fillStyle = '#3a2414'; g.fillRect(0, 0, w, h); for (let r = 0; r < 24; r++) { let x = -rnd() * 200; while (x < w) { const len = 140 + rnd() * 220, v = (rnd() - 0.5) * 28; g.fillStyle = `rgb(${96 + v},${60 + v * 0.7},${36 + v * 0.5})`; g.fillRect(x, r * h / 24 + 1, len - 2, h / 24 - 2); for (let k = 0; k < 4; k++) { g.fillStyle = 'rgba(40,20,8,0.15)'; g.fillRect(x, r * h / 24 + 2 + rnd() * (h / 24 - 4), len - 2, 1); } x += len; } } }), roughness: 0.7 }));
    floor.material.map.wrapS = floor.material.map.wrapT = THREE.RepeatWrapping; floor.material.map.repeat.set(4, 3); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; this.root.add(floor);
    const brick = tex(512, 512, (g, w, h) => { g.fillStyle = '#2a1712'; g.fillRect(0, 0, w, h); for (let r = 0; r < 16; r++) for (let c = -1; c < 5; c++) { const v = (rnd() - 0.5) * 30; g.fillStyle = `rgb(${110 + v},${48 + v * 0.5},${36 + v * 0.4})`; g.fillRect(c * w / 4 + (r % 2) * w / 8 + 2, r * h / 16 + 2, w / 4 - 4, h / 16 - 4); } });
    brick.wrapS = brick.wrapT = THREE.RepeatWrapping; brick.repeat.set(4, 1.5);
    const wall = new THREE.Mesh(new THREE.PlaneGeometry(14, 4), new THREE.MeshStandardMaterial({ map: brick, roughness: 0.95 })); wall.position.set(0, 2, -3.2); this.root.add(wall);
    const wall2 = wall.clone(); wall2.position.set(-4.5, 2, 0); wall2.rotation.y = Math.PI / 2; this.root.add(wall2);
    const sign = tex(1024, 256, (g, w, h) => { g.fillStyle = 'rgba(0,0,0,0)'; g.clearRect(0, 0, w, h); g.font = 'italic bold 150px Georgia, serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.shadowColor = neon; g.shadowBlur = 40; g.fillStyle = neon; g.fillText(name, w / 2, h / 2); g.shadowBlur = 10; g.fillStyle = '#fff'; g.globalAlpha = 0.6; g.fillText(name, w / 2, h / 2); });
    this.sign = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 0.6), new THREE.MeshBasicMaterial({ map: sign, transparent: true, toneMapped: false, depthWrite: false })); this.sign.position.set(0, 2.3, -3.18); this.root.add(this.sign);
    const neonLight = new THREE.PointLight(new THREE.Color(neon), 2.5, 5, 1.5); neonLight.position.set(0, 2.2, -2.8); this.root.add(neonLight);
    const lampY = H + 0.95, shadeMat = new THREE.MeshStandardMaterial({ color: 0x1d4a2a, roughness: 0.5, metalness: 0.3, side: THREE.DoubleSide }), bar = new THREE.Mesh(new THREE.BoxGeometry(L * 0.9, 0.03, 0.03), new THREE.MeshStandardMaterial({ color: 0x8a6a2a, metalness: 0.8, roughness: 0.3 }));
    bar.position.set(0, lampY + 0.12, 0); this.lamp = new THREE.Group(); this.root.add(this.lamp); this.lamp.add(bar);
    for (const x of [-L * 0.32, 0, L * 0.32]) {
      const shade = new THREE.Mesh(new THREE.ConeGeometry(0.22, 0.18, 24, 1, true), shadeMat); shade.position.set(x, lampY, 0); this.lamp.add(shade);
      const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.04, 10, 8), new THREE.MeshBasicMaterial({ color: 0xfff1cc })); bulb.position.set(x, lampY - 0.05, 0); this.lamp.add(bulb);
      const l = new THREE.SpotLight(0xffe6b8, 5, 3, 0.95, 0.55, 1.4); l.position.set(x, lampY - 0.06, 0); l.target.position.set(x, H, 0); l.castShadow = x === 0; if (l.castShadow) { l.shadow.mapSize.set(1024, 1024); l.shadow.bias = -0.0005; } this.root.add(l, l.target);
    }
    this.root.add(new THREE.HemisphereLight(0x6a5a50, 0x1a120c, 0.35));
    // balls, cue, aim line and ghost ball
    this.balls = new Map(); const geo = new THREE.SphereGeometry(o.r, 32, 20);
    for (let n = 0; n <= 15; n++) { const m = new THREE.Mesh(geo, new THREE.MeshPhysicalMaterial({ map: ballTex(n), roughness: 0.12, clearcoat: 1, clearcoatRoughness: 0.02 })); m.castShadow = true; m.rotation.set(rnd() * 6, rnd() * 6, rnd() * 6); this.root.add(m); this.balls.set(n, { m, sink: 0 }); }
    this.balls.get(0).m.userData.body = true;
    this.cue = new THREE.Group(); const stick = new THREE.Mesh(cueGeo(), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.55 })); stick.rotation.z = -Math.PI / 2; stick.castShadow = true; this.cue.add(stick); this.stick = stick; this.root.add(this.cue);
    this.aimGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(1, 0, 0)]);
    this.aimLine = new THREE.Line(this.aimGeo, new THREE.LineDashedMaterial({ color: 0xffffff, dashSize: 0.02, gapSize: 0.015, transparent: true, opacity: 0.7 })); this.root.add(this.aimLine);
    this.deflGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(1, 0, 0), new THREE.Vector3(), new THREE.Vector3(1, 0, 0)]);
    this.defl = new THREE.LineSegments(this.deflGeo, new THREE.LineBasicMaterial({ color: 0xffe08a, transparent: true, opacity: 0.6 })); this.root.add(this.defl);
    this.ghost = new THREE.Mesh(new THREE.RingGeometry(o.r * 0.85, o.r, 28), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.6, side: THREE.DoubleSide })); this.ghost.rotation.x = -Math.PI / 2; this.root.add(this.ghost);
    this.cursor = new THREE.Group(); this.cursor.userData.body = true; this.root.add(this.cursor);
  }
  setBalls(balls, dt = 0) {
    const r = TABLE.r, y = this.H + r;
    for (const b of balls) {
      const v = this.balls.get(b.n); if (!v) continue;
      if (b.in) { v.sink = Math.min(1, v.sink + dt * 4); v.m.visible = v.sink < 1; v.m.position.y = y - v.sink * 0.08; continue; }
      v.sink = 0; v.m.visible = true;
      const sp = Math.hypot(b.vx || 0, b.vz || 0); if (sp > 1e-3 && dt) v.m.rotateOnWorldAxis(new THREE.Vector3(b.vz, 0, -b.vx).normalize(), sp * dt / r);
      v.m.position.set(b.x, y, b.z);
    }
  }
  /** Aim visuals: cue behind the cue ball, pulled back by power; dashed line to the first ball hit and its path. */
  aim(cue, angle, pull, show, pred) {
    const y = this.H + TABLE.r, dx = Math.cos(angle), dz = Math.sin(angle);
    this.cue.visible = show; this.aimLine.visible = this.ghost.visible = this.defl.visible = show && !!pred;
    const back = 0.03 + pull * 0.28;
    this.cue.position.set(cue.x - dx * back, y + 0.012, cue.z - dz * back); this.cue.rotation.set(0, -angle + Math.PI, 0); this.stick.rotation.z = -Math.PI / 2 + 0.07;
    this.stick.position.set(0, 0, 0);
    if (pred) {
      const pa = this.aimGeo.attributes.position; pa.setXYZ(0, cue.x, y, cue.z); pa.setXYZ(1, pred.gx, y, pred.gz); pa.needsUpdate = true; this.aimLine.computeLineDistances();
      this.ghost.position.set(pred.gx, this.H + 0.002, pred.gz);
      const pd = this.deflGeo.attributes.position;
      if (pred.hit) { pd.setXYZ(0, pred.hit.x, y, pred.hit.z); pd.setXYZ(1, pred.hit.x + pred.hit.dx * 0.35, y, pred.hit.z + pred.hit.dz * 0.35); pd.setXYZ(2, pred.gx, y, pred.gz); pd.setXYZ(3, pred.gx + pred.cdx * 0.2, y, pred.gz + pred.cdz * 0.2); }
      else for (let i = 0; i < 4; i++) pd.setXYZ(i, pred.gx, y, pred.gz);
      pd.needsUpdate = true;
      this.cursor.position.set(pred.gx, y, pred.gz);
    }
  }
  update(dt) { this.t += dt; this.sign.material.opacity = 0.9 + Math.sin(this.t * 13) * 0.03 + (Math.random() < 0.004 ? -0.5 : 0); }
}
