import Phaser from 'phaser';
import { Checkpoint } from './Checkpoint';

export interface LevelData {
  id: string;
  width: number;
  height: number;
  tileSize: number;
  groundY: number;
  checkpoints: { x: number; y: number }[];
  nextLevelId?: string;
  transitionX?: number;
}

export class LevelManager {
  private scene: Phaser.Scene;
  private currentLevel: LevelData | null = null;
  private checkpoints: Checkpoint[] = [];
  private activeCheckpoint: Checkpoint | null = null;
  private groundLayer: Phaser.GameObjects.Rectangle | null = null;
  private playerSpawn: { x: number; y: number } = { x: 100, y: 300 };

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  loadLevel(levelData: LevelData): void {
    this.currentLevel = levelData;

    // Remove previous ground if exists
    if (this.groundLayer) {
      this.groundLayer.destroy();
    }

    // Create ground rectangle as a static physics body
    this.groundLayer = this.scene.add.rectangle(
      levelData.width / 2,
      levelData.groundY,
      levelData.width,
      20,
      0x00aa00
    );
    this.scene.physics.add.existing(this.groundLayer, true);

    // Set camera bounds to level size
    this.scene.cameras.main.setBounds(0, 0, levelData.width, levelData.height);

    // Clear old checkpoints
    this.checkpoints.forEach(cp => cp.destroy());
    this.checkpoints = [];

    // Create checkpoints
    this.checkpoints = levelData.checkpoints.map(cp => new Checkpoint(this.scene, cp.x, cp.y));

    // Set spawn to first checkpoint or default
    if (this.checkpoints.length > 0) {
      this.playerSpawn = { x: this.checkpoints[0].x, y: this.checkpoints[0].y };
    } else {
      this.playerSpawn = { x: 100, y: levelData.groundY - 50 };
    }

    this.activeCheckpoint = null;
  }

  getSpawnPoint(): { x: number; y: number } {
    return this.playerSpawn;
  }

  setActiveCheckpoint(checkpoint: Checkpoint): void {
    if (this.activeCheckpoint) {
      this.activeCheckpoint.deactivate();
    }
    this.activeCheckpoint = checkpoint;
    checkpoint.activate();
    this.playerSpawn = { x: checkpoint.x, y: checkpoint.y };
  }

  respawnPlayer(player: Phaser.GameObjects.Rectangle): void {
    player.setPosition(this.playerSpawn.x, this.playerSpawn.y);
    player.setVelocity(0, 0);
  }

  update(player: Phaser.GameObjects.Rectangle): void {
    if (!this.currentLevel) return;

    // Check checkpoint overlap
    for (const cp of this.checkpoints) {
      if (!cp.active && Phaser.Geom.Intersects.RectangleToRectangle(
        player.getBounds(),
        cp.getBounds()
      )) {
        this.setActiveCheckpoint(cp);
      }
    }

    // Check level transition
    if (this.currentLevel.transitionX !== undefined && player.x > this.currentLevel.transitionX) {
      this.transitionToNextLevel();
    }
  }

  private transitionToNextLevel(): void {
    if (!this.currentLevel?.nextLevelId) return;
    // In a real implementation, this would load the next level data.
    // For now, we just log and keep the same level.
    console.log(`Transition to level: ${this.currentLevel.nextLevelId}`);
    // Placeholder: reload same level
    this.loadLevel(this.currentLevel);
  }
}