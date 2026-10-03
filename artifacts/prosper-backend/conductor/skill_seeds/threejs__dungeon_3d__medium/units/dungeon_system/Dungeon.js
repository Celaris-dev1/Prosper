// Builds one floor from generator output: instanced floors, walls, columns and props (a handful of draw calls),
// chests, keys, potions, coins, traps and the exit gate, plus grid queries for collision and AI.
import * as THREE from 'three';
import { rng } from '../runtime/index.js';
import { TILE, distanceField } from './Gen.js';

export const S = 2;                                  // world units per grid cell (kit models are 1 unit per cell)

export class Dungeon {
  constructor(game, data) {
    this.game = game; this.data = data; this.cells = data.cells; this.w = data.w; this.h = data.h;
    this.group = new THREE.Group(); this.group.name = 'dungeon'; game.scene.add(this.group);
    this.R = rng(data.seed * 31 + data.floor);
    this.items = []; this.chests = []; this.traps = []; this.gate = null; this.torches = [];
    this.revealed = Array.from({ length: this.h }, () => new Uint8Array(this.w));
    this._build();
  }

  // ── grid <-> world ───────────────────────────────────────────────────────
  cell(x, z) { return [Math.floor(x / S), Math.floor(z / S)]; }
  centre(cx, cy, out = new THREE.Vector3()) { return out.set((cx + 0.5) * S, 0, (cy + 0.5) * S); }
  isFloor(cx, cy) { return cx >= 0 && cy >= 0 && cx < this.w && cy < this.h && this.cells[cy][cx] === TILE.FLOOR; }
  // A circle of radius r at world (x, z) overlapping a wall cell
  blocked(x, z, r = 0.45) {
    for (const [dx, dz] of [[-r, -r], [r, -r], [-r, r], [r, r]]) { const [cx, cy] = this.cell(x + dx, z + dz); if (!this.isFloor(cx, cy)) return true; }
    return false;
  }
  // straight line between two world points free of walls (sampled each half cell)
  los(a, b) {
    const n = Math.ceil(Math.hypot(b.x - a.x, b.z - a.z) / (S * 0.5));
    for (let i = 1; i < n; i++) { const t = i / n, [cx, cy] = this.cell(a.x + (b.x - a.x) * t, a.z + (b.z - a.z) * t); if (!this.isFloor(cx, cy)) return false; }
    return true;
  }
  flowFrom(x, z) { const [cx, cy] = this.cell(x, z); return distanceField(this.cells, cx, cy); }

