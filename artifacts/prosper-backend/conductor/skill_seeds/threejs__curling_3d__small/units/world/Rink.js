// The curling hall for the logic (curling/Curling.js). Sheet y (down the ice) maps to world -z, sheet x to world x, the
// ice at y = 0. A glossy pebbled sheet with the houses painted under the ice (blue twelve-foot, white eight, red four,
// white button) at both ends, red hog lines, tee, centre and back lines, hacks, foam dividers and two neighbouring
// sheets with stones resting on them; granite stones with coloured handles that turn as they curl; brooms with
// pads; ice spray when sweeping; stands of spectators down both sides who rise on big shots, banners, light panels
// over each sheet and an end-by-end scoreboard over the far end.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { S } from '../curling/Curling.js';

let sd = 21; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.6, metalness: 0.05, ...o });
function tex(w, h, draw, srgb = true) { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d'), w, h); const t = new THREE.CanvasTexture(cv); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
export const Z = (y) => -y;
export const NEAR_TEE = -6.4, HACK = -10.06;
const Y0 = -12, Y1 = S.END, LEN = Y1 - Y0;

function houseTexture(c12, c4) {
  return tex(1024, 1024, (x, w) => {
    const c = w / 2, k = c / S.HOUSE; x.clearRect(0, 0, w, w);
    const ring = (r, col) => { x.fillStyle = col; x.beginPath(); x.arc(c, c, r * k, 0, 7); x.fill(); };
    ring(S.HOUSE, c12); ring(S.R12, '#f4f8fb'); ring(S.R4, c4); ring(S.BUTTON, '#f4f8fb');
    // painted under the ice: soften the edges and frost it a little
    const d = x.getImageData(0, 0, w, w), p = d.data; for (let i = 0; i < p.length; i += 4) { if (p[i + 3] > 0) { const n = (Math.random() - 0.5) * 14; p[i] += n; p[i + 1] += n; p[i + 2] += n; p[i + 3] = Math.min(255, p[i + 3]) * 0.92; } } x.putImageData(d, 0, 0);
  });
}
function iceTextures() {
  const W = 512, H = 4096;
  const map = tex(W, H, (x) => {
    x.fillStyle = '#d6e2ea'; x.fillRect(0, 0, W, H);
    for (let i = 0; i < 9000; i++) { x.fillStyle = `rgba(${200 + rnd() * 40},${215 + rnd() * 30},${230 + rnd() * 25},${0.15 + rnd() * 0.2})`; x.fillRect(rnd() * W, rnd() * H, 1 + rnd() * 3, 1 + rnd() * 3); }
    // scratches from stones and brooms along the sheet
    x.strokeStyle = 'rgba(255,255,255,0.35)'; x.lineWidth = 1; for (let i = 0; i < 260; i++) { const sx = W * (0.3 + rnd() * 0.4), sy = rnd() * H; x.beginPath(); x.moveTo(sx, sy); x.quadraticCurveTo(sx + (rnd() - 0.5) * 60, sy + 200, sx + (rnd() - 0.5) * 80, sy + 300 + rnd() * 500); x.stroke(); }
  });
  const bump = tex(256, 256, (x, w, h) => { x.fillStyle = '#808080'; x.fillRect(0, 0, w, h); for (let i = 0; i < 2500; i++) { const g = x.createRadialGradient(0, 0, 0, 0, 0, 2.5); const px = rnd() * w, py = rnd() * h; x.save(); x.translate(px, py); g.addColorStop(0, '#c8c8c8'); g.addColorStop(1, 'rgba(128,128,128,0)'); x.fillStyle = g; x.fillRect(-3, -3, 6, 6); x.restore(); } }, false);
  bump.wrapS = bump.wrapT = THREE.RepeatWrapping; bump.repeat.set(4, 36);
  return { map, bump };
}
function graniteTexture(base) {
  return tex(512, 256, (x, w, h) => {
    x.fillStyle = base; x.fillRect(0, 0, w, h);
    for (let i = 0; i < 9000; i++) { const v = rnd(); x.fillStyle = v < 0.45 ? `rgba(30,30,36,${0.3 + rnd() * 0.5})` : v < 0.8 ? `rgba(230,230,232,${0.2 + rnd() * 0.4})` : `rgba(150,120,110,${0.3 + rnd() * 0.3})`; x.fillRect(rnd() * w, rnd() * h, 1 + rnd() * 2.5, 1 + rnd() * 2.5); }
    // the polished running band and striking band
    x.fillStyle = 'rgba(255,255,255,0.08)'; x.fillRect(0, h * 0.42, w, h * 0.16);
  });
}

export function buildStone(color, granite) {
  const g = new THREE.Group(), r = S.r, h = 0.114;
  const prof = [[0, 0], [0.06, 0], [0.118, 0.006], [0.138, 0.022], [r, 0.05], [r, 0.064], [0.139, 0.092], [0.122, 0.108], [0.07, h], [0, h]].map(([a, b]) => new THREE.Vector2(a, b));
  const body = new THREE.Mesh(new THREE.LatheGeometry(prof, 40), new THREE.MeshPhysicalMaterial({ map: granite, roughness: 0.32, metalness: 0.05, clearcoat: 0.6, clearcoatRoughness: 0.2 })); body.castShadow = true; g.add(body);
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.072, 0.075, 0.012, 32), std(color, { roughness: 0.35 })); cap.position.y = h + 0.004; g.add(cap);
  const curve = new THREE.CatmullRomCurve3([new THREE.Vector3(0, h + 0.008, -0.05), new THREE.Vector3(0, h + 0.05, -0.04), new THREE.Vector3(0, h + 0.058, 0.03), new THREE.Vector3(0, h + 0.05, 0.1)]);
  const handle = new THREE.Mesh(new THREE.TubeGeometry(curve, 16, 0.013, 10, false), std(color, { roughness: 0.3, metalness: 0.1 })); handle.castShadow = true; g.add(handle);
  const grip = new THREE.Mesh(new THREE.BoxGeometry(0.028, 0.012, 0.1), std(0x202024, { roughness: 0.8 })); grip.position.set(0, h + 0.05, 0.03); g.add(grip);
  return g;
}

