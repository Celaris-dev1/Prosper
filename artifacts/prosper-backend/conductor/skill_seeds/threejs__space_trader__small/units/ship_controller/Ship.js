// The player's freighter: arcade flight (throttle, turn, boost that burns three times the fuel), hull damage from rocks and lasers, auto-aimed bolts.
import * as THREE from 'three';
import { clamp, damp } from '../runtime/index.js';

// the edge of the system: past it the ship is held back (the stations and fields are all well inside)
export const EDGE = { x: 0, z: 150, r: 1000 };
export const SHIP = { cruise: 42, boost: 80, accel: 38, yaw: 1.9, brake: 70, limp: 10, fuelPerUnit: 1 / 25, boostFuel: 3, bolt: 170, boltLife: 0.9, fireCd: 0.38 };

export class Ship {
  constructor(game, hold) {
    this.hold = hold; this.game = game;
    this.group = new THREE.Group(); this.group.name = 'ship'; this.group.userData.body = true;
    this.body = game.assets.model('craft_cargoA', { length: 8 }); this.body.rotation.y = 0; this.group.add(this.body);
    this.flame = new THREE.Mesh(new THREE.ConeGeometry(0.7, 3, 10), new THREE.MeshBasicMaterial({ color: 0x6be3ff, transparent: true, opacity: 0.85 })); this.flame.rotation.x = -Math.PI / 2; this.flame.position.set(0, 1.4, -4.6); this.group.add(this.flame);
    game.scene.add(this.group); this.bolts = []; this.events = [];
    this.pos = this.group.position; this.heading = 0; this.speed = 0; this.roll = 0; this.cool = 0; this.bump = 0; this.boosting = false; this.limping = false; this.invuln = 0;
    this.boltGeo = new THREE.CapsuleGeometry(0.18, 1.6, 4, 6).rotateX(Math.PI / 2); this.boltMat = new THREE.MeshBasicMaterial({ color: 0xfff3a0 });
  }
  reset(x, z, heading = 0) { this.pos.set(x, 0, z); this.heading = heading; this.speed = 0; this.bump = 0; this.invuln = 1.5; for (const b of this.bolts) this.game.scene.remove(b.mesh); this.bolts.length = 0; this.group.visible = true; }
  fwd(out = new THREE.Vector3()) { return out.set(Math.sin(this.heading), 0, Math.cos(this.heading)); }

  /** inp: { throttle (-1..1), turn (-1..1, right positive), boost, fire }; world has hitRock; enemies = list with .pos and .hp. */
  update(dt, inp, world, enemies) {
    const h = this.hold, S = SHIP;
    this.invuln = Math.max(0, this.invuln - dt); this.bump = Math.max(0, this.bump - dt); this.cool -= dt;
    this.limping = h.fuel <= 0.01;
    this.boosting = !!inp.boost && inp.throttle > 0 && !this.limping && h.fuel > 3;
    let target = inp.throttle > 0 ? (this.boosting ? S.boost : S.cruise) * inp.throttle : inp.throttle < 0 ? 0 : this.speed * 0.985;
    if (this.limping) target = Math.min(target, S.limp);
    const a = (target < this.speed ? (inp.throttle < 0 ? S.brake : 18) : S.accel) * dt;
    this.speed += clamp(target - this.speed, -a, a);
    if (this.bump > 0.5) this.speed *= 0.97;
    this.heading -= inp.turn * S.yaw * dt * (0.55 + Math.min(1, this.speed / 30) * 0.45);
    const f = this.fwd(), step = this.speed * dt; this.pos.x += f.x * step; this.pos.z += f.z * step;
    if (inp.throttle > 0 && !this.limping) h.fuel = Math.max(0, h.fuel - step * S.fuelPerUnit * (this.boosting ? S.boostFuel : 1));
    const ex = this.pos.x - EDGE.x, ez = this.pos.z - EDGE.z, ed = Math.hypot(ex, ez);
    if (ed > EDGE.r) { this.pos.x = EDGE.x + (ex / ed) * EDGE.r; this.pos.z = EDGE.z + (ez / ed) * EDGE.r; this.speed *= 0.9; this.events.push('edge'); }
    // rocks hurt: a hit costs hull, throws the ship back a little and gives a moment of grace
    const hit = world.hitRock(this.pos, 2);
    if (hit) {
      const dx = this.pos.x - hit.k.x, dz = this.pos.z - hit.k.z, d = Math.hypot(dx, dz) || 1, push = hit.k.r + 2 - hit.d;
      this.pos.x += (dx / d) * (push + 0.3); this.pos.z += (dz / d) * (push + 0.3);
      if (this.invuln <= 0) { this.hurt(5); this.invuln = 1.0; this.speed *= 0.4; this.bump = 0.8; this.events.push('bump'); } else this.speed *= 0.8;
    }
    this.group.position.y = 0; this.group.rotation.y = this.heading;
    this.roll = damp(this.roll, -inp.turn * 0.45, 6, dt); this.body.rotation.z = this.roll;
    this.flame.visible = inp.throttle > 0 && !this.limping; this.flame.scale.set(1, (this.boosting ? 2.4 : 1.1) + Math.random() * 0.4, 1); this.flame.material.color.setHex(this.boosting ? 0xff9a3c : 0x6be3ff);
    if (inp.fire && this.cool <= 0) this.fire(enemies);
    for (let i = this.bolts.length - 1; i >= 0; i--) {
      const b = this.bolts[i]; b.mesh.position.addScaledVector(b.dir, S.bolt * dt); b.life -= dt;
      if (b.life <= 0) { this.game.scene.remove(b.mesh); this.bolts.splice(i, 1); }
    }
  }
  hurt(n) { if (this.invuln > 0) return false; this.hold.hull = Math.max(0, this.hold.hull - n); this.invuln = Math.max(this.invuln, 0.6); this.events.push('hurt'); return true; }
  fire(enemies) {
    let best = null, bd = 120 * 120; const f = this.fwd();
    for (const e of enemies) { const dx = e.pos.x - this.pos.x, dz = e.pos.z - this.pos.z, d = dx * dx + dz * dz; if (d < bd && (dx * f.x + dz * f.z) > 0) { bd = d; best = e; } }
    const dir = best ? new THREE.Vector3(best.pos.x - this.pos.x, 0, best.pos.z - this.pos.z).normalize() : f.clone();
    const mesh = new THREE.Mesh(this.boltGeo, this.boltMat); mesh.position.set(this.pos.x + dir.x * 5, 0, this.pos.z + dir.z * 5); mesh.lookAt(mesh.position.clone().add(dir));
    this.game.scene.add(mesh); this.bolts.push({ mesh, dir, life: SHIP.boltLife }); this.cool = SHIP.fireCd; this.events.push('fire');
  }
}
