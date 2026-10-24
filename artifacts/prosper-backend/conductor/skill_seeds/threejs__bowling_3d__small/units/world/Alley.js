// The bowling alley drawn around the lane logic (lane/Bowling.js), all procedural: a glossy maple lane with arrows,
// dots and the foul line, gutters and caps, neighbouring lanes with their own racks, a neon masking panel over the
// pins, lathe-turned pins with red neck stripes, a marbled ball that really rolls, the pinsetter sweep, and an
// overhead monitor that shows the score sheet. Units are metres, the same as the logic.
import * as THREE from 'three';
import { LANE, rack } from '../lane/Bowling.js';

const PITCH = LANE.width + LANE.gutter * 2 + 0.16;     // lane-to-lane spacing

function tex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
let seed = 11; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

function laneTex() {
  // 39 boards across; maple near the ends, pine in the middle; the texture covers the full lane length once
  return tex(512, 4096, (g, w, h) => {
    const n = 39, bw = w / n;
    for (let i = 0; i < n; i++) for (let seg = 0; seg < 16; seg++) {
      const y = seg * h / 16, pine = seg > 2 && seg < 13, base = pine ? [196, 150, 98] : [222, 184, 132], v = (rnd() - 0.5) * 22;
      g.fillStyle = `rgb(${base[0] + v},${base[1] + v * 0.8},${base[2] + v * 0.6})`; g.fillRect(i * bw, y, bw, h / 16);
      for (let k = 0; k < 10; k++) { g.strokeStyle = `rgba(120,70,30,${0.05 + rnd() * 0.08})`; g.lineWidth = 1; const x = i * bw + rnd() * bw; g.beginPath(); g.moveTo(x, y); g.lineTo(x + (rnd() - 0.5) * 3, y + h / 16); g.stroke(); }
      g.fillStyle = 'rgba(80,45,20,0.35)'; g.fillRect(i * bw, y, 1, h / 16);
    }
  });
}
function pinGeo() {
  const pts = [[0, 0], [0.026, 0], [0.042, 0.03], [0.058, 0.09], [0.0605, 0.125], [0.057, 0.165], [0.044, 0.215], [0.026, 0.25], [0.0215, 0.268], [0.026, 0.3], [0.03, 0.335], [0.027, 0.362], [0.016, 0.377], [0, 0.381]].map(([r, y]) => new THREE.Vector2(r, y));
  const geo = new THREE.LatheGeometry(pts, 28), pos = geo.attributes.position, col = new Float32Array(pos.count * 3);
  for (let i = 0; i < pos.count; i++) { const y = pos.getY(i), red = (y > 0.243 && y < 0.252) || (y > 0.26 && y < 0.269); col.set(red ? [0.75, 0.04, 0.05] : [0.96, 0.95, 0.92], i * 3); }
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.computeVertexNormals(); return geo;
}
function ballTex(hex) {
  const c = new THREE.Color(hex), c2 = c.clone().offsetHSL(0.08, 0, 0.18), c3 = c.clone().offsetHSL(-0.05, 0, -0.2);
  return tex(512, 256, (g, w, h) => {
    g.fillStyle = '#' + c.getHexString(); g.fillRect(0, 0, w, h);
    for (let k = 0; k < 60; k++) {   // marbled swirls
      g.strokeStyle = '#' + (k % 2 ? c2 : c3).getHexString(); g.globalAlpha = 0.25 + rnd() * 0.35; g.lineWidth = 2 + rnd() * 9;
      g.beginPath(); let x = rnd() * w, y = rnd() * h; g.moveTo(x, y); for (let s = 0; s < 6; s++) { const nx = x + (rnd() - 0.5) * 140, ny = y + (rnd() - 0.5) * 70; g.quadraticCurveTo(x + (rnd() - 0.5) * 90, y + (rnd() - 0.5) * 60, nx, ny); x = nx; y = ny; } g.stroke();
    }
    g.globalAlpha = 1; g.fillStyle = '#0b0b0e';
    for (const [x, y, r] of [[w * 0.25, h * 0.32, 13], [w * 0.29, h * 0.24, 12], [w * 0.25, h * 0.55, 15]]) { g.beginPath(); g.ellipse(x, y, r, r * 1.3, 0, 0, 7); g.fill(); }
  });
}

