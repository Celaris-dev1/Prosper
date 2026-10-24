// The machine for the pinball logic (pinball/Pinball.js), built from the same layout the physics uses: a tilted
// playfield with painted carnival art (big-top stripes under the arch, a sunburst, stars, lane and insert artwork),
// chrome guide rails, rubber-ringed posts, pop bumpers with lit caps, plastic slingshots, drop targets that fall,
// standups, flippers, a chrome ball, a spring plunger, light inserts that follow the rules, a printed apron, a wood
// cabinet on chrome legs with a lockdown bar, and a backbox with a backglass and an orange dot-matrix display. It sits
// in a dark arcade with neon carpet and other machines glowing behind it.
import * as THREE from 'three';
import { T, layout } from '../pinball/Pinball.js';

const S = 0.1;                       // metres per table unit
let sd = 47; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
function tex(w, h, draw) { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d'), w, h); const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.6, ...o });

function star(x, cx, cy, r0, r1, n = 5, rot = -Math.PI / 2) { x.beginPath(); for (let i = 0; i < n * 2; i++) { const a = rot + i * Math.PI / n, r = i % 2 ? r0 : r1; x.lineTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r); } x.closePath(); }

/** Playfield art in canvas pixels: 100 px per table unit, x 0..10, y -1..20. */
function playfieldTexture({ title, c1, c2, c3, ink }) {
  const k = 100, W = 1000, H = 2100, X = (x) => x * k, Y = (y) => (20 - y) * k;
  return tex(W, H, (x) => {
    const g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#12082a'); g.addColorStop(0.5, '#1f0c44'); g.addColorStop(1, '#0c0620'); x.fillStyle = g; x.fillRect(0, 0, W, H);
    // sunburst behind the bumpers and the jackpot star
    x.save(); x.translate(X(4.8), Y(9.6)); for (let i = 0; i < 36; i++) { x.fillStyle = i % 2 ? c2 : '#00000000'; x.globalAlpha = 0.35; x.beginPath(); x.moveTo(0, 0); x.arc(0, 0, 1500, i * Math.PI / 18, (i + 1) * Math.PI / 18); x.closePath(); x.fill(); } x.restore(); x.globalAlpha = 1;
    // the big top under the arch: red and cream wedges with a scalloped hem
    x.save(); x.beginPath(); x.arc(X(5), Y(15.2), 4.7 * k, Math.PI, 0); x.lineTo(X(9.7), Y(14.2)); x.lineTo(X(0.3), Y(14.2)); x.closePath(); x.clip();
    for (let i = 0; i < 14; i++) { x.fillStyle = i % 2 ? '#f3e6c8' : c1; x.beginPath(); x.moveTo(X(5), Y(21)); x.lineTo(X(i * 0.75 - 0.3), Y(14.2)); x.lineTo(X(i * 0.75 + 0.45), Y(14.2)); x.closePath(); x.fill(); }
    x.fillStyle = 'rgba(10,4,30,0.35)'; x.fillRect(0, 0, W, Y(14.2)); x.restore();
    x.fillStyle = c1; for (let i = 0; i < 12; i++) { x.beginPath(); x.arc(X(0.3 + i * 0.8 + 0.4), Y(14.25), 0.4 * k, 0, Math.PI); x.fill(); }
    x.strokeStyle = '#f7d36b'; x.lineWidth = 6; x.beginPath(); for (let i = 0; i < 12; i++) x.arc(X(0.3 + i * 0.8 + 0.4), Y(14.25), 0.4 * k, Math.PI, 0, true); x.stroke();
    // a scatter of small stars and a ring of bulbs round the centre star
    for (let i = 0; i < 160; i++) { x.fillStyle = `rgba(255,${200 + rnd() * 55},${150 + rnd() * 100},${0.2 + rnd() * 0.5})`; star(x, rnd() * W, Y(3) - rnd() * 1100, 2 + rnd() * 3, 5 + rnd() * 8); x.fill(); }
    x.fillStyle = c3; x.globalAlpha = 0.9; star(x, X(4.65), Y(8.6), 0.55 * k, 1.35 * k); x.fill(); x.globalAlpha = 1; x.strokeStyle = '#fff3'; x.lineWidth = 5; x.stroke();
    for (let i = 0; i < 24; i++) { const a = i / 24 * Math.PI * 2; x.fillStyle = i % 2 ? '#ffe9a0' : '#ff7ab0'; x.beginPath(); x.arc(X(4.65) + Math.cos(a) * 1.75 * k, Y(8.6) + Math.sin(a) * 1.75 * k, 7, 0, Math.PI * 2); x.fill(); }
    // the title across the lower field
    x.save(); x.translate(X(4.65), Y(6.9)); x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = 'italic 900 92px Impact, "Arial Black", sans-serif';
    x.lineWidth = 16; x.strokeStyle = '#1a0630'; x.strokeText(title, 0, 0); x.fillStyle = '#ffd34a'; x.fillText(title, 0, 0); x.lineWidth = 3; x.strokeStyle = c1; x.strokeText(title, 0, 0); x.restore();
    // rollover lanes and the shooter lane
    x.fillStyle = 'rgba(255,255,255,0.08)'; for (const [a, b] of [[2.75, 4.05], [4.05, 5.35], [5.35, 6.65]]) x.fillRect(X(a), Y(17.2), (b - a) * k, 1.6 * k);
    x.fillStyle = '#0a0418'; x.fillRect(X(9.0), 0, 0.7 * k, H); x.strokeStyle = c3; x.lineWidth = 4; x.setLineDash([24, 18]); x.beginPath(); x.moveTo(X(9.35), Y(1)); x.lineTo(X(9.35), Y(13.5)); x.stroke(); x.setLineDash([]);
    x.fillStyle = '#ffffff55'; x.font = 'bold 28px sans-serif'; x.save(); x.translate(X(9.36), Y(7)); x.rotate(-Math.PI / 2); x.textAlign = 'center'; x.fillText('S H O O T E R', 0, 10); x.restore();
    // insert artwork: lit rings round where the lamps sit, labels by the targets
    x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = 'bold 30px "Arial Black", sans-serif';
    const lbl = (t, xx, yy, rot = 0, col = ink) => { x.save(); x.translate(X(xx), Y(yy)); x.rotate(rot); x.fillStyle = col; x.fillText(t, 0, 0); x.restore(); };
    lbl('2X', 3.55, 4.75); lbl('3X', 4.25, 4.75); lbl('4X', 4.95, 4.75); lbl('5X', 5.65, 4.75);
    lbl('BONUS', 4.6, 6.0, 0, '#ffd34a');
    lbl('DROP', 1.65, 9.2, -Math.PI / 2); lbl('BANK', 1.95, 9.2, -Math.PI / 2);
    lbl('JACKPOT', 7.6, 9.7, Math.PI / 2); lbl('JACKPOT', 4.65, 7.85, 0, '#1a0630');
    lbl('SKILL', 4.7, 18.55, 0, '#ffd34a');
    x.fillStyle = '#ffffff22'; for (const [a, b] of [[1.45, 4.0], [7.85, 4.0]]) { x.beginPath(); x.arc(X((a + b) / 2), Y(3.9), 6, 0, 7); x.fill(); }
    // flipper area: a dark band and the drain gap
    const fg = x.createLinearGradient(0, Y(4), 0, Y(-1)); fg.addColorStop(0, '#00000000'); fg.addColorStop(1, '#000000cc'); x.fillStyle = fg; x.fillRect(0, Y(4), W, 5 * k);
    // grain and wear
    for (let i = 0; i < 25000; i++) { x.fillStyle = `rgba(255,255,255,${rnd() * 0.025})`; x.fillRect(rnd() * W, rnd() * H, 2, 2); }
  });
}