export function buildBroom(color) {
  const g = new THREE.Group();
  const stick = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, 1.35, 8), std(0x202024, { roughness: 0.3, metalness: 0.6 })); stick.position.y = 0.68; g.add(stick);
  const pad = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.035, 0.09), std(color, { roughness: 0.9 })); pad.position.y = 0.02; g.add(pad);
  const head = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.03, 0.07), std(0x15151a)); head.position.y = 0.05; g.add(head);
  g.traverse((m) => { if (m.isMesh) m.castShadow = true; });
  return g;
}

export class Rink {
  constructor(game, { c0 = '#d8262e', c1 = '#f2c418', house = '#1a5ad8', button = '#d8262e', title = 'STONE COLD', names = ['RED', 'YELLOW'], ends = 3 } = {}) {
    this.game = game; this.root = new THREE.Group(); game.scene.add(this.root); this.t = 0; this.colors = [c0, c1]; this.names = names; this.nEnds = ends;
    const pm = new THREE.PMREMGenerator(game.renderer); this.env = pm.fromScene(new RoomEnvironment(), 0.04).texture; pm.dispose();
    this.granite = graniteTexture('#6a6a72');
    const { map, bump } = iceTextures();
    const iceM = new THREE.MeshPhysicalMaterial({ map, bumpMap: bump, bumpScale: 0.6, roughness: 0.14, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.05, envMap: this.env, envMapIntensity: 0.35 });
    const hT = houseTexture(house, button), houseM = new THREE.MeshBasicMaterial({ map: hT, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, opacity: 0.92 });
    const lineM = (c) => new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: 0.85, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 });
    const red = lineM(0xc8202a), blue = lineM(0x1a3a8a), black = lineM(0x101820);
    this.sheets = [];
    for (const ox of [-5.2, 0, 5.2]) {
      const g = new THREE.Group(); g.position.x = ox; this.root.add(g); this.sheets.push(g);
      const ice = new THREE.Mesh(new THREE.PlaneGeometry(2 * S.W, LEN), iceM); ice.rotation.x = -Math.PI / 2; ice.position.set(0, 0, Z(Y0 + LEN / 2)); ice.receiveShadow = true; g.add(ice);
      for (const ty of [S.TEE, NEAR_TEE]) { const h = new THREE.Mesh(new THREE.PlaneGeometry(2 * S.HOUSE, 2 * S.HOUSE), houseM); h.rotation.x = -Math.PI / 2; h.position.set(0, 0.001, Z(ty)); g.add(h); }
      const line = (y, w, m, len = 2 * S.W) => { const l = new THREE.Mesh(new THREE.PlaneGeometry(len, w), m); l.rotation.x = -Math.PI / 2; l.position.set(0, 0.002, Z(y)); g.add(l); };
      line(0, 0.1, red); line(S.HOG, 0.1, red); line(S.TEE, 0.013, black); line(NEAR_TEE, 0.013, black); line(S.BACK, 0.013, black); line(NEAR_TEE - 1.83, 0.013, black);
      const cl = new THREE.Mesh(new THREE.PlaneGeometry(0.013, S.BACK - (NEAR_TEE - 1.83) + 3.66), black); cl.rotation.x = -Math.PI / 2; cl.position.set(0, 0.002, Z((S.BACK + NEAR_TEE - 1.83) / 2)); g.add(cl);
      for (const hy of [HACK, S.TEE + 3.66]) for (const s of [-1, 1]) { const hk = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.03, 0.2), std(0x111114, { roughness: 0.9 })); hk.position.set(s * 0.1, 0.015, Z(hy)); g.add(hk); }
      // dividers and end boards
      for (const s of [-1, 1]) { const d = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.06, LEN), std(s * ox > 0 || ox === 0 ? 0x1a2a6a : 0x1a2a6a, { roughness: 0.7 })); d.position.set(s * (S.W + 0.2), 0.03, Z(Y0 + LEN / 2)); g.add(d); }
      const eb = new THREE.Mesh(new THREE.BoxGeometry(2 * S.W + 0.4, 0.25, 0.08), std(0x13203e)); eb.position.set(0, 0.125, Z(Y1 + 0.04)); g.add(eb);
      void blue;
    }
    // stones resting on the neighbouring sheets
    const rest = [buildStone(c0, this.granite), buildStone(c1, this.granite)];
    for (const ox of [-5.2, 5.2]) for (let i = 0; i < 6; i++) { const s = rest[i % 2].clone(); s.position.set(ox + (rnd() - 0.5) * 2.4, 0, Z(S.TEE + (rnd() - 0.5) * 3)); s.rotation.y = rnd() * 6; this.root.add(s); }
    for (const ox of [-5.2, 5.2]) for (let i = 0; i < 8; i++) { const s = rest[i % 2].clone(); s.position.set(ox + (i < 4 ? -1 : 1) * 2.0, 0, Z(HACK - 1.2 - (i % 4) * 0.4)); this.root.add(s); }
    // rink floor around the ice, outer boards
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 80), std(0x1c2230, { roughness: 0.85 })); floor.rotation.x = -Math.PI / 2; floor.position.set(0, -0.01, Z(10)); floor.receiveShadow = true; this.root.add(floor);
    for (const s of [-1, 1]) { const b = new THREE.Mesh(new THREE.BoxGeometry(0.1, 1.1, LEN + 6), std(0x24324e)); b.position.set(s * 8.6, 0.55, Z(Y0 + LEN / 2)); this.root.add(b); }
    this.stands(c0, c1);
    this.hall(title, c0, c1);
    // the delivered stone's ice spray
    this.pN = 400; this.parts = []; this.pPos = new Float32Array(this.pN * 3);
    for (let i = 0; i < this.pN; i++) this.parts.push({ life: 0, x: 0, y: -9, z: 0, vx: 0, vy: 0, vz: 0 });
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(this.pPos, 3));
    const dot = tex(32, 32, (x, w) => { const g = x.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2); g.addColorStop(0, 'rgba(255,255,255,0.9)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, w, w); });
    this.spray = new THREE.Points(pg, new THREE.PointsMaterial({ size: 0.05, map: dot, transparent: true, depthWrite: false, color: 0xeef6ff })); this.spray.frustumCulled = false; this.root.add(this.spray); this.pi = 0;
    // lights: a cool key with shadows that follows the play, a hemisphere fill, and the panels' glow
    this.root.add(new THREE.HemisphereLight(0xdfe8ff, 0x2a3040, 0.55));
    const key = new THREE.DirectionalLight(0xffffff, 1.5); key.position.set(3, 14, 4); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); const sc = key.shadow.camera; sc.left = -6; sc.right = 6; sc.top = 8; sc.bottom = -8; sc.near = 1; sc.far = 40; key.shadow.bias = -0.0004; this.root.add(key, key.target); this.key = key;
    this.stoneMeshes = new Map();
  }
  stands(c0, c1) {
    const seats = [];
    for (const s of [-1, 1]) for (let row = 0; row < 8; row++) for (let i = 0; i < 70; i++) { if (rnd() < 0.18) continue; seats.push({ x: s * (9.6 + row * 0.75), y: 0.6 + row * 0.45, z: Z(-10 + i * 0.62 + (rnd() - 0.5) * 0.1), s }); }
    const stepM = std(0x2a2e3e, { roughness: 0.9 });
    for (const s of [-1, 1]) for (let row = 0; row < 8; row++) { const st = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.45 * (row + 1) + 0.2, 46), stepM); st.position.set(s * (9.6 + row * 0.75), (0.45 * (row + 1) + 0.2) / 2 - 0.2, Z(12.5)); st.receiveShadow = true; this.root.add(st); }
    const body = new THREE.BoxGeometry(0.38, 0.5, 0.3), head = new THREE.SphereGeometry(0.11, 10, 8);
    this.crowd = new THREE.InstancedMesh(body, std(0xffffff, { roughness: 0.85 }), seats.length); this.heads = new THREE.InstancedMesh(head, std(0xffffff, { roughness: 0.7 }), seats.length);
    const pal = [c0, c1, '#2a3a6a', '#e8e8ea', '#3a3a40', '#6a2a2a', '#2a5a3a', '#c8c8d0', '#1a2a4a'], skin = ['#f2d0b0', '#d8a880', '#a87050', '#6a4028', '#f0c8a0'], c = new THREE.Color(), m = new THREE.Matrix4(), q = new THREE.Quaternion(), one = new THREE.Vector3(1, 1, 1), v = new THREE.Vector3();
    seats.forEach((st, i) => { c.set(pal[Math.floor(rnd() * pal.length)]).offsetHSL(0, 0, (rnd() - 0.5) * 0.1); this.crowd.setColorAt(i, c); c.set(skin[Math.floor(rnd() * skin.length)]); this.heads.setColorAt(i, c); st.ph = rnd() * 6; q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), st.s > 0 ? -Math.PI / 2 : Math.PI / 2); st.q = q.clone(); v.set(st.x, st.y + 0.25, st.z); m.compose(v, st.q, one); this.crowd.setMatrixAt(i, m); v.y += 0.38; m.compose(v, st.q, one); this.heads.setMatrixAt(i, m); });
    this.root.add(this.crowd, this.heads); this.seats = seats; this._m = m; this._v = v; this._one = one; this.cheer = 0;
  }
  hall(title, c0, c1) {
    // walls, roof with light panels over each sheet, banners, the scoreboard over the far end
    const wallM = std(0x161a26, { roughness: 0.95 });
    const back = new THREE.Mesh(new THREE.PlaneGeometry(40, 14), wallM); back.position.set(0, 7, Z(S.END + 6)); this.root.add(back);
    const front = new THREE.Mesh(new THREE.PlaneGeometry(40, 14), wallM); front.position.set(0, 7, Z(-16)); front.rotation.y = Math.PI; this.root.add(front);
    for (const s of [-1, 1]) { const w = new THREE.Mesh(new THREE.PlaneGeometry(56, 14), wallM); w.position.set(s * 16, 7, Z(10)); w.rotation.y = -s * Math.PI / 2; this.root.add(w); }
    const roof = new THREE.Mesh(new THREE.PlaneGeometry(40, 56), std(0x0e1018)); roof.rotation.x = Math.PI / 2; roof.position.set(0, 10, Z(10)); this.root.add(roof);
    const panelM = new THREE.MeshBasicMaterial({ color: 0xf4f8ff, toneMapped: false });
    for (const ox of [-5.2, 0, 5.2]) for (let i = 0; i < 8; i++) { const p = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.06, 2.4), panelM); p.position.set(ox, 9.6, Z(-8 + i * 5.4)); this.root.add(p); }
    for (let i = 0; i < 6; i++) { const s = i % 2 ? 1 : -1, col = [c0, c1, '#1a3a8a'][i % 3]; const bt = tex(256, 512, (x, w, h) => { x.fillStyle = col; x.fillRect(0, 0, w, h); x.fillStyle = 'rgba(255,255,255,0.9)'; x.font = '900 46px system-ui, sans-serif'; x.textAlign = 'center'; x.save(); x.translate(w / 2, h / 2); x.rotate(-Math.PI / 2); x.fillText(title, 0, 16); x.restore(); x.fillStyle = 'rgba(0,0,0,0.2)'; x.fillRect(0, h - 40, w, 40); });
      const b = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 2.8), new THREE.MeshStandardMaterial({ map: bt, roughness: 0.9, side: THREE.DoubleSide })); b.position.set(s * 15.9, 7.2, Z(2 + Math.floor(i / 2) * 11)); b.rotation.y = -s * Math.PI / 2; this.root.add(b); }
    const signT = tex(1024, 192, (x, w, h) => { x.fillStyle = '#0a1230'; x.fillRect(0, 0, w, h); x.fillStyle = '#ffffff'; x.font = '900 120px system-ui, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(title, w / 2, h / 2 + 6); });
    const sign = new THREE.Mesh(new THREE.PlaneGeometry(10, 1.9), new THREE.MeshBasicMaterial({ map: signT, toneMapped: false })); sign.position.set(0, 8.6, Z(S.END + 5.9)); this.root.add(sign);
    this.boardCv = document.createElement('canvas'); this.boardCv.width = 1024; this.boardCv.height = 300; this.boardT = new THREE.CanvasTexture(this.boardCv); this.boardT.colorSpace = THREE.SRGBColorSpace;
    const board = new THREE.Mesh(new THREE.PlaneGeometry(8.5, 2.5), new THREE.MeshBasicMaterial({ map: this.boardT, toneMapped: false })); board.position.set(0, 5.6, Z(S.END + 5.9)); this.root.add(board);
    const frame = new THREE.Mesh(new THREE.BoxGeometry(8.8, 2.8, 0.1), std(0x0a0c14)); frame.position.set(0, 5.6, Z(S.END + 5.98)); this.root.add(frame);
    this.setBoard([[], []], [0, 0], 0, 0);
  }
  /** The scoreboard: each end's points, totals and who has the hammer. */
  setBoard(endScores, total, hammer, end) {
    const x = this.boardCv.getContext('2d'), W = 1024, H = 300, n = Math.max(this.nEnds, endScores.length); x.fillStyle = '#05070e'; x.fillRect(0, 0, W, H);
    const cw = Math.min(70, 560 / n), x0 = 300; x.font = 'bold 30px monospace'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillStyle = '#8a96b0';
    for (let i = 0; i < n; i++) x.fillText(String(i + 1), x0 + cw * (i + 0.5), 50); x.fillText('TOT', x0 + n * cw + 70, 50);
    for (const t of [0, 1]) {
      const y = 140 + t * 100; x.fillStyle = this.colors[t]; x.fillRect(20, y - 34, 18, 68); x.textAlign = 'left'; x.fillStyle = '#ffffff'; x.font = 'bold 42px monospace'; x.fillText(this.names[t].slice(0, 9), 52, y);
      if (hammer === t) { x.fillStyle = '#ffd34a'; x.font = 'bold 30px monospace'; x.fillText('●', 255, y); }
      x.textAlign = 'center'; x.font = 'bold 44px monospace';
      for (let i = 0; i < n; i++) { const v = endScores[i] ? endScores[i][t] : null; x.fillStyle = i === end ? '#1a2440' : '#0c1020'; x.fillRect(x0 + cw * i + 3, y - 36, cw - 6, 72); x.fillStyle = v ? this.colors[t] : '#3a4660'; if (v !== null && v !== undefined) x.fillText(String(v), x0 + cw * (i + 0.5), y + 2); }
      x.fillStyle = '#ffffff'; x.font = 'bold 60px monospace'; x.fillText(String(total[t]), x0 + n * cw + 70, y + 2);
    }
    this.boardT.needsUpdate = true;
  }
  /** Keep one mesh per stone in the match, turning with its spin, hidden when out of play. */
  syncStones(stones, dt) {
    const seen = new Set();
    for (const s of stones) {
      let g = this.stoneMeshes.get(s.n); if (!g) { g = buildStone(this.colors[s.team], this.granite); g.rotation.y = Math.PI; this.root.add(g); this.stoneMeshes.set(s.n, g); g.userData.team = s.team; }
      seen.add(s.n); g.visible = s.live || g.userData.fade > 0; g.position.set(s.x, 0, Z(s.y));
      const v = Math.hypot(s.vx || 0, s.vy || 0); if (v > 0.01) g.rotation.y -= (s.spin || 0) * Math.min(1, v) * 0.55 * dt;
      if (!s.live) { g.userData.fade = (g.userData.fade ?? 0.6) - dt; g.visible = g.userData.fade > 0; } else g.userData.fade = undefined;
    }
    for (const [n, g] of this.stoneMeshes) if (!seen.has(n)) { this.root.remove(g); this.stoneMeshes.delete(n); }
  }
  clearStones() { for (const [, g] of this.stoneMeshes) this.root.remove(g); this.stoneMeshes.clear(); }
  sprayAt(x, y, n) { for (let i = 0; i < n; i++) { const p = this.parts[this.pi = (this.pi + 1) % this.pN]; p.x = x + (rnd() - 0.5) * 0.25; p.y = 0.02; p.z = Z(y) + (rnd() - 0.5) * 0.1; p.vx = (rnd() - 0.5) * 1.2; p.vy = 0.3 + rnd() * 0.6; p.vz = (rnd() - 0.5) * 0.6; p.life = 0.3 + rnd() * 0.3; } }
  update(dt, focus) {
    this.t += dt; this.cheer = Math.max(0, this.cheer - dt * 0.4);
    if (focus) { this.key.position.set(focus.x + 3, 14, focus.z + 4); this.key.target.position.set(focus.x, 0, focus.z); }
    for (let i = 0; i < this.pN; i++) { const p = this.parts[i]; if (p.life > 0) { p.life -= dt; p.vy -= 3 * dt; p.x += p.vx * dt; p.y = Math.max(0.005, p.y + p.vy * dt); p.z += p.vz * dt; } this.pPos[i * 3] = p.x; this.pPos[i * 3 + 1] = p.life > 0 ? p.y : -9; this.pPos[i * 3 + 2] = p.z; }
    this.spray.geometry.attributes.position.needsUpdate = true;
    // spectators: a gentle sway, rising and jumping when they cheer
    const m = this._m, v = this._v, one = this._one;
    for (let i = 0; i < this.seats.length; i++) { const s = this.seats[i], j = this.cheer > 0 ? Math.max(0, Math.sin(this.t * 9 + s.ph)) * 0.18 * Math.min(1, this.cheer) + 0.1 * Math.min(1, this.cheer) : Math.sin(this.t * 0.8 + s.ph) * 0.01; v.set(s.x, s.y + 0.25 + j, s.z); m.compose(v, s.q, one); this.crowd.setMatrixAt(i, m); v.y += 0.38; m.compose(v, s.q, one); this.heads.setMatrixAt(i, m); }
    this.crowd.instanceMatrix.needsUpdate = true; this.heads.instanceMatrix.needsUpdate = true;
  }
}
