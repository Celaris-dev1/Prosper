// The archery field for the ballistics in archery/Archery.js: a mown lawn with lane and distance lines, straw bosses
// on A-frame stands carrying painted ten-ring faces (and the arrows that hit them), wind flags that stream and flutter
// with the wind, marquee tents, bunting and a tree line. The archer's bow is built here too, held in front of the
// camera: laminated recurve limbs, a riser with sight bar and glowing pin, a string that draws back with the arrow.
import * as THREE from 'three';
import { BOW } from '../archery/Archery.js';

let sd = 7; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
export const LANES = { player: 0, rival: 3.2 };

function tex(w, h, draw) { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d'), w, h); const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
export const RING_COLORS = ['#f6f4ef', '#f6f4ef', '#1c1c1e', '#1c1c1e', '#2e8fd6', '#2e8fd6', '#e8352d', '#e8352d', '#ffd23a', '#ffd23a'];
export function drawFace(x, s, { lines = true } = {}) {
  const c = s / 2;
  for (let i = 0; i < 10; i++) { const r = c * (1 - i / 10); x.beginPath(); x.arc(c, c, r, 0, 7); x.fillStyle = RING_COLORS[i]; x.fill(); if (lines) { x.lineWidth = Math.max(1, s / 400); x.strokeStyle = i === 2 || i === 3 ? '#f6f4ef' : '#1c1c1e'; x.stroke(); } }
  x.beginPath(); x.arc(c, c, c / 20, 0, 7); x.lineWidth = Math.max(1, s / 500); x.strokeStyle = '#1c1c1e'; x.stroke();
  x.beginPath(); x.moveTo(c - s / 120, c); x.lineTo(c + s / 120, c); x.moveTo(c, c - s / 120); x.lineTo(c, c + s / 120); x.stroke();
}

/** One target: stand, straw boss, face. The face centre sits at BOW.center height; stuck arrows are children. */
function buildTarget(face, number) {
  const g = new THREE.Group(), wood = new THREE.MeshStandardMaterial({ color: 0x7a5a36, roughness: 0.9 });
  for (const s of [-1, 1]) { const leg = new THREE.Mesh(new THREE.BoxGeometry(0.08, 2.2, 0.08), wood); leg.position.set(s * 0.55, 1.0, -0.22); leg.rotation.x = -0.12; leg.castShadow = true; g.add(leg); }
  const back = new THREE.Mesh(new THREE.BoxGeometry(0.08, 2.0, 0.08), wood); back.position.set(0, 0.95, -0.85); back.rotation.x = 0.42; g.add(back);
  const straw = new THREE.MeshStandardMaterial({ map: tex(256, 256, (x, w, h) => { x.fillStyle = '#c9a85e'; x.fillRect(0, 0, w, h); for (let k = 0; k < 1600; k++) { x.strokeStyle = `rgba(${rnd() < 0.5 ? '110,80,30' : '240,220,150'},0.35)`; x.beginPath(); const a = rnd() * 6.28, px = rnd() * w, py = rnd() * h; x.moveTo(px, py); x.lineTo(px + Math.cos(a) * 14, py + Math.sin(a) * 14); x.stroke(); } }), roughness: 1 });
  const boss = new THREE.Mesh(new THREE.CylinderGeometry(0.66, 0.66, 0.3, 40), straw); boss.rotation.x = Math.PI / 2 - 0.0; boss.position.set(0, BOW.center, 0.05); boss.castShadow = boss.receiveShadow = true; g.add(boss);
  const fm = new THREE.MeshStandardMaterial({ map: tex(1024, 1024, (x, s) => drawFace(x, s)), roughness: 0.8, transparent: true });
  const faceM = new THREE.Mesh(new THREE.CircleGeometry(face, 64), fm); faceM.position.set(0, BOW.center, 0.205); g.add(faceM);
  const plate = new THREE.Mesh(new THREE.PlaneGeometry(0.42, 0.26), new THREE.MeshStandardMaterial({ map: tex(128, 80, (x, w, h) => { x.fillStyle = '#f6f4ef'; x.fillRect(0, 0, w, h); x.fillStyle = '#1c1c1e'; x.font = 'bold 60px sans-serif'; x.textAlign = 'center'; x.fillText(String(number), w / 2, 62); }) }));
  plate.position.set(0, BOW.center + 0.82, 0.12); g.add(plate);
  g.userData.face = faceM; g.userData.stuck = new THREE.Group(); g.add(g.userData.stuck);
  return g;
}

export function buildArrow(color = '#ff5a3a') {
  const g = new THREE.Group();
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.0035, 0.0035, 0.72, 6), new THREE.MeshStandardMaterial({ color: 0x2a2a30, metalness: 0.5, roughness: 0.3 })); shaft.rotation.x = Math.PI / 2; g.add(shaft);
  const pt = new THREE.Mesh(new THREE.ConeGeometry(0.005, 0.03, 6), new THREE.MeshStandardMaterial({ color: 0xc8ccd0, metalness: 0.9, roughness: 0.2 })); pt.rotation.x = -Math.PI / 2; pt.position.z = -0.375; g.add(pt);
  const vm = new THREE.MeshStandardMaterial({ color, roughness: 0.5, side: THREE.DoubleSide }), vg = new THREE.PlaneGeometry(0.07, 0.016); vg.translate(0, 0.008, 0);
  for (let k = 0; k < 3; k++) { const v = new THREE.Mesh(vg, k ? vm : new THREE.MeshStandardMaterial({ color: 0xf2f2f2, side: THREE.DoubleSide })); v.rotation.set(0, Math.PI / 2, k * 2.094); v.position.z = 0.3; const p = new THREE.Group(); p.rotation.z = k * 2.094; v.rotation.set(0, Math.PI / 2, 0); p.add(v); p.position.z = 0.3; v.position.z = 0; g.add(p); }
  const nock = new THREE.Mesh(new THREE.CylinderGeometry(0.005, 0.005, 0.02, 6), new THREE.MeshStandardMaterial({ color })); nock.rotation.x = Math.PI / 2; nock.position.z = 0.37; g.add(nock);
  return g;   // points along -z
}

