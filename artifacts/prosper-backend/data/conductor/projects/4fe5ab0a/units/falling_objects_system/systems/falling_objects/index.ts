import Phaser from 'phaser';
import { spawnFallingObject } from './spawner.js';
import { applyFallMotion } from './motion.js';
import { cleanupOffscreenObjects } from './cleanup.js';

export interface FallingObjectConfig {
  /** Spawn interval in milliseconds */
  spawnInterval: number;
  /** Probability (0‑1) that a spawned object is a bomb */
  bombProbability: number;
  /** Falling speed in pixels per second */
  fallSpeed: number;
  /** Maximum number of objects allowed simultaneously */
  maxObjects: number;
}

/** Central manager for falling objects (coins & bombs). */
export class FallingObjectsSystem {
  private scene: Phaser.Scene;
  private group: Phaser.GameObjects.Group;
  private config: FallingObjectConfig;
  private timerEvent?: Phaser.Time.TimerEvent;
  private active: boolean = false;

  constructor(scene: Phaser.Scene, config?: Partial<FallingObjectConfig>) {
    this.scene = scene;
    // default configuration
    const defaultConfig: FallingObjectConfig = {
      spawnInterval: 1000,
      bombProbability: 0.2,
      fallSpeed: 150,
      maxObjects: 30,
    };
    this.config = { ...defaultConfig, ...config };
    this.group = this.scene.add.group({
      classType: Phaser.GameObjects.Image,
      runChildUpdate: true,
    });
  }

  /** Start spawning and moving objects. */
  start() {
    if (this.active) return;
    this.active = true;
    this.timerEvent = this.scene.time.addEvent({
      delay: this.config.spawnInterval,
      loop: true,
      callback: () => {
        if (this.group.getLength() < this.config.maxObjects) {
          spawnFallingObject(this.scene, this.group, this.config);
        }
      },
    });
    // Hook into the scene's update loop
    this.scene.events.on('update', this.update, this);
  }

  /** Stop all activity and clean up. */
  stop() {
    if (!this.active) return;
    this.active = false;
    this.timerEvent?.remove(false);
    this.scene.events.off('update', this.update, this);
    this.group.clear(true, true);
  }

  /** Called each frame by the scene. */
  private update(time: number, delta: number) {
    if (!this.active) return;
    applyFallMotion(this.group, this.config.fallSpeed, delta);
    cleanupOffscreenObjects(this.group, this.scene.scale.height);
  }

  /** Expose the underlying group for external queries (e.g., collisions). */
  getGroup(): Phaser.GameObjects.Group {
    return this.group;
  }
}