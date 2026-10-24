// The stadium for the tennis logic (tennis/Tennis.js): a regulation court drawn from the same dimensions it plays on,
// on grass (mown stripes, worn baselines), clay (brushed terracotta that keeps ball marks) or a hard court (blue with a
// green surround); a net that sags to the centre strap with its white tape and posts; the umpire's chair; tiered
// stands round all four sides with a crowd whose heads follow the ball; dark green hoardings, a scoreboard and a serve
// speed board; a part roof and a summer sky. Also the fuzzy ball with its shadow and trail, and a racket.
import * as THREE from 'three';
import { COURT, netHeight } from '../tennis/Tennis.js';

let sd = 77; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
function tex(w, h, draw) { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d'), w, h); const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.8, ...o });

export const SURFACES = {
  grass: { court: '#4f8a3a', court2: '#5c9a44', around: '#477f33', wear: '#a89a62', line: '#f4f4ee' },
  clay: { court: '#c0603a', court2: '#b85a35', around: '#b45634', wear: '#d07a52', line: '#f4f0e8' },
  hard: { court: '#2f5f9e', court2: '#2f5f9e', around: '#3f7a4c', wear: '#3a68a8', line: '#f6f6f6' },
};

/** Court surface: 40 m x 20 m around the court, 40 px per metre. */
function courtTexture(surface) {
  const S = SURFACES[surface] || SURFACES.grass, k = 40, W = 20 * k, H = 40 * k, X = (x) => (x + 10) * k, Z = (z) => (z + 20) * k;
  const D = COURT.W + COURT.alley, L = COURT.L;
  return tex(W, H, (x) => {
    x.fillStyle = S.around; x.fillRect(0, 0, W, H);
    if (surface === 'hard') { x.fillStyle = S.court; x.fillRect(X(-D - 0.6), Z(-L - 1.2), (2 * D + 1.2) * k, (2 * L + 2.4) * k); }
    if (surface === 'grass') for (let i = 0; i < 40; i++) { x.fillStyle = i % 2 ? S.court : S.court2; x.fillRect(0, i * k, W, k); }          // mowing stripes
    if (surface === 'clay') { for (let i = 0; i < 26000; i++) { x.fillStyle = rnd() < 0.5 ? 'rgba(90,30,10,0.08)' : 'rgba(255,220,180,0.06)'; x.fillRect(rnd() * W, rnd() * H, 2 + rnd() * 5, 1 + rnd() * 2); } for (let i = 0; i < 40; i++) { x.strokeStyle = 'rgba(255,230,200,0.05)'; x.lineWidth = 6; x.beginPath(); x.moveTo(0, rnd() * H); x.lineTo(W, rnd() * H); x.stroke(); } }
    // worn patches behind the baselines and down the middle
    const wear = (cx, cz, rx, rz, a) => { const g = x.createRadialGradient(X(cx), Z(cz), 0, X(cx), Z(cz), rx * k); g.addColorStop(0, S.wear); g.addColorStop(1, S.wear + '00'); x.globalAlpha = a; x.save(); x.translate(X(cx), Z(cz)); x.scale(1, rz / rx); x.translate(-X(cx), -Z(cz)); x.fillStyle = g; x.beginPath(); x.arc(X(cx), Z(cz), rx * k, 0, 7); x.fill(); x.restore(); x.globalAlpha = 1; };
    if (surface !== 'hard') for (const s of [-1, 1]) { wear(0, s * (L + 0.6), 3.2, 1.4, surface === 'grass' ? 0.85 : 0.4); wear(0, s * (L - 2), 1.4, 2.2, surface === 'grass' ? 0.4 : 0.2); }
    // lines: 5 cm, the baselines 10 cm
    x.fillStyle = S.line; const ln = (x0, z0, x1, z1, w = 0.05) => { if (x0 === x1) x.fillRect(X(x0) - w * k / 2, Z(Math.min(z0, z1)), w * k, Math.abs(z1 - z0) * k); else x.fillRect(X(Math.min(x0, x1)), Z(z0) - w * k / 2, Math.abs(x1 - x0) * k, w * k); };
    for (const s of [-1, 1]) { ln(-D, s * L, D, s * L, 0.1); ln(s * D, -L, s * D, L); ln(s * COURT.W, -L, s * COURT.W, L); ln(-COURT.W, s * COURT.service, COURT.W, s * COURT.service); ln(0, s * L, 0, s * (L - 0.1), 0.05); }
    ln(0, -COURT.service, 0, COURT.service);
    for (let i = 0; i < 9000; i++) { x.fillStyle = `rgba(0,0,0,${rnd() * 0.04})`; x.fillRect(rnd() * W, rnd() * H, 2, 2); }
  });
}

export function ballTexture(color = '#d8ec3a') {
  return tex(256, 128, (x, w, h) => {
    x.fillStyle = color; x.fillRect(0, 0, w, h);
    for (let i = 0; i < 3000; i++) { x.fillStyle = rnd() < 0.5 ? 'rgba(255,255,220,0.2)' : 'rgba(80,90,0,0.12)'; x.fillRect(rnd() * w, rnd() * h, 2, 2); }
    x.strokeStyle = '#f4f4ea'; x.lineWidth = 7; x.beginPath(); for (let i = 0; i <= 64; i++) { const u = i / 64, px = u * w, py = h / 2 + Math.sin(u * Math.PI * 4) * h * 0.28; i ? x.lineTo(px, py) : x.moveTo(px, py); } x.stroke();
  });
}

/** A racket with its head pointing up +y from the grip at the origin. */
export function buildRacket(color = '#e8342a') {
  const g = new THREE.Group(), frameM = std(color, { roughness: 0.35, metalness: 0.3 }), gripM = std(0x1a1a1a, { roughness: 0.9 });
  const grip = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.014, 0.19, 8), gripM); grip.position.y = 0.095; g.add(grip);
  for (const s of [-1, 1]) { const th = new THREE.Mesh(new THREE.CylinderGeometry(0.007, 0.007, 0.16, 6), frameM); th.position.set(s * 0.028, 0.25, 0); th.rotation.z = -s * 0.32; g.add(th); }
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.115, 0.009, 8, 32), frameM); ring.scale.set(1, 1.3, 1); ring.position.y = 0.46; g.add(ring);
  const strings = tex(64, 64, (x, w) => { x.clearRect(0, 0, w, w); x.strokeStyle = 'rgba(240,240,230,0.85)'; x.lineWidth = 1; for (let i = 2; i < w; i += 4) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, w); x.stroke(); x.beginPath(); x.moveTo(0, i); x.lineTo(w, i); x.stroke(); } });
  const face = new THREE.Mesh(new THREE.CircleGeometry(0.112, 28), new THREE.MeshBasicMaterial({ map: strings, transparent: true, side: THREE.DoubleSide, depthWrite: false })); face.scale.set(1, 1.3, 1); face.position.y = 0.46; g.add(face);
  g.traverse((m) => { if (m.isMesh) m.castShadow = true; });
  return g;
}

