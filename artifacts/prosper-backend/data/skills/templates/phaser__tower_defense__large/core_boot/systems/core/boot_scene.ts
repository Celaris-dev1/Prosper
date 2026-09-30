import Phaser from 'phaser';
import { SCENE_KEYS, FALLBACK_SCENE, isSceneKey } from './config';
import { SceneRegistry } from './scene_registry';
import { loadAllAssets, ASSET_MANIFEST } from './asset_manifest';
import { ErrorHandler } from './error_handler';

/**
 * Boot / preloader scene. Registered under the declared key 'preloader'.
 * Loads every catalog asset once, renders the loading progress with real
 * catalog textures (no placeholder shapes), applies the retry-once-then-
 * error-screen policy on load failure, validates the target scene key, and
 * starts the main_menu scene (or the safe fallback).
 */
export class BootScene extends Phaser.Scene {  preload() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor('#1c2b1e');

    // Loading UI built from real catalog textures — never placeholder shapes.
    const pad = 24;
    const barWidth = width - pad * 2;
    const segments = 20;
    const segW = barWidth / segments;
    const barY = height * 0.62;
    for (let i = 0; i < segments; i++) {
      const seg = this.add.image(pad + segW * (i + 0.5), barY, 'tile_dirt_path');
      seg.setDisplaySize(segW - 2, 18).setAlpha(0.25).setTint(0x555555);
      this.barSprites.push(seg);
    }
    this.spinner = this.add.image(width / 2, height * 0.42, 'turret_gun')
      .setDisplaySize(72, 72).setDepth(10);
    this.titleText = this.add.text(width / 2, height * 0.3, 'BASTION PASS', {
      fontFamily: 'Arial Black, Arial, sans-serif',
      fontSize: '40px',
      color: '#ffe47a',
      stroke: '#1a1a1a',
      strokeThickness: 6,
    }).setOrigin(0.5).setDepth(10);
    this.add.text(width / 2, barY + 40, 'Defend the keep. Art: CC0 / CC-BY contributors.', {
      fontFamily: 'Arial, sans-serif', fontSize: '12px', color: '#a8b5a0',
    }).setOrigin(0.5).setDepth(10);

    this.load.on('progress', (value: number) => {
      const filled = Math.round(value * this.barSprites.length);
      this.barSprites.forEach((seg, i) => {
        seg.setAlpha(i < filled ? 1 : 0.25).clearTint();
      });
    });

    this.load.on('loaderror', (fileObj: Phaser.Loader.File) => {
      this.errorHandler.handleLoadError(fileObj.key);
    });

    loadAllAssets(this, ASSET_MANIFEST);
  }

  create() {
    if (this.errorHandler.isFatal()) {
      this.renderErrorScreen();
      return;
    }
    this.startTargetScene(this.targetScene);
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  private barSprites: Phaser.GameObjects.Image[] = [];
  private spinner!: Phaser.GameObjects.Image;
  private titleText!: Phaser.GameObjects.Text;
  private errorHandler: ErrorHandler = new ErrorHandler();
  private targetScene: string = FALLBACK_SCENE;

  constructor() {
    super({ key: SCENE_KEYS.BOOT });
  }

  

  

  /** Validate the requested scene key and start it, or the safe fallback. */
  startTargetScene(key: string): void {
    const target = isSceneKey(key) ? key : FALLBACK_SCENE;
    this.scene.start(target);
  }

  /** Fatal-load error screen, built from catalog textures. */
  private renderErrorScreen(): void {
    const { width, height } = this.scale;
    this.add.image(width / 2, height / 2, 'ui_panel')
      .setDisplaySize(width * 0.7, height * 0.4).setAlpha(0.9).setDepth(20);
    this.add.text(width / 2, height * 0.42, 'ASSET LOAD FAILED', {
      fontFamily: 'Arial Black, Arial, sans-serif',
      fontSize: '32px',
      color: '#ff6b5e',
      stroke: '#1a1a1a',
      strokeThickness: 5,
    }).setOrigin(0.5).setDepth(21);
    this.add.text(width / 2, height * 0.55, this.errorHandler.summary(), {
      fontFamily: 'Arial, sans-serif',
      fontSize: '16px',
      color: '#e8e8e8',
      wordWrap: { width: width * 0.6 },
    }).setOrigin(0.5).setDepth(21);
  }
}

export default BootScene;