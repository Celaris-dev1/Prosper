// Arcade car: heading + velocity with lateral grip (drift when braking while turning), boost, surface drag
// (kerb / grass), wall contact at the track edge. Used for the player and, with an AI driver, the opponents.
import * as THREE from 'three';
import { clamp, damp, wrapAngle } from '../runtime/index.js';

export const CAR_SPECS = {
  accel: 34, maxSpeed: 58, reverse: 14, drag: 0.35, brake: 55, steer: 2.3, grip: 7, driftGrip: 2.2, boostSpeed: 82, boostTime: 1.1, boostCooldown: 3.5,
};

export class Car {
  constructor(game, track, { model = 'raceCarRed', name = 'car', player = false, spec = {} } = {}) {
    this.track = track; this.player = player; this.name = name; this.spec = { ...CAR_SPECS, ...spec };
    this.object = new THREE.Group(); this.object.name = name; this.object.userData.body = true;
    this.body = game.assets.model(model, { length: 4.6, shadows: true });
    this.object.add(this.body);
    this.pos = new THREE.Vector3(); this.heading = 0; this.vel = new THREE.Vector3(); this.speed = 0;
    this.input = { throttle: 0, steer: 0, brake: 0, boost: false, drift: false };
    this.boostLeft = 0; this.boostCd = 0; this.surface = 'road'; this.index = 0; this.lat = 0; this.wall = 0;
    this.lap = 0; this.total = 0; this.progress = 0; this.finished = false; this.finishTime = 0; this.bestLap = Infinity; this.lapStart = 0;
    this.shake = 0; this.visualRoll = 0; this.visualPitch = 0;
  }

  reset(slot) {
    this.pos.copy(slot.pos); this.heading = slot.heading; this.vel.set(0, 0, 0); this.speed = 0;
    this.lap = 0; this.total = 0; this.progress = 0; this.finished = false; this.finishTime = 0; this.bestLap = Infinity; this.lapStart = 0;
    this.boostLeft = 0; this.boostCd = 0; this.index = slot.index; this.input.throttle = this.input.steer = this.input.brake = 0;
    this._sync();
  }

  fwd(out = new THREE.Vector3()) { return out.set(Math.sin(this.heading), 0, Math.cos(this.heading)); }
  kmh() { return Math.round(this.vel.length() * 3.6); }

  update(dt) {
    const s = this.spec, f = this.fwd(), right = new THREE.Vector3(-f.z, 0, f.x);
    let vF = this.vel.dot(f), vR = this.vel.dot(right);
    // surface from the track query
    const q = this.track.nearest(this.pos.x, this.pos.z, this.index);
    this.index = q.i; this.lat = q.lat;
    const edge = Math.abs(q.lat), half = this.track.half;
    this.surface = edge < half ? 'road' : edge < half + 1.1 ? 'kerb' : 'grass';
    const dragMul = this.surface === 'grass' ? 3.2 : this.surface === 'kerb' ? 1.4 : 1;
    // throttle / brake
    const boosting = this.boostLeft > 0;
    const top = boosting ? s.boostSpeed : s.maxSpeed * (this.surface === 'grass' ? 0.55 : 1);
    if (this.input.throttle > 0 && !this.finished) vF += s.accel * this.input.throttle * dt * (boosting ? 2.2 : 1) * (vF < top ? 1 : 0);
    if (this.input.brake > 0) vF -= (vF > 0 ? s.brake : s.reverse) * this.input.brake * dt;
    vF -= vF * s.drag * dragMul * dt + Math.sign(vF) * 1.2 * dt;
    if (vF > top && !boosting) vF -= (vF - top) * 3 * dt;
    vF = clamp(vF, -s.reverse, s.boostSpeed);
    // steering: authority fades at very low and very high speed; reverse flips
    const sp = Math.abs(vF), auth = clamp(sp / 8, 0, 1) * (1 - clamp((sp - 30) / 90, 0, 0.55));
    this.heading += this.input.steer * s.steer * auth * Math.sign(vF || 1) * dt;
    // lateral grip: slides when the handbrake is on, otherwise the car follows its heading
    const grip = this.input.drift && sp > 14 ? s.driftGrip : s.grip * (this.surface === 'grass' ? 0.7 : 1);
    vR = damp(vR, 0, grip, dt);
    const nf = this.fwd(), nr = new THREE.Vector3(-nf.z, 0, nf.x);
    this.vel.copy(nf).multiplyScalar(vF).addScaledVector(nr, vR);
    this.speed = this.vel.length();
    this.pos.addScaledVector(this.vel, dt);
    // wall: the outer edge of the run-off stops the car and bleeds speed
    const wallAt = half + 9;
    this.wall = 0;
    if (Math.abs(q.lat) > wallAt) {
      const over = Math.abs(q.lat) - wallAt, sgn = Math.sign(q.lat);
      this.pos.x -= q.n.x * sgn * over; this.pos.z -= q.n.z * sgn * over;
      const hit = Math.abs(this.vel.dot(q.n));
      this.vel.addScaledVector(q.n, -this.vel.dot(q.n) * 1.4);
      this.vel.multiplyScalar(0.8); this.wall = hit;
    }
    // boost
    this.boostCd = Math.max(0, this.boostCd - dt);
    if (this.input.boost && this.boostCd <= 0 && !boosting && this.boostLeft <= 0) { this.boostLeft = s.boostTime; this.boostCd = s.boostCooldown; this.onBoost && this.onBoost(); }
    this.boostLeft = Math.max(0, this.boostLeft - dt);
    for (const pad of this.track.boostPads) if ((pad.pos.x - this.pos.x) ** 2 + (pad.pos.z - this.pos.z) ** 2 < 25 && this.boostLeft < 0.4) { this.boostLeft = 1.0; this.onBoost && this.onBoost(true); }
    this._sync(dt);
  }

  _sync(dt = 0.016) {
    this.object.position.copy(this.pos);
    this.object.rotation.y = this.heading;
    // body roll into corners and pitch under acceleration, for feel only
    const f = this.fwd(), vR = this.vel.dot(new THREE.Vector3(-f.z, 0, f.x));
    this.visualRoll = damp(this.visualRoll, clamp(-vR * 0.012 - this.input.steer * 0.03 * clamp(this.speed / 40, 0, 1), -0.12, 0.12), 8, dt);
    this.visualPitch = damp(this.visualPitch, clamp(-(this.input.throttle - this.input.brake) * 0.025, -0.04, 0.04), 6, dt);
    this.body.rotation.z = this.visualRoll; this.body.rotation.x = this.visualPitch;
  }
}
