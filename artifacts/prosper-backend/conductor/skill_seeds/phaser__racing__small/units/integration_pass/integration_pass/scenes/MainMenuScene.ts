import Phaser from 'phaser';

export class MainMenuScene extends Phaser.Scene {
  constructor() {
    super('main_menu');
  }

  preload() {}

  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor('#1d3a1d');
    const bg = this.add.tileSprite(0, 0, width, height, 'background').setOrigin(0, 0);

    // Decorative cars in bottom corners (must not overlap text)
    const player = this.add.image(width * 0.12, height * 0.78, 'player_car').setScale(0.6);
    this.tweens.add({ targets: player, y: '-=10', duration: 900, yoyo: true, repeat: -1, ease: 'Sine.inOut' });

    [['ai_car', 'car_red_1', width * 0.88, height * 0.78], ['ai_car2', 'car_yellow_1', width * 0.82, height * 0.68], ['ai_car3', 'car_black_1', width * 0.88, height * 0.62]].forEach(([tex, key, fx, fy], i) => {
      const e = this.add.image(fx as number, fy as number, tex as string).setScale(0.5);
      this.tweens.add({ targets: e, x: '+=24', duration: 1400 + i * 200, yoyo: true, repeat: -1, ease: 'Sine.inOut' });
    });

    this.add.text(width / 2, height * 0.22, ((this.cache.json.get('config') || {}).title || 'TURBO CIRCUIT'), {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '60px', color: '#7cfc00', stroke: '#1d3a1d', strokeThickness: 10,
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.35, 'Three tracks. Three laps. First to the finish wins.', {
      fontFamily: 'Arial, sans-serif', fontSize: '18px', color: '#ffffff', stroke: '#1d3a1d', strokeThickness: 4,
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.48, 'PRESS SPACE OR CLICK TO START', {
      fontFamily: 'Arial, sans-serif', fontSize: '24px', color: '#ffe47a', stroke: '#1d3a1d', strokeThickness: 5,
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.add.text(width / 2, height - 12, 'Arrows / WASD to drive   -   Hold UP to accelerate   -   LEFT/RIGHT to steer', {
      fontFamily: 'Arial, sans-serif', fontSize: '14px', color: '#c9d6e8', stroke: '#1d3a1d', strokeThickness: 3,
    }).setOrigin(0.5, 1);

    let started = false;
    const go = () => {
      if (started) return;
      started = true;
      if (this.cache.audio.exists('sfx_select')) this.sound.play('sfx_select', { volume: 0.5 });
      this.cameras.main.fadeOut(250);
      this.cameras.main.once('camerafadeoutcomplete', () => this.scene.start('game'));
    };
    this.input.keyboard?.once('keydown-SPACE', go);
    this.input.keyboard?.once('keydown-ENTER', go);
    this.input.once('pointerdown', go);
  }

  update() {}
}
