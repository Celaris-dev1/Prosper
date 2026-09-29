import Phaser from 'phaser';
import { Beetle, BeetleConfig } from './Beetle';
import { Spike, SpikeConfig } from './Spike';
import rawConfig from './enemy_config.json';

export interface EnemySpawnDef {
  type: 'beetle' | 'spike';
  x: number;
  y: number;
  minX?: number;
  maxX?: number;
  speed?: number;
}

export interface EnemyHooks {
  onStomp: (points: number) => void;
  onPlayerHurt: (sourceX: number) => void;
}

interface EnemyConfigShape {
  beetle?: { speed?: number; scale?: number; stompPoints?: number };
  spike?: { scale?: number };
}

function readConfig(): EnemyConfigShape {
  if (!rawConfig || typeof rawConfig !== 'object') return {};
  return rawConfig as EnemyConfigShape;
}

/**
 * Owns all beetles and spikes for a level: pooled spawning, patrol updates,
 * and collision wiring against the player's sprite. Recovers gracefully from
 * malformed spawn definitions and missing textures.
 */
export class EnemyManager {
  readonly beetleGroup: Phaser.Physics.Arcade.Group;
  readonly spikeGroup: Phaser.Physics.Arcade.StaticGroup;
  private beetles: Beetle[] = [];
  private spikes: Spike[] = [];
  private hooks: EnemyHooks | null = null;
  private stompPoints = 50;
  private cfg = readConfig();

  constructor(private scene: Phaser.Scene) {
    this.beetleGroup = scene.physics.add.group({ allowGravity: true });
    this.spikeGroup = scene.physics.add.staticGroup();
    if (this.cfg.beetle && typeof this.cfg.beetle.stompPoints === 'number') {
      this.stompPoints = this.cfg.beetle.stompPoints;
    }
  }

  /** Spawn a batch of enemies from (possibly malformed) level data. */
  spawn(defs: EnemySpawnDef[]): void {
    if (!Array.isArray(defs)) return;
    for (const d of defs) {
      if (!d || typeof d.x !== 'number' || typeof d.y !== 'number') continue;
      if (d.type === 'beetle') this.spawnBeetle(d);
      else if (d.type === 'spike') this.spawnSpike(d);
    }
  }

  private spawnBeetle(d: EnemySpawnDef): void {
    const minX = typeof d.minX === 'number' ? d.minX : d.x - 128;
    const maxX = typeof d.maxX === 'number' ? d.maxX : d.x + 128;
    const beetle = new Beetle(this.scene, {
      x: d.x,
      y: d.y,
      minX,
      maxX,
      speed: typeof d.speed === 'number' ? d.speed : this.cfg.beetle?.speed,
      scale: this.cfg.beetle?.scale,
    } as BeetleConfig);
    this.beetleGroup.add(beetle.sprite);
    this.beetles.push(beetle);
  }

  private spawnSpike(d: EnemySpawnDef): void {
    const spike = new Spike(this.scene, { x: d.x, y: d.y, scale: this.cfg.spike?.scale } as SpikeConfig);
    this.spikeGroup.add(spike.sprite);
    this.spikes.push(spike);
  }

  /**
   * Wire collisions: beetles collide with solids; the player overlaps beetles
   * (stomp from above, hurt otherwise) and spikes (always hurt).
   */
  attach(
    playerSprite: Phaser.Physics.Arcade.Sprite,
    solids: Phaser.Physics.Arcade.StaticGroup,
    hooks: EnemyHooks,
  ): void {
    this.hooks = hooks;
    this.scene.physics.add.collider(this.beetleGroup, solids);
    this.scene.physics.add.overlap(playerSprite, this.beetleGroup, (_p, e) => {
      const beetle = this.beetles.find((b) => b.sprite === e);
      if (!beetle || beetle.squashed || !beetle.sprite.active) return;
      const pb = playerSprite.body as Phaser.Physics.Arcade.Body;
      if (beetle.isStompedBy(pb)) {
        beetle.squash(this.scene);
        pb.setVelocityY(-480);
        hooks.onStomp(this.stompPoints);
      } else {
        hooks.onPlayerHurt(beetle.sprite.x);
      }
    });
    this.scene.physics.add.overlap(playerSprite, this.spikeGroup, (_p, s) => {
      hooks.onPlayerHurt((s as Phaser.Physics.Arcade.Sprite).x);
    });
  }

  /** Per-frame patrol AI for every live beetle. */
  update(): void {
    for (const b of this.beetles) b.update();
  }

  /** Clear everything (level restart). Sprites are pooled via Phaser groups. */
  clear(): void {
    for (const b of this.beetles) b.destroy();
    for (const s of this.spikes) s.destroy();
    this.beetles = [];
    this.spikes = [];
    this.hooks = null;
  }

  get stompedCount(): number {
    return this.beetles.filter((b) => b.squashed).length;
  }
}