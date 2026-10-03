// Towers, projectiles and the economy rules (cost, upgrade, sell). Targeting: the enemy furthest along the path
// inside range. Arrow towers fire fast single shots, cannons deal splash, frost towers slow.
import * as THREE from 'three';
import { CELL } from '../path_system/Maps.js';
import { GROUND_Y } from '../path_system/Board.js';

export const TOWERS = {
  arrow: { name: 'Arrow Tower', key: '1', cost: 50, damage: 9, range: 5.4, rate: 0.45, speed: 18, models: ['tower-round-build-a', 'tower-round-build-d', 'tower-round-build-f'], ammo: 'weapon-ammo-arrow', sound: 'shoot', info: 'fast, single target' },
  cannon: { name: 'Cannon', key: '2', cost: 90, damage: 28, range: 4.7, rate: 1.5, speed: 11, splash: 1.9, models: ['tower-square-build-a', 'tower-square-build-d', 'tower-square-build-f'], ammo: 'weapon-ammo-boulder', sound: 'boom', info: 'splash damage' },
  frost: { name: 'Frost Tower', key: '3', cost: 70, damage: 3, range: 4.6, rate: 0.8, speed: 15, slow: 0.45, slowTime: 2.2, models: ['tower-round-build-c', 'tower-round-build-e', 'tower-round-build-b'], tint: 0x9fe4ff, ammo: null, sound: 'laser', info: 'slows enemies' },
};
export const MAX_LEVEL = 3;
export const SELL_RATE = 0.7;

export const statsOf = (type, level) => {
  const d = TOWERS[type], k = level - 1;
  return { damage: d.damage * (1 + 0.5 * k), range: d.range * (1 + 0.08 * k), rate: d.rate * (1 - 0.12 * k), splash: d.splash ? d.splash * (1 + 0.1 * k) : 0, slow: d.slow || 0, slowTime: d.slowTime || 0 };
};
export const upgradeCost = (type, level) => (level >= MAX_LEVEL ? Infinity : Math.round(TOWERS[type].cost * 0.8 * level));

export class Tower {
  constructor(game, type, gx, gy, board) {
    Object.assign(this, { game, type, gx, gy, level: 1, cd: 0.3, invested: TOWERS[type].cost, aim: 0, recoil: 0 });
    this.pos = board.centre(gx, gy);
    this.object = new THREE.Group(); this.object.name = 'tower-' + type; this.object.position.copy(this.pos);
    this._model();
  }
  _model() {
    if (this.model) this.object.remove(this.model);
    const d = TOWERS[this.type];
    this.model = this.game.assets.model(d.models[this.level - 1], { scale: CELL * 0.95, tint: d.tint }); this.model.rotation.y = this.aim;
    this.object.add(this.model);
  }
  get stats() { return statsOf(this.type, this.level); }
  get sellValue() { return Math.floor(this.invested * SELL_RATE); }
  upgrade() { this.level++; this._model(); }
}

export class TowerSystem {
  constructor(game, board) {
    Object.assign(this, { game, board });
    this.towers = []; this.shots = []; this.events = [];
    this._ammo = new THREE.SphereGeometry(0.22, 10, 8); this._iceMat = new THREE.MeshStandardMaterial({ color: 0x9fe4ff, emissive: 0x2a8fd0, emissiveIntensity: 1.2 });
  }
  place(type, gx, gy) {
    const t = new Tower(this.game, type, gx, gy, this.board);
    this.board.occupied.set(gx + ',' + gy, t); this.towers.push(t); this.game.scene.add(t.object); this.events.push(['build', t]); return t;
  }
  upgrade(t) { t.invested += upgradeCost(t.type, t.level); t.upgrade(); this.events.push(['upgrade', t]); }
  sell(t) { this.board.occupied.delete(t.gx + ',' + t.gy); this.towers = this.towers.filter((x) => x !== t); this.game.scene.remove(t.object); this.events.push(['sell', t]); }
  clear() { for (const t of this.towers) this.game.scene.remove(t.object); for (const s of this.shots) this.game.scene.remove(s.obj); this.towers = []; this.shots = []; this.board.occupied.clear(); }

  update(dt, enemies) {
    this._enemies = enemies;
    for (const t of this.towers) {
      t.cd -= dt; t.recoil = Math.max(0, t.recoil - dt * 4);
      const st = t.stats; let best = null;
      for (const e of enemies) { if (e.dead) continue; if (Math.hypot(e.pos.x - t.pos.x, e.pos.z - t.pos.z) <= st.range && (!best || e.dist > best.dist)) best = e; }
      if (best) {
        const want = Math.atan2(best.pos.x - t.pos.x, best.pos.z - t.pos.z); let d = want - t.aim; while (d > Math.PI) d -= 6.2832; while (d < -Math.PI) d += 6.2832;
        t.aim += d * Math.min(1, dt * 12); t.model.rotation.y = t.aim;
        if (t.cd <= 0) { t.cd = st.rate; t.recoil = 1; this._shoot(t, best, st); }
      }
      t.model.scale.setScalar(1 + t.recoil * 0.04);
    }
    for (const s of this.shots) {
      const tp = s.target && !s.target.dead && !s.target.reached ? s.target.pos : s.last;
      s.last = s.last.copy(tp);
      const dx = tp.x - s.obj.position.x, dy = tp.y - s.obj.position.y, dz = tp.z - s.obj.position.z, dist = Math.hypot(dx, dy, dz), step = s.speed * dt;
      if (dist <= step + 0.2) { s.done = true; this._impact(s, tp); }
      else { s.obj.position.x += dx / dist * step; s.obj.position.y += dy / dist * step; s.obj.position.z += dz / dist * step; s.obj.lookAt(tp); }
    }
    if (this.shots.some((s) => s.done)) { for (const s of this.shots) if (s.done) this.game.scene.remove(s.obj); this.shots = this.shots.filter((s) => !s.done); }
  }

  _shoot(t, target, st) {
    const d = TOWERS[t.type];
    const obj = d.ammo ? this.game.assets.model(d.ammo, { length: 0.9, shadows: false }) : new THREE.Mesh(this._ammo, this._iceMat);
    obj.position.set(t.pos.x, GROUND_Y + 2.2 + t.level * 0.3, t.pos.z); this.game.scene.add(obj);
    this.shots.push({ obj, target, last: target.pos.clone(), speed: d.speed, st, type: t.type, done: false, from: t });
    this.events.push(['shot', t]);
  }
  _impact(s, p) {
    const hit = [];
    if (s.st.splash) { for (const e of this._enemies) if (!e.dead && Math.hypot(e.pos.x - p.x, e.pos.z - p.z) <= s.st.splash) hit.push(e); this.events.push(['splash', p.clone()]); }
    else if (s.target && !s.target.dead && !s.target.reached) hit.push(s.target);
    for (const e of hit) { e.hurt(s.st.damage); if (s.st.slow) e.slow(s.st.slow, s.st.slowTime); this.events.push(['hit', e]); }
  }
}
