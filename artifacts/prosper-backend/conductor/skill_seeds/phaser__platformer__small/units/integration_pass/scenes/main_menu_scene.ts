import Phaser from 'phaser';
import { GAME_WIDTH, GAME_HEIGHT, SCENE_KEYS } from '../../core_config/systems/core/config';
import { playSfx, readBestScore } from '../../asset_system/systems/assets/audio';
import { addBackdrop } from '../../level_system/systems/level/parallax';

const TITLE: Phaser.Types.GameObjects.Text.TextStyle = {
  fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '72px', color: '#ffd23f',
  stroke: '#2b2b44', strokeThickness: 10,
};
const BODY: Phaser.Types.GameObjects.Text.TextStyle = {
  fontFamily: 'Arial, sans-serif', fontSize: '24px', color: '#ffffff',
  stroke: '#2b2b44', strokeThickness: 5, align: 'center',
};

export class MainMenuScene extends Phaser.Scene {
  private bg!: Phaser.GameObjects.TileSprite;
  private starting = false;

  constructor() {
    super(SCENE_KEYS.MAIN_MENU);
  }

  create(): void {
    this.starting = false;
    this.bg = addBackdrop(this).hills;
    for (let x = 32; x < GAME_WIDTH; x += 64) this.add.image(x, GAME_HEIGHT - 32, 'ground_top');

    this.add.text(GAME_WIDTH / 2, 130, ((this.cache.json.get('config') || {}).title || 'COIN RUNNER'), TITLE).setOrigin(0.5);
    const hero = this.add.sprite(GAME_WIDTH / 2 - 90, GAME_HEIGHT - 110, 'player_idle').setScale(0.6);
    hero.play('player-walk');
    this.tweens.add({ targets: hero, x: GAME_WIDTH / 2 + 90, duration: 2200, yoyo: true, repeat: -1, ease: 'Sine.inOut',
      onYoyo: () => hero.setFlipX(true), onRepeat: () => hero.setFlipX(false) });
    const coin = this.add.sprite(GAME_WIDTH / 2, 215, 'coin').play('coin-spin');
    this.tweens.add({ targets: coin, y: 205, duration: 600, yoyo: true, repeat: -1, ease: 'Sine.inOut' });

    const prompt = this.add.text(GAME_WIDTH / 2, 300, 'Press SPACE / ENTER or tap to start', BODY).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 700, yoyo: true, repeat: -1 });
    this.add.text(GAME_WIDTH / 2, 360,
      '←/→ or A/D run   ↑/W/SPACE jump   stomp slimes, avoid spikes\nP pause   O sound options', { ...BODY, fontSize: '18px' }).setOrigin(0.5);
    const best = readBestScore();
    if (best > 0) this.add.text(GAME_WIDTH / 2, 420, `Best score: ${best}`, { ...BODY, fontSize: '20px', color: '#ffd23f' }).setOrigin(0.5);

    const kb = this.input.keyboard!;
    kb.once('keydown-SPACE', () => this.startGame());
    kb.once('keydown-ENTER', () => this.startGame());
    kb.once('keydown-O', () => this.scene.start(SCENE_KEYS.OPTIONS_AUDIO));
    this.input.once('pointerdown', () => this.startGame());
  }

  update(_t: number, dt: number): void {
    this.bg.tilePositionX += dt * 0.02;
  }

  private startGame(): void {
    if (this.starting) return;
    this.starting = true;
    playSfx(this, 'sfx_select');
    this.cameras.main.fadeOut(250, 0, 0, 0);
    this.cameras.main.once('camerafadeoutcomplete', () => this.scene.start(SCENE_KEYS.GAME));
  }
}
