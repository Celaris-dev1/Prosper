// Zombie: spawns at the world edge, goes for the nearest thing worth chewing (the survivor, a structure, the camp's
// heart), attacks whatever blocks its way, burns up at dawn. Movement slides along walls instead of sticking.
import * as THREE from 'three';
import { damp, dampAngle } from '../runtime/index.js';

export class Zombie {
  constructor(game, pos, { hp = 45, damage = 9, speed = 2.4, scale = 3.4, variant = 'character-male-b' } = {}) {
    this.game = game;
    this.object = new THREE.Group(); this.object.name = 'zombie'; this.object.userData.body = true;
    this.body = game.assets.model(variant, { scale, tint: 0x8fcf8f }); this.object.add(this.body);
    this.anim = game.assets.animator(this.body);
    this.pos = pos.clone(); this.vel = new THREE.Vector3(); this.facing = 0;
    Object.assign(this, { hp, maxHp: hp, damage, speed, radius: 0.5, reach: 1.5, state: 'chase', t: 0, cd: 0.5 + Math.random() * 0.5, target: null, dead: false, gone: false, flash: 0, animName: '', stun: 0 });
    this.object.position.copy(this.pos);
  }
  hurt(dmg, from, knock = 3) {
    if (this.dead) return false;
    this.hp -= dmg; this.flash = 0.15; this.stun = 0.18;
    if (from) { const d = this.pos.clone().sub(from).setY(0).normalize(); this.vel.addScaledVector(d, knock); }
    if (this.hp <= 0) { this.dead = true; this.t = 0; return true; }
    return false;
  }
  burn() { if (!this.dead) { this.dead = true; this.t = 0; this.burned = true; } }

  // pick the nearest target among the survivor and structures
  _pick(player, base) {
    let best = null, bd = 1e9;
    if (player && !player.dead) { const d = Math.hypot(player.pos.x - this.pos.x, player.pos.z - this.pos.z); if (d < 14) { best = { kind: 'player', x: player.pos.x, z: player.pos.z, ref: player }; bd = d * 0.8; } }
    for (const s of base.list) { if (s.kind === 'trap') continue; const d = Math.hypot(s.x - this.pos.x, s.z - this.pos.z) + (s.kind === 'heart' ? 0 : 2); if (d < bd) { bd = d; best = { kind: 'structure', x: s.x, z: s.z, ref: s }; } }
    return best;
  }

  update(dt, player, base, others) {
    this.flash = Math.max(0, this.flash - dt); this.cd = Math.max(0, this.cd - dt); this.t += dt; this.stun = Math.max(0, this.stun - dt);
    if (this.dead) { this._anim('die', false); this.anim.update(dt); if (this.t > 1.8) this.gone = true; this._sync(); return; }
    if (!this.target || this.retarget <= 0 || (this.target.kind === 'structure' && this.target.ref.dead)) { this.target = this._pick(player, base); this.retarget = 0.6; }
    this.retarget -= dt;
    let want = new THREE.Vector3(), speed = 0, attacking = false;
    const tg = this.target;
    if (tg && this.stun <= 0) {
      if (tg.kind === 'player') { tg.x = player.pos.x; tg.z = player.pos.z; }
      const dx = tg.x - this.pos.x, dz = tg.z - this.pos.z, dist = Math.hypot(dx, dz);
      const reach = tg.kind === 'structure' ? this.reach + 0.9 : this.reach;
      if (this.state === 'windup') { attacking = true; if (this.t > 0.4) { this.state = 'chase'; this._strike(player); this.cd = 1.0; } }
      else if (dist <= reach && this.cd <= 0) { this.state = 'windup'; this.t = 0; this.facing = Math.atan2(dx, dz); attacking = true; }
      else if (dist > reach * 0.85) { want.set(dx / dist, 0, dz / dist); speed = this.speed; }
      for (const o of others) if (o !== this && !o.dead) { const d = this.pos.clone().sub(o.pos).setY(0), l = d.length(); if (l < 1 && l > 1e-3) want.addScaledVector(d.normalize(), (1 - l) * 1.2); }
    }
    this.vel.x = damp(this.vel.x, want.x * speed, 10, dt); this.vel.z = damp(this.vel.z, want.z * speed, 10, dt);
    const nx = this.pos.x + this.vel.x * dt, nz = this.pos.z + this.vel.z * dt;
    const bx = base.blocked(nx, this.pos.z, this.radius), bz = base.blocked(this.pos.x, nz, this.radius);
    if (!bx) this.pos.x = nx; else { this.vel.x = 0; this._chew(bx); }
    if (!bz) this.pos.z = nz; else { this.vel.z = 0; this._chew(bz); }
    const sp = Math.hypot(this.vel.x, this.vel.z);
    if (sp > 0.5 && !attacking) this.facing = dampAngle(this.facing, Math.atan2(this.vel.x, this.vel.z), 10, dt);
    this._anim(attacking ? 'attack-melee-right' : sp > 0.5 ? 'walk' : 'idle'); this.anim.update(dt); this._sync();
  }
  // walls in the way become the target
  _chew(s) { if (s && s.kind !== 'trap' && (!this.target || this.target.kind !== 'structure' || this.target.ref !== s) && this.cd <= 0.6) this.target = { kind: 'structure', x: s.x, z: s.z, ref: s }; }
  _strike(player) {
    const tg = this.target; if (!tg) return;
    if (tg.kind === 'player') { if (Math.hypot(player.pos.x - this.pos.x, player.pos.z - this.pos.z) < this.reach + 0.6) player.hurt(this.damage, this.pos); }
    else if (!tg.ref.dead && Math.hypot(tg.x - this.pos.x, tg.z - this.pos.z) < this.reach + 1.2) this.struck = [tg.ref, this.damage];
  }
  _anim(n, loop = true) { if (n !== this.animName) { this.anim.play(n, { loop: loop && !n.startsWith('attack'), fade: 0.1 }); this.animName = n; } }
  _sync() {
    this.object.position.copy(this.pos); this.object.rotation.y = this.facing; this.object.position.y = this.dead ? Math.max(-0.5, -this.t * 0.3) : 0;
    this.body.traverse((o) => { if (o.isMesh && o.material && o.material.emissive) o.material.emissive.setRGB(this.flash > 0 ? 0.8 : 0, this.flash > 0 ? 0.15 : 0, 0); });
  }
}