  // ── construction ─────────────────────────────────────────────────────────
  _build() {
    const A = this.game.assets, T = [], W = [], D = [], C = [], P = { barrel: [], pot: [], rocks: [], stones: [] };
    const R = this.R;
    for (let cy = 0; cy < this.h; cy++) for (let cx = 0; cx < this.w; cx++) {
      const x = (cx + 0.5) * S, z = (cy + 0.5) * S;
      if (this.cells[cy][cx]) { (R() > 0.82 ? D : T).push({ x, y: 0, z, ry: Math.floor(R() * 4) * Math.PI / 2 }); }
      else if (this._nearFloor(cx, cy)) W.push({ x, y: 0, z, ry: 0 });
    }
    this.group.add(A.batch('floor', T, { scale: S, shadows: false }), A.batch('floor-detail', D, { scale: S, shadows: false }), A.batch('wall', W, { scale: S }));
    // columns at the corners of rooms; props along the walls of rooms
    for (const r of this.data.rooms) {
      for (const [cx, cy] of [[r.x, r.y], [r.x + r.w - 1, r.y], [r.x, r.y + r.h - 1], [r.x + r.w - 1, r.y + r.h - 1]]) if (R() > 0.35) C.push({ x: (cx + 0.5) * S, y: 0, z: (cy + 0.5) * S });
      for (let i = 0; i < 3; i++) {
        const cx = r.x + Math.floor(R() * r.w), cy = r.y + (R() > 0.5 ? 0 : r.h - 1), kind = ['barrel', 'pot', 'rocks', 'stones'][Math.floor(R() * 4)];
        if (!(cx === this.data.start.cx && cy === this.data.start.cy)) P[kind].push({ x: (cx + 0.5) * S + (R() - 0.5) * 0.5, y: 0, z: (cy + 0.5) * S, ry: R() * 6 });
      }
    }
    this.group.add(A.batch('column', C, { scale: S }));
    for (const k of Object.keys(P)) if (P[k].length) this.group.add(A.batch(k, P[k], { scale: S }));
    // pickups and fixtures
    const place = (name, p, h = 0, scale = S) => { const m = A.model(name, { scale }); this.centre(p.x, p.y, m.position); m.position.y = h; this.group.add(m); return m; };
    for (const p of this.data.spawns.chests) { const m = place('chest', p); m.rotation.y = R() * 6; this.chests.push({ obj: m, x: m.position.x, z: m.position.z, open: false, anim: A.animator(m) }); }
    for (const p of this.data.spawns.potions) { const m = place('potion', p, 0.15); this.items.push({ kind: 'potion', obj: m, x: m.position.x, z: m.position.z, taken: false, base: 0.15 }); }
    for (const p of this.data.spawns.coins) { const m = place('coin', p, 0.45, S * 0.8); this.items.push({ kind: 'coin', obj: m, x: m.position.x, z: m.position.z, taken: false, base: 0.45 }); }
    for (const p of this.data.spawns.traps) { const m = place('trap', p); this.traps.push({ obj: m, x: m.position.x, z: m.position.z, t: R() * 3, anim: A.animator(m), active: false }); }
    const kr = this.data.keyRoom, key = place('key', { x: kr.cx, y: kr.cy }, 0.7, S * 1.2);
    this.items.push({ kind: 'key', obj: key, x: key.position.x, z: key.position.z, taken: false, base: 0.7 });
    const ex = this.data.exit, g = place('gate', { x: ex.cx, y: ex.y - 1 + 0 }, 0, S * 1.2);
    g.position.set((ex.cx + 0.5) * S, 0, (ex.cy + 0.5) * S);
    this.gate = { obj: g, x: g.position.x, z: g.position.z, open: false, anim: A.animator(g) };
    // lighting: warm torches in each room on top of a dim ambient
    this.group.add(new THREE.HemisphereLight(0x8a93c8, 0x3a2a30, 1.7));
    for (const r of this.data.rooms) {
      const l = new THREE.PointLight(0xffb060, 30, S * 12, 1.4); l.position.set((r.cx + 0.5) * S, 3.2, (r.cy + 0.5) * S); l.userData.shadow = false; l.userData.flicker = Math.random() * 6; this.group.add(l); this.torches.push(l);
    }
  }

  _nearFloor(cx, cy) {
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) if (this.isFloor(cx + dx, cy + dy)) return true;
    return false;
  }

  reveal(x, z, radius = 6) {
    const [cx, cy] = this.cell(x, z);
    for (let dy = -radius; dy <= radius; dy++) for (let dx = -radius; dx <= radius; dx++) {
      const nx = cx + dx, ny = cy + dy;
      if (nx >= 0 && ny >= 0 && nx < this.w && ny < this.h && dx * dx + dy * dy <= radius * radius) this.revealed[ny][nx] = 1;
    }
  }

  openGate() { if (this.gate.open) return; this.gate.open = true; this.gate.anim.play('open', { loop: false }) || (this.gate.obj.rotation.y += 1.4); }

  update(dt, t) {
    for (const i of this.items) if (!i.taken) { i.obj.rotation.y += dt * 2; i.obj.position.y = i.base + Math.sin(t * 3 + i.x) * 0.06; }
    for (const l of this.torches) l.intensity = 28 + Math.sin(t * 9 + l.userData.flicker) * 4 + Math.sin(t * 23 + l.userData.flicker * 3) * 2;
    for (const tr of this.traps) { tr.t += dt; const on = (tr.t % 3) > 1.6; if (on !== tr.active) { tr.active = on; tr.anim.play(on ? 'show' : 'hide', { loop: false }); } tr.anim.update(dt); }
    for (const c of this.chests) c.anim.update(dt);
    this.gate.anim.update(dt);
  }

  dispose() { this.game.scene.remove(this.group); }
}
