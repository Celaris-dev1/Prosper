// Builds a level from LevelData: platforms from the Kenney block kit, collision boxes, moving platforms,
// coins, hazards, springs, checkpoints, the goal flag, scenery and a kill plane. update(dt) animates it all.
import * as THREE from 'three';
import { StaticWorld, AABB, rng } from '../runtime/index.js';
import { layout } from './LevelData.js';

const BLOCK = { grass: 'block-grass-large', snow: 'block-snow-large' };
const BLOCK_LOW = { grass: 'block-grass-low-large', snow: 'block-snow-low-large' };

export class Level {
  constructor(game, def, index) {
    this.game = game; this.def = def; this.index = index; this.scene = game.scene;
    this.group = new THREE.Group(); this.group.name = 'level'; this.scene.add(this.group);
    this.world = new StaticWorld(4);
    this.platforms = layout(def);
    this.movers = []; this.coins = []; this.hazards = []; this.springs = []; this.checkpoints = []; this.goal = null;
    this.t = 0; this.rand = rng(11 + index);
    for (const p of this.platforms) this._platform(p);
    this._scenery();
    this.killY = Math.min(...this.platforms.map((p) => p.y)) - 9;
    this.spawn = new THREE.Vector3(0, 0.05, 0);
    this.respawn = this.spawn.clone();
    this.totalCoins = this.coins.length;
  }

  _model(name, h) { const m = this.game.assets.model(name, { height: h }); this.group.add(m); return m; }

  _platform(p) {
    const a = this.game.assets, th = p.kind;
    // tile the top face with 2x2-unit blocks; the box below is what the hero collides with
    const cx = Math.round(p.w / 2), cz = Math.round(p.d / 2);
    const holder = new THREE.Group(); holder.position.set(p.x, p.y, p.z); this.group.add(holder);
    for (let i = 0; i < cx; i++) for (let j = 0; j < cz; j++) {
      const b = a.model(BLOCK[th] || BLOCK.grass, { length: 2.08, shadows: true });
      // scale uniformly so a block is 2 wide; its height follows (about 1.0 -> 1.0)
      b.position.set((i - (cx - 1) / 2) * 2, -1, (j - (cz - 1) / 2) * 2);
      holder.add(b);
    }
    p.holder = holder;
    const box = new AABB(new THREE.Vector3(p.x - p.w / 2, p.y - 1, p.z - p.d / 2), new THREE.Vector3(p.x + p.w / 2, p.y, p.z + p.d / 2));
    p.box = box;
    if (p.moving) this.movers.push({ p, base: new THREE.Vector3(p.x, p.y, p.z), prev: new THREE.Vector3(p.x, p.y, p.z), delta: new THREE.Vector3(), phase: p.i * 0.9 });
    else this.world.add(box);
    // items sit on the top face
    const top = p.y;
    if (p.coins) for (let k = 0; k < p.coins; k++) this._coin(p, k, top);
    if (p.spring) this._spring(p, top);
    if (p.hazard) this._hazard(p, top);
    if (p.checkpoint) this._flag(p, top, false);
    if (p.goal) this._flag(p, top, true);
    if (p.i === 0) { this.spawn = new THREE.Vector3(p.x, p.y + 0.05, p.z + p.d * 0.25); }
  }

  _coin(p, k, top) {
    const gold = this.game.assets.model(k % 5 === 4 ? 'coin-silver' : 'coin-gold', { height: 0.55 });
    const ang = (k / Math.max(1, p.coins)) * Math.PI * 2, r = Math.min(p.w, p.d) * 0.28;
    const x = p.coins === 1 ? p.x : p.x + Math.cos(ang) * r, z = p.coins === 1 ? p.z : p.z + Math.sin(ang) * r;
    gold.position.set(x, top + 0.55, z); gold.userData.body = false; this.group.add(gold);
    this.coins.push({ obj: gold, p, taken: false, base: top + 0.55, offset: this.rand() * 6 });
  }

  _spring(p, top) {
    const m = this._model('spring', 0.5); m.position.set(p.x + p.w * 0.25, top, p.z);
    this.springs.push({ obj: m, p, x: m.position.x, z: m.position.z, squash: 0 });
  }

