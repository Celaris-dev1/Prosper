// The mountain for the ski logic (ski/Ski.js): a snow terrain mesh sampled from the course's height function (groomed
// corduroy on the piste, wind-blown drifts off it), orange safety nets along both edges, red and blue gates with
// panels, kicker lips marked in blue dye, snowy pines, a start hut, a finish arch with crowd barriers, a chairlift
// running up the side, and the skier: a Kenney character on two skis with poles, leaning into turns, plus snow spray.
import * as THREE from 'three';

let sd = 3; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
function tex(w, h, draw, rep) { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d'), w, h); const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; if (rep) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep[0], rep[1]); } return t; }
export const P = (c, x, d, lift = 0) => new THREE.Vector3(x, c.height(x, d) + lift, -d);

export class Slope {
  constructor(game, course, { net = '#ff6a1a', red = '#e8342a', blue = '#2a6ae8' } = {}) {
    this.game = game; this.c = course; this.root = new THREE.Group(); game.scene.add(this.root); this.t = 0;
    const c = course, D = c.D;
    // terrain: a grid that follows the piste's centre line so the edges stay crisp
    const W = 260, NX = 96, d0 = -80, d1 = c.len + 160, NZ = Math.ceil((d1 - d0) / 3);
    const pos = new Float32Array((NX + 1) * (NZ + 1) * 3), col = new Float32Array(pos.length), uv = new Float32Array((NX + 1) * (NZ + 1) * 2), idx = [];
    const cl = new THREE.Color();
    for (let j = 0; j <= NZ; j++) {
      const d = d0 + (d1 - d0) * j / NZ, cx = c.cx(Math.max(0, d));
      for (let i = 0; i <= NX; i++) {
        const u = i / NX - 0.5, off = Math.sign(u) * Math.pow(Math.abs(u) * 2, 1.6) * W / 2, x = cx + off, k = j * (NX + 1) + i;
        pos.set([x, c.height(x, d), -d], k * 3); uv.set([off / 4, d / 4], k * 2);
        const inP = Math.abs(off) < D.piste / 2, n = rnd() * 0.04;
        if (inP) cl.setRGB(0.9 + n, 0.93 + n, 0.98); else cl.setRGB(0.74 + n, 0.81 + n, 0.94);
        col.set([cl.r, cl.g, cl.b], k * 3);
        if (i < NX && j < NZ) { const a = k, b = k + 1, e = k + NX + 1, f = e + 1; idx.push(a, e, b, b, e, f); }
      }
    }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); geo.setIndex(idx); geo.computeVertexNormals();
    const cord = tex(256, 256, (x, w, h) => { x.fillStyle = '#ffffff'; x.fillRect(0, 0, w, h); for (let i = 0; i < w; i += 6) { x.fillStyle = 'rgba(120,145,190,0.32)'; x.fillRect(i, 0, 2, h); } for (let k = 0; k < 500; k++) { x.fillStyle = `rgba(${rnd() < 0.5 ? '170,190,220' : '255,255,255'},0.25)`; x.fillRect(rnd() * w, rnd() * h, 2, 2); } });
    cord.wrapS = cord.wrapT = THREE.RepeatWrapping;
    const snow = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, map: cord, roughness: 0.75, metalness: 0 })); snow.receiveShadow = true; snow.name = 'snow'; this.root.add(snow);
    // safety nets along both edges
    const netTex = tex(64, 64, (x, w, h) => { x.clearRect(0, 0, w, h); x.strokeStyle = net; x.lineWidth = 5; for (let i = 0; i <= w; i += 16) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, h); x.stroke(); x.beginPath(); x.moveTo(0, i); x.lineTo(w, i); x.stroke(); } });
    netTex.wrapS = THREE.RepeatWrapping;
    for (const side of [-1, 1]) {
      const pts = [], N = Math.ceil(c.len / 4) + 4;
      for (let i = 0; i <= N; i++) { const d = -6 + i * 4, x = c.cx(Math.max(0, d)) + side * (D.piste / 2 + 2); pts.push([x, c.height(x, d), -d]); }
      const p = new Float32Array(pts.length * 6), q = new Float32Array(pts.length * 4), id = [];
      pts.forEach(([x, y, z], i) => { p.set([x, y, z, x, y + 1.3, z], i * 6); q.set([i * 0.6, 0, i * 0.6, 1], i * 4); if (i) { const a = (i - 1) * 2; id.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); } });
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.BufferAttribute(q, 2)); g.setIndex(id); g.computeVertexNormals();
      const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: netTex, transparent: true, side: THREE.DoubleSide, depthWrite: false, alphaTest: 0.1 })); this.root.add(m);
      const postG = new THREE.CylinderGeometry(0.04, 0.04, 1.5, 5), postI = new THREE.InstancedMesh(postG, new THREE.MeshStandardMaterial({ color: 0x333333 }), Math.ceil(pts.length / 2)), mm = new THREE.Matrix4();
      for (let i = 0; i < pts.length; i += 2) postI.setMatrixAt(i / 2, mm.makeTranslation(pts[i][0], pts[i][1] + 0.75, pts[i][2])); this.root.add(postI);
    }
    // gates
    this.gates = [];
    const poleG = new THREE.CylinderGeometry(0.04, 0.04, 2.2, 8), panelG = new THREE.PlaneGeometry(1.1, 0.8, 6, 2);
    for (const g of c.gates) {
      const grp = new THREE.Group(), colr = g.color === 'red' ? red : blue, pm = new THREE.MeshStandardMaterial({ color: colr, roughness: 0.4 }), fm = new THREE.MeshStandardMaterial({ color: colr, roughness: 0.7, side: THREE.DoubleSide, emissive: colr, emissiveIntensity: 0.15 });
      for (const s of [-1, 1]) {
        const x = g.x + s * g.w / 2, y = c.height(x, g.d); const pole = new THREE.Mesh(poleG, pm); pole.position.set(x, y + 1.1, -g.d); pole.castShadow = true; grp.add(pole);
        { const pan = new THREE.Mesh(panelG, fm); if (D.width <= 5.5) pan.scale.setScalar(0.55); pan.position.set(x - s * (D.width > 5.5 ? 0.58 : 0.32), y + (D.width > 5.5 ? 1.7 : 1.95), -g.d); pan.castShadow = true; grp.add(pan); grp.userData.panels = (grp.userData.panels || []).concat(pan); }
      }
      this.root.add(grp); this.gates.push({ g: grp, mats: [pm, fm] });
    }
    // kicker lips: blue dye line on the lip
    for (const q of c.kickers) { const lip = new THREE.Mesh(new THREE.PlaneGeometry(q.w, 0.25), new THREE.MeshBasicMaterial({ color: 0x2a6ae8 })); lip.rotation.x = -Math.PI / 2 + 0.2; lip.position.copy(P(c, q.x, q.d - 0.2, 0.05)); this.root.add(lip); }
    // pines with snow caps
    const trunk = new THREE.CylinderGeometry(0.15, 0.25, 1.6, 6); trunk.translate(0, 0.8, 0);
    const cone = new THREE.ConeGeometry(1.4, 3.6, 7); cone.translate(0, 3.0, 0); const cap = new THREE.ConeGeometry(0.95, 1.6, 7); cap.translate(0, 4.5, 0);
    const tr = c.trees, tI = new THREE.InstancedMesh(trunk, new THREE.MeshStandardMaterial({ color: 0x4a3420 }), tr.length), cI = new THREE.InstancedMesh(cone, new THREE.MeshStandardMaterial({ color: 0x1f4a2e, roughness: 0.9, flatShading: true }), tr.length), sI = new THREE.InstancedMesh(cap, new THREE.MeshStandardMaterial({ color: 0xf4f8ff, roughness: 0.8, flatShading: true }), tr.length);
    const m = new THREE.Matrix4(), qq = new THREE.Quaternion(), sv = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
    tr.forEach((t, i) => { m.compose(new THREE.Vector3(t.x, c.height(t.x, t.d) - 0.2, -t.d), qq.setFromAxisAngle(up, rnd() * 6), sv.setScalar(t.s * 1.2)); tI.setMatrixAt(i, m); cI.setMatrixAt(i, m); sI.setMatrixAt(i, m); });
    tI.castShadow = cI.castShadow = sI.castShadow = true; this.root.add(tI, cI, sI);
    // start hut and finish arch
    const hut = new THREE.Group(), wood = new THREE.MeshStandardMaterial({ color: 0x7a4a2a, roughness: 0.85 });
    const box = new THREE.Mesh(new THREE.BoxGeometry(6, 3, 3), wood); box.position.y = 1.5; const roof = new THREE.Mesh(new THREE.BoxGeometry(6.6, 0.4, 3.8), new THREE.MeshStandardMaterial({ color: 0xf4f8ff })); roof.position.y = 3.2; hut.add(box, roof);
    hut.position.copy(P(c, c.cx(0) + D.piste / 2 + 5, -6)); hut.traverse((o) => { if (o.isMesh) o.castShadow = true; }); this.root.add(hut);
    const fin = new THREE.Group(), fx = c.cx(c.len), fy = c.height(fx, c.len), span = D.piste + 4;
    const pyl = new THREE.MeshStandardMaterial({ color: 0x222831, metalness: 0.4, roughness: 0.5 });
    for (const s of [-1, 1]) { const p = new THREE.Mesh(new THREE.BoxGeometry(0.8, 6, 0.8), pyl); p.position.set(fx + s * span / 2, fy + 3, -c.len); fin.add(p); }
    const ban = new THREE.Mesh(new THREE.BoxGeometry(span, 1.4, 0.3), new THREE.MeshStandardMaterial({ map: tex(1024, 96, (x, w, h) => { x.fillStyle = red; x.fillRect(0, 0, w, h); x.fillStyle = '#fff'; x.font = 'bold 70px sans-serif'; x.textAlign = 'center'; x.fillText('FINISH', w / 2, 72); }) }));
    ban.position.set(fx, fy + 6, -c.len); fin.add(ban); this.root.add(fin);
    const bar = new THREE.MeshStandardMaterial({ color: 0x2a6ae8 });
    for (const s of [-1, 1]) for (let i = 0; i < 14; i++) { const d = c.len + 4 + i * 3, x = c.cx(c.len) + s * (D.piste / 2 + 1); const b = new THREE.Mesh(new THREE.BoxGeometry(0.1, 1, 2.8), bar); b.position.copy(P(c, x, d, 0.5)); this.root.add(b); }
    // chairlift up the side
    this.chairs = []; const lx = (d) => c.cx(d) + D.piste / 2 + 34, towerM = new THREE.MeshStandardMaterial({ color: 0x8a96a4, metalness: 0.5, roughness: 0.4 });
    const cablePts = []; for (let d = -20; d <= c.len + 40; d += 60) { const x = lx(d), y = c.height(x, d); const tw = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.35, 11, 8), towerM); tw.position.set(x, y + 5.5, -d); tw.castShadow = true; const arm = new THREE.Mesh(new THREE.BoxGeometry(4, 0.3, 0.3), towerM); arm.position.set(x, y + 11, -d); this.root.add(tw, arm); cablePts.push(new THREE.Vector3(x, y + 10.8, -d)); }
    this.cable = new THREE.CatmullRomCurve3(cablePts);
    for (const s of [-1.6, 1.6]) { const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(this.cable.getPoints(200).map((p) => p.clone().add(new THREE.Vector3(s, 0, 0)))), new THREE.LineBasicMaterial({ color: 0x333333 })); this.root.add(line); }
    const chairM = new THREE.MeshStandardMaterial({ color: 0x2a6ae8 });
    for (let i = 0; i < 26; i++) { const ch = new THREE.Group(), seat = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.12, 0.5), chairM), hang = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 1.6), towerM); seat.position.y = -1.6; hang.position.y = -0.8; ch.add(seat, hang); ch.userData = { u: i / 26, side: i % 2 ? 1.6 : -1.6 }; this.root.add(ch); this.chairs.push(ch); }
    // spray particles
    this.spray = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.06, 0), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.85 }), 220); this.spray.frustumCulled = false; this.root.add(this.spray); this.sp = [];
  }
  /** A skier rig around a loaded character holder: skis, poles. */
  rig(holder) {
    const g = new THREE.Group(); g.add(holder);
    const skiM = new THREE.MeshStandardMaterial({ color: 0xe8342a, roughness: 0.35, metalness: 0.2 });
    for (const s of [-1, 1]) { const ski = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.03, 1.7), skiM); ski.position.set(s * 0.13, 0.02, -0.05); const tip = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.03, 0.18), skiM); tip.position.set(0, 0.05, -0.9); tip.rotation.x = 0.5; ski.add(tip); g.add(ski); }
    const poleM = new THREE.MeshStandardMaterial({ color: 0x222222, metalness: 0.6 });
    g.userData.poles = [];
    for (const s of [-1, 1]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 1.2), poleM); p.position.set(s * 0.42, 0.65, 0.15); p.rotation.x = -0.5; g.add(p); g.userData.poles.push(p); }
    g.traverse((o) => { if (o.isMesh) o.castShadow = true; });
    return g;
  }
  puff(x, y, z, vx, vz, n = 3) { for (let i = 0; i < n; i++) this.sp.push({ x: x + (rnd() - 0.5) * 0.4, y: y + 0.05, z: z + (rnd() - 0.5) * 0.4, vx: vx + (rnd() - 0.5) * 2, vy: 1 + rnd() * 2.5, vz: vz + (rnd() - 0.5) * 2, t: 0 }); if (this.sp.length > 220) this.sp.splice(0, this.sp.length - 220); }
  markGate(i, ok) { const g = this.gates[i]; if (!g) return; if (!ok) for (const m of g.mats) { m.color.set(0x8a8f96); m.emissiveIntensity = 0; } else for (const m of g.mats) m.emissiveIntensity = 0.6; }
  update(dt) {
    this.t += dt;
    for (const ch of this.chairs) { ch.userData.u = (ch.userData.u + dt * 0.004 * (ch.userData.side > 0 ? 1 : -1) + 1) % 1; const p = this.cable.getPointAt(ch.userData.u); ch.position.set(p.x + ch.userData.side, p.y, p.z); }
    for (const g of this.gates) if (g.g.userData.panels) for (const pn of g.g.userData.panels) pn.rotation.y = Math.sin(this.t * 3 + pn.position.z) * 0.15;
    const m = new THREE.Matrix4(); let n = 0;
    for (const p of this.sp) { p.t += dt; p.vy -= 6 * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; if (p.t < 0.9) { const s = 1 + p.t * 2.5; this.spray.setMatrixAt(n++, m.makeScale(s, s, s).setPosition(p.x, p.y, p.z)); } }
    this.sp = this.sp.filter((p) => p.t < 0.9); this.spray.count = n; this.spray.instanceMatrix.needsUpdate = true;
  }
}