export class Court {
  constructor(game, { surface = 'grass', venue = 'CENTRE COURT', names = ['YOU', 'RIVAL'], hoarding = '#1d4a2a', accent = '#6a2a8a' } = {}) {
    this.game = game; this.root = new THREE.Group(); game.scene.add(this.root); this.t = 0; this.surface = surface; this.names = names; this.venue = venue; this.hoarding = hoarding; this.accent = accent;
    const L = COURT.L, D = COURT.W + COURT.alley;
    // ground: the court texture over a wider plane of surround
    const S = SURFACES[surface] || SURFACES.grass;
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(120, 120), std(S.around, { roughness: 0.95 })); ground.rotation.x = -Math.PI / 2; ground.position.y = -0.01; ground.receiveShadow = true; this.root.add(ground);
    const court = new THREE.Mesh(new THREE.PlaneGeometry(20, 40), std(0xffffff, { map: courtTexture(surface), roughness: surface === 'hard' ? 0.6 : 0.95 })); court.rotation.x = -Math.PI / 2; court.receiveShadow = true; this.root.add(court);
    // the net: sagging mesh, white tape and centre strap, posts outside the doubles alleys
    const NW = D + 0.914, netT = tex(512, 64, (x, w, h) => { x.clearRect(0, 0, w, h); x.strokeStyle = 'rgba(20,20,20,0.9)'; x.lineWidth = 1.5; for (let i = 0; i < w; i += 6) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, h); x.stroke(); } for (let j = 0; j < h; j += 6) { x.beginPath(); x.moveTo(0, j); x.lineTo(w, j); x.stroke(); } });
    netT.wrapS = THREE.RepeatWrapping; netT.repeat.set(8, 1);
    const ng = new THREE.PlaneGeometry(NW * 2, 1, 48, 1), pos = ng.attributes.position;
    for (let i = 0; i < pos.count; i++) { const px = pos.getX(i), top = pos.getY(i) > 0; pos.setY(i, top ? netHeight(px) - 0.04 : 0.03); }
    ng.computeVertexNormals(); const net = new THREE.Mesh(ng, new THREE.MeshBasicMaterial({ map: netT, transparent: true, side: THREE.DoubleSide, depthWrite: false })); this.root.add(net);
    const tapeM = std(0xfafafa, { roughness: 0.6 }); for (let i = 0; i < 24; i++) { const x0 = -NW + i * NW / 12, x1 = x0 + NW / 12, y0 = netHeight(x0), y1 = netHeight(x1); const t = new THREE.Mesh(new THREE.BoxGeometry(NW / 12 + 0.01, 0.07, 0.02), tapeM); t.position.set((x0 + x1) / 2, (y0 + y1) / 2 - 0.035, 0); t.rotation.z = Math.atan2(y1 - y0, x1 - x0); this.root.add(t); }
    const strap = new THREE.Mesh(new THREE.BoxGeometry(0.05, COURT.net, 0.015), tapeM); strap.position.set(0, COURT.net / 2, 0); this.root.add(strap);
    const postM = std(0x1d4a2a, { roughness: 0.4, metalness: 0.3 }); for (const s of [-1, 1]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, COURT.post + 0.05, 10), postM); p.position.set(s * NW, (COURT.post + 0.05) / 2, 0); p.castShadow = true; this.root.add(p); const cap = new THREE.Mesh(new THREE.SphereGeometry(0.05, 10, 8), postM); cap.position.set(s * NW, COURT.post + 0.06, 0); this.root.add(cap); }
    // umpire's chair
    const chairM = std(0x1d4a2a, { roughness: 0.5 }), cx = -(NW + 1.0);
    for (const [dx, dz] of [[-0.3, -0.3], [0.3, -0.3], [-0.3, 0.3], [0.3, 0.3]]) { const leg = new THREE.Mesh(new THREE.BoxGeometry(0.06, 1.9, 0.06), chairM); leg.position.set(cx + dx, 0.95, dz); this.root.add(leg); }
    const seat = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.08, 0.8), chairM); seat.position.set(cx, 1.9, 0); this.root.add(seat); const back = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.7, 0.8), chairM); back.position.set(cx - 0.36, 2.25, 0); this.root.add(back);
    const roofC = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.05, 1.0), std(0xf0f0f0)); roofC.position.set(cx, 3.05, 0); this.root.add(roofC); const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 1.0, 6), chairM); pole.position.set(cx - 0.36, 2.55, 0); this.root.add(pole);
    this.chairSeat = new THREE.Vector3(cx + 0.05, 1.94, 0);
    // benches and a cooler beside the chair
    for (const s of [-1, 1]) { const b = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.45, 1.6), std(0x1d4a2a)); b.position.set(cx - 0.4, 0.225, s * 2.6); this.root.add(b); }
    // hoardings round the court with the venue name, scoreboard, speed board
    const hoardT = tex(2048, 128, (x, w, h) => { x.fillStyle = hoarding; x.fillRect(0, 0, w, h); x.fillStyle = '#f2e9c8'; x.font = 'bold 64px Georgia, serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; for (let i = 0; i < 2; i++) x.fillText(venue, w * (0.25 + i * 0.5), h / 2); x.fillStyle = accent; x.fillRect(0, h - 10, w, 10); });
    const hoardM = new THREE.MeshStandardMaterial({ map: hoardT, roughness: 0.7 }), wallM = std(hoarding, { roughness: 0.85 });
    const BX = D + 6.5, BZ = L + 7.5;
    const wall = (len, x, z, rot) => { const m = new THREE.Mesh(new THREE.BoxGeometry(len, 1.1, 0.2), [wallM, wallM, wallM, wallM, hoardM, wallM]); m.position.set(x, 0.55, z); m.rotation.y = rot; m.receiveShadow = true; this.root.add(m); };
    wall(BX * 2, 0, -BZ, 0); wall(BX * 2, 0, BZ, Math.PI); wall(BZ * 2, -BX, 0, Math.PI / 2); wall(BZ * 2, BX, 0, -Math.PI / 2);
    // stands and crowd: bodies and heads, heads turn to follow the ball
    const standM = std(0x2a3a2e, { roughness: 0.9 }), seats = [];
    const tier = (cx2, cz2, w, rot, rows, step = 0.85, rise = 0.5, fill = 0.88) => {
      const g = new THREE.Group(); g.position.set(cx2, 0, cz2); g.rotation.y = rot; this.root.add(g);
      for (let k = 0; k < rows; k++) { const st = new THREE.Mesh(new THREE.BoxGeometry(w, rise, step), standM); st.position.set(0, 1.1 + k * rise, -k * step); g.add(st); for (let i = 0; i < w / 0.62; i++) if (rnd() < fill) seats.push({ g, x: -w / 2 + 0.31 + i * 0.62 + (rnd() - 0.5) * 0.08, y: 1.35 + k * rise, z: -k * step - 0.12 }); }
      const roof = new THREE.Mesh(new THREE.BoxGeometry(w + 1, 0.3, rows * step * 0.55), std(0x1c2a20, { metalness: 0.3 })); roof.position.set(0, 1.1 + rows * rise + 3.2, -rows * step * 0.7); g.add(roof);
      const backW = new THREE.Mesh(new THREE.BoxGeometry(w + 1, rows * rise + 3.4, 0.3), std(0x1c2a20)); backW.position.set(0, (rows * rise + 3.4) / 2 + 1.1, -rows * step - 0.2); g.add(backW);
    };
    tier(0, -BZ - 0.4, BX * 2, 0, 14); tier(0, BZ + 0.4, BX * 2, Math.PI, 14); tier(-BX - 0.4, 0, BZ * 2, Math.PI / 2, 16); tier(BX + 0.4, 0, BZ * 2, -Math.PI / 2, 16);
    const body = new THREE.BoxGeometry(0.42, 0.55, 0.28); body.translate(0, 0.27, 0); const head = new THREE.BoxGeometry(0.2, 0.22, 0.2); head.translate(0, 0.1, 0);
    this.crowd = new THREE.InstancedMesh(body, std(0xffffff, { roughness: 0.85 }), seats.length); this.heads = new THREE.InstancedMesh(head, std(0xffffff, { roughness: 0.7 }), seats.length); this.seats = seats;
    const c = new THREE.Color(), pal = ['#f4f4f0', '#f4f4f0', '#2a4a8a', '#c83a3a', '#f0c040', '#3a8a5a', '#1e1e1e', '#e0a0c0', '#8ac0e8'], skin = ['#f2d0b0', '#e0b090', '#c08a60', '#8a5a3a', '#5a3a28'];
    const m = new THREE.Matrix4(), v = new THREE.Vector3(), q = new THREE.Quaternion(), one = new THREE.Vector3(1, 1, 1);
    seats.forEach((s, i) => { c.set(pal[Math.floor(rnd() * pal.length)]).offsetHSL(0, 0, (rnd() - 0.5) * 0.1); this.crowd.setColorAt(i, c); c.set(skin[Math.floor(rnd() * skin.length)]); this.heads.setColorAt(i, c); s.ph = rnd() * 6; s.g.updateMatrixWorld(); v.set(s.x, s.y, s.z).applyMatrix4(s.g.matrixWorld); s.w = v.clone(); s.q = s.g.quaternion.clone(); m.compose(v, s.q, one); this.crowd.setMatrixAt(i, m); s.hp = v.clone().add(new THREE.Vector3(0, 0.58, 0)); });
    this.root.add(this.crowd, this.heads); this._m = m; this._q = q; this._one = one; this._v = v; this.cheer = 0;
    // scoreboard over the far stand and a serve-speed board
    this.boardCv = document.createElement('canvas'); this.boardCv.width = 1024; this.boardCv.height = 384; this.boardT = new THREE.CanvasTexture(this.boardCv); this.boardT.colorSpace = THREE.SRGBColorSpace;
    const sb = new THREE.Mesh(new THREE.PlaneGeometry(10, 3.75), new THREE.MeshBasicMaterial({ map: this.boardT, toneMapped: false })); sb.position.set(0, 12.4, -BZ - 7); this.root.add(sb);
    const sbB = new THREE.Mesh(new THREE.BoxGeometry(10.6, 4.3, 0.4), std(0x10241a)); sbB.position.set(0, 12.4, -BZ - 7.25); this.root.add(sbB);
    this.speedCv = document.createElement('canvas'); this.speedCv.width = 512; this.speedCv.height = 128; this.speedT = new THREE.CanvasTexture(this.speedCv); this.speedT.colorSpace = THREE.SRGBColorSpace;
    const spB = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 0.8), new THREE.MeshBasicMaterial({ map: this.speedT, toneMapped: false })); spB.position.set(BX - 3, 1.5, -BZ + 0.12); this.root.add(spB);
    this.setSpeed(0); this.setBoard({ names, sets: [0, 0], games: [0, 0], call: 'LOVE ALL', server: 0 });
    // sky and light
    const skyM = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: {}, vertexShader: 'varying vec3 vp; void main(){ vp = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: 'varying vec3 vp; void main(){ float h = clamp(vp.y, 0.0, 1.0); vec3 c = mix(vec3(0.78,0.86,0.95), vec3(0.32,0.55,0.88), pow(h, 0.6)); gl_FragColor = vec4(c, 1.0); }' });
    const sky = new THREE.Mesh(new THREE.SphereGeometry(200, 24, 12), skyM); this.root.add(sky);
    for (let i = 0; i < 14; i++) { const cl = new THREE.Mesh(new THREE.SphereGeometry(1, 8, 6), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.85, fog: false })); const a = rnd() * Math.PI * 2, r = 120 + rnd() * 40; cl.position.set(Math.cos(a) * r, 35 + rnd() * 30, Math.sin(a) * r); cl.scale.set(14 + rnd() * 14, 3 + rnd() * 3, 8 + rnd() * 6); this.root.add(cl); }
    // the ball, its shadow and a short trail
    this.ball = new THREE.Mesh(new THREE.SphereGeometry(COURT.r * 1.25, 18, 12), std(0xffffff, { map: ballTexture(), roughness: 0.95 })); this.ball.castShadow = true; this.root.add(this.ball);
    const shT = tex(64, 64, (x, w) => { const g = x.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2); g.addColorStop(0, 'rgba(0,0,0,0.55)'); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(0, 0, w, w); });
    this.shadow = new THREE.Mesh(new THREE.PlaneGeometry(0.22, 0.22), new THREE.MeshBasicMaterial({ map: shT, transparent: true, depthWrite: false })); this.shadow.rotation.x = -Math.PI / 2; this.shadow.position.y = 0.012; this.root.add(this.shadow);
    this.trailN = 14; this.trailPts = []; const tg = new THREE.BufferGeometry(); tg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(this.trailN * 3), 3)); tg.setAttribute('color', new THREE.BufferAttribute(new Float32Array(this.trailN * 3), 3));
    this.trail = new THREE.Line(tg, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.55 })); this.trail.frustumCulled = false; this.root.add(this.trail);
    // ball marks (clay keeps them)
    this.marks = []; this.markM = new THREE.MeshBasicMaterial({ color: surface === 'clay' ? 0x8a3a1e : 0xffffff, transparent: true, opacity: surface === 'clay' ? 0.55 : 0.0, depthWrite: false });
  }
  mark(x, z) {
    if (this.surface !== 'clay') return; const m = new THREE.Mesh(new THREE.CircleGeometry(0.05, 12), this.markM.clone()); m.scale.set(1, 1.8, 1); m.rotation.x = -Math.PI / 2; m.position.set(x, 0.011, z); this.root.add(m); this.marks.push(m);
    if (this.marks.length > 12) { const o = this.marks.shift(); this.root.remove(o); }
  }
  setSpeed(kmh) { const x = this.speedCv.getContext('2d'); x.fillStyle = '#0a1a10'; x.fillRect(0, 0, 512, 128); x.fillStyle = '#ffd34a'; x.font = 'bold 70px monospace'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(kmh ? `${Math.round(kmh)} KM/H` : 'SERVE SPEED', 256, 66); this.speedT.needsUpdate = true; }
  setBoard({ names, sets, games, call, server, setScores = [] }) {
    const x = this.boardCv.getContext('2d'), W = 1024, H = 384; x.fillStyle = '#0d2016'; x.fillRect(0, 0, W, H);
    x.fillStyle = '#f2e9c8'; x.font = 'bold 40px Georgia, serif'; x.textAlign = 'center'; x.fillText(this.venue, W / 2, 50);
    x.textAlign = 'left'; x.font = 'bold 64px monospace';
    names.forEach((n, i) => { const y = 140 + i * 90; x.fillStyle = '#ffffff'; x.fillText(n.slice(0, 10), 60, y); if (server === i) { x.fillStyle = '#d8ec3a'; x.beginPath(); x.arc(30, y - 22, 13, 0, 7); x.fill(); } x.fillStyle = '#ffd34a'; let cx = 600; for (const s of setScores) { x.fillStyle = '#9ab09a'; x.fillText(String(s[i]), cx, y); cx += 70; } x.fillStyle = '#ffd34a'; x.fillText(String(games[i]), cx + 20, y); x.fillStyle = '#7ad0ff'; x.fillText(String(sets[i]), 900, y); });
    x.fillStyle = '#f2e9c8'; x.font = 'bold 54px monospace'; x.textAlign = 'center'; x.fillText(call, W / 2, 350); this.boardT.needsUpdate = true;
  }
  /** Per frame: ball, shadow, trail, crowd heads following the ball, a cheer that makes them jump. */
  update(dt, ball, heldPos) {
    this.t += dt; this.cheer = Math.max(0, this.cheer - dt * 0.5);
    const p = heldPos || (ball ? ball.p : null); this.ball.visible = !!p;
    if (p) { this.ball.position.set(p[0], p[1], p[2]); if (ball && !heldPos) { this.ball.rotation.x += ball.v[2] * dt * 6; this.ball.rotation.z -= ball.v[0] * dt * 6; } this.shadow.position.set(p[0], 0.012, p[2]); const s = Math.max(0.4, 1.2 - p[1] * 0.18); this.shadow.scale.set(s, s, s); this.shadow.material.opacity = Math.max(0.15, 1 - p[1] * 0.2); }
    this.shadow.visible = !!p;
    // trail
    if (p && ball && !heldPos && Math.hypot(ball.v[0], ball.v[2]) > 8) this.trailPts.push([p[0], p[1], p[2]]); else if (this.trailPts.length) this.trailPts.shift();
    while (this.trailPts.length > this.trailN) this.trailPts.shift();
    const tp = this.trail.geometry.attributes.position, tc = this.trail.geometry.attributes.color, n = this.trailPts.length;
    for (let i = 0; i < this.trailN; i++) { const q = this.trailPts[Math.min(n - 1, Math.max(0, i - (this.trailN - n)))] || [0, -5, 0]; tp.setXYZ(i, q[0], q[1], q[2]); const a = n ? Math.max(0, (i - (this.trailN - n)) / this.trailN) : 0; tc.setXYZ(i, 0.85 * a, 0.95 * a, 0.3 * a); }
    tp.needsUpdate = true; tc.needsUpdate = true;
    // crowd
    this._f = (this._f || 0) + 1; if (this._f % 2) return;
    const m = this._m, v = this._v, q = this._q, one = this._one, look = new THREE.Vector3(p ? p[0] : 0, 0, p ? p[2] : 0), e = new THREE.Euler(), ch = this.cheer;
    for (let i = 0; i < this.seats.length; i++) {
      const s = this.seats[i], j = ch > 0 ? Math.max(0, Math.sin(this.t * 9 + s.ph)) * 0.25 * ch : 0;
      v.copy(s.w); v.y += j; m.compose(v, s.q, one); this.crowd.setMatrixAt(i, m);
      e.set(0, Math.atan2(look.x - s.hp.x, look.z - s.hp.z) + Math.sin(this.t * 0.7 + s.ph) * 0.08, 0); q.setFromEuler(e); v.copy(s.hp); v.y += j; m.compose(v, q, one); this.heads.setMatrixAt(i, m);
    }
    this.crowd.instanceMatrix.needsUpdate = true; this.heads.instanceMatrix.needsUpdate = true;
  }
}