  _hazard(p, top) {
    const kind = p.hazard;
    if (kind === 'spikes') {
      for (let k = 0; k < 3; k++) { const m = this._model('trap-spikes', 0.4); m.position.set(p.x + (k - 1) * 0.9, top, p.z - p.d * 0.1); this.hazards.push({ obj: m, kind, p, x: m.position.x, z: m.position.z, r: 0.42, y: top }); }
    } else if (kind === 'spikeblock') {
      const m = this._model('spike-block', 0.9); m.position.set(p.x, top, p.z); this.hazards.push({ obj: m, kind, p, x: p.x, z: p.z, r: 0.55, y: top, h: 0.9 });
    } else if (kind === 'saw') {
      const m = this._model('saw', 0.8); m.position.set(p.x, top + 0.45, p.z); m.userData.spin = true;
      this.hazards.push({ obj: m, kind, p, x: p.x, z: p.z, r: 0.5, y: top, h: 0.9, sweep: Math.min(p.w, p.d) * 0.4, phase: this.rand() * 6 });
    }
  }

  _flag(p, top, goal) {
    const m = this._model('flag', goal ? 1.8 : 1.2); m.position.set(p.x + p.w * 0.3, top, p.z - p.d * 0.2);
    if (goal) { this.goal = { obj: m, x: m.position.x, z: m.position.z, y: top, p }; }
    else this.checkpoints.push({ obj: m, x: m.position.x, z: m.position.z, y: top, p, on: false });
  }

