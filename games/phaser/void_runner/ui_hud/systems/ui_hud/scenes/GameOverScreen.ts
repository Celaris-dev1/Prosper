import Phaser from 'phaser';
import { SCENE_KEYS, GAME_OVER_SCREEN, HUD, formatScore } from '../constants';

export interface GameOverInitData {
  finalScore: number;
  bestScore: number;
  isNewBest: boolean;
}

/**
 * Game-over scene (declared key: 'game_over').
 * Receives { finalScore, bestScore, isNewBest } via scene.start(key, data),
 * shows the final score, and restarts to the game scene on SPACE / click.
 */
export class GameOverScreen extends Phaser.Scene {  preload() {
    this.load.image('background_alt', 'asset_manifest/assets/downloaded/background_alt/blue.png');
  }

  create(data: GameOverInitData) {
    this.restarting = false;
    this.finalScore = Math.max(0, Math.floor(Number(data?.finalScore) || 0));
    this.bestScore = Math.max(this.finalScore, Math.floor(Number(data?.bestScore) || 0));
    this.isNewBest = Boolean(data?.isNewBest);

    const { width, height } = this.scale;

    this.add.tileSprite(0, 0, width, height, 'background_alt')
      .setOrigin(0, 0)
      .setDepth(-10)
      .setAlpha(0.6);

    this.add
      .text(width / 2, height * 0.3, GAME_OVER_SCREEN.TITLE)
      .setFontSize(52)
      .setFontFamily('monospace')
      .setColor(HUD.WARNING_COLOR)
      .setOrigin(0.5)
      .setDepth(10);

    this.add
      .text(width / 2, height * 0.46, `${GAME_OVER_SCREEN.FINAL_SCORE_LABEL}  ${formatScore(this.finalScore)}`)
      .setFontSize(28)
      .setFontFamily('monospace')
      .setColor(HUD.COLOR)
      .setOrigin(0.5)
      .setDepth(10);

    const bestLine = this.isNewBest
      ? GAME_OVER_SCREEN.NEW_BEST_LABEL
      : `${GAME_OVER_SCREEN.BEST_LABEL}  ${formatScore(this.bestScore)}`;
    this.add
      .text(width / 2, height * 0.56, bestLine)
      .setFontSize(this.isNewBest ? 26 : 22)
      .setFontFamily('monospace')
      .setColor(HUD.BEST_COLOR)
      .setOrigin(0.5)
      .setDepth(10);

    this.promptText = this.add
      .text(width / 2, height * 0.74, GAME_OVER_SCREEN.PROMPT)
      .setFontSize(22)
      .setFontFamily('monospace')
      .setColor('#ffd700')
      .setOrigin(0.5)
      .setDepth(10);

    this.blinkTimer = this.time.addEvent({
      delay: GAME_OVER_SCREEN.BLINK_INTERVAL_MS,
      loop: true,
      callback: () => this.promptText.setVisible(!this.promptText.visible),
    });

    const keyboard = this.input.keyboard;
    if (keyboard) {
      keyboard.once('keydown-SPACE', this.restart, this);
    }
    this.input.once('pointerdown', this.restart, this);
  }

  update(time: number, delta: number) {
    // Slow fade-in of the prompt plus a bob; also allow ENTER to restart.
    const bob = Math.sin(time / 500) * 5;
    this.promptText.y = this.scale.height * 0.74 + bob;
    const enter = this.input.keyboard?.addKey(Phaser.Input.Keyboard.KeyCodes.ENTER);
    if (!this.restarting && enter && Phaser.Input.Keyboard.JustDown(enter)) {
      this.restart();
    }
  }

  private finalScore = 0;
  private bestScore = 0;
  private isNewBest = false;
  private promptText!: Phaser.GameObjects.Text;
  private blinkTimer!: Phaser.Time.TimerEvent;
  private restarting = false;

  constructor() {
    super(SCENE_KEYS.GAME_OVER);
  }

  

  

  

  private restart(): void {
    if (this.restarting) return;
    this.restarting = true;
    this.blinkTimer.remove();
    if (this.cache.audio.exists('sfx_lose')) {
      this.sound.play('sfx_lose');
    }
    this.scene.start(SCENE_KEYS.GAME);
  }
}