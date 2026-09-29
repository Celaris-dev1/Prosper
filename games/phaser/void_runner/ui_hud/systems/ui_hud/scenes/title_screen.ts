import Phaser from 'phaser';
import { HUD_CONSTANTS } from '../hud/combat_hud';

/**
 * Title / main menu scene. Registered under the declared scene key
 * 'main_menu'. Press SPACE (or click) to start the game scene.
 */
export class TitleScreenScene extends Phaser.Scene {  preload() {
    this.load.image('background', 'asset_manifest/assets/downloaded/background/darkPurple.png');
    this.load.image('star_particle', 'asset_manifest/assets/downloaded/star_particle/star1.png');
    this.load.image('player_ship', 'asset_manifest/assets/downloaded/player_ship/playerShip1_blue.png');
    this.load.audio('sfx_select', 'asset_manifest/assets/downloaded/sfx_select/sfx_twoTone.ogg');
  }

  create() {
    const { width, height } = this.scale;
    this.background = this.add.tileSprite(0, 0, width, height, 'background').setOrigin(0, 0).setDepth(0);

    // Twinkling star field.
    for (let i = 0; i < 24; i += 1) {
      const star = this.add
        .image(Phaser.Math.Between(0, width), Phaser.Math.Between(0, height), 'star_particle')
        .setDepth(1)
        .setAlpha(Phaser.Math.FloatBetween(0.2, 0.9))
        .setScale(Phaser.Math.FloatBetween(0.2, 0.6));
      this.stars.push(star);
    }

    this.add.image(width / 2, height * 0.32, 'player_ship').setDepth(2).setScale(1.4);

    const style: Phaser.Types.GameObjects.Text.TextStyle = {
      fontFamily: HUD_CONSTANTS.FONT_FAMILY,
      color: '#ffffff',
    };

    this.add
      .text(width / 2, height * 0.5, 'VOID RUNNER', { ...style, fontSize: '48px' })
      .setOrigin(0.5)
      .setDepth(3);
    this.add
      .text(width / 2, height * 0.6, 'WASD / Arrows to move — hold SPACE to fire', { ...style, fontSize: '16px' })
      .setOrigin(0.5)
      .setDepth(3);
    this.promptText = this.add
      .text(width / 2, height * 0.72, 'PRESS SPACE TO START', { ...style, fontSize: '22px' })
      .setOrigin(0.5)
      .setDepth(3);

    const keyboard = this.input.keyboard;
    if (keyboard) {
      keyboard.once('keydown-SPACE', this.startGame, this);
    }
    this.input.once('pointerdown', this.startGame, this);
  }

  update(time: number, _delta: number) {
    if (this.background) {
      this.background.tilePositionY -= 0.6;
    }
    for (let i = 0; i < this.stars.length; i += 1) {
      const star = this.stars[i];
      star.y += 0.4 + (i % 3) * 0.25;
      if (star.y > this.scale.height) star.y = 0;
      star.setAlpha(0.25 + 0.65 * Math.abs(Math.sin(time / 500 + i)));
    }
    if (this.promptText) {
      this.promptText.setAlpha(0.5 + 0.5 * Math.abs(Math.sin(time / 400)));
    }
  }

  private background?: Phaser.GameObjects.TileSprite;
  private stars: Phaser.GameObjects.Image[] = [];
  private promptText?: Phaser.GameObjects.Text;
  private started = false;

  constructor() {
    super('main_menu');
  }

  

  

  

  private startGame(): void {
    if (this.started) return;
    this.started = true;
    this.sound.play('sfx_select');
    this.scene.start('game');
  }
}