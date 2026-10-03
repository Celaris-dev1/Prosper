// Structures on a 2-unit grid: walls and the campfire block movement, traps hurt zombies that step on them, the tent is
// the camp's heart. All have hit points; zombies chew through whatever is in their way.
import * as THREE from 'three';
import { CELL, CAMP, SIZE } from '../world_system/World.js';

export const KINDS = {
  wall: { name: 'Wall', key: '1', cost: { wood: 4 }, hp: 120, blocks: true, model: 'fence-fortified', scale: 4.4 },
  campfire: { name: 'Campfire', key: '2', cost: { wood: 6, stone: 3 }, hp: 80, blocks: true, model: 'campfire-pit', scale: 6, heal: 3, light: true },
  trap: { name: 'Spike trap', key: '3', cost: { wood: 3, stone: 2 }, hp: 40, blocks: false, model: 'metal-panel-screws-narrow', scale: 3.4, dps: 28 },
};
export const SHARPEN = { cost: 8, max: 3 };                         // stone per level; each level adds 25% axe damage

export const canAfford = (res, cost) => Object.entries(cost).every(([k, v]) => (res[k] || 0) >= v);
export const pay = (res, cost) => { for (const [k, v] of Object.entries(cost)) res[k] -= v; };
export const refund = (res, cost) => { for (const [k, v] of Object.entries(cost)) res[k] = (res[k] || 0) + Math.floor(v / 2); };

export class Base {
  constructor(game) {
    this.game = game; this.group = new THREE.Group(); this.group.name = 'base'; game.scene.add(this.group);
    this.cells = new Map(); this.list = []; this.events = [];
    this.heart = this._add('heart', Math.floor(CAMP.x / CELL), Math.floor(CAMP.z / CELL), { hp: 900, blocks: true, model: null });
    this.heart.obj = new THREE.Object3D(); this.heart.obj.position.set((this.heart.gx + 0.5) * CELL, 0, (this.heart.gz + 0.5) * CELL);
    this.heart.obj.userData.body = true; this.heart.obj.name = 'camp-heart'; this.group.add(this.heart.obj);
    this.heart.x = this.heart.obj.position.x; this.heart.z = this.heart.obj.position.z;
  }
  _add(kind, gx, gz, def) {
    const s = { kind, gx, gz, x: (gx + 0.5) * CELL, z: (gz + 0.5) * CELL, hp: def.hp, max: def.hp, blocks: def.blocks, def, t: 0, dead: false };
    this.cells.set(gx + ',' + gz, s); this.list.push(s); return s;
  }
  at(gx, gz) { return this.cells.get(gx + ',' + gz) || null; }
  inside(gx, gz) { return gx > 0 && gz > 0 && gx < SIZE / CELL - 1 && gz < SIZE / CELL - 1; }
  place(kind, gx, gz) {
    const d = KINDS[kind], s = this._add(kind, gx, gz, d);
    s.obj = this.game.assets.model(d.model, { scale: d.scale }); s.obj.position.set(s.x, 0, s.z); s.obj.rotation.y = ((gx * 7 + gz * 13) % 4) * Math.PI / 2 * (kind === 'wall' ? 0 : 1);
    if (kind === 'campfire') { s.light = new THREE.PointLight(0xff9a40, 26, 14, 1.5); s.light.position.set(s.x, 2, s.z); this.group.add(s.light); }
    this.group.add(s.obj); this.events.push(['place', s]); return s;
  }
  remove(s) { this.cells.delete(s.gx + ',' + s.gz); this.list = this.list.filter((x) => x !== s); if (s.obj && s !== this.heart) this.group.remove(s.obj); if (s.light) this.group.remove(s.light); s.dead = true; }
  damage(s, dmg) {
    if (s.dead) return false; s.hp -= dmg; s.flash = 0.15;
    if (s.hp <= 0) { if (s === this.heart) { this.events.push(['heart-down', s]); s.hp = 0; return true; } this.remove(s); this.events.push(['destroyed', s]); return true; }
    return false;
  }
  // can the cell in front of (x, z) take a structure?
  canPlace(gx, gz, avoid = []) {
    if (!this.inside(gx, gz) || this.at(gx, gz)) return false;
    return !avoid.some((a) => Math.floor(a.x / CELL) === gx && Math.floor(a.z / CELL) === gz);
  }
  blocked(x, z, r = 0.45) {
    for (const [dx, dz] of [[-r, -r], [r, -r], [-r, r], [r, r]]) { const s = this.at(Math.floor((x + dx) / CELL), Math.floor((z + dz) / CELL)); if (s && s.blocks) return s; }
    return null;
  }
  update(dt, t, day = false) {
    if (day && this.heart.hp < this.heart.max) this.heart.hp = Math.min(this.heart.max, this.heart.hp + 10 * dt);     // the camp mends itself by day
    for (const s of this.list) {
      if (s.flash > 0) s.flash = Math.max(0, s.flash - dt);
      if (s.light) s.light.intensity = 24 + Math.sin(t * 11 + s.gx) * 3 + Math.sin(t * 27 + s.gz) * 1.5;
    }
  }
  clear() { for (const s of [...this.list]) if (s !== this.heart) this.remove(s); this.heart.hp = this.heart.max; }
  dispose() { this.game.scene.remove(this.group); }
}
