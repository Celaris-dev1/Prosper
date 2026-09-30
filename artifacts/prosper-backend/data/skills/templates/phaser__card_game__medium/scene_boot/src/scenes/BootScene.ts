import Phaser from 'phaser';
import { SCENE_KEYS } from './sceneKeys';
import { PreloadScene } from './PreloadScene';
import { ASSET_MANIFEST } from '../assets/AssetManifest';
import { PlaceholderFactory } from '../assets/PlaceholderFactory';

/**
 * Boot scene registered under the declared 'preloader' key.
 * Loads all card art, UI sprites and audio with a progress bar; failed
 * loads fall back to procedural placeholders and log warnings.
 */
export class BootScene extends Phaser.Scene {  preload() {
    const w = this.scale.width;
    const h = this.scale.height;

    this.progressBox = this.add.graphics();
    this.progressBox.fillStyle(0x222222, 0.8);
    this.progressBox.fillRect(w / 2 - 210, h / 2 - 40, 420, 60);

    this.progressBar = this.add.graphics();
    this.loadingText = this.add.text(w / 2, h / 2 - 70, 'Summoning the crypt...', {
      fontFamily: 'Georgia, serif', fontSize: '22px', color: '#c9b98a',
    }).setOrigin(0.5);
    this.pctText = this.add.text(w / 2, h / 2 + 40, '0%', {
      fontFamily: 'Georgia, serif', fontSize: '14px', color: '#8a8a8a',
    }).setOrigin(0.5);

    this.pipeline = new PreloadScene(this);
    this.pipeline.loadAll({
      onProgress: (pct: number) => {
        this.progressBar.clear();
        this.progressBar.fillStyle(0x8a1a1a, 1);
        this.progressBar.fillRect(w / 2 - 200, h / 2 - 30, 400 * pct, 40);
        this.pctText.setText(`${Math.round(pct * 100)}%`);
      },
      onFileError: (key: string) => {
        this.loadingText.setText(`Missing relic: ${key} — improvising...`);
      },
      onComplete: (failedKeys: string[]) => {
        this.loadDone = true;
        if (failedKeys.length > 0) {
          console.warn('[BootScene] assets failed, will retry:', failedKeys);
        }
      },
    });
  }

  create() {
    // Retry flaky loads once; anything still missing gets a placeholder.
    if (this.pipeline.failedKeys.length > 0) {
      this.pipeline.retryFailed();
      this.retryTimer = this.time.delayedCall(2500, () => {
        this.pipeline.applyPlaceholders();
        this.finishBoot();
      });
    } else {
      this.finishBoot();
    }
  }

  update(time: number, delta: number) {
    // Animate the loading label while assets stream in / retries run.
    if (!this.loadDone || this.pipeline.isRetrying) {
      const pulse = 0.6 + 0.4 * Math.sin(time / 250);
      this.loadingText.setAlpha(pulse);
    } else {
      this.loadingText.setAlpha(1);
    }
    if (this.progressBar) {
      this.progressBar.setDepth(10);
    }
  }

  private pipeline!: PreloadScene;
  private progressBar!: Phaser.GameObjects.Graphics;
  private progressBox!: Phaser.GameObjects.Graphics;
  private loadingText!: Phaser.GameObjects.Text;
  private pctText!: Phaser.GameObjects.Text;
  private loadDone: boolean = false;
  private retryTimer: number = 0;

  constructor() {
    super(SCENE_KEYS.PRELOADER);
  }

  

  

  private finishBoot(): void {
    // Guarantee every image key exists before gameplay scenes run.
    const created = PlaceholderFactory.ensureAllPlaceholders(this, ASSET_MANIFEST);
    if (created > 0) {
      console.warn(`[BootScene] created ${created} placeholder textures for missing assets.`);
    }
    this.cameras.main.fadeOut(300, 0, 0, 0);
    this.cameras.main.once(Phaser.Cameras.Scene2D.EFFECT_COMPLETE, () => {
      this.scene.start(SCENE_KEYS.MAIN_MENU);
    });
  }

  
}