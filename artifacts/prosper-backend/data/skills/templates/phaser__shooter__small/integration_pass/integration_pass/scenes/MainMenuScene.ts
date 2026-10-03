import Phaser from 'phaser';

export class MainMenuScene extends Phaser.Scene {
  constructor() {
    super('main_menu');
  }

  preload() {}

  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor('#0b0820');
    const bg = this.add.tileSprite(0, 0, width, height, 'background').setOrigin(0, 0);
    this.tweens.add({ targets: bg, tilePositionY: -512, duration: 14000, repeat: -1 });

    const ship = this.add.image(width / 2, height * 0.66, 'player_ship').setScale(0.8);
    const flame = this.add.image(width / 2, ship.y + 34, 'thruster').setOrigin(0.5, 0).setScale(0.7);
    this.tweens.add({ targets: [ship, flame], y: '-=10', duration: 900, yoyo: true, repeat: -1, ease: 'Sine.inOut' });
    this.tweens.add({ targets: flame, alpha: 0.5, duration: 90, yoyo: true, repeat: -1 });
    [['enemy_fighter', 0.2], ['enemy_scout', 0.8], ['enemy_heavy', 0.12], ['enemy_fighter', 0.88]].forEach(([k, f], i) => {
      const e = this.add.image(width * (f as number), height * (0.2 + (i % 2) * 0.12), k as string).setScale(0.5);
      this.tweens.add({ targets: e, x: '+=24', duration: 1400 + i * 200, yoyo: true, repeat: -1, ease: 'Sine.inOut' });
    });

    this.add.text(width / 2, height * 0.24, ((this.cache.json.get('config') || {}).title || 'STAR LANCER'), {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '60px', color: '#7fd8ff', stroke: '#0b0820', strokeThickness: 10,
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.36, 'Five waves stand between you and the sector', {
      fontFamily: 'Arial, sans-serif', fontSize: '18px', color: '#ffffff', stroke: '#0b0820', strokeThickness: 4,
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.46, 'PRESS SPACE OR CLICK TO LAUNCH', {
      fontFamily: 'Arial, sans-serif', fontSize: '24px', color: '#ffe47a', stroke: '#0b0820', strokeThickness: 5,
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.add.text(width / 2, height - 12, 'Arrows / WASD to fly   -   Space to fire   -   Grab power-ups: shield, double shot, stars', {
      fontFamily: 'Arial, sans-serif', fontSize: '14px', color: '#c9d6e8', stroke: '#0b0820', strokeThickness: 3,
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
