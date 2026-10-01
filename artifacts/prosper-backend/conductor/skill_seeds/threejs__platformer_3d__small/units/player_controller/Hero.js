// The player: a rigged Kenney character with a kinematic controller (coyote time, jump buffer, variable jump,
// springs, moving-platform carry), animation state, damage, respawn and checkpoint handling.
import * as THREE from 'three';
import { clamp, damp, dampAngle } from '../runtime/index.js';
import { HERO } from '../level_system/LevelData.js';

export class Hero {
  constructor(game, { model = 'character-oobi', name = 'player' } = {}) {
    this.game = game;
    this.object = new THREE.Group(); this.object.name = name; this.object.userData.body = true;
    this.body = game.assets.model(model, { height: HERO.height });
    this.object.add(this.body);
    this.anim = game.assets.animator(this.body);
    this.pos = new THREE.Vector3(); this.vel = new THREE.Vector3(); this.facing = 0;
    this.onGround = false; this.coyote = 0; this.buffer = 0; this.mover = null; this.invuln = 0; this.dead = false; this.hitFlash = 0;
    this.lives = 3; this.coins = 0; this.deaths = 0; this.state = 'idle'; this.stepTimer = 0; this.complete = false;
    this.events = [];
  }

  attach(level) { this.level = level; this.respawn = level.spawn.clone(); this.place(this.respawn); this.coins = 0; this.complete = false; this.dead = false; }
  place(p) { this.pos.copy(p); this.vel.set(0, 0, 0); this.object.position.copy(p); this.mover = null; this.onGround = false; this.invuln = 1.2; }

  _blocked(x, z) {
    for (const b of this.level.world.near(x, z, HERO.radius + 0.15)) {
      if (b.max.y - this.pos.y <= HERO.step) continue;                 // a ledge we can step up onto is not a wall
      if (b.min.y > this.pos.y + HERO.height) continue;                // overhead
      if (x + HERO.radius > b.min.x && x - HERO.radius < b.max.x && z + HERO.radius > b.min.z && z - HERO.radius < b.max.z) return true;
    }
    return false;
  }

  hurt(source = 'hit') {
    if (this.invuln > 0 || this.dead || this.complete) return;
    this.lives--; this.hitFlash = 0.6; this.invuln = 1.6; this.vel.y = 8; this.events.push(['hurt', source]);
    if (this.lives <= 0) { this.dead = true; this.events.push(['dead']); }
  }

  fall() {
    if (this.dead) return;
    this.lives--; this.events.push(['fell']);
    if (this.lives <= 0) { this.dead = true; this.events.push(['dead']); return; }
    this.place(this.respawn);
  }

  update(dt, wish, jumpPressed, jumpHeld) {
    const L = this.level;
    this.invuln = Math.max(0, this.invuln - dt); this.hitFlash = Math.max(0, this.hitFlash - dt);
    if (this.dead || this.complete) { this.wish = wish; this._animate(dt, 0); return; }
    // horizontal: accelerate toward the wish velocity (snappier on the ground than in the air)
    const k = this.onGround ? 14 : 5;
    this.vel.x = damp(this.vel.x, wish.x * HERO.speed, k, dt); this.vel.z = damp(this.vel.z, wish.z * HERO.speed, k, dt);
    // carry: ride the moving platform we stand on
    if (this.mover) { this.pos.x += this.mover.delta.x; this.pos.z += this.mover.delta.z; }
    const nx = this.pos.x + this.vel.x * dt, nz = this.pos.z + this.vel.z * dt;
    if (!this._blocked(nx, this.pos.z)) this.pos.x = nx; else this.vel.x = 0;
    if (!this._blocked(this.pos.x, nz)) this.pos.z = nz; else this.vel.z = 0;
    // jump
    this.coyote = this.onGround ? HERO.coyote : Math.max(0, this.coyote - dt);
    this.buffer = jumpPressed ? 0.12 : Math.max(0, this.buffer - dt);
    if (this.buffer > 0 && this.coyote > 0) { this.vel.y = HERO.jump; this.onGround = false; this.coyote = 0; this.buffer = 0; this.mover = null; this.events.push(['jump']); }
    if (!jumpHeld && this.vel.y > 3.5 && !this.springing) this.vel.y *= 0.6;       // release early: shorter hop
    if (this.vel.y <= 0) this.springing = false;
    this.vel.y -= HERO.gravity * dt;
    this.pos.y += this.vel.y * dt;
    // ground
    const g = L.groundAt(this.pos.x, this.pos.z, this.pos.y, HERO.step);
    const wasAir = !this.onGround;
    if (this.vel.y <= 0 && this.pos.y <= g.y + 0.001) { this.pos.y = g.y; if (wasAir && this.vel.y < -6) this.events.push(['land']); this.vel.y = 0; this.onGround = true; this.mover = g.mover; }
    else { this.onGround = false; this.mover = null; }
    if (this.pos.y < L.killY) this.fall();
    // things in the world
    const near = (o, r, ry = 1.2) => (this.pos.x - o.x) ** 2 + (this.pos.z - o.z) ** 2 < r * r && Math.abs(this.pos.y + 0.4 - (o.y ?? this.pos.y)) < ry;
    for (const c of L.coins) if (!c.taken && near({ x: c.obj.position.x, z: c.obj.position.z, y: c.obj.position.y }, 0.6, 1.0)) { c.taken = true; c.obj.visible = false; this.coins++; this.events.push(['coin']); }
    for (const sp of L.springs) if (this.vel.y <= 0 && near({ x: sp.x, z: sp.z, y: sp.obj.position.y + 0.2 }, 0.5, 0.5)) { this.vel.y = HERO.springJump; this.springing = true; this.onGround = false; sp.squash = 1; this.events.push(['spring']); }
    for (const h of L.hazards) {
      const top = h.y + (h.h || 0.4);
      if ((this.pos.x - h.x) ** 2 + (this.pos.z - h.z) ** 2 < (h.r + HERO.radius) ** 2 && this.pos.y < top && this.pos.y + HERO.height > h.y) this.hurt(h.kind);
    }
    for (const cp of L.checkpoints) if (!cp.on && near(cp, 1.0, 1.4)) { cp.on = true; this.respawn = new THREE.Vector3(cp.x, cp.y + 0.05, cp.z); this.events.push(['checkpoint']); }
    if (L.goal && near(L.goal, 1.15, 1.6)) { this.complete = true; this.events.push(['goal']); }
    this._animate(dt, Math.hypot(this.vel.x, this.vel.z));
  }

  _animate(dt, speed) {
    // facing follows the direction of travel
    if (speed > 0.6) this.facing = dampAngle(this.facing, Math.atan2(this.vel.x, this.vel.z), 14, dt);
    this.object.position.copy(this.pos); this.object.rotation.y = this.facing;
    const next = this.dead ? 'die' : this.complete ? 'emote-yes' : !this.onGround ? (this.vel.y > 0 ? 'jump' : 'fall') : speed > 4.4 ? 'sprint' : speed > 0.6 ? 'walk' : 'idle';
    if (next !== this.state) { this.anim.play(next, { loop: next !== 'die' && next !== 'jump', fade: 0.12 }); this.state = next; }
    this.anim.update(dt);
    // blink while invulnerable after a hit
    this.body.visible = !(this.invuln > 0 && !this.dead && Math.floor(this.invuln * 14) % 2 === 0 && this.hitFlash > 0);
    if (this.onGround && speed > 0.6) { this.stepTimer -= dt; if (this.stepTimer <= 0) { this.stepTimer = speed > 4.4 ? 0.22 : 0.32; this.events.push(['step']); } }
  }
}
