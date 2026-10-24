// The puzzle drawn from a Puzzle (puzzle/Sokoban.js): Kenney mini-dungeon floor and walls, glowing pressure plates,
// pits, plank crates that slide tile to tile and light up gold on a plate, torches, and the explorer who walks
// and pushes. Moves tween over a fraction of a second; the logic has already moved.
import * as THREE from 'three';

export const TILE = 1.6;

// Canvas textures so walls read as solid stone blocks and crates as proper framed plank boxes.
function canvasTex(draw, size = 256) {
  const c = document.createElement('canvas'); c.width = c.height = size; draw(c.getContext('2d'), size);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
let r0 = 3; const noise = () => ((r0 = (r0 * 16807) % 2147483647) / 2147483647);
function brickTex(top) {
  return canvasTex((g, s) => {
    g.fillStyle = top ? '#6b6272' : '#3a3442'; g.fillRect(0, 0, s, s);
    const rows = top ? 1 : 4, h = s / rows;
    for (let r = 0; r < rows; r++) {
      const n = top ? 1 : 2, w = s / n, off = (r % 2) * w / 2;
      for (let c = -1; c <= n; c++) {
        const v = (top ? 120 : 92) + Math.floor(noise() * 30), x = c * w + off + 3, y = r * h + 3;
        g.fillStyle = `rgb(${v - 4},${v - 10},${v + 14})`; g.fillRect(x, y, w - 6, h - 6);
        g.fillStyle = 'rgba(255,255,255,0.08)'; g.fillRect(x, y, w - 6, 4);
        for (let k = 0; k < 18; k++) { g.fillStyle = `rgba(0,0,0,${noise() * 0.18})`; g.fillRect(x + noise() * (w - 10), y + noise() * (h - 10), 3 + noise() * 8, 2 + noise() * 5); }
      }
    }
  });
}
function crateTex() {
  return canvasTex((g, s) => {
    g.fillStyle = '#8a5a2e'; g.fillRect(0, 0, s, s);
    for (let i = 0; i < 4; i++) { const y = i * s / 4; g.fillStyle = i % 2 ? '#9b6735' : '#8f5f31'; g.fillRect(0, y, s, s / 4 - 3); g.fillStyle = '#4a2c12'; g.fillRect(0, y + s / 4 - 3, s, 3);
      for (let k = 0; k < 6; k++) { g.strokeStyle = 'rgba(60,32,10,0.35)'; g.beginPath(); const yy = y + 6 + noise() * (s / 4 - 14); g.moveTo(0, yy); g.bezierCurveTo(s * 0.3, yy + 4, s * 0.6, yy - 4, s, yy + 2); g.stroke(); } }
    const b = 26; g.fillStyle = '#b07a42'; g.fillRect(0, 0, s, b); g.fillRect(0, s - b, s, b); g.fillRect(0, 0, b, s); g.fillRect(s - b, 0, b, s);
    g.save(); g.translate(s / 2, s / 2); g.rotate(-Math.PI / 4); g.fillRect(-s * 0.68, -b / 2, s * 1.36, b); g.restore();
    g.strokeStyle = '#3a220c'; g.lineWidth = 3; g.strokeRect(b, b, s - 2 * b, s - 2 * b); g.strokeRect(1.5, 1.5, s - 3, s - 3);
    g.fillStyle = '#2a1a0a'; for (const [x, y] of [[13, 13], [s - 13, 13], [13, s - 13], [s - 13, s - 13]]) { g.beginPath(); g.arc(x, y, 4, 0, 7); g.fill(); }
  });
}
let SHARED = null;
function shared() {
  if (SHARED) return SHARED;
  const side = new THREE.MeshStandardMaterial({ map: brickTex(false), roughness: 0.95 }), top = new THREE.MeshStandardMaterial({ map: brickTex(true), roughness: 0.9 });
  const wallGeo = new THREE.BoxGeometry(TILE, TILE * 0.95, TILE); wallGeo.translate(0, TILE * 0.475, 0);
  const crateGeo = new THREE.BoxGeometry(TILE * 0.84, TILE * 0.84, TILE * 0.84); crateGeo.translate(0, TILE * 0.42, 0);
  return (SHARED = { wallMats: [side, side, top, side, side, side], wallGeo, crateGeo, crateMap: crateTex() });
}

export class Vault {
  constructor(game, { hero = 'character-human', plate = 0xffc94a } = {}) {
    this.game = game; this.root = new THREE.Group(); game.scene.add(this.root); this.hero = hero; this.plateColor = plate; this.t = 0;
  }
  wx(i) { return (i - this.ox) * TILE; }
  wz(j) { return (j - this.oz) * TILE; }
  build(pz) {
    this.game.scene.remove(this.root); this.root = new THREE.Group(); this.game.scene.add(this.root);
    this.pz = pz; this.ox = (pz.w - 1) / 2; this.oz = (pz.h - 1) / 2; this.plates = []; this.pitMeshes = new Map(); this.crates = new Map(); this.arrow = null;
    const A = this.game.assets, near = (i, j) => [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]].some(([a, b]) => pz.floor.has(pz.key(i + a, j + b)) && !pz.walls.has(pz.key(i + a, j + b)));
    let r = 7; const rnd = () => ((r = (r * 16807) % 2147483647) / 2147483647);
    // a dark plinth under the whole vault
    const base = new THREE.Mesh(new THREE.BoxGeometry((pz.w + 1) * TILE, 1, (pz.h + 1) * TILE), new THREE.MeshStandardMaterial({ color: 0x1a1620, roughness: 1 }));
    base.position.y = -0.55; base.receiveShadow = true; this.root.add(base);
    this.root.add(new THREE.HemisphereLight(0xffe2c0, 0x30283a, 0.9));
    for (let j = 0; j < pz.h; j++) for (let i = 0; i < pz.w; i++) {
      const k = pz.key(i, j), x = this.wx(i), z = this.wz(j);
      if (pz.walls.has(k)) {
        if (!near(i, j)) continue;
        const S = shared(), w = new THREE.Mesh(S.wallGeo, S.wallMats); w.position.set(x, 0, z); w.castShadow = w.receiveShadow = true; this.root.add(w);
        continue;
      }
      if (!pz.floor.has(k)) continue;
      if (pz.pits.has(k)) {
        const hole = new THREE.Mesh(new THREE.BoxGeometry(TILE * 0.96, 0.05, TILE * 0.96), new THREE.MeshStandardMaterial({ color: 0x050407, roughness: 1 }));
        hole.position.set(x, 0.01, z); this.root.add(hole);
        const rim = A.model('stones', { length: TILE * 0.9 }); rim.position.set(x, 0, z); rim.scale.y *= 0.4; this.root.add(rim);
        this.pitMeshes.set(k, { hole, rim }); continue;
      }
      const f = A.model(rnd() < 0.18 ? 'floor-detail' : 'floor', { scale: TILE }); f.position.set(x, 0, z); f.rotation.y = Math.floor(rnd() * 4) * Math.PI / 2; this.root.add(f);
      if (pz.goals.has(k)) {
        const g = new THREE.Group();
        const disc = new THREE.Mesh(new THREE.CylinderGeometry(TILE * 0.36, TILE * 0.4, 0.08, 28), new THREE.MeshStandardMaterial({ color: this.plateColor, emissive: this.plateColor, emissiveIntensity: 0.5, metalness: 0.6, roughness: 0.3 }));
        disc.position.y = 0.05; g.add(disc);
        const ring = new THREE.Mesh(new THREE.TorusGeometry(TILE * 0.43, 0.04, 8, 32), new THREE.MeshBasicMaterial({ color: this.plateColor, transparent: true, opacity: 0.6 }));
        ring.rotation.x = Math.PI / 2; ring.position.y = 0.06; g.add(ring);
        g.position.set(x, 0, z); this.root.add(g); this.plates.push({ k, disc, ring });
      }
    }
    // torches on two walls and columns at the outer corners
    const wallTiles = [...pz.walls].filter((k) => near(k % 64, Math.floor(k / 64)));
    for (const n of [0, Math.floor(wallTiles.length / 2)]) {
      const k = wallTiles[n]; if (k === undefined) continue; const l = new THREE.PointLight(0xff9a40, 14, 9, 1.6); l.position.set(this.wx(k % 64), 2.4, this.wz(Math.floor(k / 64))); this.root.add(l);
      const flame = new THREE.Mesh(new THREE.SphereGeometry(0.14, 8, 6), new THREE.MeshBasicMaterial({ color: 0xffb040 })); flame.position.copy(l.position); this.root.add(flame); (this.flames ||= []).push({ l, flame });
    }
    for (const [i, j] of [[0, 0], [pz.w - 1, 0], [0, pz.h - 1], [pz.w - 1, pz.h - 1]]) { const c = A.model('column', { height: 2.6 }); c.position.set(this.wx(i), 0, this.wz(j)); this.root.add(c); }
    // props on a few wall tops
    for (let n = 0; n < Math.min(4, wallTiles.length); n++) { const k = wallTiles[Math.floor(rnd() * wallTiles.length)], p = A.model(['barrel', 'pot', 'chest', 'rocks'][n % 4], { height: 0.8 }); p.position.set(this.wx(k % 64), TILE * 0.95, this.wz(Math.floor(k / 64))); this.root.add(p); }
    // crates and the explorer
    for (const b of pz.boxes) { const S = shared(), mat = new THREE.MeshStandardMaterial({ map: S.crateMap, roughness: 0.8, emissive: new THREE.Color(this.plateColor), emissiveIntensity: 0 }), c = new THREE.Mesh(S.crateGeo, mat); c.castShadow = c.receiveShadow = true; c.position.set(this.wx(b.i), 0, this.wz(b.j)); this.root.add(c); const mats = [mat]; this.crates.set(b.id, { m: c, mats, x: this.wx(b.i), z: this.wz(b.j), y: 0, glow: 0 }); }
    this.heroM = A.model(this.hero, { height: 1.5 }); this.heroM.userData.body = true; this.root.add(this.heroM);
    this.anim = A.animator(this.heroM); this.animName = ''; this.hx = this.wx(pz.player.i); this.hz = this.wz(pz.player.j); this.walkT = 0; this.pushT = 0;
    const DIRY = { up: Math.PI, down: 0, left: -Math.PI / 2, right: Math.PI / 2 }; this.DIRY = DIRY; this.heroM.rotation.y = DIRY[pz.player.dir] || 0;
  }
  /** Show an arrow on the floor pointing the hinted way, or clear it with null. */
  hint(dir) {
    if (this.arrow) { this.root.remove(this.arrow); this.arrow = null; } if (!dir) return;
    const s = new THREE.Shape(); s.moveTo(0, 0.5); s.lineTo(0.35, 0.05); s.lineTo(0.13, 0.05); s.lineTo(0.13, -0.4); s.lineTo(-0.13, -0.4); s.lineTo(-0.13, 0.05); s.lineTo(-0.35, 0.05); s.closePath();
    const m = new THREE.Mesh(new THREE.ShapeGeometry(s), new THREE.MeshBasicMaterial({ color: 0x6affd0, transparent: true, opacity: 0.85, side: THREE.DoubleSide, depthWrite: false }));
    m.rotation.x = -Math.PI / 2; m.rotation.z = { up: 0, down: Math.PI, left: Math.PI / 2, right: -Math.PI / 2 }[dir];
    const p = this.pz.player, [di, dj] = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] }[dir];
    m.position.set(this.wx(p.i + di * 0.55), 0.12, this.wz(p.j + dj * 0.55)); this.root.add(m); this.arrow = m;
  }
  update(dt, pushing = false) {
    this.t += dt; const pz = this.pz, k = Math.min(1, dt * 14);
    // the explorer glides to the logic's tile, faces the way they last tried to go
    const tx = this.wx(pz.player.i), tz = this.wz(pz.player.j), moving = Math.hypot(tx - this.hx, tz - this.hz) > 0.05;
    this.hx += (tx - this.hx) * k; this.hz += (tz - this.hz) * k; this.heroM.position.set(this.hx, 0, this.hz);
    let dy = (this.DIRY[pz.player.dir] || 0) - this.heroM.rotation.y; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); this.heroM.rotation.y += dy * Math.min(1, dt * 18);
    const want = moving ? 'walk' : 'idle';
    if (want !== this.animName) { this.anim.play(want); this.animName = want; }
    this.anim.update(dt * (moving ? 1.6 : 1));
    for (const b of pz.boxes) {
      const c = this.crates.get(b.id); if (!c) continue;
      const tx2 = this.wx(b.i), tz2 = this.wz(b.j); c.x += (tx2 - c.x) * k; c.z += (tz2 - c.z) * k;
      const ty = b.sunk ? -TILE * 0.68 : 0; c.y += (ty - c.y) * Math.min(1, dt * (b.sunk ? 6 : 14)); c.m.position.set(c.x, c.y, c.z);
      const on = pz.onGoal(b); c.glow += ((on ? 0.55 : 0) - c.glow) * Math.min(1, dt * 6); for (const m of c.mats) m.emissiveIntensity = c.glow;
    }
    for (const [key, p] of this.pitMeshes) { const filled = !pz.pits.has(key); p.hole.visible = !filled; }
    for (const p of this.plates) { const i = p.k % 64, j = Math.floor(p.k / 64), on = !!pz.boxAt(i, j); p.disc.material.emissiveIntensity = on ? 1.2 : 0.35 + Math.sin(this.t * 3 + p.k) * 0.15; p.ring.material.opacity = on ? 0.95 : 0.45; p.ring.scale.setScalar(on ? 1 : 1 + Math.sin(this.t * 3 + p.k) * 0.04); }
    for (const f of this.flames || []) { const fl = 0.85 + Math.random() * 0.3; f.l.intensity = 14 * fl; f.flame.scale.setScalar(fl); }
    if (this.arrow) this.arrow.material.opacity = 0.5 + Math.sin(this.t * 6) * 0.35;
  }
}
