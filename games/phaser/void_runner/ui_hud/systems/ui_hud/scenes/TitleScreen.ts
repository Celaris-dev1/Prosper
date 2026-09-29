import Phaser from 'phaser';
import { SCENE_KEYS, TITLE_SCREEN } from '../constants';

/**
 * Title screen scene (declared key: 'main_menu').
 * Shows the game title, controls, a blinking start prompt, and starts the
 * game scene on SPACE / click / tap.
 */
export class TitleScreen extends Phaser.Scene {  preload() {
    // Background tile used behind the title; loaded by the preloader too,
    // re-loading the same key is a no-op in Phaser.
    this.load.image('background', 'asset_manifest/assets/downloaded/background/darkPurple.png');
  }

  create() {
    this.started = false;
    const { width, height } = this.scale;

    this.add.tileSprite(0, 0, width, height, 'background')
      .setOrigin(0, 0)
      .setDepth(-10)
      .setAlpha(0.85);

    this.add
      .text(width / 2, height * 0.28, TITLE_SCREEN.GAME_TITLE)
      .setFontSize(56)
      .setFontFamily('monospace')
      .setColor('#66ccff')
      .setOrigin(0.5)
      .setDepth(10);

    this.add
      .text(width / 2, height * 0.42, TITLE_SCREEN.SUBTITLE)
      .setFontSize(18)
      .setFontFamily('monospace')
      .setColor('#aaaaaa')
      .setOrigin(0.5)
      .setDepth(10);

    this.add
      .text(width / 2, height * 0.55, TITLE_SCREEN.CONTROLS)
      .setFontSize(18)
      .setFontFamily('monospace')
      .setColor('#ffffff')
      .setOrigin(0.5)
      .setDepth(10);

    this.promptText = this.add
      .text(width / 2, height * 0.72, TITLE_SCREEN.PROMPT)
      .setFontSize(24)
      .setFontFamily('monospace')
      .setColor('#ffd700')
      .setOrigin(0.5)
      .setDepth(10);

    this.add
      .text(width / 2, height - 16, TITLE_SCREEN.CREDITS)
      .setFontSize(12)
      .setFontFamily('monospace')
      .setColor('#666666')
      .setOrigin(0.5, 1)
      .setDepth(10);

    this.blinkTimer = this.time.addEvent({
      delay: TITLE_SCREEN.BLINK_INTERVAL_MS,
      loop: true,
      callback: () => {
        this.promptText.setVisible(!this.promptText.visible);
      },
    });

    const keyboard = this.input.keyboard;
    if (keyboard) {
      keyboard.once('keydown-SPACE', this.startGame, this);
    }
    this.input.once('pointerdown', this.startGame, this);
  }

  update(time: number, delta: number) {
    // Gentle title bob so the scene visibly animates while waiting for input.
    const bob = Math.sin(time / 600) * 6;
    this.promptText.y = this.scale.height * 0.72 + bob;
    if (!this.started && this.input.keyboard?.checkDown(
      this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.ENTER),
    )) {
      this.startGame();
    }
  }

  private promptText!: Phaser.GameObjects.Text;
  private blinkTimer!: Phaser.Time.TimerEvent;
  private started = false;

  constructor() {
    super(SCENE_KEYS.MAIN_MENU);
  }

  

  

  

  private startGame(): void {
    if (this.started) return;
    this.started = true;
    this.blinkTimer.remove();
    if (this.sound && this.cache.audio.exists('sfx_select')) {
      this.sound.play('sfx_select');
    }
    this.scene.start(SCENE_KEYS.GAME);
  }
}