/** A recurve bow: riser with grip and sight, limbs that recurve at the tips, string (two segments to the nock point). */
export function buildBow(color = '#2a4a8a') {
  const g = new THREE.Group();
  const riserM = new THREE.MeshStandardMaterial({ color, metalness: 0.6, roughness: 0.3 }), limbM = new THREE.MeshStandardMaterial({ color: 0x1a1a1e, roughness: 0.35, metalness: 0.2 });
  const riser = new THREE.Mesh(new THREE.BoxGeometry(0.035, 0.62, 0.05), riserM); g.add(riser);
  const grip = new THREE.Mesh(new THREE.CapsuleGeometry(0.022, 0.1, 4, 8), new THREE.MeshStandardMaterial({ color: 0x3a2a1e, roughness: 0.8 })); grip.position.set(0, -0.02, 0.02); g.add(grip);
  const tips = [];
  for (const s of [1, -1]) {
    const c = new THREE.CubicBezierCurve3(new THREE.Vector3(0, s * 0.3, 0), new THREE.Vector3(0, s * 0.5, 0.09), new THREE.Vector3(0, s * 0.68, 0.06), new THREE.Vector3(0, s * 0.76, -0.04));
    const limb = new THREE.Mesh(new THREE.TubeGeometry(c, 20, 0.011, 6), limbM); limb.scale.x = 2.2; g.add(limb); tips.push(new THREE.Vector3(0, s * 0.76, -0.04));
  }
  // sight: a bar out to the side of the riser, an extension forward above the pin line, a short stem down to the pin
  const bar = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.008, 0.008), riserM); bar.position.set(0.055, 0.15, -0.02); g.add(bar);
  const ext = new THREE.Mesh(new THREE.BoxGeometry(0.008, 0.008, 0.2), riserM); ext.position.set(0.11, 0.15, -0.12); g.add(ext);
  const stem = new THREE.Mesh(new THREE.BoxGeometry(0.003, 0.03, 0.003), riserM); stem.position.set(0.11, 0.135, -0.22); g.add(stem);
  const pin = new THREE.Mesh(new THREE.SphereGeometry(0.0035, 10, 8), new THREE.MeshBasicMaterial({ color: 0x5aff7a })); pin.position.set(0.11, 0.12, -0.22);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.013, 0.0016, 6, 24), new THREE.MeshStandardMaterial({ color: 0x111111 })); ring.position.copy(pin.position); g.add(ring, pin);
  const stab = new THREE.Mesh(new THREE.CylinderGeometry(0.007, 0.007, 0.6, 8), limbM); stab.rotation.x = Math.PI / 2; stab.position.set(0, -0.06, -0.32); g.add(stab);
  const wt = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, 0.05, 10), riserM); wt.rotation.x = Math.PI / 2; wt.position.set(0, -0.06, -0.62); g.add(wt);
  const sGeo = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3));
  const string = new THREE.Line(sGeo, new THREE.LineBasicMaterial({ color: 0xf0eee8 })); string.frustumCulled = false; g.add(string);
  const arrow = buildArrow(); g.add(arrow);
  g.userData = { tips, string, arrow, pin };
  g.traverse((o) => { if (o.isMesh) { o.castShadow = false; } });
  return g;
}
/** Draw the string back by d metres (0..0.6) and place the nocked arrow. */
export function setDraw(bow, d, nocked = true) {
  const { tips, string, arrow } = bow.userData, p = string.geometry.attributes.position, nz = 0.06 + d;
  p.setXYZ(0, tips[0].x, tips[0].y, tips[0].z); p.setXYZ(1, 0, 0.0, nz); p.setXYZ(2, tips[1].x, tips[1].y, tips[1].z); p.needsUpdate = true;
  arrow.visible = nocked; arrow.position.set(-0.012, 0.0, nz - 0.37);
}

