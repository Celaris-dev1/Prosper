import Phaser from 'phaser';
import { MapLoader } from './MapLoader';
import { EntityFactory, BuiltEntities } from './EntityFactory';

export interface Span { from: number; to: number }
export interface PlatformDef { row: number; col: number; len: number }
export interface Point { col: number; row: number }
export interface EnemyDef { col: number; minCol: number; maxCol: number }

export interface LevelData {
  name: string;
  widthTiles: number;
  heightTiles: number;
  groundRow: number;
  ground: Span[];
  platforms: PlatformDef[];
  spikes: number[];
  gems: Point[];
  enemies: EnemyDef[];
  playerStart: Point;
  flag: Point;
}

export interface LevelConfig {
  tileSize?: number;
  gameWidth?: number;
  gameHeight?: number;
  levels: unknown[];
}

export interface Checkpoint {
  levelIndex: number;
  score: number;
  lives: number;
}

export const SCENE_KEYS = {
  PRELOADER: 'preloader',
  MAIN_MENU: 'main_menu',
  GAME: 'game',
  GAME_OVER: 'game_over',
} as const;

/**
 * LevelManager — owns level lifecycle: parse map data, build entities,
 * track progression, save checkpoints, and transition to game over.
 * Falls back to a safe default level when parsing fails.
 */
export class LevelManager {
  private loader: MapLoader;
  private factory: EntityFactory | null = null;
  private levels: LevelData[] = [];
  private levelIndex = 0;
  private built: BuiltEntities | null = null;
  private checkpoint: Checkpoint = { levelIndex: 0, score: 0, lives: 3 };
  private checkpointSaved = false;

  constructor(
    private scene: Phaser.Scene,
    config?: unknown,
    tileSize: number = 64,
  ) {
    this.loader = new MapLoader(tileSize);
    this.levels = this.loader.loadFromConfig(config);
    this.factory = new EntityFactory(scene, tileSize);
  }

  /** Load and build the current level. Returns built entity groups. */
  loadCurrentLevel(): BuiltEntities {
    return this.loadLevel(this.levelIndex);
  }

  loadLevel(index: number): BuiltEntities {
    if (index < 0 || index >= this.levels.length) {
      console.error(`[LevelManager] level index ${index} out of range, falling back to level 0`);
      index = 0;
    }
    this.levelIndex = index;
    const data = this.levels[index];
    this.built = this.factory!.build(data);
    this.scene.cameras.main.setBounds(0, 0, this.built.worldWidth, this.built.worldHeight);
    this.scene.physics.world.setBounds(0, 0, this.built.worldWidth, this.built.worldHeight + 256);
    return this.built;
  }

  getEntities(): BuiltEntities | null {
    return this.built;
  }

  getCurrentLevel(): LevelData {
    return this.levels[this.levelIndex];
  }

  getLevelIndex(): number {
    return this.levelIndex;
  }

  getLevelCount(): number {
    return this.levels.length;
  }

  getSpawn(): Phaser.Math.Vector2 {
    return this.built ? this.built.spawn : new Phaser.Math.Vector2(128, 384);
  }

  /** Save a checkpoint (respawn point) at the current progress. */
  saveCheckpoint(score: number, lives: number): void {
    this.checkpoint = { levelIndex: this.levelIndex, score, lives };
    this.checkpointSaved = true;
  }

  getCheckpoint(): Checkpoint {
    return { ...this.checkpoint };
  }

  hasCheckpoint(): boolean {
    return this.checkpointSaved;
  }

  /** Advance to the next level; returns false when the game is complete. */
  advanceLevel(): boolean {
    if (this.levelIndex + 1 >= this.levels.length) return false;
    this.levelIndex++;
    return true;
  }

  /** Transition to the game over scene, carrying final stats. */
  goToGameOver(finalScore: number, gemsCollected: number): void {
    this.scene.scene.start(SCENE_KEYS.GAME_OVER, {
      score: finalScore,
      gems: gemsCollected,
      levelIndex: this.levelIndex,
    });
  }

  /** Restart the game scene from the last checkpoint (or level 0). */
  restartFromCheckpoint(): void {
    this.levelIndex = this.checkpointSaved ? this.checkpoint.levelIndex : 0;
    this.scene.scene.start(SCENE_KEYS.GAME, {
      fromCheckpoint: true,
      score: this.checkpoint.score,
      lives: this.checkpoint.lives,
    });
  }

  /** Per-frame update: patrol enemies built by the factory. */
  update(delta: number): void {
    if (this.built) {
      this.factory!.updateEnemies(this.built.enemies, delta);
    }
  }

  /** Tear down built entities (call on scene shutdown). */
  destroy(): void {
    if (this.built) {
      this.built.gems.clear(true, true);
      this.built.enemies.clear(true, true);
      this.built.solids.clear(true, true);
      this.built.oneWay.clear(true, true);
      this.built.spikes.clear(true, true);
      this.built.flag.destroy();
      this.built.goal.destroy();
      this.built = null;
    }
  }
}