  _scenery() {
    const r = this.rand, A = this.game.assets;
    const xs = this.platforms.map((p) => p.x), zs = this.platforms.map((p) => p.z), ys = this.platforms.map((p) => p.y);
    const cx = (Math.min(...xs) + Math.max(...xs)) / 2, cz = (Math.min(...zs) + Math.max(...zs)) / 2, span = Math.max(40, Math.max(...zs) * -1);
    // sea far below: the kill plane made visible
    const sea = new THREE.Mesh(new THREE.PlaneGeometry(900, 900), new THREE.MeshStandardMaterial({ color: this.def.theme === 'snow' ? 0x9bc2e6 : 0x3d8fd1, roughness: 0.35, metalness: 0.1, transparent: true, opacity: 0.92 }));
    sea.rotation.x = -Math.PI / 2; sea.position.y = Math.min(...ys) - 8.5; this.group.add(sea); this.sea = sea;
    // distant floating islands for depth: a grass cap over a tapering rock root, one or two trees on each
    const snow = this.def.theme === 'snow';
    const capMat = new THREE.MeshStandardMaterial({ color: snow ? 0xdde6f0 : 0x6f9f5a, roughness: 0.95, flatShading: true });
    const rootMat = new THREE.MeshStandardMaterial({ color: snow ? 0x7d8796 : 0x8a5a3a, roughness: 1, flatShading: true });
    for (let i = 0; i < 18; i++) {
      const p = this.platforms[Math.floor(r() * this.platforms.length)];
      const side = r() > 0.5 ? 1 : -1, dist = 10 + r() * 16, rad = 1.4 + r() * 1.4;
      const isle = new THREE.Group();
      const cap = new THREE.Mesh(new THREE.CylinderGeometry(rad, rad * 0.92, 0.5, 9), capMat);
      const root = new THREE.Mesh(new THREE.ConeGeometry(rad * 0.9, rad * 2.2, 8), rootMat);
      root.rotation.x = Math.PI; root.position.y = -0.25 - rad * 1.1; cap.receiveShadow = true;
      isle.add(cap, root);
      for (let k = 0, n = r() > 0.6 ? 2 : 1; k < n; k++) {
        const name = snow ? (r() > 0.5 ? 'tree-pine-snow' : 'tree-snow') : (r() > 0.5 ? 'tree-pine' : 'tree');
        const t = A.model(name, { height: 2.2 + r() * 2.2 });
        t.position.set((r() - 0.5) * rad * 0.9, 0.25, (r() - 0.5) * rad * 0.9); isle.add(t);
      }
      isle.position.set(p.x + side * (p.w / 2 + dist), p.y - 5 - r() * 9, p.z + (r() - 0.5) * 14);
      isle.rotation.y = r() * 6.28; this.group.add(isle);
    }
    for (let i = 0; i < 14; i++) {
      const c = new THREE.Mesh(new THREE.SphereGeometry(2 + r() * 3, 10, 8), new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, transparent: true, opacity: 0.85 }));
      c.scale.set(2.2, 0.7, 1.2); c.position.set(cx + (r() - 0.5) * 120, Math.max(...ys) + 12 + r() * 14, cz + (r() - 0.5) * 140); this.group.add(c);
    }
    // decoration on platforms
    for (const p of this.platforms) {
      if (p.i === 0 || p.moving || p.goal) continue;
      for (let k = 0; k < 3; k++) if (r() > 0.25) { const n = A.model(r() > 0.35 ? 'flowers' : 'rocks', { height: 0.3 + r() * 0.2 }); n.position.set(p.x + (r() - 0.5) * (p.w - 0.8), p.y, p.z + (r() - 0.5) * (p.d - 0.8)); n.rotation.y = r() * 6; this.group.add(n); }
    }
  }

  // ── per-frame ───────────────────────────────────────────────────────────
  update(dt) {
    this.t += dt;
    for (const m of this.movers) {
      const { p, base, prev } = m, s = p.moving, ph = this.t * s.speed + m.phase, o = Math.sin(ph) * s.range;
      prev.set(p.x, p.y, p.z);
      p.x = base.x + (s.axis === 'x' ? o : 0); p.y = base.y + (s.axis === 'y' ? o : 0); p.z = base.z + (s.axis === 'z' ? o : 0);
      m.delta.set(p.x - prev.x, p.y - prev.y, p.z - prev.z);
      p.holder.position.set(p.x, p.y, p.z);
      p.box.min.set(p.x - p.w / 2, p.y - 1, p.z - p.d / 2); p.box.max.set(p.x + p.w / 2, p.y, p.z + p.d / 2);
      // anything riding on it (coins/hazards/springs placed on this platform) follows
      for (const c of this.coins) if (c.p === p) { c.obj.position.x += m.delta.x; c.obj.position.z += m.delta.z; c.base += m.delta.y; }
      for (const h of this.hazards) if (h.p === p) { h.obj.position.x += m.delta.x; h.obj.position.z += m.delta.z; h.obj.position.y += m.delta.y; h.x += m.delta.x; h.z += m.delta.z; h.y += m.delta.y; }
      for (const sp of this.springs) if (sp.p === p) { sp.obj.position.x += m.delta.x; sp.obj.position.z += m.delta.z; sp.obj.position.y += m.delta.y; sp.x += m.delta.x; sp.z += m.delta.z; }
    }
    for (const c of this.coins) if (!c.taken) { c.obj.rotation.y += dt * 3; c.obj.position.y = c.base + Math.sin(this.t * 3 + c.offset) * 0.07; }
    for (const h of this.hazards) {
      if (h.obj.userData.spin) h.obj.rotation.z -= dt * 9;
      if (h.kind === 'saw') { const s = Math.sin(this.t * 1.4 + h.phase) * h.sweep; h.obj.position.x = h.p.x + s; h.x = h.obj.position.x; }
    }
    for (const sp of this.springs) { sp.squash = Math.max(0, sp.squash - dt * 4); sp.obj.scale.y = 1 - sp.squash * 0.5; }
    if (this.goal) this.goal.obj.rotation.y = Math.sin(this.t * 2) * 0.2;
    this.sea.position.x = this.platforms[0].x; this.sea.position.z = this.platforms[this.platforms.length >> 1].z;
  }

  // ground the hero stands on at (x, z): static boxes plus moving platforms (returns { y, mover } or null)
  groundAt(x, z, fromY, step) {
    let y = this.world.groundAt(x, z, fromY, step), mover = null;
    for (const m of this.movers) {
      const b = m.p.box;
      if (x >= b.min.x && x <= b.max.x && z >= b.min.z && z <= b.max.z && b.max.y <= fromY + step && b.max.y > y) { y = b.max.y; mover = m; }
    }
    return { y, mover };
  }

  dispose() { this.scene.remove(this.group); this.group.traverse((o) => { if (o.isMesh) { o.geometry && o.geometry.dispose && 0; } }); }
}
