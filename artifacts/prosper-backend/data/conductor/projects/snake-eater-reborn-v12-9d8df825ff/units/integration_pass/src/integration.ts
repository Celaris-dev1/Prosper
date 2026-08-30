import Phaser from 'phaser';
import { DesignManager } from '../design_subagent';
import { AssetManifest } from '../asset_manifest';
import { GameplayManager } from '../core_gameplay';
import { UIManager } from '../ui_system';
import { gameConfig } from './config';

export class MainScene extends Phaser.Scene {
  private designManager!: DesignManager;
  private assetManifest!: AssetManifest;
  private gameplayManager!: GameplayManager;
  private uiManager!: UIManager;

  constructor() {
    super('MainScene');
  }

  preload(): void {
    this.designManager = new DesignManager(this);
    this.assetManifest = new AssetManifest(this);
    this.gameplayManager = new GameplayManager(this);
    this.uiManager = new UIManager(this);

    // Load all assets defined in the asset manifest
    this.assetManifest.loadAssets();
  }

  create(): void {
    this.designManager.create();
    this.gameplayManager.create();
    this.uiManager.create();
  }

  update(time: number, delta: number): void {
    this.gameplayManager.update(time, delta);
    this.uiManager.update(time, delta);
  }
}

export function createGame(): Phaser.Game {
  const config: Phaser.Types.Core.GameConfig = {
    ...gameConfig,
    scene: [MainScene]
  };
  return new Phaser.Game(config);
}