function apronTexture({ c1, ink }) {
  return tex(1024, 256, (x, w, h) => {
    x.fillStyle = '#1b1430'; x.fillRect(0, 0, w, h); x.fillStyle = c1; x.fillRect(0, 0, w, 10);
    x.fillStyle = ink; x.font = 'bold 26px "Arial Black", sans-serif'; x.textAlign = 'center';
    x.fillText('LIGHT ALL 3 LANES TO RAISE BONUS X', w / 2, 150); x.fillText('HIT BOTH STANDUPS TO LIGHT JACKPOT', w / 2, 184);
    x.font = 'bold 22px sans-serif'; x.fillStyle = '#ffd34a'; x.fillText('SKILL SHOT · ROLL THE LIT LANE FROM THE PLUNGER', w / 2, 214);
    x.fillStyle = '#fff8'; x.font = '18px sans-serif'; x.fillText('FLIPPERS ROTATE LIT LANES · 3 BALLS PER GAME', w / 2, 242);
  });
}

/** An orange dot-matrix display: 128 x 32 dots drawn from text. */
class DMD {
  constructor(color) {
    this.cols = 128; this.rows = 32; this.src = document.createElement('canvas'); this.src.width = 128; this.src.height = 32; this.sx = this.src.getContext('2d', { willReadFrequently: true });
    this.cv = document.createElement('canvas'); this.cv.width = 1024; this.cv.height = 256; this.x = this.cv.getContext('2d');
    this.tex = new THREE.CanvasTexture(this.cv); this.tex.colorSpace = THREE.SRGBColorSpace; this.color = new THREE.Color(color); this.key = '';
  }
  show(big, small = '', small2 = '') {
    const key = big + '|' + small + '|' + small2; if (key === this.key) return; this.key = key;
    const s = this.sx; s.fillStyle = '#000'; s.fillRect(0, 0, 128, 32); s.fillStyle = '#fff'; s.textAlign = 'center'; s.textBaseline = 'middle';
    if (small || small2) { s.font = `bold ${big.length > 11 ? 12 : 16}px monospace`; s.fillText(big, 64, 11, 126); s.font = '9px monospace'; s.textAlign = 'left'; s.fillText(small, 2, 27); s.textAlign = 'right'; s.fillText(small2, 126, 27); }
    else { s.font = `bold ${big.length > 9 ? 14 : 22}px monospace`; s.fillText(big, 64, 17, 126); }
    const d = s.getImageData(0, 0, 128, 32).data, x = this.x, c = this.color, dim = `rgb(${c.r * 40 | 0},${c.g * 18 | 0},${c.b * 8 | 0})`, lit = `rgb(${c.r * 255 | 0},${c.g * 255 | 0},${c.b * 255 | 0})`;
    x.fillStyle = '#080402'; x.fillRect(0, 0, 1024, 256);
    for (let r = 0; r < 32; r++) for (let q = 0; q < 128; q++) { const v = d[(r * 128 + q) * 4]; x.fillStyle = v > 90 ? lit : dim; x.beginPath(); x.arc(q * 8 + 4, r * 8 + 4, 3.2, 0, 7); x.fill(); }
    this.tex.needsUpdate = true;
  }
}

