// The level as a floating sky course: checker tiles with bevelled sides, ramps, wall blocks, scrolling conveyor belts,
// glossy ice, bumpers that flash, spinning gems, a goal gate with banners, kit support columns dropping into the
// clouds, and the glass marble. Everything sits in `world`, which tilts about the marble while the camera stays level.
import * as THREE from 'three';
import { T, STEP, BALL } from '../board/Board.js';

const THEMES = {
  candy:   { a: 0xff8fb8, b: 0xffd1e2, side: 0xc4567f, wall: 0x7a4fd6, accent: 0xffe14a },
  meadow:  { a: 0x7ccf6a, b: 0xb6e89a, side: 0x4f8a3e, wall: 0x8a6a4a, accent: 0xffb13b },
  arcade:  { a: 0x3a3fd8, b: 0x6c71ff, side: 0x22257a, wall: 0xff3fa4, accent: 0x40f0ff },
  marble:  { a: 0xe9e4da, b: 0xbfb7a8, side: 0x8a8274, wall: 0x5a6e8a, accent: 0xd4a640 },
};
export const THEME_NAMES = Object.keys(THEMES);

function checkerTex(a, b) {
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
  g.fillStyle = '#' + new THREE.Color(a).getHexString(); g.fillRect(0, 0, 64, 64);
  g.fillStyle = '#' + new THREE.Color(b).getHexString(); g.fillRect(0, 0, 32, 32); g.fillRect(32, 32, 32, 32);
  g.strokeStyle = 'rgba(255,255,255,0.35)'; g.lineWidth = 2; g.strokeRect(1, 1, 62, 62);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.NearestFilter; return t;
}
function arrowTex() {
  const c = document.createElement('canvas'); c.width = 64; c.height = 64; const g = c.getContext('2d');
  g.fillStyle = '#2a2d36'; g.fillRect(0, 0, 64, 64); g.fillStyle = '#ffcf3a';
  for (const y of [8, 40]) { g.beginPath(); g.moveTo(16, y + 16); g.lineTo(32, y); g.lineTo(48, y + 16); g.lineTo(40, y + 16); g.lineTo(32, y + 8); g.lineTo(24, y + 16); g.fill(); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; return t;
}
function stripeTex(color) {
  const c = document.createElement('canvas'); c.width = 128; c.height = 64; const g = c.getContext('2d');
  g.fillStyle = '#ffffff'; g.fillRect(0, 0, 128, 64); g.fillStyle = color;
  for (let i = 0; i < 4; i++) g.fillRect(i * 32, 0, 14, 64);
  g.fillStyle = 'rgba(0,0,0,0.15)'; g.fillRect(0, 28, 128, 8);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

export class Stage {
  constructor(game, { theme = 'candy', ball = '#ff4f6d' } = {}) {
    this.game = game; this.th = THEMES[theme] || THEMES.candy;
    this.pivot = new THREE.Group(); this.world = new THREE.Group(); this.pivot.add(this.world); game.scene.add(this.pivot);
    this.level = null; this.convTex = []; this.bumperMeshes = []; this.gemMeshes = []; this.fans = []; this.t = 0;
    // the marble: glossy, striped so its roll reads
    this.ball = new THREE.Mesh(new THREE.SphereGeometry(BALL.r, 32, 20), new THREE.MeshPhysicalMaterial({ map: stripeTex(ball), roughness: 0.12, metalness: 0.0, clearcoat: 1, clearcoatRoughness: 0.08 }));
    this.ball.castShadow = true; this.ball.userData.body = true; this.world.add(this.ball);
    this.shadow = new THREE.Mesh(new THREE.CircleGeometry(BALL.r * 1.1, 20), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.28, depthWrite: false }));
    this.shadow.rotation.x = -Math.PI / 2; this.world.add(this.shadow);
    // clouds far below sell the height
    this.clouds = new THREE.Group(); game.scene.add(this.clouds);
    const cm = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, transparent: true, opacity: 0.9 });
    for (let k = 0; k < 40; k++) {
      const c = new THREE.Group(), n = 3 + (k % 3);
      for (let q = 0; q < n; q++) { const s = new THREE.Mesh(new THREE.SphereGeometry(4 + Math.random() * 5, 10, 8), cm); s.position.set(q * 5 - n * 2.5, Math.random() * 2, Math.random() * 4); s.scale.y = 0.55; c.add(s); }
      const a = Math.random() * Math.PI * 2, d = 20 + Math.random() * 160; c.position.set(Math.cos(a) * d, -38 - Math.random() * 18, Math.sin(a) * d); this.clouds.add(c);
    }
  }

  build(level) {
    for (const ch of [...this.world.children]) if (ch !== this.ball && ch !== this.shadow) this.world.remove(ch);
    this.level = level; this.convTex = []; this.bumperMeshes = []; this.gemMeshes = []; this.fans = [];
    const th = this.th, A = this.game.assets, thick = 1.4;
    const top = new THREE.MeshStandardMaterial({ map: checkerTex(th.a, th.b), roughness: 0.55 });
    const side = new THREE.MeshStandardMaterial({ color: th.side, roughness: 0.7 });
    const ice = new THREE.MeshPhysicalMaterial({ color: 0xbfeaff, roughness: 0.05, metalness: 0, transmission: 0, clearcoat: 1, transparent: true, opacity: 0.85 });
    const wallM = new THREE.MeshStandardMaterial({ color: th.wall, roughness: 0.5 });
    const tileGeo = new THREE.BoxGeometry(T, thick, T);
    const mats = (m) => [side, side, m, side, side, side];
    for (let j = 0; j < level.h; j++) for (let i = 0; i < level.w; i++) {
      const c = level.at(i, j); if (c === '.') continue;
      const base = level.level(i, j), x = i * T, z = j * T;
      if (c === '/') {
        const r = level.ramp(i, j), rise = r.b - r.a, len = Math.hypot(T, rise), ang = Math.atan2(rise, T);
        const g = new THREE.Mesh(new THREE.BoxGeometry(r.axis === 'x' ? len : T, thick, r.axis === 'z' ? len : T), mats(top));
        g.position.set(x, (r.a + r.b) / 2 - thick / 2, z); if (r.axis === 'z') g.rotation.x = ang; else g.rotation.z = ang;
        g.receiveShadow = true; this.world.add(g); continue;
      }
      let m = top; if (c === 'i') m = ice;
      if ('<>^v'.includes(c)) { const tx = arrowTex(); tx.center.set(0.5, 0.5); tx.rotation = { '^': 0, 'v': Math.PI, '<': Math.PI / 2, '>': -Math.PI / 2 }[c]; this.convTex.push({ tx, c }); m = new THREE.MeshStandardMaterial({ map: tx, roughness: 0.6 }); }
      const tile = new THREE.Mesh(tileGeo, mats(m)); tile.position.set(x, base - thick / 2, z); tile.receiveShadow = true; this.world.add(tile);
      if (c === 'W') { const w = new THREE.Mesh(new THREE.BoxGeometry(T, STEP * 2, T), wallM); w.position.set(x, base + STEP, z); w.castShadow = w.receiveShadow = true; this.world.add(w); }
      // step faces: where a neighbour is lower, extend this tile's side down to it
      for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const nc = level.at(i + di, j + dj); if (nc === '.' || nc === '/') continue; const drop = base - level.level(i + di, j + dj); if (drop <= 0.01) continue;
        const f = new THREE.Mesh(new THREE.BoxGeometry(di ? 0.2 : T, drop, dj ? 0.2 : T), side); f.position.set(x + di * T / 2, base - drop / 2, z + dj * T / 2); this.world.add(f);
      }
      // rails on easy levels: low posts and a bar along every edge that faces the void
      if (level.rails) for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        if (level.at(i + di, j + dj) !== '.') continue;
        const bar = new THREE.Mesh(new THREE.BoxGeometry(di ? 0.25 : T, 0.5, dj ? 0.25 : T), new THREE.MeshStandardMaterial({ color: th.accent, roughness: 0.4 }));
        bar.position.set(x + di * (T / 2 - 0.12), base + 0.35, z + dj * (T / 2 - 0.12)); bar.castShadow = true; this.world.add(bar);
      }
    }
    for (const b of level.bumpers) {
      const g = new THREE.Group(), base = level.level(b.i, b.j);
      const post = new THREE.Mesh(new THREE.CylinderGeometry(b.r, b.r * 1.1, 1.1, 24), new THREE.MeshStandardMaterial({ color: th.wall, roughness: 0.4 }));
      const ring = new THREE.Mesh(new THREE.TorusGeometry(b.r, 0.16, 10, 28), new THREE.MeshStandardMaterial({ color: th.accent, emissive: th.accent, emissiveIntensity: 0.4 }));
      ring.rotation.x = Math.PI / 2; ring.position.y = 0.75; post.position.y = 0.55; post.castShadow = true; g.add(post, ring); g.position.set(b.x, base, b.z); this.world.add(g);
      this.bumperMeshes.push({ b, g, ring, kick: 0 });
    }
    const gemGeo = new THREE.OctahedronGeometry(0.55), gemMat = new THREE.MeshStandardMaterial({ color: 0x5ff0ff, emissive: 0x1aa0c0, emissiveIntensity: 0.7, roughness: 0.2, metalness: 0.3 });
    for (const gm of level.gems) { const m = new THREE.Mesh(gemGeo, gemMat); m.position.set(gm.x, gm.y, gm.z); m.castShadow = true; this.world.add(m); this.gemMeshes.push({ gm, m }); }
    // the goal: a gate of two kit banners and a glowing ring on the floor
    const G = level.goal, gy = level.level(G.i, G.j);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(1.5, 0.18, 10, 36), new THREE.MeshStandardMaterial({ color: th.accent, emissive: th.accent, emissiveIntensity: 0.9 }));
    ring.rotation.x = Math.PI / 2; ring.position.set(G.x, gy + 0.1, G.z); this.world.add(ring); this.goalRing = ring;
    for (const s of [-1, 1]) { const bn = A.model('banner-high', { height: 4 }); bn.position.set(G.x + s * 1.8, gy, G.z); this.world.add(bn); }
    const arch = new THREE.Mesh(new THREE.BoxGeometry(3.8, 0.4, 0.3), new THREE.MeshStandardMaterial({ map: checkerTex(0x111111, 0xffffff), roughness: 0.5 })); arch.position.set(G.x, gy + 4, G.z); this.world.add(arch);
    // support columns under the course, dropping into the clouds
    const corners = [];
    for (let j = 0; j < level.h; j += 3) for (let i = 0; i < level.w; i += 3) if (level.at(i, j) !== '.' && level.at(i, j) !== '/') corners.push([i, j]);
    for (const [i, j] of corners) {
      const base = level.level(i, j) - 1.4;
      for (let k = 0; k < 7; k++) { const seg = A.model(k === 0 ? 'support-color-four-top' : 'support-color-four-middle', { height: 2 }); seg.scale.multiplyScalar(1.6); seg.position.set(i * T, base - (k + 1) * 3.1, j * T); if (k === 0) seg.rotation.x = Math.PI; this.world.add(seg); }
    }
    // spinning kit fans either side of the goal gate
    for (const sd of [-1, 1]) {
      const f = A.model('fan-standing-four', { height: 1.6 }); f.position.set(G.x + sd * (T / 2 - 0.3), gy, G.z - T / 2 + 0.3); this.world.add(f);
      f.traverse((o) => { if (o.name === 'fan') this.fans.push(o); });
    }
  }

  update(dt, m, tilt) {
    this.t += dt; const T0 = this.t;
    // tilt the world about the marble (visual only: the physics already used the tilt)
    this.pivot.position.set(m.x, m.y, m.z); this.world.position.set(-m.x, -m.y, -m.z);
    this.pivot.rotation.set(tilt.z * 0.9, 0, -tilt.x * 0.9);
    this.ball.position.set(m.x, m.y, m.z);
    const sp = Math.hypot(m.vx, m.vz); if (sp > 1e-3) { const ax = new THREE.Vector3(m.vz, 0, -m.vx).normalize(); this.ball.rotateOnWorldAxis(ax, sp * dt / BALL.r); }
    const fy = this.level.floorAt(m.x, m.z); this.shadow.visible = fy !== null && m.y - fy < 8;
    if (fy !== null) { this.shadow.position.set(m.x, fy + 0.03, m.z); this.shadow.material.opacity = 0.3 * Math.max(0, 1 - (m.y - fy - BALL.r) / 6); }
    for (const c of this.convTex) c.tx.offset.y = (c.tx.offset.y - dt * 0.8) % 1;
    for (const bm of this.bumperMeshes) { bm.kick = Math.max(0, bm.kick - dt * 3); const s = 1 + bm.kick * 0.35; bm.g.scale.set(s, 1, s); bm.ring.material.emissiveIntensity = 0.4 + bm.kick * 2; }
    for (const g of this.gemMeshes) { g.m.visible = !g.gm.got; g.m.rotation.y += dt * 2; g.m.position.y = g.gm.y + Math.sin(T0 * 3 + g.gm.x) * 0.15; }
    if (this.goalRing) { this.goalRing.material.emissiveIntensity = 0.7 + Math.sin(T0 * 4) * 0.3; this.goalRing.scale.setScalar(1 + Math.sin(T0 * 3) * 0.05); }
    for (const f of this.fans) f.rotation.z += dt * 6;
    for (const c of this.clouds.children) { c.position.x += dt * 1.5; if (c.position.x > 200) c.position.x = -200; }
  }
  bump(b) { const bm = this.bumperMeshes.find((x) => x.b === b); if (bm) bm.kick = 1; }
}
