import Phaser from 'phaser';
import { gameConfig } from './config';
import { BootScene } from './boot_scene';
import { MainMenuScene } from './main_menu';
import { GameplayScene } from './gameplay';
import { GameOverScene } from './game_over';
import { UIManager } from './ui_system';
import { ScoreDifficultySystem } from './score_difficulty';
import { AssetManifest } from './asset_manifest';
import { CoreGameplay } from './core_gameplay';

export class Game extends Phaser.Game {
  constructor() {
    // Register all scenes
    gameConfig.scene = [
      BootScene,
      MainMenuScene,
      GameplayScene,
      GameOverScene
    ];
    super(gameConfig);

    // Initialize UI system
    UIManager.init(this);

    // Initialize score/difficulty system
    ScoreDifficultySystem.init(this);

    // Initialize core gameplay systems (snake, food, collisions)
    CoreGameplay.init(this);

    // Load assets from manifest
    this.loadAssets();

    // Start boot scene
    this.scene.start('BootScene');
  }

  private loadAssets(): void {
    // Use AssetManifest to load all assets
    AssetManifest.load(this);
  }
}