function envMap(renderer) {
  // a small studio for reflections: warm and coloured panels round a dark room, for the chrome ball and rails
  const sc = new THREE.Scene(); sc.background = new THREE.Color(0x0a0612);
  const panel = (c, w, h, p, r) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide })); m.position.set(...p); m.rotation.set(...r); sc.add(m); };
  panel(0xffffff, 4, 1, [0, 3, 0], [Math.PI / 2, 0, 0]); panel(0xff3a9a, 2, 2, [-3, 0.5, 0], [0, Math.PI / 2, 0]); panel(0x3ac8ff, 2, 2, [3, 0.5, 0], [0, -Math.PI / 2, 0]);
  panel(0xffc060, 3, 1, [0, 0.6, -3], [0, 0, 0]); panel(0x40306a, 6, 6, [0, -2, 0], [Math.PI / 2, 0, 0]);
  const pm = new THREE.PMREMGenerator(renderer), rt = pm.fromScene(sc, 0.02); pm.dispose(); return rt.texture;
}

export class Machine {
  constructor(game, { title = 'STAR CARNIVAL', c1 = '#e8304a', c2 = '#7a2ad0', c3 = '#ff9a2a', cabinet = '#5a1f8a', dmd = '#ff8a1a', ink = '#ffffff' } = {}) {
    this.game = game; this.L = layout(); this.t = 0; this.flashes = {};
    const root = this.root = new THREE.Group(); game.scene.add(root);
    const env = this.env = envMap(game.renderer);
    const chrome = std(0xe8ecf4, { metalness: 1, roughness: 0.12, envMap: env, envMapIntensity: 1.2 });
    const tilt = T.tilt * Math.PI / 180, FH = 0.92;                         // playfield front height
    // the playfield group: x across, -z up the table, y out of the playfield; tilted up at the back
    const pf = this.pf = new THREE.Group(); pf.position.set(0, FH, 0.1 - 1 * S); pf.rotation.x = tilt; root.add(pf);
    this.P = (x, y, h = 0) => new THREE.Vector3((x - 5) * S, h, -y * S);
    const field = new THREE.Mesh(new THREE.PlaneGeometry(10 * S, 21 * S), std(0xffffff, { map: playfieldTexture({ title, c1, c2, c3, ink }), roughness: 0.35, metalness: 0.05, envMap: env, envMapIntensity: 0.25 }));
    field.rotation.x = -Math.PI / 2; field.position.copy(this.P(5, 9.5)); field.receiveShadow = true; pf.add(field);
    // wood under-body so the drop targets can sink out of sight
    const wood = std(0x3a2414, { roughness: 0.7 });
    // side and back walls of the playfield box
    const cab = std(cabinet, { roughness: 0.45, metalness: 0.2 });
    for (const s of [-1, 1]) { const side = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.12, 21.6 * S), cab); side.position.copy(this.P(s < 0 ? -0.05 : 10.05, 9.5, 0.03)); pf.add(side); const rail = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.02, 21.6 * S), chrome); rail.position.copy(this.P(s < 0 ? -0.05 : 10.05, 9.5, 0.1)); pf.add(rail); }
    const backW = new THREE.Mesh(new THREE.BoxGeometry(10.2 * S, 0.12, 0.04), cab); backW.position.copy(this.P(5, 20.2, 0.03)); pf.add(backW);
    const under = new THREE.Mesh(new THREE.BoxGeometry(10 * S, 0.02, 21 * S), wood); under.position.copy(this.P(5, 9.5, -0.06)); pf.add(under);
    // guide rails along every wall segment
    const railH = 0.045, railM = chrome, plastic = std(c1, { roughness: 0.3, transparent: true, opacity: 0.85, emissive: c1, emissiveIntensity: 0.25 });
    const seg = (a, b, h, w, mat, y0 = 0) => { const dx = b[0] - a[0], dy = b[1] - a[1], len = Math.hypot(dx, dy) * S; const m = new THREE.Mesh(new THREE.BoxGeometry(len + w, h, w), mat); m.position.copy(this.P((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, y0 + h / 2)); m.rotation.y = Math.atan2(dy, dx); m.castShadow = true; pf.add(m); return m; };
    this.L.walls.forEach((w, wi) => { for (let i = 0; i < w.length - 1; i++) seg(w[i], w[i + 1], railH, wi === 0 ? 0.012 : 0.008, wi >= 4 ? plastic : railM); });
    // posts with black rubber rings
    const rubber = std(0x101012, { roughness: 0.85 }), whiteRubber = std(0xf4f4f0, { roughness: 0.7 });
    for (const [x, y, r] of this.L.posts) { const p = new THREE.Mesh(new THREE.CylinderGeometry(r * S * 0.6, r * S * 0.6, 0.05, 12), chrome); p.position.copy(this.P(x, y, 0.025)); pf.add(p); const ring = new THREE.Mesh(new THREE.TorusGeometry(r * S * 0.8, 0.004, 6, 16), rubber); ring.rotation.x = Math.PI / 2; ring.position.copy(this.P(x, y, 0.02)); pf.add(ring); }
    // pop bumpers: a black base, a skirt, a lit body and a star cap
    this.bumpers = this.L.bumpers.map((b, i) => {
      const g = new THREE.Group(); g.position.copy(this.P(b.x, b.y)); pf.add(g); const R = b.r * S;
      const base = new THREE.Mesh(new THREE.CylinderGeometry(R * 1.05, R * 1.1, 0.012, 24), rubber); base.position.y = 0.006; g.add(base);
      const skirt = new THREE.Mesh(new THREE.CylinderGeometry(R * 1.25, R * 1.25, 0.004, 24), std(0xdedede, { metalness: 0.6, roughness: 0.3, envMap: env })); skirt.position.y = 0.014; g.add(skirt);
      const col = [c1, c3, c2][i % 3], bodyM = std(col, { emissive: col, emissiveIntensity: 0.4, roughness: 0.3 });
      const body = new THREE.Mesh(new THREE.CylinderGeometry(R * 0.85, R * 0.9, 0.03, 24), bodyM); body.position.y = 0.032; g.add(body);
      const capT = tex(256, 256, (x, w) => { x.fillStyle = '#fff7e0'; x.fillRect(0, 0, w, w); x.fillStyle = col; star(x, 128, 128, 46, 112); x.fill(); x.fillStyle = '#1a0630'; x.font = 'bold 40px sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('100', 128, 132); });
      const capM = new THREE.MeshStandardMaterial({ map: capT, emissive: 0xffffff, emissiveMap: capT, emissiveIntensity: 0.3, roughness: 0.25, transparent: true, opacity: 0.95 });
      const cap = new THREE.Mesh(new THREE.CylinderGeometry(R, R * 0.95, 0.014, 24), [std(0xfff4e0, { roughness: 0.3 }), capM, capM]); cap.position.y = 0.054; g.add(cap);
      const lamp = new THREE.PointLight(col, 0, 0.5, 2); lamp.position.y = 0.08; g.add(lamp);
      return { g, bodyM, capM, lamp, ring: skirt };
    });
    // slingshots: a plastic cap over each triangle, a white rubber band along the kicking face
    this.slings = this.L.slings.map((s) => {
      const sh = new THREE.Shape(s.tri.map(([x, y]) => new THREE.Vector2((x - 5) * S, y * S)));
      const geo = new THREE.ExtrudeGeometry(sh, { depth: 0.035, bevelEnabled: false }); geo.rotateX(-Math.PI / 2);
      const m = std(c2, { emissive: c2, emissiveIntensity: 0.35, roughness: 0.3, transparent: true, opacity: 0.9 }); const mesh = new THREE.Mesh(geo, m); mesh.castShadow = true; pf.add(mesh);
      const band = seg(s.a, s.b, 0.03, 0.01, whiteRubber); return { m, band, a: s.a, b: s.b };
    });
    // drop targets and standups
    const dropM = [c3, c1, c3].map((c) => std(c, { emissive: c, emissiveIntensity: 0.3, roughness: 0.4 }));
    this.drops = this.L.drops.map((d, i) => { const m = seg(d.a, d.b, 0.04, 0.014, dropM[i]); m.userData.h = 0.02; return m; });
    this.standups = this.L.standups.map((d) => { const m = seg(d.a, d.b, 0.035, 0.01, std(0xf0f0f0, { emissive: 0xffd34a, emissiveIntensity: 0.1, roughness: 0.4 })); return m; });
    // flippers: a tapered bat with a red rubber edge, pivoting on a chrome pin
    const fs = new THREE.Shape(), f0 = this.L.flippers[0], len = f0.len * S, r0 = 0.22 * S, r1 = 0.11 * S, a = Math.asin((r0 - r1) / len);
    fs.absarc(0, 0, r0, Math.PI / 2 + a, Math.PI * 1.5 - a, false); fs.absarc(len, 0, r1, -Math.PI / 2 - a, Math.PI / 2 + a, false); fs.closePath();
    const fg = new THREE.ExtrudeGeometry(fs, { depth: 0.022, bevelEnabled: true, bevelSize: 0.002, bevelThickness: 0.002, bevelSegments: 2 }); fg.rotateX(-Math.PI / 2);
    const fRub = new THREE.ExtrudeGeometry(fs, { depth: 0.012, bevelEnabled: false }); fRub.rotateX(-Math.PI / 2); fRub.scale(1.07, 1, 1.16);
    this.flips = this.L.flippers.map((f) => { const g = new THREE.Group(); g.position.copy(this.P(f.px, f.py, 0.003)); pf.add(g); const bat = new THREE.Mesh(fg, std(0xd8d4cc, { roughness: 0.5 })); bat.position.y = 0.006; bat.castShadow = true; g.add(bat); const rub = new THREE.Mesh(fRub, std(0xd8202a, { roughness: 0.8 })); rub.position.y = 0.01; g.add(rub); const pin = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.036, 8), chrome); pin.position.y = 0.02; g.add(pin); return g; });
    // the ball
    this.ball = new THREE.Mesh(new THREE.SphereGeometry(T.r * S, 32, 20), std(0xffffff, { metalness: 1, roughness: 0.06, envMap: env, envMapIntensity: 1.6 })); this.ball.castShadow = true; pf.add(this.ball);
    // inserts: lamps under the playfield plastic that the rules light
    const insert = (x, y, r, color, shape = 'disc') => { const geo = shape === 'tri' ? new THREE.CircleGeometry(r * S, 3) : shape === 'star' ? new THREE.ShapeGeometry((() => { const s2 = new THREE.Shape(); for (let i = 0; i < 10; i++) { const aa = Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * S * 0.45 : r * S; s2[i ? 'lineTo' : 'moveTo'](Math.cos(aa) * rr, Math.sin(aa) * rr); } return s2; })()) : new THREE.CircleGeometry(r * S, 20); const m = new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.95, toneMapped: false }); const mesh = new THREE.Mesh(geo, m); mesh.rotation.x = -Math.PI / 2; if (shape === 'tri') mesh.rotation.z = Math.PI / 2; mesh.position.copy(this.P(x, y, 0.0015)); pf.add(mesh); mesh.userData.c = new THREE.Color(color); return mesh; };
    this.ins = {
      lanes: [3.4, 4.7, 6.0].map((x) => insert(x, 16.4, 0.22, '#ffe066')),
      skill: [3.4, 4.7, 6.0].map((x) => insert(x, 18.0, 0.3, '#ff5ab0', 'star')),
      mult: [3.55, 4.25, 4.95, 5.65].map((x) => insert(x, 5.2, 0.24, '#ff9a2a')),
      drops: [0, 1, 2].map((i) => insert(1.25, 8.38 + i * 0.85, 0.16, '#3ae0ff')),
      stand: [9.25, 10.2].map((y) => insert(8.15, y, 0.18, '#ffe066', 'tri')),
      jackpot: insert(4.65, 8.6, 0.55, '#ff3a7a', 'star'),
      save: insert(4.65, 1.3, 0.22, '#ff3a3a'),
    };
    // apron over the bottom of the field
    const apronT = apronTexture({ c1, ink });
    const ap = new THREE.Shape([[0.3, -1], [0.3, 1.0], [3.4, 1.0], [3.4, -1]].map(([x, y]) => new THREE.Vector2((x - 5) * S, y * S)));
    const apM = std(0xffffff, { map: apronT, roughness: 0.4, metalness: 0.3 }); const apron = new THREE.Mesh(new THREE.ShapeGeometry(new THREE.Shape([[0.3, -1], [9.0, -1], [9.0, 0.35], [6.2, 0.35], [5.6, 0.95], [3.7, 0.95], [3.1, 0.35], [0.3, 0.35]].map(([x, y]) => new THREE.Vector2((x - 5) * S, y * S)))), apM);
    void ap; apron.rotation.x = -Math.PI / 2; apron.position.y = 0.004; pf.add(apron);
    { const g = apron.geometry, pos = g.attributes.position, uv = g.attributes.uv; for (let i = 0; i < pos.count; i++) uv.setXY(i, (pos.getX(i) / S + 4.7) / 8.7, (pos.getY(i) / S + 1) / 1.95); uv.needsUpdate = true; }
    for (const s of [-1, 1]) { const tri = new THREE.Shape((s < 0 ? [[0.3, 0.35], [0.3, 4.5], [2.95, 2.4], [2.95, 0.35]] : [[9.0, 0.35], [9.0, 4.5], [6.35, 2.4], [6.35, 0.35]]).map(([x, y]) => new THREE.Vector2((x - 5) * S, y * S))); const m = new THREE.Mesh(new THREE.ShapeGeometry(tri), std(0x1b1430, { roughness: 0.5, metalness: 0.3 })); m.rotation.x = -Math.PI / 2; m.position.y = 0.003; pf.add(m); }
    // plunger: a chrome rod and red knob through the front of the cabinet, below the shooter lane
    const pl = this.plunger = new THREE.Group(); pl.userData.body = true; pf.add(pl);
    const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.005, 0.005, 0.2, 10), chrome); rod.rotation.x = Math.PI / 2; rod.position.z = 0.05; pl.add(rod);
    const knob = new THREE.Mesh(new THREE.SphereGeometry(0.018, 16, 12), std(0xd8202a, { roughness: 0.25 })); knob.scale.z = 0.7; knob.position.z = 0.16; pl.add(knob);
    const spring = new THREE.Mesh(new THREE.CylinderGeometry(0.009, 0.009, 0.06, 10, 1, true), std(0xaaaaaa, { metalness: 0.9, roughness: 0.4, wireframe: true })); spring.rotation.x = Math.PI / 2; spring.position.z = 0.03; pl.add(spring); this.spring = spring;
    pl.position.copy(this.P(9.35, -1, 0.02)); this.plBase = pl.position.clone();
    // cabinet body, legs, lockdown bar, buttons
    const body = new THREE.Group(); root.add(body);
    const cabT = tex(1024, 256, (x, w, h) => { x.fillStyle = cabinet; x.fillRect(0, 0, w, h); for (let i = 0; i < 9; i++) { x.fillStyle = i % 2 ? c1 : c3; x.globalAlpha = 0.85; star(x, 60 + i * 115, 128, 22, 54); x.fill(); } x.globalAlpha = 1; x.fillStyle = '#ffd34a'; x.font = 'italic 900 64px Impact, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineWidth = 10; x.strokeStyle = '#1a0630'; x.strokeText(title, w / 2, h / 2); x.fillText(title, w / 2, h / 2); });
    const len2 = 21.6 * S, cabM = std(0xffffff, { map: cabT, roughness: 0.45 });
    const box = new THREE.Mesh(new THREE.BoxGeometry(10.6 * S, 0.34, len2), [cabM, cabM, cab, cab, cab, cab]); box.position.set(0, FH - 0.2 + Math.sin(tilt) * len2 / 2 * 0.5, 0.1 - len2 / 2); box.rotation.x = tilt; body.add(box); box.castShadow = true;
    const legM = chrome; for (const [lx, lz, lh] of [[-0.48, 0.02, FH - 0.32], [0.48, 0.02, FH - 0.32], [-0.48, -2.05, FH - 0.32 + 0.22], [0.48, -2.05, FH - 0.32 + 0.22]]) { const l = new THREE.Mesh(new THREE.BoxGeometry(0.06, lh, 0.06), legM); l.position.set(lx, lh / 2, lz); body.add(l); const foot = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.04, 0.02, 12), legM); foot.position.set(lx, 0.01, lz); body.add(foot); }
    const lock = new THREE.Mesh(new THREE.BoxGeometry(10.8 * S, 0.035, 0.08), chrome); lock.position.set(0, FH + 0.06, 0.1); body.add(lock);
    const front = new THREE.Mesh(new THREE.BoxGeometry(10.6 * S, 0.36, 0.02), cab); front.position.set(0, FH - 0.16, 0.115); body.add(front);
    for (const [x, c] of [[-0.31, 0xffd34a], [0.25, 0xffd34a]]) { const b = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.02, 16), std(c, { emissive: c, emissiveIntensity: 0.4 })); b.rotation.z = Math.PI / 2; b.position.set(x < 0 ? -0.54 : 0.54, FH - 0.04, 0.0); body.add(b); }
    const start = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, 0.02, 16), std(0x3ae07a, { emissive: 0x3ae07a, emissiveIntensity: 0.8 })); start.rotation.x = Math.PI / 2; start.position.set(-0.36, FH - 0.08, 0.13); body.add(start);
    const coin = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.14, 0.01), std(0x2a2a30, { metalness: 0.8, roughness: 0.3, envMap: env })); coin.position.set(0, FH - 0.2, 0.127); body.add(coin);
    for (const s of [-0.025, 0.025]) { const sl = new THREE.Mesh(new THREE.PlaneGeometry(0.008, 0.03), new THREE.MeshBasicMaterial({ color: 0xff3a3a, toneMapped: false })); sl.position.set(s, FH - 0.18, 0.133); body.add(sl); }
    // backbox: head on a neck at the back with a backglass and the dot-matrix display
    const backZ = 0.1 - Math.cos(tilt) * 21.2 * S, backY = FH + Math.sin(tilt) * 21.2 * S;
    const head = new THREE.Group(); head.position.set(0, backY, backZ - 0.05); root.add(head);
    const bb = new THREE.Mesh(new THREE.BoxGeometry(1.08, 0.82, 0.24), cab); bb.position.set(0, 0.62, -0.06); head.add(bb);
    const glassT = tex(1024, 640, (x, w, h) => {
      const g = x.createRadialGradient(w / 2, h * 0.7, 20, w / 2, h * 0.7, w * 0.7); g.addColorStop(0, '#ff9a2a'); g.addColorStop(0.4, c2); g.addColorStop(1, '#12082a'); x.fillStyle = g; x.fillRect(0, 0, w, h);
      for (let i = 0; i < 24; i++) { x.fillStyle = i % 2 ? '#f3e6c8' : c1; x.beginPath(); x.moveTo(w / 2, -40); x.lineTo(i * 46 - 40, h * 0.55); x.lineTo(i * 46 + 6, h * 0.55); x.closePath(); x.fill(); }
      x.fillStyle = '#12082acc'; x.fillRect(0, 0, w, h * 0.12);
      for (let i = 0; i < 40; i++) { x.fillStyle = '#ffe9a0'; star(x, rnd() * w, h * 0.6 + rnd() * h * 0.4, 3, 9); x.fill(); }
      x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = 'italic 900 128px Impact, "Arial Black", sans-serif'; x.lineWidth = 22; x.strokeStyle = '#1a0630';
      const words = title.split(' '); const lines = words.length > 1 ? [words.slice(0, Math.ceil(words.length / 2)).join(' '), words.slice(Math.ceil(words.length / 2)).join(' ')] : [title];
      lines.forEach((t, i) => { const y = h * (lines.length > 1 ? 0.44 + i * 0.24 : 0.55); x.strokeText(t, w / 2, y, w - 60); x.fillStyle = '#ffd34a'; x.fillText(t, w / 2, y, w - 60); x.lineWidth = 4; x.strokeStyle = c1; x.strokeText(t, w / 2, y, w - 60); x.lineWidth = 22; x.strokeStyle = '#1a0630'; });
      for (let i = 0; i < 30; i++) { x.fillStyle = i % 2 ? '#ffe9a0' : '#ff5ab0'; x.beginPath(); x.arc(20 + i * (w - 40) / 29, h - 18, 8, 0, 7); x.fill(); x.beginPath(); x.arc(20 + i * (w - 40) / 29, 18, 8, 0, 7); x.fill(); }
    });
    this.glassM = new THREE.MeshStandardMaterial({ map: glassT, emissive: 0xffffff, emissiveMap: glassT, emissiveIntensity: 0.75, roughness: 0.2 });
    const glass = new THREE.Mesh(new THREE.PlaneGeometry(0.98, 0.56), this.glassM); glass.position.set(0, 0.74, 0.062); head.add(glass);
    this.dmd = new DMD(dmd); const dm = new THREE.Mesh(new THREE.PlaneGeometry(0.64, 0.16), new THREE.MeshBasicMaterial({ map: this.dmd.tex, toneMapped: false })); dm.position.set(0, 0.32, 0.062); head.add(dm);
    const bezel = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.2, 0.01), std(0x111111, { roughness: 0.4 })); bezel.position.set(0, 0.32, 0.056); head.add(bezel);
    for (const s of [-1, 1]) { const spk = new THREE.Mesh(new THREE.CircleGeometry(0.06, 20), std(0x151515, { roughness: 0.9 })); spk.position.set(s * 0.42, 0.32, 0.062); head.add(spk); }
    const neck = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.24, 0.2), cab); neck.position.set(0, 0.1, -0.06); head.add(neck);
    this.dmd.show(title);
    // general illumination over the playfield
    this.gi = []; for (const [x, y, c] of [[1.5, 6, 0xffe0c0], [8, 6, 0xffe0c0], [4.8, 12, 0xffd0f0], [4.8, 17.5, 0xfff0d0]]) { const l = new THREE.PointLight(c, 0.35, 1.6, 1.4); l.position.copy(this.P(x, y, 0.45)); pf.add(l); this.gi.push(l); }
    this.room(game, { c1, c2, c3 });
  }
  room(game, { c1, c2, c3 }) {
    // an arcade: neon carpet, a dark back wall with a neon strip, two more machines glowing in the gloom
    const carpet = tex(1024, 1024, (x, w, h) => { x.fillStyle = '#07040f'; x.fillRect(0, 0, w, h); const cs = ['#ff3a9a', '#3ac8ff', '#ffd34a', '#7a5aff']; for (let i = 0; i < 260; i++) { x.strokeStyle = cs[i % 4]; x.lineWidth = 3 + rnd() * 3; x.globalAlpha = 0.5; const cx = rnd() * w, cy = rnd() * h, r = 8 + rnd() * 24; const t = i % 3; x.beginPath(); if (t === 0) x.arc(cx, cy, r, 0, 7); else if (t === 1) { x.moveTo(cx - r, cy); x.lineTo(cx, cy - r); x.lineTo(cx + r, cy); } else { x.moveTo(cx - r, cy - r); x.quadraticCurveTo(cx, cy + r, cx + r, cy - r); } x.stroke(); } x.globalAlpha = 1; });
    carpet.wrapS = carpet.wrapT = THREE.RepeatWrapping; carpet.repeat.set(5, 5);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(14, 14), std(0xffffff, { map: carpet, roughness: 0.95 })); floor.rotation.x = -Math.PI / 2; floor.position.z = -2; floor.receiveShadow = true; this.root.add(floor);
    const wall = new THREE.Mesh(new THREE.PlaneGeometry(14, 4), std(0x120a20, { roughness: 0.95 })); wall.position.set(0, 2, -4.2); this.root.add(wall);
    for (const [y, c] of [[2.6, c1], [2.75, '#3ac8ff']]) { const n = new THREE.Mesh(new THREE.BoxGeometry(10, 0.03, 0.03), new THREE.MeshBasicMaterial({ color: c, toneMapped: false })); n.position.set(0, y, -4.15); this.root.add(n); }
    for (const s of [-1, 1]) {
      const g = new THREE.Group(); g.position.set(s * 1.7, 0, -1.0); g.rotation.y = -s * 0.12; this.root.add(g);
      const b = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.9, 1.9), std(0x1a1028, { roughness: 0.5 })); b.position.set(0, 0.8, -0.8); g.add(b);
      const h = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.7, 0.2), std(0x1a1028)); h.position.set(0, 1.6, -1.7); g.add(h);
      const gl = new THREE.Mesh(new THREE.PlaneGeometry(0.66, 0.42), new THREE.MeshBasicMaterial({ color: s < 0 ? c2 : '#1a6aff', toneMapped: false, transparent: true, opacity: 0.35 })); gl.position.set(0, 1.66, -1.59); g.add(gl);
      const top = new THREE.Mesh(new THREE.PlaneGeometry(0.62, 1.7), new THREE.MeshBasicMaterial({ color: s < 0 ? c3 : '#3ae0ff', transparent: true, opacity: 0.12, toneMapped: false })); top.rotation.x = -Math.PI / 2 + 0.11; top.position.set(0, 1.26, -0.8); g.add(top);
    }
    const fill = new THREE.PointLight(0xff7ab0, 1.2, 6, 1.5); fill.position.set(-1.5, 2.4, 1); this.root.add(fill);
    const fill2 = new THREE.PointLight(0x5ac8ff, 1.0, 6, 1.5); fill2.position.set(1.6, 2.2, -1); this.root.add(fill2);
  }
  /** Light a bumper, sling, target or the whole field for a moment. */
  flash(kind, i = 0, t = 0.12) { this.flashes[kind + i] = t; }
  /** Mirror the table's state: ball, flippers, targets, inserts and the plunger pull (0..1). */
  update(dt, tb, pull = 0) {
    this.t += dt; const F = this.flashes; for (const k in F) F[k] = Math.max(0, F[k] - dt);
    const b = tb && tb.ball; this.ball.visible = !!b && b.y > -0.3;
    if (b) this.ball.position.copy(this.P(b.x, b.y, T.r * S)), this.ball.rotation.x -= (b.vy * S / (T.r * S)) * dt, this.ball.rotation.z -= (b.vx * S / (T.r * S)) * dt;
    if (tb) {
      tb.flip.forEach((f, i) => { this.flips[i].rotation.y = f.side === 1 ? f.ang : Math.PI - f.ang; });
      this.drops.forEach((m, i) => { const up = tb.drops[i]; m.position.y += ((up ? 0.02 : -0.045) - m.position.y) * Math.min(1, dt * (up ? 10 : 30)); });
      const blink = (on, fast) => on ? 1 : 0, pulse = (Math.sin(this.t * 10) > 0) ? 1 : 0.15, slow = 0.55 + 0.45 * Math.sin(this.t * 4);
      const set = (m, v) => { m.material.color.copy(m.userData.c).multiplyScalar(0.12 + 0.88 * v); };
      this.ins.lanes.forEach((m, i) => set(m, tb.lanesLit[i] ? 1 : 0));
      this.ins.skill.forEach((m, i) => set(m, tb.skillArmed > 0 || (tb.inLane && tb.ball) ? (i === tb.skillLane ? pulse : 0) : 0));
      this.ins.mult.forEach((m, i) => set(m, tb.mult >= i + 2 ? 1 : 0));
      this.ins.drops.forEach((m, i) => set(m, tb.drops[i] ? 0 : 1));
      this.ins.stand.forEach((m, i) => set(m, tb.standLit[i] ? 1 : tb.jackpot > 0 ? pulse : 0));
      set(this.ins.jackpot, tb.jackpot > 0 ? pulse : F.jack0 ? 1 : 0.05 + 0.1 * slow);
      set(this.ins.save, tb.saveLeft > 0 && !tb.saved ? (tb.saveLeft < 2 ? pulse : 1) : 0);
      void blink;
    }
    this.bumpers.forEach((bp, i) => { const f = F['bumper' + i] || 0; bp.bodyM.emissiveIntensity = 0.4 + f * 18; bp.capM.emissiveIntensity = 0.3 + f * 10; bp.lamp.intensity = f * 6; bp.ring.position.y = 0.014 - f * 0.05; });
    this.slings.forEach((s, i) => { const f = F['sling' + i] || 0; s.m.emissiveIntensity = 0.35 + f * 12; });
    this.standups.forEach((m, i) => { const f = F['stand' + i] || 0; m.material.emissiveIntensity = 0.1 + f * 10; });
    const gi = F.gi0 ? (Math.sin(this.t * 40) > 0 ? 0.8 : 0.05) : 0.35; this.gi.forEach((l) => { l.intensity = gi; });
    this.glassM.emissiveIntensity = 0.65 + 0.15 * Math.sin(this.t * 2) + (F.gi0 ? 0.5 : 0);
    this.plunger.position.copy(this.plBase); this.plunger.position.z += pull * 0.07; this.spring.scale.y = 1 - pull * 0.6; this.spring.position.z = 0.03 + pull * 0.012;
  }
}
