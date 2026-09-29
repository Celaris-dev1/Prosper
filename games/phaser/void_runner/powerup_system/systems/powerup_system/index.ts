import type Phaser from 'phaser';
import {
  DROP_TEXTURES,
  SFX_PICKUP,
  isPowerupType,
  type PowerupType,
} from './constants';
import { DropSpawner, rollDrop, type Rng } from './drops';
import { PlayerEffects } from './effects';

export { POWERUP_TYPES, DROP_RATES, DURATIONS, isPowerupType } from './constants';
export type { PowerupType } from './constants';
export { DropSpawner, rollDrop } from './drops';
export type { Rng } from './drops';
export { PlayerEffects } from './effects';
export type { EffectState } from './effects';

export interface PowerupSystemOptions {
  player?: Phaser.GameObjects.GameObject | any;
  rng?: Rng;
  onPickup?: (type: PowerupType, drop: any) => void;
  onExpire?: (type: PowerupType) => void;
}

/**
 * PowerupSystem — drops and manages shield / double-shot upgrades from
 * wrecked enemies. Owns the falling-drop group, the pickup overlap, and
 * the temporary-duration effect timers on the player.
 */
export class PowerupSystem {
  readonly scene: Phaser.Scene;
  readonly spawner: DropSpawner;
  readonly effects: PlayerEffects;
  player: any;
  private rng: Rng;
  private onPickup?: (type: PowerupType, drop: any) => void;
  private onExpire?: (type: PowerupType) => void;
  private overlapWired = false;
  private pickedThisFrame = new WeakSet<object>();

  constructor(scene: Phaser.Scene, options: PowerupSystemOptions = {}) {
    this.scene = scene;
    this.player = options.player ?? null;
    this.rng = options.rng ?? (() => (scene.rnd ? scene.rnd.frac() : Math.random()));
    this.onPickup = options.onPickup;
    this.onExpire = options.onExpire;
    this.effects = new PlayerEffects(scene);
    this.spawner = new DropSpawner(scene);
  }

  setPlayer(player: any): void {
    this.player = player;
    this.wireOverlap();
  }

  get drops(): Phaser.Physics.Arcade.Group {
    return this.spawner.drops;
  }

  /** Called by combat hooks when an enemy is destroyed. May drop a powerup. */
  onEnemyDestroyed(enemy: any): PowerupType | null {
    if (!enemy || !Number.isFinite(Number(enemy?.x)) || !Number.isFinite(Number(enemy?.y))) return null;
    const type = rollDrop(this.rng);
    if (!type) return null;
    this.spawner.spawn(Number(enemy.x), Number(enemy.y), type);
    return type;
  }

  /** Manually spawn a specific powerup (debug / scripted waves). */
  spawn(x: number, y: number, type: PowerupType): any | null {
    return this.spawner.spawn(x, y, type);
  }

  /** Frame update: cull dead drops, expire finished timers. */
  update(time?: number, _delta?: number): void {
    const now = Number.isFinite(time) ? Number(time) : this.scene.time.now;
    this.spawner.cull(now);
    const expired = this.effects.update(now);
    for (const type of expired) {
      this.onExpire?.(type);
      this.scene.events.emit('powerup:expired', type);
    }
  }

  /** Programmatic pickup (used by overlap handler and tests). */
  collect(drop: any): PowerupType | null {
    if (!drop || !drop.active) return null;
    if (this.pickedThisFrame.has(drop)) return null; // dedup overlapping pickups
    this.pickedThisFrame.add(drop);
    const raw = typeof drop.getData === 'function' ? drop.getData('powerupType') : null;
    if (!isPowerupType(raw)) {
      drop.destroy();
      return null;
    }
    const type: PowerupType = raw;
    const now = this.scene.time.now;
    this.effects.apply(type, now);
    if (this.scene.sound && typeof this.scene.sound.play === 'function' && this.scene.cache?.audio?.exists?.(SFX_PICKUP)) {
      this.scene.sound.play(SFX_PICKUP);
    }
    this.scene.events.emit('powerup:picked', { type, texture: DROP_TEXTURES[type] });
    this.onPickup?.(type, drop);
    drop.destroy();
    return type;
  }

  hasShield(): boolean {
    return this.effects.hasShield();
  }

  hasDoubleShot(): boolean {
    return this.effects.hasDoubleShot();
  }

  reset(): void {
    this.effects.reset();
    this.spawner.drops.clear(true, true);
  }

  private wireOverlap(): void {
    if (this.overlapWired || !this.player) return;
    this.overlapWired = true;
    this.scene.physics.add.overlap(
      this.player,
      this.spawner.drops,
      (playerOrDrop: any, dropOrPlayer: any) => {
        // Overlap pair order is not guaranteed — identify by data tag.
        const drop = isPowerupType(
          typeof dropOrPlayer?.getData === 'function' ? dropOrPlayer.getData('powerupType') : null,
        )
          ? dropOrPlayer
          : playerOrDrop;
        if (drop && typeof drop.getData === 'function' && isPowerupType(drop.getData('powerupType'))) {
          this.collect(drop);
        }
      },
    );
  }
}