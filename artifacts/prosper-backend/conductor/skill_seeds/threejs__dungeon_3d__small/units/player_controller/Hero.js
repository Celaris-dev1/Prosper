// The hero: movement relative to the camera, melee swing, dodge roll, stamina, potions, damage.
import * as THREE from 'three';
import { damp, dampAngle } from '../runtime/index.js';
import { S } from '../dungeon_system/Dungeon.js';

export const HERO = { speed: 5.6, rollSpeed: 11, rollTime: 0.32, rollCost: 28, hp: 100, stamina: 100, regen: 22, radius: 0.45, swingTime: 0.42, hitAt: 0.16, range: 2.7, arc: 1.25, damage: 26, knockback: 5 };

export class Hero {
  constructor(game, { model = 'character-human' } = {}) {
    this.game = game;
    this.object = new THREE.Group(); this.object.name = 'hero'; this.object.userData.body = true;
    this.body = game.assets.model(model, { scale: S }); this.object.add(this.body);
    this.anim = game.assets.animator(this.body);
    this.pos = new THREE.Vector3(); this.vel = new THREE.Vector3(); this.facing = 0;
    this.reset();
  }

  reset() {
    Object.assign(this, { hp: HERO.hp, stamina: HERO.stamina, potions: 1, keys: 0, coins: 0, kills: 0, swing: -1, roll: 0, invuln: 0, hit: false, dead: false, state: '', cd: 0, flash: 0, stepT: 0 });
    this.vel.set(0, 0, 0); this.events = [];
  }
  place(p) { this.pos.copy(p); this.object.position.copy(p); }

  hurt(dmg, from) {
    if (this.invuln > 0 || this.dead) return false;
    this.hp = Math.max(0, this.hp - dmg); this.invuln = 0.7; this.flash = 0.25; this.events.push(['hurt', dmg]);
    if (from) { const d = this.pos.clone().sub(from).setY(0).normalize(); this.vel.addScaledVector(d, 6); }
    if (this.hp <= 0) { this.dead = true; this.events.push(['dead']); }
    return true;
  }
  heal(n) { this.hp = Math.min(HERO.hp, this.hp + n); }

  update(dt, wish, dungeon, input) {
    this.invuln = Math.max(0, this.invuln - dt); this.flash = Math.max(0, this.flash - dt); this.cd = Math.max(0, this.cd - dt);
    if (this.dead) { this._anim('die'); this.anim.update(dt); return; }
    // actions
    if (this.roll > 0) { this.roll -= dt; this.vel.x = this._rx * HERO.rollSpeed; this.vel.z = this._rz * HERO.rollSpeed; }
    else {
      if (input.dodge && this.stamina >= HERO.rollCost && wish.lengthSq() > 0.01 && this.swing < 0) {
        this.roll = HERO.rollTime; this.stamina -= HERO.rollCost; this.invuln = HERO.rollTime + 0.08; this._rx = wish.x; this._rz = wish.z; this.events.push(['roll']);
      } else {
        const slow = this.swing >= 0 ? 0.35 : 1, k = 16;
        this.vel.x = damp(this.vel.x, wish.x * HERO.speed * slow, k, dt); this.vel.z = damp(this.vel.z, wish.z * HERO.speed * slow, k, dt);
        if (input.attack && this.swing < 0 && this.cd <= 0 && this.stamina >= 8) { this.swing = 0; this.hit = false; this.stamina -= 8; this.cd = HERO.swingTime + 0.08; this.events.push(['swing']); }
      }
    }
    if (this.swing >= 0) {
      this.swing += dt;
      if (!this.hit && this.swing >= HERO.hitAt) { this.hit = true; this.events.push(['strike']); }
      if (this.swing >= HERO.swingTime) this.swing = -1;
    }
    if (input.potion && this.potions > 0 && this.hp < HERO.hp) { this.potions--; this.heal(45); this.events.push(['potion']); }
    this.stamina = Math.min(HERO.stamina, this.stamina + HERO.regen * dt * (this.swing >= 0 || this.roll > 0 ? 0.3 : 1));
    // move with wall sliding
    const nx = this.pos.x + this.vel.x * dt, nz = this.pos.z + this.vel.z * dt;
    if (!dungeon.blocked(nx, this.pos.z, HERO.radius)) this.pos.x = nx; else this.vel.x = 0;
    if (!dungeon.blocked(this.pos.x, nz, HERO.radius)) this.pos.z = nz; else this.vel.z = 0;
    const sp = Math.hypot(this.vel.x, this.vel.z);
    if (this.swing < 0 && sp > 0.8) this.facing = dampAngle(this.facing, Math.atan2(this.vel.x, this.vel.z), 18, dt);
    if (sp > 1 && this.roll <= 0) { this.stepT -= dt; if (this.stepT <= 0) { this.stepT = 0.3; this.events.push(['step']); } }
    this._anim(this.swing >= 0 ? 'attack-melee-right' : this.roll > 0 ? 'sprint' : sp > 4.4 ? 'sprint' : sp > 0.8 ? 'walk' : 'idle');
    this.anim.update(dt);
    this.object.position.copy(this.pos); this.object.rotation.y = this.facing;
    this.body.visible = !(this.invuln > 0 && this.roll <= 0 && Math.floor(this.invuln * 16) % 2 === 0);
  }

  _anim(name) { if (name !== this.state) { this.anim.play(name, { loop: name !== 'die' && !name.startsWith('attack'), fade: 0.08 }); this.state = name; } }
  // nearest living enemy inside the swing cone, for aim assist on a hit
  facingVector(out = new THREE.Vector3()) { return out.set(Math.sin(this.facing), 0, Math.cos(this.facing)); }
}
