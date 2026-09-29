import Phaser from 'phaser';
import { CombatHud, HUD_CONSTANTS } from '../hud/combat_hud';

/**
 * Game-over scene. Registered under the declared scene key 'game_over'.
 * Shows the final score, the persistent best score, and a restart prompt.
 */
export class GameOverScene extends Phaser.Scene {  preload() {
    this.load.image('background_alt', 'asset_manifest/assets/downloaded/background_alt/blue.png');
    this.load.audio('sfx_lose', 'asset_manifest/assets/downloaded/sfx_lose/sfx_lose.ogg');
  }

  create() {
    const { width, height } = this.scale;
    this.background = this.add.tileSprite(0, 0, width, height, 'background_alt').setOrigin(0, 0).setDepth(0);

    // Pull the final score from the shared registry (written by the game scene).
    const registryScore = Number(this.registry.get('score') ?? 0);
    this.finalScore = Number.isFinite(registryScore) ? Math.max(0, Math.trunc(registryScore)) : 0;

    // Update the persistent best score if this run beat it.
    const storedBest = CombatHud.loadBestScore();
    this.bestScore = Math.max(storedBest, this.finalScore);
    if (this.finalScore > storedBest) {
      CombatHud.saveBestScore(this.finalScore);
    }

    const style: Phaser.Types.GameObjects.Text.TextStyle = {
      fontFamily: HUD_CONSTANTS.FONT_FAMILY,
      color: '#ffffff',
    };

    this.add
      .text(width / 2, height * 0.3, 'GAME OVER', { ...style, fontSize: '44px', color: '#ff6666' })
      .setOrigin(0.5)
      .setDepth(3);
    this.add
      .text(width / 2, height * 0.45, CombatHud.formatScore(this.finalScore, HUD_CONSTANTS.SCORE_LABEL), { ...style, fontSize: '26px' })
      .setOrigin(0.5)
      .setDepth(3);
    this.add
      .text(width / 2, height * 0.54, CombatHud.formatScore(this.bestScore, HUD_CONSTANTS.BEST_LABEL), { ...style, fontSize: '20px', color: '#aaddff' })
      .setOrigin(0.5)
      .setDepth(3);
    this.promptText = this.add
      .text(width / 2, height * 0.7, 'PRESS SPACE TO RETRY', { ...style, fontSize: '20px' })
      .setOrigin(0.5)
      .setDepth(3);

    this.sound.play('sfx_lose');

    const keyboard = this.input.keyboard;
    if (keyboard) {
      keyboard.once('keydown-SPACE', this.restart, this);
    }
    this.input.once('pointerdown', this.restart, this);
  }

  update(time: number, _delta: number) {
    if (this.background) {
      this.background.tilePositionY -= 0.3;
    }
    if (this.promptText) {
      this.promptText.setAlpha(0.5 + 0.5 * Math.abs(Math.sin(time / 400)));
    }
  }

  private background?: Phaser.GameObjects.TileSprite;
  private promptText?: Phaser.GameObjects.Text;
  private finalScore = 0;
  private bestScore = 0;
  private restarted = false;

  constructor() {
    super('game_over');
  }

  

  

  

  private restart(): void {
    if (this.restarted) return;
    this.restarted = true;
    this.registry.set('score', 0);
    this.scene.start('game');
  }
}