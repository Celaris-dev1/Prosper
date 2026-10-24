// The pub for the darts logic (darts/Darts.js): a regulation board drawn from the same geometry it scores with
// (sisal beds, red and green rings, the wire spider, the number ring) in a dark wood cabinet with a chalk scoreboard
// on its door, a brick back wall, plank floor with the raised oche, a bar with stools, pumps and a back shelf of
// bottles, tables with pints, a glowing neon sign, hanging lamps and warm light, and darts that fly and stick.
import * as THREE from 'three';
import { BOARD, ORDER } from '../darts/Darts.js';

let sd = 31; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
function tex(w, h, draw) { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d'), w, h); const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.8, ...o });

export function boardTexture({ red = '#c8202a', green = '#1e7a3a', cream = '#efe2c4', black = '#16130f' } = {}) {
  const S = 2048, R = 0.235, k = S / 2 / R, c = S / 2, o = BOARD;
  return tex(S, S, (x) => {
    x.fillStyle = '#0d0b09'; x.fillRect(0, 0, S, S);
    x.fillStyle = black; x.beginPath(); x.arc(c, c, o.edge * k, 0, Math.PI * 2); x.fill();
    const seg = (r0, r1, i, col) => { const a0 = (-90 - 9 + i * 18) * Math.PI / 180, a1 = a0 + 18 * Math.PI / 180; x.fillStyle = col; x.beginPath(); x.arc(c, c, r1 * k, a0, a1); x.arc(c, c, r0 * k, a1, a0, true); x.closePath(); x.fill(); };
    for (let i = 0; i < 20; i++) { const even = i % 2 === 0; seg(o.outer, o.doubleOut, i, even ? black : cream); seg(o.trebleIn, o.trebleOut, i, even ? red : green); seg(o.doubleIn, o.doubleOut, i, even ? red : green); }
    x.fillStyle = green; x.beginPath(); x.arc(c, c, o.outer * k, 0, Math.PI * 2); x.fill(); x.fillStyle = red; x.beginPath(); x.arc(c, c, o.bull * k, 0, Math.PI * 2); x.fill();
    // sisal fibres
    for (let i = 0; i < 90000; i++) { const a = rnd() * Math.PI * 2, r = Math.sqrt(rnd()) * o.doubleOut * k; x.fillStyle = `rgba(${rnd() < 0.5 ? '0,0,0' : '255,240,210'},${rnd() * 0.12})`; x.fillRect(c + Math.cos(a) * r, c + Math.sin(a) * r, 2, 2); }
    // wire spider
    x.strokeStyle = '#c9ccd2'; x.lineWidth = 3;
    for (const r of [o.outer, o.bull, o.trebleIn, o.trebleOut, o.doubleIn, o.doubleOut]) { x.beginPath(); x.arc(c, c, r * k, 0, Math.PI * 2); x.stroke(); }
    for (let i = 0; i < 20; i++) { const a = (-90 - 9 + i * 18) * Math.PI / 180; x.beginPath(); x.moveTo(c + Math.cos(a) * o.outer * k, c + Math.sin(a) * o.outer * k); x.lineTo(c + Math.cos(a) * o.doubleOut * k, c + Math.sin(a) * o.doubleOut * k); x.stroke(); }
    // number ring
    x.fillStyle = '#f2efe6'; x.font = `bold ${Math.round(0.03 * k)}px Georgia, serif`; x.textAlign = 'center'; x.textBaseline = 'middle';
    ORDER.forEach((n, i) => { const a = (-90 + i * 18) * Math.PI / 180, r = (o.doubleOut + o.edge) / 2 * k; x.save(); x.translate(c + Math.cos(a) * r, c + Math.sin(a) * r); x.rotate(a + Math.PI / 2); x.fillText(String(n), 0, 0); x.restore(); });
    x.strokeStyle = '#c9ccd2'; x.lineWidth = 6; x.beginPath(); x.arc(c, c, o.edge * k - 4, 0, Math.PI * 2); x.stroke();
  });
}

/** A dart pointing down -z, tip at the origin: steel point, knurled tungsten barrel, shaft and kite flights. */
export function buildDart(color = '#e8342a') {
  const g = new THREE.Group(), steel = std(0xd8dce4, { metalness: 0.9, roughness: 0.25 }), tung = std(0x6a6e78, { metalness: 0.85, roughness: 0.35 }), dark = std(0x24262c, { metalness: 0.6 });
  const tip = new THREE.Mesh(new THREE.ConeGeometry(0.0012, 0.032, 8), steel); tip.rotation.x = -Math.PI / 2; tip.position.z = 0.016; g.add(tip);
  const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.0034, 0.003, 0.046, 12), tung); barrel.rotation.x = Math.PI / 2; barrel.position.z = 0.055; g.add(barrel);
  for (let i = 0; i < 5; i++) { const ring = new THREE.Mesh(new THREE.TorusGeometry(0.0034, 0.0006, 4, 12), dark); ring.position.z = 0.042 + i * 0.006; g.add(ring); }
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.0018, 0.0018, 0.036, 8), std(color, { roughness: 0.4 })); shaft.rotation.x = Math.PI / 2; shaft.position.z = 0.094; g.add(shaft);
  const fl = new THREE.Shape(); fl.moveTo(0, 0); fl.lineTo(0.016, 0.014); fl.lineTo(0.016, 0.038); fl.lineTo(0, 0.036); fl.closePath();
  const flM = new THREE.MeshStandardMaterial({ color, roughness: 0.5, side: THREE.DoubleSide, emissive: color, emissiveIntensity: 0.15 });
  for (let i = 0; i < 4; i++) { const f = new THREE.Mesh(new THREE.ShapeGeometry(fl), flM); f.rotation.set(Math.PI / 2, 0, 0); const h = new THREE.Group(); h.add(f); h.rotation.z = i * Math.PI / 2; h.position.z = 0.1; f.rotation.x = -Math.PI / 2; g.add(h); }
  g.traverse((m) => { if (m.isMesh) m.castShadow = true; });
  return g;
}