export class Alley {
  constructor(game, { ball = '#2d6bff', neon = '#ff3fa4', neon2 = '#3fe0ff', lanes = 2 } = {}) {
    this.game = game; this.root = new THREE.Group(); game.scene.add(this.root); this.t = 0; this.flash = 0;
    this.neon = new THREE.Color(neon); this.neon2 = new THREE.Color(neon2);
    const L = LANE, half = L.width / 2, len = L.deck + 1;
    const laneMat = new THREE.MeshPhysicalMaterial({ map: laneTex(), roughness: 0.32, clearcoat: 1, clearcoatRoughness: 0.08 });
    const gutterMat = new THREE.MeshStandardMaterial({ color: 0x5d6470, metalness: 0.7, roughness: 0.38, side: THREE.DoubleSide });
    const capMat = new THREE.MeshStandardMaterial({ color: 0x23202b, roughness: 0.5 });
    const darkMat = new THREE.MeshStandardMaterial({ color: 0x0a0910, roughness: 1 });
    this.pinGeo = pinGeo(); this.pinMat = new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: 0.25, clearcoat: 1, clearcoatRoughness: 0.1 });
    const markMat = new THREE.MeshBasicMaterial({ color: 0x2a160a }), foulMat = new THREE.MeshBasicMaterial({ color: 0x111111 });
    const tri = new THREE.Shape(); tri.moveTo(0, 0.09); tri.lineTo(0.022, -0.05); tri.lineTo(-0.022, -0.05); tri.closePath(); const triGeo = new THREE.ShapeGeometry(tri);
    const buildLane = (ox, main) => {
      const g = new THREE.Group(); g.position.x = ox;
      const lane = new THREE.Mesh(new THREE.PlaneGeometry(L.width, len + 4.5), laneMat); lane.rotation.x = -Math.PI / 2; lane.position.set(0, 0, (len - 4.5) / 2); lane.receiveShadow = true; g.add(lane);
      for (const s of [-1, 1]) {
        const gut = new THREE.Mesh(new THREE.CylinderGeometry(L.gutter / 2, L.gutter / 2, L.deck, 18, 1, true, Math.PI / 2, Math.PI), gutterMat);
        gut.rotation.x = Math.PI / 2; gut.position.set(s * (half + L.gutter / 2), 0.0, L.deck / 2); g.add(gut);
        const cap = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.06, len + 4.5), capMat); cap.position.set(s * (half + L.gutter + 0.04), 0.01, (len - 4.5) / 2); g.add(cap);
      }
      const foul = new THREE.Mesh(new THREE.PlaneGeometry(L.width, 0.02), foulMat); foul.rotation.x = -Math.PI / 2; foul.position.set(0, 0.002, 0); g.add(foul);
      for (let k = -3; k <= 3; k++) { const a = new THREE.Mesh(triGeo, markMat); a.rotation.x = -Math.PI / 2; a.rotation.z = Math.PI; a.position.set(k * 5 * L.width / 39, 0.002, 4.6 + Math.abs(k) * 0.3); g.add(a); }
      for (const k of [-10, -5, 5, 10, -3, 3]) { const d = new THREE.Mesh(new THREE.CircleGeometry(0.009, 10), markMat); d.rotation.x = -Math.PI / 2; d.position.set(k * L.width / 39, 0.002, 2.1); g.add(d); }
      const pit = new THREE.Mesh(new THREE.BoxGeometry(L.width + L.gutter * 2 + 0.2, 0.5, 1.2), darkMat); pit.position.set(0, -0.26, L.deck + 0.6); g.add(pit);
      const curtain = new THREE.Mesh(new THREE.PlaneGeometry(L.width + L.gutter * 2 + 0.2, 1.1), new THREE.MeshStandardMaterial({ color: 0x14121c, roughness: 1 })); curtain.position.set(0, 0.5, L.deck + 1.1); curtain.rotation.y = Math.PI; g.add(curtain);
      if (!main) { for (const p of rack()) { const m = new THREE.Mesh(this.pinGeo, this.pinMat); m.position.set(p.x, 0, p.z); g.add(m); } }
      this.root.add(g); return g;
    };
    buildLane(0, true); for (let k = 1; k <= lanes; k++) { buildLane(k * PITCH, false); buildLane(-k * PITCH, false); }
    // approach floor, side walls, ceiling and lights
    const span = PITCH * (lanes * 2 + 1) + 2;
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(span, 6), new THREE.MeshStandardMaterial({ color: 0x1d1a26, roughness: 0.6 })); floor.rotation.x = -Math.PI / 2; floor.position.set(0, -0.005, -4.6); floor.scale.y = 0.05; this.root.add(floor);
    const carpet = new THREE.Mesh(new THREE.PlaneGeometry(span, 9), new THREE.MeshStandardMaterial({ map: tex(256, 256, (g, w, h) => { g.fillStyle = '#16122a'; g.fillRect(0, 0, w, h); for (let k = 0; k < 90; k++) { g.fillStyle = ['#ff3fa4', '#3fe0ff', '#ffd23f', '#7a5cff'][k % 4]; g.globalAlpha = 0.8; const x = rnd() * w, y = rnd() * h; g.beginPath(); if (k % 3) g.arc(x, y, 3 + rnd() * 5, 0, 7); else g.rect(x, y, 10, 3); g.fill(); } }), roughness: 0.95 }));
    carpet.material.map.wrapS = carpet.material.map.wrapT = THREE.RepeatWrapping; carpet.material.map.repeat.set(span / 2, 4.5); carpet.rotation.x = -Math.PI / 2; carpet.position.set(0, -0.01, -9); this.root.add(carpet);
    game.scene.background = new THREE.Color(0x0b0816);
    const under = new THREE.Mesh(new THREE.PlaneGeometry(span, L.deck + 6), new THREE.MeshStandardMaterial({ color: 0x15121c, roughness: 0.8 })); under.rotation.x = -Math.PI / 2; under.position.set(0, -0.12, (L.deck + 6) / 2 - 4.5); this.root.add(under);
    const back = new THREE.Mesh(new THREE.PlaneGeometry(span, 3.4), new THREE.MeshStandardMaterial({ color: 0x0e0c16, roughness: 1 })); back.position.set(0, 1.6, L.deck + 1.15); back.rotation.y = Math.PI; this.root.add(back);
    for (const sx of [-1, 1]) {
      const wall = new THREE.Mesh(new THREE.PlaneGeometry(34, 3.6), new THREE.MeshStandardMaterial({ color: 0x1a1428, roughness: 0.9 })); wall.rotation.y = -sx * Math.PI / 2; wall.position.set(sx * span / 2, 1.5, 8); this.root.add(wall);
      const stripe = new THREE.Mesh(new THREE.PlaneGeometry(34, 0.05), new THREE.MeshBasicMaterial({ color: sx < 0 ? this.neon : this.neon2, toneMapped: false })); stripe.rotation.y = -sx * Math.PI / 2; stripe.position.set(sx * (span / 2 - 0.01), 1.1, 8); this.root.add(stripe);
    }
    const ceil = new THREE.Mesh(new THREE.PlaneGeometry(span, 34), darkMat); ceil.rotation.x = Math.PI / 2; ceil.position.set(0, 3.2, 8); this.root.add(ceil);
    for (let k = -lanes; k <= lanes; k++) {
      const strip = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.03, 18), new THREE.MeshBasicMaterial({ color: 0xfff2dd })); strip.position.set(k * PITCH + PITCH / 2, 3.15, 9); this.root.add(strip);
    }
    this.root.add(new THREE.HemisphereLight(0xfff0e0, 0x2a2238, 0.7));
    const spot = new THREE.SpotLight(0xfff4e8, 9, 9, 0.55, 0.6, 1.2); spot.position.set(0, 2.6, L.length - 1.5); spot.target.position.set(0, 0, L.length + 0.4); spot.castShadow = true; spot.shadow.mapSize.set(1024, 1024); spot.shadow.camera.near = 0.5; this.root.add(spot, spot.target);
    const fill = new THREE.PointLight(0xfff0dd, 6, 12, 1.5); fill.position.set(0, 2.4, 6); this.root.add(fill);
    // neon masking panel over the pins
    this.maskTex = tex(2048, 256, (g) => this.drawMask(g, 0)); this.maskCanvas = this.maskTex.image;
    const mask = new THREE.Mesh(new THREE.PlaneGeometry(span - 2, (span - 2) / 8), new THREE.MeshBasicMaterial({ map: this.maskTex, toneMapped: false })); mask.rotation.y = Math.PI; mask.position.set(0, 1.25 + (span - 2) / 16, L.length - 0.9); this.root.add(mask);
    const maskBack = new THREE.Mesh(new THREE.PlaneGeometry(span, 3.2), darkMat); maskBack.position.set(0, 1.6 + (span - 2) / 16 + 0.1, L.length - 0.88); maskBack.position.y = 1.25 + (span - 2) / 8 + 1.6; maskBack.rotation.y = Math.PI; this.root.add(maskBack);
    // overhead score monitor above the approach, facing the bowler
    this.sheet = document.createElement('canvas'); this.sheet.width = 1024; this.sheet.height = 200; this.sheetTex = new THREE.CanvasTexture(this.sheet); this.sheetTex.colorSpace = THREE.SRGBColorSpace;
    const mon = new THREE.Group(); const body = new THREE.Mesh(new THREE.BoxGeometry(1.75, 0.4, 0.06), new THREE.MeshStandardMaterial({ color: 0x111111, roughness: 0.4 })); mon.add(body);
    const scr = new THREE.Mesh(new THREE.PlaneGeometry(1.68, 0.33), new THREE.MeshBasicMaterial({ map: this.sheetTex, toneMapped: false })); scr.position.z = -0.032; scr.rotation.y = Math.PI; mon.add(scr);
    mon.position.set(0, 2.3, 2.4); mon.rotation.x = -0.25; this.root.add(mon);
    // the ball, the rack, the sweep bar, the aim arrow
    this.ballR = L.ballR; this.ball = new THREE.Mesh(new THREE.SphereGeometry(L.ballR, 40, 24), new THREE.MeshPhysicalMaterial({ map: ballTex(ball), roughness: 0.15, clearcoat: 1, clearcoatRoughness: 0.03 }));
    this.ball.castShadow = true; this.root.add(this.ball); this.ballQ = new THREE.Quaternion();
    this.pins = new Map();
    for (const p of rack()) { const holder = new THREE.Group(), m = new THREE.Mesh(this.pinGeo, this.pinMat); m.castShadow = true; holder.add(m); this.root.add(holder); this.pins.set(p.n, { holder, m }); }
    this.sweep = new THREE.Mesh(new THREE.BoxGeometry(L.width + 0.3, 0.12, 0.05), new THREE.MeshStandardMaterial({ color: 0x333842, metalness: 0.6, roughness: 0.4 })); this.sweep.position.set(0, 1.4, L.length - 0.35); this.root.add(this.sweep); this.sweepT = -1;
    const arrowShape = new THREE.Shape(); arrowShape.moveTo(-0.025, 0); arrowShape.lineTo(0.025, 0); arrowShape.lineTo(0.025, 2.2); arrowShape.lineTo(0.07, 2.2); arrowShape.lineTo(0, 2.45); arrowShape.lineTo(-0.07, 2.2); arrowShape.lineTo(-0.025, 2.2); arrowShape.closePath();
    this.arrow = new THREE.Mesh(new THREE.ShapeGeometry(arrowShape), new THREE.MeshBasicMaterial({ color: 0x3fe0ff, transparent: true, opacity: 0.75, depthWrite: false, side: THREE.DoubleSide })); this.arrow.rotation.order = 'YXZ'; this.root.add(this.arrow);
    this.cursor = new THREE.Group(); this.cursor.userData.body = true; this.root.add(this.cursor);     // the arrow's tip, so the play gate sees aiming move
    this.trail = new THREE.Mesh(new THREE.PlaneGeometry(0.03, 1), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0 })); this.trail.visible = false;
  }
  drawMask(g, flash) {
    const w = 2048, h = 256; g.fillStyle = '#07060c'; g.fillRect(0, 0, w, h);
    const grd = g.createLinearGradient(0, 0, w, 0); grd.addColorStop(0, '#' + this.neon.getHexString()); grd.addColorStop(1, '#' + this.neon2.getHexString());
    g.strokeStyle = grd; g.lineWidth = 6; g.shadowColor = '#' + this.neon.getHexString(); g.shadowBlur = 20 + flash * 40;
    for (let k = 0; k < 7; k++) { g.beginPath(); const x0 = k * w / 7; g.moveTo(x0, h * 0.85); for (let s = 0; s <= 12; s++) g.lineTo(x0 + s * w / 84, h * 0.85 - Math.abs(Math.sin(s * 0.9 + k)) * 40); g.stroke(); }
    g.font = 'bold 120px system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = grd; g.fillText(flash > 0.05 ? this.flashText || 'STRIKE!' : 'STRIKE LANE', w / 2, h * 0.42);
  }
  /** Redraw the score monitor from the sheet painter (see main.js). */
  paintSheet(fn) { fn(this.sheet.getContext('2d'), this.sheet.width, this.sheet.height); this.sheetTex.needsUpdate = true; }
  celebrate(text) { this.flash = 1.5; this.flashText = text; }
  /** Place pins from the logic (standing / fallen / gone). */
  setPins(pins) {
    const seen = new Set();
    for (const p of pins) {
      const v = this.pins.get(p.n); if (!v) continue; seen.add(p.n);
      v.holder.visible = !p.gone; v.holder.position.set(p.x, 0, p.z);
      // a fallen pin tips over toward the way it was knocked
      v.holder.rotation.set(0, 0, 0); if (p.tilt) { v.holder.rotation.y = p.dir; v.m.rotation.x = p.tilt; v.m.position.y = Math.sin(p.tilt) * 0.06; } else { v.m.rotation.x = 0; v.m.position.y = 0; }
    }
    for (const [n, v] of this.pins) if (!seen.has(n)) v.holder.visible = false;
  }
  setBall(b, dt) {
    const x = b.gutter ? b.x : b.x, y = b.gutter ? LANE.ballR - LANE.gutter * 0.3 : LANE.ballR; this.ball.position.set(x, b.gone ? -1 : y, b.z);
    const v = Math.hypot(b.vx, b.vz); if (v > 0.01 && dt) { const ax = new THREE.Vector3(b.vz, 0, -b.vx).normalize(), q = new THREE.Quaternion().setFromAxisAngle(ax, v * dt / LANE.ballR); this.ball.quaternion.premultiply(q); }
    if (b.spin && dt && !b.gone) this.ball.rotateY(b.spin * dt * 4);
  }
  aim(x, angle, show) {
    this.arrow.visible = show; this.arrow.position.set(x, 0.006, 0.4); this.arrow.rotation.set(-Math.PI / 2, angle, 0);
    this.arrow.rotation.set(0, 0, 0); this.arrow.rotateY(angle); this.arrow.rotateX(-Math.PI / 2);
    this.cursor.position.set(x + Math.sin(angle) * 2.85, 0, 0.4 + Math.cos(angle) * 2.85);
  }
  update(dt) {
    this.t += dt; this.arrow.material.opacity = 0.55 + Math.sin(this.t * 6) * 0.2;
    if (this.flash > 0 || (this._lastFlash || 0) > 0) { this.flash = Math.max(0, this.flash - dt); const g = this.maskCanvas.getContext('2d'); this.drawMask(g, this.flash > 0 ? (Math.sin(this.t * 20) > 0 ? 1 : 0.4) : 0); this.maskTex.needsUpdate = true; this._lastFlash = this.flash; }
    if (this.sweepT >= 0) { this.sweepT += dt; const k = this.sweepT; this.sweep.position.y = k < 0.4 ? 1.4 - k / 0.4 * 1.32 : k < 1.3 ? 0.08 : Math.min(1.4, 0.08 + (k - 1.3) * 3); this.sweep.position.z = LANE.length - 0.35 + (k > 0.4 && k < 1.3 ? (k - 0.4) / 0.9 * 1.4 : k >= 1.3 ? 1.4 - Math.min(1.4, (k - 1.3) * 4) : 0); if (k > 2) this.sweepT = -1; }
  }
  startSweep() { this.sweepT = 0; }
}
export { PITCH };
