// Small collision and movement helpers: enough for arenas, platforms and tracks without a physics engine.
import * as THREE from 'three';

export class AABB {
  constructor(min, max) { this.min = min; this.max = max; }
  static fromMesh(m) { const b = new THREE.Box3().setFromObject(m); return new AABB(b.min.clone(), b.max.clone()); }
  contains(p) { return p.x >= this.min.x && p.x <= this.max.x && p.y >= this.min.y && p.y <= this.max.y && p.z >= this.min.z && p.z <= this.max.z; }
}

// Spatial hash of static boxes for fast broad-phase queries.
export class StaticWorld {
  constructor(cell = 8) { this.cell = cell; this.boxes = []; this.grid = new Map(); }
  add(box) {
    this.boxes.push(box);
    const c = this.cell;
    for (let x = Math.floor(box.min.x / c); x <= Math.floor(box.max.x / c); x++)
      for (let z = Math.floor(box.min.z / c); z <= Math.floor(box.max.z / c); z++) {
        const k = x + ',' + z; (this.grid.get(k) || this.grid.set(k, []).get(k)).push(box);
      }
    return box;
  }
  near(x, z, r = 1) {
    const c = this.cell, out = new Set();
    for (let i = Math.floor((x - r) / c); i <= Math.floor((x + r) / c); i++)
      for (let j = Math.floor((z - r) / c); j <= Math.floor((z + r) / c); j++) (this.grid.get(i + ',' + j) || []).forEach((b) => out.add(b));
    return out;
  }
  // Highest surface under (x, z) at or below `fromY + step` (so characters step up small ledges), or -Infinity.
  groundAt(x, z, fromY, step = 0.6) {
    let best = -Infinity;
    for (const b of this.near(x, z, 0.01)) if (x >= b.min.x && x <= b.max.x && z >= b.min.z && z <= b.max.z && b.max.y <= fromY + step && b.max.y > best) best = b.max.y;
    return best;
  }
}

// Kinematic capsule-ish mover: slides along walls (axis-separated), gravity, ground snap, jump.
export class Mover {
  constructor({ radius = 0.45, height = 1.8, gravity = 28, step = 0.55, world = null } = {}) {
    Object.assign(this, { radius, height, gravity, step, world });
    this.pos = new THREE.Vector3(); this.vel = new THREE.Vector3(); this.onGround = false; this.floorY = 0; this.bounds = null;
    this.coyote = 0; this.buffer = 0;
  }
  // Wall hit test for a body at (x, y) against boxes whose top is above the step height
  _blocked(x, z) {
    if (!this.world) return false;
    for (const b of this.world.near(x, z, this.radius + 0.1)) {
      if (b.max.y - this.pos.y <= this.step) continue;            // a ledge we can step onto is not a wall
      if (b.min.y > this.pos.y + this.height) continue;           // overhead
      if (x + this.radius > b.min.x && x - this.radius < b.max.x && z + this.radius > b.min.z && z - this.radius < b.max.z) return true;
    }
    return false;
  }
  jump(speed = 11) { this.buffer = 0.12; this._jumpSpeed = speed; }
  update(dt, wish, speed) {
    this.coyote = this.onGround ? 0.1 : Math.max(0, this.coyote - dt);
    this.buffer = Math.max(0, this.buffer - dt);
    this.vel.x = wish.x * speed; this.vel.z = wish.z * speed;
    let nx = this.pos.x + this.vel.x * dt, nz = this.pos.z + this.vel.z * dt;
    if (!this._blocked(nx, this.pos.z)) this.pos.x = nx;
    if (!this._blocked(this.pos.x, nz)) this.pos.z = nz;
    if (this.buffer > 0 && this.coyote > 0) { this.vel.y = this._jumpSpeed || 11; this.onGround = false; this.coyote = 0; this.buffer = 0; }
    this.vel.y -= this.gravity * dt;
    this.pos.y += this.vel.y * dt;
    const g = this.world ? Math.max(this.floorY, this.world.groundAt(this.pos.x, this.pos.z, this.pos.y, this.step)) : this.floorY;
    if (this.pos.y <= g && this.vel.y <= 0) { this.pos.y = g; this.vel.y = 0; this.onGround = true; } else this.onGround = false;
    if (this.bounds) { this.pos.x = Math.max(-this.bounds, Math.min(this.bounds, this.pos.x)); this.pos.z = Math.max(-this.bounds, Math.min(this.bounds, this.pos.z)); }
    return this.pos;
  }
}

// Circle-vs-circle overlap (enemies, pickups, projectiles) on the XZ plane.
export const hitXZ = (a, ar, b, br) => (a.x - b.x) ** 2 + (a.z - b.z) ** 2 <= (ar + br) ** 2;

// Pool of reusable objects so bullets/particles do not allocate every frame.
export class Pool {
  constructor(make, reset = () => {}) { this.make = make; this.reset = reset; this.free = []; this.live = new Set(); }
  get() { const o = this.free.pop() || this.make(); this.reset(o); this.live.add(o); return o; }
  release(o) { if (this.live.delete(o)) this.free.push(o); }
}
