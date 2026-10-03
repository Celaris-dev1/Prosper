// A driver that follows the track spline: looks ahead by speed, brakes for curvature, keeps a lane offset,
// has a skill factor, and gets mild rubber-banding so the pack stays together without cheating visibly.
import { clamp } from '../runtime/index.js';

export class AIDriver {
  constructor(car, track, { skill = 0.9, lane = 0, difficulty = 1 } = {}) {
    this.car = car; this.track = track; this.skill = skill; this.lane = lane; this.difficulty = difficulty;
    this.mistake = 0; this.nextMistake = 4 + Math.random() * 8;
  }

  update(dt, playerProgress = 0) {
    const c = this.car, t = this.track;
    this.nextMistake -= dt;
    if (this.nextMistake <= 0) { this.mistake = 0.5 + Math.random() * 0.5; this.nextMistake = 6 + Math.random() * 10; }   // a short lapse
    this.mistake = Math.max(0, this.mistake - dt);
    const look = clamp(8 + c.speed * 0.55, 10, 42);
    const target = t.ahead(c.index, look).clone();
    const n = t.nrm[(c.index + Math.round(look / t.step)) % t.N];
    const wantLane = clamp(this.lane, -t.half + 2.5, t.half - 2.5);
    target.x += n.x * wantLane; target.z += n.z * wantLane;
    // steering toward the target
    const dx = target.x - c.pos.x, dz = target.z - c.pos.z;
    const want = Math.atan2(dx, dz);
    let diff = want - c.heading; while (diff > Math.PI) diff -= Math.PI * 2; while (diff < -Math.PI) diff += Math.PI * 2;
    c.input.steer = clamp(diff * 1.9, -1, 1) * (this.mistake > 0 ? 0.55 : 1);
    // speed plan: slow for the sharpest bend within the lookahead
    let curv = 0; for (let m = 6; m <= 40; m += 8) curv = Math.max(curv, t.curvature((c.index + Math.round(m / t.step)) % t.N, 16));
    const cornerSpeed = clamp(58 / (1 + curv * 95), 24, c.spec.maxSpeed);
    // rubber band: a driver far ahead of the player eases off, one far behind pushes
    const gap = c.progress - playerProgress;
    const band = clamp(1 - gap * 0.12, 0.88, 1.08);
    const target_v = cornerSpeed * this.skill * this.difficulty * band * (this.mistake > 0 ? 0.8 : 1);
    const v = c.vel.length();
    c.input.throttle = v < target_v ? 1 : 0;
    c.input.brake = v > target_v + 4 ? clamp((v - target_v) / 20, 0, 1) : 0;
    c.input.boost = false; c.input.drift = false;
  }
}
