// Orc: idle until it notices the hero, then chases (straight when it can see the hero, along the flow field when it
// cannot), winds up, strikes, recovers. Flow field = walking distance to the hero's cell, shared by all orcs.
import * as THREE from 'three';
import { dampAngle, damp } from '../runtime/index.js';
import { S } from '../dungeon_system/Dungeon.js';

export class Orc {
  constructor(game, pos, { hp = 42, damage = 11, speed = 3.0, scale = 1, boss = false, tint } = {}) {
    this.game = game; this.boss = boss;
    this.object = new THREE.Group(); this.object.name = boss ? 'boss' : 'orc'; this.object.userData.body = true;
    this.body = game.assets.model('character-orc', { scale: S * scale, tint }); this.object.add(this.body);
    this.anim = game.assets.animator(this.body);
    this.pos = pos.clone(); this.vel = new THREE.Vector3(); this.facing = Math.random() * 6;
    Object.assign(this, { hp, maxHp: hp, damage, speed, radius: 0.45 * scale, reach: 1.7 * scale, state: 'idle', t: 0, cd: 1 + Math.random(), alerted: false, dead: false, flash: 0, stun: 0, gone: false, anim_state: '' });
    this.object.position.copy(this.pos);
  }

  hurt(dmg, from, knock = 4) {
    if (this.dead) return false;
    this.hp -= dmg; this.flash = 0.18; this.alerted = true; this.stun = this.boss ? 0.08 : 0.25;
    const d = this.pos.clone().sub(from).setY(0).normalize(); this.vel.addScaledVector(d, this.boss ? knock * 0.3 : knock);
    if (this.hp <= 0) { this.dead = true; this.state = 'dead'; this.t = 0; return true; }
    return false;
  }

  update(dt, hero, dungeon, flow, others) {
    this.flash = Math.max(0, this.flash - dt); this.cd = Math.max(0, this.cd - dt); this.t += dt;
    if (this.dead) { this._anim('die', false); this.anim.update(dt); if (this.t > 2.4) this.gone = true; this._sync(); return; }
    const to = hero.pos.clone().sub(this.pos).setY(0), dist = to.length();
    // notice the hero: close, or close along the corridors
    if (!this.alerted) { const [cx, cy] = dungeon.cell(this.pos.x, this.pos.z); const walk = flow[cy] ? flow[cy][cx] : -1; if (dist < 9 && dungeon.los(this.pos, hero.pos) || (walk >= 0 && walk < 7)) this.alerted = true; }
    let want = new THREE.Vector3(), speed = 0;
    if (this.stun > 0) { this.stun -= dt; }
    else if (this.state === 'windup') { if (this.t > (this.boss ? 0.7 : 0.5)) { this.state = 'strike'; this.t = 0; } }
    else if (this.state === 'strike') {
      if (this.t < 0.05 + dt && dist < this.reach + 0.5 && !hero.dead) { hero.hurt(this.damage, this.pos); this.game.audio.play('hit', { volume: 0.7 }); }
      if (this.t > 0.35) { this.state = 'recover'; this.t = 0; }
    } else if (this.state === 'recover') { if (this.t > 0.6) { this.state = 'chase'; this.t = 0; } }
    else if (this.alerted && !hero.dead) {
      this.state = 'chase';
      if (dist < this.reach && this.cd <= 0) { this.state = 'windup'; this.t = 0; this.cd = 1.5; this.facing = Math.atan2(to.x, to.z); }
      else if (dist > this.reach * 0.8) {
        if (dungeon.los(this.pos, hero.pos)) want.copy(to).normalize();
        else { // step toward the neighbouring cell with the lowest walking distance
          const [cx, cy] = dungeon.cell(this.pos.x, this.pos.z); let best = flow[cy] ? flow[cy][cx] : 99, bx = cx, by = cy;
          for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]]) { const v = flow[cy + dy] ? flow[cy + dy][cx + dx] : -1; if (v >= 0 && v < best) { best = v; bx = cx + dx; by = cy + dy; } }
          want.set((bx + 0.5) * S - this.pos.x, 0, (by + 0.5) * S - this.pos.z).normalize();
        }
        speed = this.speed * (this.boss ? 1.1 : 1);
        for (const o of others) if (o !== this && !o.dead) { const d = this.pos.clone().sub(o.pos).setY(0), l = d.length(); if (l < 1.1 && l > 1e-3) want.addScaledVector(d.normalize(), (1.1 - l) * 1.4); }
      }
    }
    this.vel.x = damp(this.vel.x, want.x * speed, 10, dt); this.vel.z = damp(this.vel.z, want.z * speed, 10, dt);
    const nx = this.pos.x + this.vel.x * dt, nz = this.pos.z + this.vel.z * dt;
    if (!dungeon.blocked(nx, this.pos.z, this.radius)) this.pos.x = nx; else this.vel.x = 0;
    if (!dungeon.blocked(this.pos.x, nz, this.radius)) this.pos.z = nz; else this.vel.z = 0;
    const sp = Math.hypot(this.vel.x, this.vel.z);
    if (sp > 0.6 && this.state === 'chase') this.facing = dampAngle(this.facing, Math.atan2(this.vel.x, this.vel.z), 12, dt);
    else if (this.state === 'windup') this.facing = dampAngle(this.facing, Math.atan2(to.x, to.z), 10, dt);
    this._anim(this.state === 'windup' || this.state === 'strike' ? 'attack-melee-right' : sp > 0.6 ? 'walk' : 'idle');
    this.anim.update(dt); this._sync();
  }

  _anim(n, loop = true) { if (n !== this.anim_state) { this.anim.play(n, { loop: loop && !n.startsWith('attack'), fade: 0.1 }); this.anim_state = n; } }
  _sync() {
    this.object.position.copy(this.pos); this.object.rotation.y = this.facing;
    this.object.position.y = this.dead ? Math.max(-0.4, -this.t * 0.2) : 0;
    this.body.traverse((o) => { if (o.isMesh && o.material && o.material.emissive) { o.material.emissive.setRGB(this.flash > 0 ? 0.9 : 0, this.flash > 0 ? 0.2 : 0, 0); } });
  }
}