export class Range {
  constructor(game, { grass = '#5f9a3e', flag = '#ff7a2a', fletch = '#ff5a3a' } = {}) {
    this.game = game; this.root = new THREE.Group(); game.scene.add(this.root); this.t = 0; this.fletch = fletch;
    // lawn: mown stripes, white lane lines and distance lines
    const lawn = tex(1024, 2048, (x, w, h) => {
      const g0 = new THREE.Color(grass); for (let i = 0; i < 32; i++) { const c = g0.clone().offsetHSL(0, 0, i % 2 ? 0.03 : -0.02); x.fillStyle = '#' + c.getHexString(); x.fillRect(0, i * h / 32, w, h / 32); }
      for (let k = 0; k < 9000; k++) { x.fillStyle = `rgba(${rnd() < 0.5 ? '20,60,10' : '180,220,120'},0.12)`; x.fillRect(rnd() * w, rnd() * h, 2, 4); }
    });
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(80, 160), new THREE.MeshStandardMaterial({ map: lawn, roughness: 0.95 })); ground.rotation.x = -Math.PI / 2; ground.position.set(0, 0, -60); ground.receiveShadow = true; ground.name = 'lawn'; this.root.add(ground);
    const outer = new THREE.Mesh(new THREE.PlaneGeometry(700, 700), new THREE.MeshStandardMaterial({ color: new THREE.Color(grass).offsetHSL(0.02, -0.1, -0.08), roughness: 1 })); outer.rotation.x = -Math.PI / 2; outer.position.set(0, -0.02, -60); outer.receiveShadow = true; this.root.add(outer);
    const lineM = new THREE.MeshBasicMaterial({ color: 0xf4f4ee });
    const shoot = new THREE.Mesh(new THREE.PlaneGeometry(30, 0.08), lineM); shoot.rotation.x = -Math.PI / 2; shoot.position.set(0, 0.01, 0.4); this.root.add(shoot);
    for (const d of [18, 30, 50, 70]) { const l = new THREE.Mesh(new THREE.PlaneGeometry(30, 0.05), lineM); l.rotation.x = -Math.PI / 2; l.position.set(0, 0.01, -d); this.root.add(l); }
    for (let k = -4; k <= 5; k++) { const l = new THREE.Mesh(new THREE.PlaneGeometry(0.04, 74), lineM); l.rotation.x = -Math.PI / 2; l.position.set(k * 3.2 - 1.6, 0.01, -36); this.root.add(l); }
    // targets: the player's and the rival's lanes are live; the other lanes carry decorative bosses
    this.targets = {}; let num = 1;
    for (let k = -3; k <= 4; k++) {
      const x = k * 3.2, live = x === LANES.player || x === LANES.rival, t = buildTarget(0.61, num++); t.position.set(x, 0, live ? -70 : -[30, 50, 70, 18][(k + 8) % 4]); this.root.add(t);
      if (x === LANES.player) this.targets.player = t; if (x === LANES.rival) this.targets.rival = t;
    }
    // wind flags: one on each live target and two down the field
    this.flags = [];
    const flagM = new THREE.MeshStandardMaterial({ color: flag, roughness: 0.7, side: THREE.DoubleSide });
    const poleM = new THREE.MeshStandardMaterial({ color: 0xdedcd6, roughness: 0.5 });
    for (const [x, z, h] of [[-1.6, -70, 3.2], [4.8, -70, 3.2], [-6.4, -35, 4], [9.6, -35, 4], [-6.4, -8, 4]]) {
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.03, h, 6), poleM); pole.position.set(x, h / 2, z); pole.castShadow = true; this.root.add(pole);
      const geo = new THREE.PlaneGeometry(0.9, 0.36, 12, 3); geo.translate(0.45, 0, 0); const f = new THREE.Mesh(geo, flagM); f.position.set(x, h - 0.2, z); f.castShadow = true; this.root.add(f);
      f.userData.base = Float32Array.from(geo.attributes.position.array); this.flags.push(f);
      if (z === -70) { if (x < 0) this.targets.player.userData.flag = f; else this.targets.rival.userData.flag = f; }
    }
    // marquees, bunting, tree line, distant hills
    const tentM = new THREE.MeshStandardMaterial({ color: 0xf6f4ee, roughness: 0.8 }), stripeM = new THREE.MeshStandardMaterial({ color: 0x2e6fd6, roughness: 0.8 });
    for (const [x, z, s] of [[-14, 4, 1], [-8, 7, 1.2], [9, 6, 1], [15, 3, 0.9]]) {
      const tg = new THREE.Group(), base = new THREE.Mesh(new THREE.BoxGeometry(4, 2.2, 4), tentM); base.position.y = 1.1; const roof = new THREE.Mesh(new THREE.ConeGeometry(3.2, 1.6, 4), stripeM); roof.rotation.y = Math.PI / 4; roof.position.y = 3; tg.add(base, roof);
      tg.position.set(x, 0, z); tg.scale.setScalar(s); tg.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true; }); this.root.add(tg);
    }
    const flagCols = [0xff5a3a, 0xffd23a, 0x2e8fd6, 0x5ac85a, 0xf6f4ee];
    for (const z of [-2, -50]) { const n = 26; for (let i = 0; i < n; i++) { const x = -14 + i * 28 / n, tri = new THREE.Mesh(new THREE.ConeGeometry(0.18, 0.4, 3), new THREE.MeshStandardMaterial({ color: flagCols[i % 5], side: THREE.DoubleSide })); tri.rotation.x = Math.PI; tri.position.set(x, 3.4 - Math.sin(Math.PI * i / n) * 0.5 - (z < -10 ? -1.5 : 0), z); this.root.add(tri); } }
    const trunk = new THREE.CylinderGeometry(0.25, 0.35, 3, 6); trunk.translate(0, 1.5, 0); const crown = new THREE.IcosahedronGeometry(2.4, 1); crown.translate(0, 4.6, 0);
    const pts = []; for (let i = 0; i < 260; i++) { const side = i % 3, x = side === 0 ? (rnd() - 0.5) * 120 : (side === 1 ? -1 : 1) * (26 + rnd() * 30), z = side === 0 ? -105 - rnd() * 40 : -rnd() * 120 + 10; pts.push([x, z, 0.8 + rnd() * 0.9]); }
    const tI = new THREE.InstancedMesh(trunk, new THREE.MeshStandardMaterial({ color: 0x5a3e26 }), pts.length), cI = new THREE.InstancedMesh(crown, new THREE.MeshStandardMaterial({ color: 0x3a7a32, roughness: 0.9, flatShading: true }), pts.length);
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), sv = new THREE.Vector3(), cc = new THREE.Color();
    pts.forEach(([x, z, s], i) => { m.compose(new THREE.Vector3(x, 0, z), q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), rnd() * 6), sv.setScalar(s)); tI.setMatrixAt(i, m); cI.setMatrixAt(i, m); cI.setColorAt(i, cc.setHSL(0.25 + rnd() * 0.1, 0.45, 0.25 + rnd() * 0.12)); });
    tI.castShadow = cI.castShadow = true; this.root.add(tI, cI);
    const hills = new THREE.Mesh(new THREE.CylinderGeometry(300, 300, 40, 48, 1, true), new THREE.MeshBasicMaterial({ color: 0x7aa070, side: THREE.BackSide, fog: true }));
    const hp = hills.geometry.attributes.position; for (let i = 0; i < hp.count; i++) if (hp.getY(i) > 0) hp.setY(i, 2 + 18 * (0.5 + 0.5 * Math.sin(i * 1.7) * Math.cos(i * 0.6))); hills.position.y = -18; this.root.add(hills);
    // flying arrows
    this.flying = [];
  }
  /** Move a lane's target to a distance (and clear stuck arrows). */
  place(lane, dist) { const t = this.targets[lane]; t.position.z = -dist; if (t.userData.flag) t.userData.flag.position.z = -dist; this.clear(lane); }
  clear(lane) { const s = this.targets[lane].userData.stuck; while (s.children.length) s.remove(s.children[0]); }
  /** Leave an arrow in a lane's face at (x, y) offsets from the lane line, tilted along its flight. */
  stick(lane, x, y, vx = 0, vy = 0) {
    const a = buildArrow(this.fletch); a.position.set(x, y, 0.21 + 0.3); a.rotation.set(-Math.atan2(vy, 60) * 0.6, Math.atan2(vx, 60) * 0.6, rnd() * 3); a.scale.setScalar(1);
    this.targets[lane].userData.stuck.add(a); return a;
  }
  update(dt, wind) {
    this.t += dt;
    for (const f of this.flags) {
      const p = f.geometry.attributes.position, b = f.userData.base, str = Math.min(1, Math.abs(wind) / 5), droop = 1 - str;
      for (let i = 0; i < p.count; i++) { const u = b[i * 3] / 0.9; p.setXYZ(i, b[i * 3] * (0.4 + 0.6 * str), b[i * 3 + 1] - u * droop * 0.5, Math.sin(this.t * (4 + str * 6) + u * 5) * 0.06 * u * (0.3 + str)); }
      p.needsUpdate = true; f.geometry.computeVertexNormals(); f.rotation.y = wind >= 0 ? 0 : Math.PI;
    }
  }
}
