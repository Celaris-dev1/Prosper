import Phaser from 'phaser';
import { TrackSystem } from '../track_system/TrackSystem';

export interface AiDriverOptions {
  scene: Phaser.Scene;
  track: TrackSystem;
  texture?: string;
  maxSpeed?: number;
  aggression?: number;
  skill?: number;
  startPosition?: { x: number; y: number; rotation: number };
  waypointOffset?: number;
}

export class AiDriver {
  readonly scene: Phaser.Scene;
  readonly car: Phaser.Physics.Arcade.Image;
  readonly body: Phaser.Physics.Arcade.Body;
  readonly track: TrackSystem;
  readonly textureKey: string;
  readonly maxSpeed: number;

  private readonly aggression: number;
  private readonly skill: number;
  private readonly waypoints: { x: number; y: number }[];
  private waypointIndex: number;
  private destroyed = false;
  private targetCar: { x: number; y: number } | null = null;
  private rubberBandBoost = 0;
  private raceActive = false;
  private currentSpeed = 0;
  private readonly accel = 120;
  private readonly brakeAccel = 200;
  private readonly maxAngToTarget = 35 * Math.PI / 180;

  constructor(options: AiDriverOptions) {
    const { scene, track, texture = 'car_red_1', maxSpeed = 200, aggression = 0.8, skill = 0.7, startPosition, waypointOffset = 0 } = options;
    this.scene = scene;
    this.track = track;
    this.textureKey = texture;
    this.maxSpeed = maxSpeed;
    this.aggression = aggression;
    this.skill = skill;

    if (!scene.textures.exists(texture)) {
      throw new Error(`Texture "${texture}" is not loaded.`);
    }

    const start = startPosition || track.getStartPosition();
    this.car = scene.physics.add.image(start.x, start.y, texture);
    this.car.setDepth(5);
    this.car.setOrigin(0.5, 0.5);
    this.car.setRotation(start.rotation);
    this.car.setScale(0.5);
    this.body = this.car.body as Phaser.Physics.Arcade.Body;
    this.body.setCircle(Math.max(this.car.width, this.car.height) * 0.42, 0, 0);
    this.body.setCollideWorldBounds(false);
    this.body.setDrag(0.85);
    this.body.setVelocity(0, 0);

    // Use the track's center line waypoints (centre of every road tile in loop
    // order). Snap the AI onto the closest forward waypoint so every car drives
    // forward along the racing line from its grid slot; lateral stagger comes
    // from the start-grid placement, not from jumping ahead on the loop.
    const allWps = track.getWaypoints();
    this.waypoints = allWps;
    let bestIdx = 0;
    if (this.waypoints.length > 0) {
      let bestDist = Infinity;
      for (let i = 0; i < this.waypoints.length; i++) {
        const wp = this.waypoints[i];
        if (!wp) continue;
        const d = Math.hypot(wp.x - start.x, wp.y - start.y);
        if (d < bestDist) { bestDist = d; bestIdx = i; }
      }
      // Aim for the next waypoint after the closest one so we drive forward.
      this.waypointIndex = (bestIdx + 1) % this.waypoints.length;
    } else {
      this.waypointIndex = 0;
    }
    if (this.waypoints.length < 2) {
      this.waypoints.push({ x: start.x, y: start.y });
      this.waypoints.push({ x: start.x + 100, y: start.y });
      this.waypointIndex = 1;
    }

    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, this.destroy, this);
    scene.events.once(Phaser.Scenes.Events.DESTROY, this.destroy, this);
  }

  setPlayerTarget(target: { x: number; y: number } | null): void {
    this.targetCar = target;
  }

  setRaceActive(active: boolean): void {
    this.raceActive = active;
  }

  update(dt: number): void {
    if (this.destroyed || !this.car.active) return;
    if (!this.raceActive) {
      this.body.setVelocity(0, 0);
      this.currentSpeed = 0;
      return;
    }
    if (this.waypoints.length < 2) return;

    const n = this.waypoints.length;
    const idx = this.waypointIndex % n;
    const target = this.waypoints[idx];
    const nextTarget = this.waypoints[(idx + 1) % n];
    const nextNext = this.waypoints[(idx + 2) % n];
    if (!target || !nextTarget) return;

    // Look-ahead steering (look-ahead = 1): when close to the current target,
    // aim at the following waypoint so we carry speed through the turn.
    const dx = target.x - this.car.x;
    const dy = target.y - this.car.y;
    const dist = Math.hypot(dx, dy);

    let lx = target.x, ly = target.y;
    if (dist < 96 && nextTarget) {
      const t = Math.min(1, (96 - dist) / 96);
      lx = target.x + (nextTarget.x - target.x) * t;
      ly = target.y + (nextTarget.y - target.y) * t;
    }

    // Desired forward direction (angle toward look-ahead point)
    const desiredAngle = Math.atan2(ly - this.car.y, lx - this.car.x);
    const forwardAngle = this.car.rotation - Math.PI / 2;

    // Angle between current forward direction and desired direction
    let angToTarget = Math.abs(((desiredAngle - forwardAngle + Math.PI) % (Math.PI * 2)) - Math.PI);

    // Steer toward the look-ahead point with look-ahead = 1
    let targetRotation = desiredAngle + Math.PI / 2;
    let rotDiff = ((targetRotation - this.car.rotation + Math.PI * 3) % (Math.PI * 2)) - Math.PI;
    this.car.rotation += rotDiff * 0.09 * (0.5 + this.skill);

    // Brake into corners: reduce speed when the angle to the next waypoint > 35 deg
    let targetSpeed = this.maxSpeed * (0.8 + this.skill * 0.3);
    const cornerFactor = 1 - Math.min(1, Math.max(0, angToTarget - this.maxAngToTarget) / (Math.PI / 2 - this.maxAngToTarget));
    targetSpeed *= cornerFactor;

    // Predict upcoming turn: angle between the car->target path segment and
    // the target->next path segment. A sharp upcoming turn means brake earlier.
    if (nextTarget && nextNext) {
      const a1 = Math.atan2(dy, dx);
      const a2 = Math.atan2(nextNext.y - nextTarget.y, nextNext.x - nextTarget.x);
      const turnDelta = Math.abs(((a2 - a1 + Math.PI) % (Math.PI * 2)) - Math.PI);
      if (turnDelta > this.maxAngToTarget) {
        const sharpness = Math.min(1, (turnDelta - this.maxAngToTarget) / (Math.PI / 2 - this.maxAngToTarget));
        targetSpeed *= 0.4 + 0.6 * (1 - sharpness);
      }
    }

    // Rubber-banding: catch up to player if far behind
    if (this.targetCar) {
      const pdx = this.targetCar.x - this.car.x;
      const pdy = this.targetCar.y - this.car.y;
      const pDist = Math.hypot(pdx, pdy);
      if (pDist > 300) {
        targetSpeed *= (1 + this.aggression * 0.15);
      }
    }

    // Apply acceleration / deceleration
    const step = Math.min(dt / 16.67, 2);
    if (targetSpeed > this.currentSpeed) {
      this.currentSpeed = Math.min(targetSpeed, this.currentSpeed + this.accel * step);
    } else {
      this.currentSpeed = Math.max(targetSpeed, this.currentSpeed - this.brakeAccel * step);
    }
    this.currentSpeed = Phaser.Math.Linear(this.currentSpeed, targetSpeed, 0.04 * step);

    const vx = Math.cos(forwardAngle) * this.currentSpeed;
    const vy = Math.sin(forwardAngle) * this.currentSpeed;
    this.body.velocity.x = vx;
    this.body.velocity.y = vy;

    if (this.rubberBandBoost > 0) {
      this.body.velocity.x += Math.cos(forwardAngle) * this.rubberBandBoost;
      this.body.velocity.y += Math.sin(forwardAngle) * this.rubberBandBoost;
      this.rubberBandBoost *= 0.92;
    }

    // Switch to the next waypoint when within ~48px
    if (dist < 48) {
      this.waypointIndex = (this.waypointIndex + 1) % n;
    }
  }

  boost(durationMs: number): void {
    this.rubberBandBoost = this.maxSpeed * 0.6;
  }

  destroy(): void {
    if (this.destroyed) return;
    this.destroyed = true;
    this.car.destroy();
  }
}
