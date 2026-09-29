import type Phaser from 'phaser';
import {
  DROP_FALL_SPEED,
  DROP_FALL_SPEED_VARIANCE,
  DROP_GATE_RATE,
  DROP_LIFETIME_MS,
  DROP_RATES,
  DROP_SPIN_SPEED,
  DROP_TEXTURES,
  POWERUP_TYPES,
  isPowerupType,
  type PowerupType,
} from './constants';

export type Rng = () => number;

/**
 * Rolls whether a wrecked enemy drops a powerup, and which kind.
 * Deterministic given the RNG sequence, so tests can seed it.
 * Returns null when no drop occurs.
 */
export function rollDrop(rng: Rng): PowerupType | null {
  if (typeof rng !== 'function') return null;
  const gate = rng();
  if (!Number.isFinite(gate) || gate > DROP_GATE_RATE) return null;
  const roll = rng();
  if (!Number.isFinite(roll)) return null;
  let cumulative = 0;
  for (const type of POWERUP_TYPES) {
    cumulative += DROP_RATES[type];
    if (roll < cumulative) return type;
  }
  return null;
}

/**
 * Spawns falling powerup sprites into a physics group.
 * Bodies are created through the physics factory (group.create) so they
 * collide/overlap correctly; velocity is set AFTER the group add.
 */
export class DropSpawner {
  private scene: Phaser.Scene;
  private group: Phaser.Physics.Arcade.Group;

  constructor(scene: Phaser.Scene, group?: Phaser.Physics.Arcade.Group) {
    this.scene = scene;
    this.group =
      group ??
      scene.physics.add.group({
        allowGravity: false,
        runChildUpdate: false,
      });
  }

  get drops(): Phaser.Physics.Arcade.Group {
    return this.group;
  }

  spawn(x: number, y: number, type: PowerupType): Phaser.Physics.Arcade.Image | null {
    if (!isPowerupType(type)) return null;
    const px = Number.isFinite(x) ? Phaser.Math.Clamp(x, 0, Number(this.scene.scale?.width ?? 800)) : 0;
    const py = Number.isFinite(y) ? y : 0;
    const drop = this.group.create(px, py, DROP_TEXTURES[type]) as Phaser.Physics.Arcade.Image;
    if (!drop) return null;
    drop.setData('powerupType', type);
    drop.setData('spawnedAt', this.scene.time.now);
    drop.setDepth(4);
    const body = drop.body as Phaser.Physics.Arcade.Body;
    body.allowGravity = false;
    const speed = DROP_FALL_SPEED + (rng01(this.scene) * DROP_FALL_SPEED_VARIANCE);
    drop.setVelocityY(speed);
    if (typeof drop.setAngularVelocity === 'function') {
      drop.setAngularVelocity((rng01(this.scene) - 0.5) * 2 * DROP_SPIN_SPEED);
    }
    drop.setCollideWorldBounds(false);
    return drop;
  }

  /** Removes drops that fell off-screen or outlived DROP_LIFETIME_MS. */
  cull(now: number): number {
    const height = Number(this.scene.scale?.height ?? 600);
    let culled = 0;
    const children = this.group.getChildren() as Phaser.Physics.Arcade.Image[];
    for (const drop of children) {
      const spawnedAt = Number(drop.getData('spawnedAt')) || 0;
      const offScreen = drop.y > height + 64 || drop.y < -128;
      const tooOld = now - spawnedAt > DROP_LIFETIME_MS;
      if (!drop.active || offScreen || tooOld) {
        drop.destroy();
        culled++;
      }
    }
    return culled;
  }
}

function rng01(scene: Phaser.Scene): number {
  const v = scene.rnd ? scene.rnd.frac() : Math.random();
  return Number.isFinite(v) ? v : Math.random();
}