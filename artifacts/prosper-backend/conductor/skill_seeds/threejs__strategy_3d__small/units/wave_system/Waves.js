// Enemies and waves. Enemies fly along the board's path polyline; `slow` is a timed speed factor from frost towers.
// Waves are data (kind, count, spacing); the system spawns them in order and reports leaks, kills and clears.
import * as THREE from 'three';

export const ENEMIES = {
  scout: { model: 'enemy-ufo-a', hp: 40, speed: 3.1, reward: 5, leak: 1, scale: 1.6 },
  grunt: { model: 'enemy-ufo-b', hp: 110, speed: 2.2, reward: 8, leak: 1, scale: 1.8 },
  heavy: { model: 'enemy-ufo-c', hp: 400, speed: 1.5, reward: 18, leak: 2, scale: 2.2 },
  boss: { model: 'enemy-ufo-d', hp: 3000, speed: 1.1, reward: 150, leak: 10, scale: 3.4 },
};

// [kind, count, seconds between spawns] groups run one after another
export const WAVES = [
  [['scout', 8, 0.9]],
  [['scout', 10, 0.7], ['grunt', 3, 1.2]],
  [['grunt', 8, 0.9], ['scout', 8, 0.5]],
  [['grunt', 10, 0.8], ['heavy', 2, 2.0]],
  [['scout', 16, 0.4], ['grunt', 8, 0.8], ['heavy', 3, 1.8]],
  [['heavy', 6, 1.5], ['grunt', 12, 0.6]],
  [['scout', 20, 0.35], ['heavy', 6, 1.4], ['grunt', 10, 0.6]],
  [['grunt', 20, 0.5], ['heavy', 8, 1.2]],
  [['scout', 24, 0.3], ['heavy', 10, 1.1], ['grunt', 14, 0.5]],
  [['heavy', 10, 1.0], ['grunt', 16, 0.5], ['boss', 1, 1], ['scout', 20, 0.3]],
];

export class Enemy {
  constructor(game, kind, walker, hpScale) {
    const d = ENEMIES[kind];
    this.kind = kind; this.def = d; this.walker = walker;
    this.hp = this.maxHp = Math.round(d.hp * hpScale); this.dist = 0; this.speed = d.speed;
    this.slowT = 0; this.slowF = 1; this.dead = false; this.reached = false; this.flash = 0; this.bob = Math.random() * 6;
    this.object = new THREE.Group(); this.object.userData.body = true; this.object.name = 'enemy-' + kind;
    this.body = game.assets.model(d.model, { scale: d.scale }); this.object.add(this.body);
    this.pos = walker.at(0); this.object.position.copy(this.pos);
    this.bar = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 0.14), new THREE.MeshBasicMaterial({ color: 0x66ff66, depthTest: false, transparent: true }));
    this.bar.position.y = 1.4 + d.scale * 0.3; this.bar.renderOrder = 5; this.object.add(this.bar);
  }
  hurt(dmg) { this.hp -= dmg; this.flash = 0.12; if (this.hp <= 0) this.dead = true; return this.dead; }
  slow(factor, seconds) { if (this.slowT <= 0 || factor <= this.slowF) this.slowF = factor; this.slowT = Math.max(this.slowT, seconds); }
  update(dt, t, camera) {
    this.slowT = Math.max(0, this.slowT - dt); if (this.slowT <= 0) this.slowF = 1;
    this.dist += this.speed * this.slowF * dt;
    if (this.dist >= this.walker.length) { this.reached = true; return; }
    this.walker.at(this.dist, this.pos);
    const a = this.walker.at(this.dist + 0.4, new THREE.Vector3());
    this.object.position.set(this.pos.x, this.pos.y + Math.sin(t * 3 + this.bob) * 0.12, this.pos.z);
    this.body.rotation.y += dt * 1.2; this.body.rotation.z = Math.sin(t * 2 + this.bob) * 0.08;
    this.flash = Math.max(0, this.flash - dt);
    const f = Math.max(0, this.hp) / this.maxHp; this.bar.scale.x = Math.max(0.001, f); this.bar.material.color.setHSL(f * 0.33, 0.9, 0.5);
    this.bar.quaternion.copy(camera.quaternion);
    this.body.traverse((o) => { if (o.isMesh && o.material && o.material.emissive) o.material.emissive.setRGB(this.flash > 0 ? 0.7 : 0, this.flash > 0 ? 0.7 : (this.slowT > 0 ? 0.15 : 0), this.flash > 0 ? 0.7 : (this.slowT > 0 ? 0.4 : 0)); });
  }
}

export class WaveSystem {
  constructor(game, board, { waves = WAVES.length, hpScale = 1 } = {}) {
    Object.assign(this, { game, board, hpScale, total: Math.min(waves, WAVES.length) });
    this.index = -1; this.running = false; this.enemies = []; this.events = []; this.queue = []; this.timer = 0; this.t = 0;
  }
  get remaining() { return this.enemies.length + this.queue.reduce((n, g) => n + g.left, 0); }
  startNext() {
    if (this.running || this.index + 1 >= this.total) return false;
    this.index++; this.running = true; this.timer = 0.6;
    this.queue = WAVES[this.index].map(([kind, count, gap]) => ({ kind, left: count, gap }));
    this.events.push(['wave', this.index]);
    return true;
  }
  update(dt, camera) {
    this.t += dt;
    if (this.running && this.queue.length) {
      this.timer -= dt;
      if (this.timer <= 0) {
        const g = this.queue[0], e = new Enemy(this.game, g.kind, this.board.walker, this.hpScale * (1 + this.index * 0.06));
        this.game.scene.add(e.object); this.enemies.push(e); g.left--; this.timer = g.gap;
        if (g.left <= 0) { this.queue.shift(); this.timer = Math.max(this.timer, 1.4); }
      }
    }
    for (const e of this.enemies) {
      if (e.dead) { this.events.push(['kill', e]); continue; }
      e.update(dt, this.t, camera);
      if (e.reached) this.events.push(['leak', e]);
    }
    const gone = this.enemies.filter((e) => e.dead || e.reached);
    for (const e of gone) { this.game.scene.remove(e.object); }
    if (gone.length) this.enemies = this.enemies.filter((e) => !(e.dead || e.reached));
    if (this.running && !this.queue.length && !this.enemies.length) { this.running = false; this.events.push(['cleared', this.index]); }
  }
  clear() { for (const e of this.enemies) this.game.scene.remove(e.object); this.enemies = []; this.queue = []; this.running = false; this.index = -1; }
}
