// The survivor: camera-relative movement, axe swing (gathers or fights), roll, hit points, tools and carried resources.
import * as THREE from 'three';
import { damp, dampAngle } from '../runtime/index.js';
import { SHARPEN } from '../build_system/Build.js';

export const SURV = { speed: 5.2, rollSpeed: 10, rollTime: 0.3, rollCost: 25, hp: 100, stamina: 100, regen: 20, radius: 0.45, swingTime: 0.45, hitAt: 0.18, range: 2.6, arc: 1.2, damage: 22, knockback: 4 };

export class Survivor {
  constructor(game, { model = 'character-female-a' } = {}) {
    this.game = game; this.object = new THREE.Group(); this.object.name = 'survivor'; this.object.userData.body = true;
    this.body = game.assets.model(model, { scale: 3.4 }); this.object.add(this.body); this.anim = game.assets.animator(this.body);
    this.pos = new THREE.Vector3(); this.vel = new THREE.Vector3(); this.facing = 0; this.reset();
  }
  reset() {
    Object.assign(this, { hp: SURV.hp, stamina: SURV.stamina, wood: 0, stone: 0, sharp: 0, kills: 0, swing: -1, roll: 0, invuln: 0, hit: false, dead: false, state: '', cd: 0, stepT: 0, flash: 0 });
    this.vel.set(0, 0, 0); this.events = [];
  }
  get damage() { return SURV.damage * (1 + 0.25 * this.sharp); }
  get res() { return this; }
  place(p) { this.pos.copy(p); this.object.position.copy(p); }
  hurt(dmg, from) {
    if (this.invuln > 0 || this.dead) return false;
    this.hp = Math.max(0, this.hp - dmg); this.invuln = 0.6; this.flash = 0.2; this.events.push(['hurt', dmg]);
    if (from) this.vel.addScaledVector(this.pos.clone().sub(from).setY(0).normalize(), 5);
    if (this.hp <= 0) { this.dead = true; this.events.push(['dead']); }
    return true;
  }
  heal(n) { this.hp = Math.min(SURV.hp, this.hp + n); }
  sharpen(stone) { if (this.sharp >= SHARPEN.max || stone < SHARPEN.cost) return false; this.sharp++; return true; }
  facingVector(out = new THREE.Vector3()) { return out.set(Math.sin(this.facing), 0, Math.cos(this.facing)); }

  update(dt, wish, blocked, input) {
    this.invuln = Math.max(0, this.invuln - dt); this.flash = Math.max(0, this.flash - dt); this.cd = Math.max(0, this.cd - dt);
    if (this.dead) { this._anim('die'); this.anim.update(dt); return; }
    if (this.roll > 0) { this.roll -= dt; this.vel.x = this._rx * SURV.rollSpeed; this.vel.z = this._rz * SURV.rollSpeed; }
    else {
      if (input.dodge && this.stamina >= SURV.rollCost && wish.lengthSq() > 0.01 && this.swing < 0) { this.roll = SURV.rollTime; this.stamina -= SURV.rollCost; this.invuln = SURV.rollTime + 0.05; this._rx = wish.x; this._rz = wish.z; this.events.push(['roll']); }
      else {
        const slow = this.swing >= 0 ? 0.4 : 1;
        this.vel.x = damp(this.vel.x, wish.x * SURV.speed * slow, 16, dt); this.vel.z = damp(this.vel.z, wish.z * SURV.speed * slow, 16, dt);
        if (input.attack && this.swing < 0 && this.cd <= 0 && this.stamina >= 6) { this.swing = 0; this.hit = false; this.stamina -= 6; this.cd = SURV.swingTime + 0.05; this.events.push(['swing']); }
      }
    }
    if (this.swing >= 0) { this.swing += dt; if (!this.hit && this.swing >= SURV.hitAt) { this.hit = true; this.events.push(['strike']); } if (this.swing >= SURV.swingTime) this.swing = -1; }
    this.stamina = Math.min(SURV.stamina, this.stamina + SURV.regen * dt * (this.swing >= 0 || this.roll > 0 ? 0.3 : 1));
    const nx = this.pos.x + this.vel.x * dt, nz = this.pos.z + this.vel.z * dt;
    if (!blocked(nx, this.pos.z, SURV.radius)) this.pos.x = nx; else this.vel.x = 0;
    if (!blocked(this.pos.x, nz, SURV.radius)) this.pos.z = nz; else this.vel.z = 0;
    const sp = Math.hypot(this.vel.x, this.vel.z);
    if (this.swing < 0 && sp > 0.8) this.facing = dampAngle(this.facing, Math.atan2(this.vel.x, this.vel.z), 18, dt);
    if (sp > 1 && this.roll <= 0) { this.stepT -= dt; if (this.stepT <= 0) { this.stepT = 0.32; this.events.push(['step']); } }
    this._anim(this.swing >= 0 ? 'attack-melee-right' : this.roll > 0 ? 'sprint' : sp > 4.2 ? 'sprint' : sp > 0.8 ? 'walk' : 'idle'); this.anim.update(dt);
    this.object.position.copy(this.pos); this.object.rotation.y = this.facing;
    this.body.visible = !(this.invuln > 0 && this.roll <= 0 && Math.floor(this.invuln * 16) % 2 === 0);
  }
  _anim(n) { if (n !== this.state) { this.anim.play(n, { loop: n !== 'die' && !n.startsWith('attack'), fade: 0.08 }); this.state = n; } }
}