export class Pub {
  constructor(game, { wall = '#6b3a2a', wood = '#5a3a22', neon = 'BULLSEYE', neonColor = '#ff3a7a', pubName = 'THE OCHE & ARROWS' } = {}) {
    this.game = game; this.root = new THREE.Group(); game.scene.add(this.root); this.t = 0;
    const o = BOARD, H = o.height, W = 8, D = 8.5, CH = 3.1;
    // brick back wall and plaster side walls with dado panelling
    const brick = tex(1024, 1024, (x, w, h) => { x.fillStyle = '#3a2a22'; x.fillRect(0, 0, w, h); const bw = 128, bh = 48; for (let r = 0; r * bh < h; r++) for (let c = -1; c * bw < w; c++) { const col = new THREE.Color(wall).offsetHSL((rnd() - 0.5) * 0.03, (rnd() - 0.5) * 0.1, (rnd() - 0.5) * 0.12); x.fillStyle = '#' + col.getHexString(); x.fillRect(c * bw + (r % 2) * bw / 2 + 4, r * bh + 4, bw - 8, bh - 8); } for (let i = 0; i < 20000; i++) { x.fillStyle = `rgba(0,0,0,${rnd() * 0.15})`; x.fillRect(rnd() * w, rnd() * h, 3, 3); } });
    brick.wrapS = brick.wrapT = THREE.RepeatWrapping; brick.repeat.set(4, 1.6);
    const back = new THREE.Mesh(new THREE.PlaneGeometry(W, CH), std(0xffffff, { map: brick, roughness: 0.95 })); back.position.set(0, CH / 2, -0.12); back.receiveShadow = true; this.root.add(back);
    const plaster = std(0x8a6a4a, { roughness: 0.95 }), panelM = std(wood, { roughness: 0.6 });
    for (const s of [-1, 1]) {
      const wl = new THREE.Mesh(new THREE.PlaneGeometry(D, CH), plaster); wl.rotation.y = -s * Math.PI / 2; wl.position.set(s * W / 2, CH / 2, D / 2 - 0.12); wl.receiveShadow = true; this.root.add(wl);
      const dado = new THREE.Mesh(new THREE.BoxGeometry(0.05, 1.0, D), panelM); dado.position.set(s * (W / 2 - 0.03), 0.5, D / 2 - 0.12); this.root.add(dado);
      const rail = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.06, D), std(0x3a2414)); rail.position.set(s * (W / 2 - 0.05), 1.02, D / 2 - 0.12); this.root.add(rail);
    }
    const front = new THREE.Mesh(new THREE.PlaneGeometry(W, CH), plaster); front.rotation.y = Math.PI; front.position.set(0, CH / 2, D - 0.12); this.root.add(front);
    // plank floor with the oche
    const planks = tex(1024, 1024, (x, w, h) => { const pw = 64; for (let i = 0; i < w / pw; i++) { const col = new THREE.Color(wood).offsetHSL(0, (rnd() - 0.5) * 0.08, (rnd() - 0.5) * 0.1 - 0.05); x.fillStyle = '#' + col.getHexString(); x.fillRect(i * pw, 0, pw, h); x.fillStyle = 'rgba(0,0,0,0.35)'; x.fillRect(i * pw, 0, 2, h); for (let j = 0; j < 3; j++) x.fillRect(i * pw, rnd() * h, pw, 2); for (let k = 0; k < 300; k++) { x.fillStyle = `rgba(0,0,0,${rnd() * 0.12})`; x.fillRect(i * pw + rnd() * pw, rnd() * h, 1, 6 + rnd() * 20); } } });
    planks.wrapS = planks.wrapT = THREE.RepeatWrapping; planks.repeat.set(3, 3);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(W, D), std(0xffffff, { map: planks, roughness: 0.55 })); floor.rotation.x = -Math.PI / 2; floor.position.set(0, 0, D / 2 - 0.12); floor.receiveShadow = true; floor.name = 'floor'; this.root.add(floor);
    const mat = new THREE.Mesh(new THREE.PlaneGeometry(0.9, o.oche + 0.6), std(0x1a1a1e, { roughness: 0.9 })); mat.rotation.x = -Math.PI / 2; mat.position.set(0, 0.004, (o.oche + 0.6) / 2); mat.receiveShadow = true; this.root.add(mat);
    const oche = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.035, 0.04), std(0xc0c4cc, { metalness: 0.9, roughness: 0.3 })); oche.position.set(0, 0.018, o.oche); this.root.add(oche);
    // ceiling with beams
    const ceil = new THREE.Mesh(new THREE.PlaneGeometry(W, D), std(0x3a2a1e)); ceil.rotation.x = Math.PI / 2; ceil.position.set(0, CH, D / 2 - 0.12); this.root.add(ceil);
    for (let z = 0.6; z < D; z += 1.6) { const b = new THREE.Mesh(new THREE.BoxGeometry(W, 0.2, 0.18), std(0x2a1a10)); b.position.set(0, CH - 0.1, z); this.root.add(b); }
    // the board in its cabinet, doors open; the left door carries the chalk scoreboard
    const cab = new THREE.Group(); cab.position.set(0, H, -0.1); this.root.add(cab);
    const cabM = std(0x2a1810, { roughness: 0.5 }), cabIn = std(0x101010);
    const backB = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.62, 0.04), cabM); backB.position.z = 0.02; cab.add(backB);
    const inner = new THREE.Mesh(new THREE.PlaneGeometry(0.56, 0.56), cabIn); inner.position.z = 0.041; cab.add(inner);
    for (const [px, py, w, h] of [[0, 0.3, 0.62, 0.03], [0, -0.3, 0.62, 0.03], [-0.3, 0, 0.03, 0.62], [0.3, 0, 0.03, 0.62]]) { const e = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.12), cabM); e.position.set(px, py, 0.06); cab.add(e); }
    this.chalkCv = document.createElement('canvas'); this.chalkCv.width = 512; this.chalkCv.height = 1024; this.chalkTex = new THREE.CanvasTexture(this.chalkCv); this.chalkTex.colorSpace = THREE.SRGBColorSpace;
    for (const s of [-1, 1]) {
      const hinge = new THREE.Group(); hinge.position.set(s * 0.31, 0, 0.12); hinge.rotation.y = -s * 0.45; cab.add(hinge);   // swung open, angled a little toward the thrower
      const door = new THREE.Mesh(new THREE.BoxGeometry(0.31, 0.62, 0.02), cabM); door.position.set(s * 0.155, 0, 0); hinge.add(door);
      const face = new THREE.Mesh(new THREE.PlaneGeometry(0.27, 0.56), s < 0 ? new THREE.MeshStandardMaterial({ map: this.chalkTex, roughness: 0.95 }) : std(0x1c2420, { roughness: 0.95 })); face.position.set(s * 0.155, 0, 0.011); hinge.add(face);
    }
    const board = new THREE.Mesh(new THREE.CircleGeometry(0.235, 96), new THREE.MeshStandardMaterial({ map: boardTexture(), roughness: 0.9, color: 0xd8d8d8 })); board.position.set(0, H, 0); board.receiveShadow = true; board.name = 'dartboard'; this.root.add(board);
    const rim = new THREE.Mesh(new THREE.CylinderGeometry(0.236, 0.236, 0.04, 96, 1, true), std(0x111111)); rim.rotation.x = Math.PI / 2; rim.position.set(0, H, -0.02); this.root.add(rim);
    // a big chalkboard on the wall for the match
    this.wallCv = document.createElement('canvas'); this.wallCv.width = 1024; this.wallCv.height = 768; this.wallTex = new THREE.CanvasTexture(this.wallCv); this.wallTex.colorSpace = THREE.SRGBColorSpace;
    const wb = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 0.9), new THREE.MeshStandardMaterial({ map: this.wallTex, roughness: 0.95 })); wb.position.set(-1.3, 1.65, -0.09); this.root.add(wb);
    const wbf = new THREE.Mesh(new THREE.BoxGeometry(1.28, 0.98, 0.03), std(0x3a2414)); wbf.position.set(-1.3, 1.65, -0.11); this.root.add(wbf);
    // board lights: a spot above, aimed down at the face
    const spot = new THREE.SpotLight(0xfff0d8, 5, 4, 0.5, 0.6, 1.2); spot.position.set(0, H + 0.95, 0.75); spot.target = board; spot.castShadow = true; spot.shadow.mapSize.set(1024, 1024); spot.shadow.bias = -0.0005; this.root.add(spot);
    const lampHood = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.14, 0.14, 16, 1, true), std(0x1e3a2a, { metalness: 0.5, side: THREE.DoubleSide })); lampHood.position.copy(spot.position); lampHood.rotation.x = 0.7; this.root.add(lampHood);
    const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.01, 0.01, 0.8, 6), std(0x222222, { metalness: 0.7 })); arm.rotation.x = Math.PI / 2; arm.position.set(0, H + 1.0, 0.38); this.root.add(arm);
    // the bar along the right wall: counter, brass rail, pumps, stools, back shelves of bottles
    const bx = W / 2 - 0.9, barM = std(0x4a2a16, { roughness: 0.45 }), topM = std(0x2a160a, { roughness: 0.25, metalness: 0.1 }), brass = std(0xc8a050, { metalness: 0.9, roughness: 0.3 });
    const counter = new THREE.Mesh(new THREE.BoxGeometry(0.6, 1.05, 5.2), barM); counter.position.set(bx, 0.525, 4.6); counter.castShadow = counter.receiveShadow = true; this.root.add(counter);
    const top = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.05, 5.3), topM); top.position.set(bx - 0.05, 1.07, 4.6); this.root.add(top);
    const foot = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 5.2, 8), brass); foot.rotation.x = Math.PI / 2; foot.position.set(bx - 0.4, 0.2, 4.6); this.root.add(foot);
    for (let i = 0; i < 4; i++) { const p = new THREE.Group(); p.position.set(bx - 0.05, 1.1, 3.0 + i * 0.35); const b = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.03, 0.25, 10), brass); b.position.y = 0.12; const h = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.012, 0.22, 8), std(['#1a1a1a', '#f0e0c0', '#8a1a1a', '#1a3a6a'][i])); h.position.y = 0.36; p.add(b, h); this.root.add(p); }
    for (let i = 0; i < 5; i++) { const st = new THREE.Group(); st.position.set(bx - 0.75, 0, 2.6 + i * 0.95); const seat = new THREE.Mesh(new THREE.CylinderGeometry(0.19, 0.19, 0.06, 16), std(0x6a1a1a, { roughness: 0.6 })); seat.position.y = 0.76; const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.05, 0.74, 8), brass); leg.position.y = 0.37; st.add(seat, leg); st.traverse((m) => { if (m.isMesh) m.castShadow = true; }); this.root.add(st); }
    const glassCols = [0x2a6a2a, 0x6a3a10, 0x8a8a90, 0x2a2a6a, 0xa8781a, 0x7a1a2a];
    for (let s = 0; s < 3; s++) { const shelf = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.03, 5.0), std(0x3a2414)); shelf.position.set(W / 2 - 0.16, 1.4 + s * 0.42, 4.6); this.root.add(shelf); for (let i = 0; i < 26; i++) { const h = 0.22 + rnd() * 0.1, b = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.04, h, 10), new THREE.MeshPhysicalMaterial({ color: glassCols[Math.floor(rnd() * glassCols.length)], roughness: 0.1, metalness: 0, transmission: 0, transparent: true, opacity: 0.85, emissive: 0x201000, emissiveIntensity: 0.4 })); b.position.set(W / 2 - 0.16, 1.415 + s * 0.42 + h / 2, 2.25 + i * 0.185 + rnd() * 0.04); this.root.add(b); const n = new THREE.Mesh(new THREE.CylinderGeometry(0.01, 0.014, 0.07, 6), b.material); n.position.set(b.position.x, b.position.y + h / 2 + 0.035, b.position.z); this.root.add(n); } }
    const mirror = new THREE.Mesh(new THREE.PlaneGeometry(5, 1.2), new THREE.MeshStandardMaterial({ color: 0x8a7a6a, metalness: 0.95, roughness: 0.15 })); mirror.rotation.y = -Math.PI / 2; mirror.position.set(W / 2 - 0.02, 1.95, 4.6); this.root.add(mirror);
    // tables with pints on the left side
    const pintM = new THREE.MeshPhysicalMaterial({ color: 0xc87a1a, roughness: 0.15, transparent: true, opacity: 0.88, emissive: 0x3a1a00, emissiveIntensity: 0.5 }), headM = std(0xf4ecd8);
    const pint = (x, y, z) => { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.032, 0.15, 12), pintM); p.position.set(x, y + 0.075, z); const h = new THREE.Mesh(new THREE.CylinderGeometry(0.041, 0.041, 0.02, 12), headM); h.position.set(x, y + 0.16, z); this.root.add(p, h); };
    for (const [tx, tz] of [[-2.8, 2.6], [-2.6, 5.0], [-1.0, 6.6]]) { const t = new THREE.Group(); t.position.set(tx, 0, tz); const tp = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.45, 0.04, 24), topM); tp.position.y = 0.74; const lg = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.72, 8), std(0x1a1a1a, { metalness: 0.6 })); lg.position.y = 0.36; const bs = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.28, 0.03, 16), lg.material); bs.position.y = 0.015; t.add(tp, lg, bs); t.traverse((m) => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } }); this.root.add(t); pint(tx + 0.15, 0.76, tz - 0.1); pint(tx - 0.18, 0.76, tz + 0.12); for (const a of [0.4, 2.5, 4.2]) { const st = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.45, 12), std(0x4a2a16)); st.position.set(tx + Math.cos(a) * 0.7, 0.225, tz + Math.sin(a) * 0.7); st.castShadow = true; this.root.add(st); } }
    // neon sign on the left wall and the pub's name board over the bar
    const neonTex = tex(1024, 256, (x, w, h) => { x.clearRect(0, 0, w, h); x.font = 'italic bold 150px Georgia, serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.shadowColor = neonColor; x.shadowBlur = 40; x.strokeStyle = neonColor; x.lineWidth = 10; x.strokeText(neon, w / 2, h / 2); x.shadowBlur = 10; x.strokeStyle = '#fff0f6'; x.lineWidth = 3; x.strokeText(neon, w / 2, h / 2); });
    this.neon = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 0.45), new THREE.MeshBasicMaterial({ map: neonTex, transparent: true, toneMapped: false, depthWrite: false })); this.neon.rotation.y = Math.PI / 2; this.neon.position.set(-W / 2 + 0.03, 2.3, 2.6); this.root.add(this.neon);
    this.neonLight = new THREE.PointLight(neonColor, 2.5, 4, 1.5); this.neonLight.position.set(-W / 2 + 0.4, 2.3, 2.6); this.root.add(this.neonLight);
    const nameTex = tex(1024, 160, (x, w, h) => { x.fillStyle = '#1a2a1e'; x.fillRect(0, 0, w, h); x.strokeStyle = '#c8a050'; x.lineWidth = 8; x.strokeRect(8, 8, w - 16, h - 16); x.fillStyle = '#e8c870'; x.font = 'bold 76px Georgia, serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(pubName, w / 2, h / 2 + 4); });
    const nb = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 0.5), new THREE.MeshStandardMaterial({ map: nameTex, roughness: 0.6 })); nb.rotation.y = -Math.PI / 2; nb.position.set(W / 2 - 0.03, 2.8, 4.6); this.root.add(nb);
    // framed pictures
    for (const [z, col] of [[4.6, '#3a5a7a'], [6.0, '#7a5a3a']]) { const pic = tex(256, 192, (x, w, h) => { x.fillStyle = col; x.fillRect(0, 0, w, h); for (let i = 0; i < 6; i++) { x.fillStyle = `rgba(255,255,255,${0.1 + rnd() * 0.2})`; x.beginPath(); x.arc(rnd() * w, rnd() * h, 20 + rnd() * 40, 0, 7); x.fill(); } x.strokeStyle = '#c8a050'; x.lineWidth = 14; x.strokeRect(0, 0, w, h); }); const p = new THREE.Mesh(new THREE.PlaneGeometry(0.7, 0.52), new THREE.MeshStandardMaterial({ map: pic })); p.rotation.y = Math.PI / 2; p.position.set(-W / 2 + 0.02, 1.75, z); this.root.add(p); }
    // hanging pendant lamps for warm pools of light
    this.lamps = [];
    for (const [x, z] of [[-2.7, 2.6], [-2.5, 5.0], [2.4, 3.4], [2.4, 5.6], [-0.9, 6.5]]) {
      const cord = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.8, 4), std(0x111111)); cord.position.set(x, CH - 0.4, z); this.root.add(cord);
      const shade = new THREE.Mesh(new THREE.ConeGeometry(0.18, 0.16, 16, 1, true), std(0x1a3a2a, { metalness: 0.4, side: THREE.DoubleSide })); shade.position.set(x, CH - 0.85, z); this.root.add(shade);
      const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.04, 10, 8), new THREE.MeshBasicMaterial({ color: 0xffd8a0, toneMapped: false })); bulb.position.set(x, CH - 0.92, z); this.root.add(bulb);
      const l = new THREE.PointLight(0xffb870, 6, 6.5, 1.4); l.position.set(x, CH - 1.0, z); this.root.add(l); this.lamps.push(l);
    }
    const room = new THREE.PointLight(0xffc890, 5, 12, 1.2); room.position.set(0, 2.7, 3.2); this.root.add(room);   // the general warm glow of the room
    this.darts = [];
    this.setChalk([501], [501], 'YOU', 'RIVAL'); this.setWall('', '', '');
  }
  /** The door's scoreboard: two columns of remaining scores as they'd be chalked up. */
  setChalk(a, b, na, nb) {
    const x = this.chalkCv.getContext('2d'), w = 512, h = 1024; x.fillStyle = '#1c2420'; x.fillRect(0, 0, w, h);
    for (let i = 0; i < 400; i++) { x.fillStyle = `rgba(255,255,255,${Math.random() * 0.03})`; x.fillRect(Math.random() * w, Math.random() * h, 20, 2); }
    x.strokeStyle = '#e8ece6cc'; x.lineWidth = 4; x.beginPath(); x.moveTo(w / 2, 40); x.lineTo(w / 2, h - 30); x.moveTo(20, 110); x.lineTo(w - 20, 110); x.stroke();
    x.fillStyle = '#eef2ec'; x.font = 'bold 54px "Comic Sans MS", cursive'; x.textAlign = 'center'; x.fillText(na, w / 4, 88); x.fillText(nb, w * 3 / 4, 88);
    const col = (arr, cx) => arr.slice(-12).forEach((v, i, all) => { x.globalAlpha = i === all.length - 1 ? 1 : 0.55; x.fillText(String(v), cx, 175 + i * 70); if (i < all.length - 1) { x.globalAlpha = 0.6; x.beginPath(); x.moveTo(cx - 55, 160 + i * 70); x.lineTo(cx + 55, 160 + i * 70); x.stroke(); } });
    x.font = 'bold 60px "Comic Sans MS", cursive'; col(a, w / 4); col(b, w * 3 / 4); x.globalAlpha = 1; this.chalkTex.needsUpdate = true;
  }
  /** The wall chalkboard: the match line, the legs, and a note (checkout, averages). */
  setWall(l1, l2, l3) {
    const x = this.wallCv.getContext('2d'), w = 1024, h = 768; x.fillStyle = '#18201c'; x.fillRect(0, 0, w, h);
    for (let i = 0; i < 600; i++) { x.fillStyle = `rgba(255,255,255,${Math.random() * 0.035})`; x.fillRect(Math.random() * w, Math.random() * h, 30, 2); }
    x.fillStyle = '#f0d070'; x.font = 'bold 80px "Comic Sans MS", cursive'; x.textAlign = 'center'; x.fillText('DARTS NIGHT', w / 2, 110);
    x.fillStyle = '#eef2ec'; x.font = 'bold 70px "Comic Sans MS", cursive'; x.fillText(l1, w / 2, 290); x.font = '56px "Comic Sans MS", cursive'; x.fillText(l2, w / 2, 430); x.fillStyle = '#9ad0ff'; x.fillText(l3, w / 2, 560);
    x.strokeStyle = '#eef2ec88'; x.lineWidth = 4; x.beginPath(); x.moveTo(180, 150); x.lineTo(w - 180, 150); x.stroke(); this.wallTex.needsUpdate = true;
  }
  update(dt) {
    this.t += dt;
    const flick = Math.sin(this.t * 37) > 0.97 ? 0.4 : 1; this.neon.material.opacity = flick; this.neonLight.intensity = 2.5 * flick;   // the neon's tube buzzes and blinks now and then
  }
}
