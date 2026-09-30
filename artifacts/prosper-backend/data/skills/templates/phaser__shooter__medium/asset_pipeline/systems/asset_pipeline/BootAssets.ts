import Phaser from 'phaser';
import { AssetLoader, LoadProgress } from './loader';
import { AudioManager } from './audio_manager';
import { ATTRIBUTION_LINE, BOOT_SCENE_KEY } from './keys';

/**
 * BootAssets — the declared 'preloader' scene.
 * Loads every catalog asset with a progress bar; failed assets get
 * procedural placeholders via AssetLoader.finalize(). When loading is done
 * it hands off to the 'main_menu' scene.
 */
export class BootAssets extends Phaser.Scene {  preload() {
    const w = this.scale.width;
    const h = this.scale.height;

    // progress bar chrome (UI chrome only — all game entities use catalog keys)
    const barW = Math.min(420, Math.floor(w * 0.7));
    const barH = 18;
    const bx = Math.floor((w - barW) / 2);
    const by = Math.floor(h * 0.55);

    this.barFrame = this.add.graphics();
    this.barFrame.lineStyle(2, 0x8ab4ff, 1);
    this.barFrame.strokeRect(bx, by, barW, barH);

    this.barFill = this.add.graphics();
    this.progressText = this.add
      .text(w / 2, by - 28, 'Loading hive assets… 0%', {
        fontFamily: 'monospace',
        fontSize: '16px',
        color: '#cfe0ff',
      })
      .setOrigin(0.5);

    this.loader = new AssetLoader(this);
    this.loader.loadAll((p: LoadProgress) => {
      this.targetRatio = p.ratio;
      this.progressText.setText(`Loading hive assets… ${Math.floor(p.ratio * 100)}%`);
    });
  }

  create() {
    const w = this.scale.width;
    const h = this.scale.height;

    // substitute placeholders for anything that failed, then expose the
    // audio manager on the scene for downstream systems.
    this.loader.finalize();
    this.audioManager = new AudioManager(this, { masterVolume: 0.8 });
    (this.scene.settings as any).audioManager = this.audioManager;

    this.attributionText = this.add
      .text(w / 2, h - 12, ATTRIBUTION_LINE, {
        fontFamily: 'monospace',
        fontSize: '10px',
        color: '#6a7a9a',
      })
      .setOrigin(0.5);

    this.progressText.setText('Assets ready — entering hive…');
    this.finished = true;
  }

  update(time: number, _delta: number) {
    // Smoothly ease the visible bar toward the loader's reported ratio so the
    // bar visibly moves even when many files complete in one tick.
    if (this.currentRatio < this.targetRatio) {
      this.currentRatio = Phaser.Math.Linear(this.currentRatio, this.targetRatio, 0.2);
      const w = this.scale.width;
      const barW = Math.min(420, Math.floor(w * 0.7));
      const bx = Math.floor((w - barW) / 2);
      const by = Math.floor(this.scale.height * 0.55);
      this.barFill.clear();
      this.barFill.fillStyle(0x66ccff, 1);
      this.barFill.fillRect(bx + 2, by + 2, (barW - 4) * this.currentRatio, 14);
    }

    // Once loading is complete and the bar has caught up, hand off to the
    // declared main_menu scene exactly once.
    if (this.finished && this.currentRatio >= 0.999 && this.attributionText) {
      this.time.delayedCall(250, () => this.scene.start('main_menu'));
      this.finished = false; // guard against double-start
    }
  }

  private loader!: AssetLoader;
  private audioManager: AudioManager | null = null;
  private barFill!: Phaser.GameObjects.Graphics;
  private barFrame!: Phaser.GameObjects.Graphics;
  private progressText!: Phaser.GameObjects.Text;
  private attributionText!: Phaser.GameObjects.Text;
  private currentRatio = 0;
  private targetRatio = 0;
  private finished = false;

  constructor() {
    super(BOOT_SCENE_KEY);
  }

  

  

  
}