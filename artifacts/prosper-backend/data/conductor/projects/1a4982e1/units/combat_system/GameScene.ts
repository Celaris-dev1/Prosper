import * as Phaser from 'phaser';
import { CombatSystem } from './combat_system.ts';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_bullet', 'assets/downloaded/hint_bullet/M484BulletCollection1.png');
    this.load.image('hint_starfield_background', 'assets/downloaded/hint_starfield_background/bg_1_1.png');
  }

  create() {
    this.combat = new CombatSystem(this);
    this.cursors = this.input.keyboard.createCursorKeys();
    this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    // UI
    this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', color: '#fff' });
    this.livesText = this.add.text(16, 48, 'Lives: 3', { fontSize: '20px', color: '#fff' });
    this.gameOverText = this.add.text(400, 300, '', { fontSize: '48px', color: '#ff0000' }).setOrigin(0.5);

    // Player
    this.combat.createPlayer(400, 550);

    // Enemy spawn timer
    this.time.addEvent({
      delay: 1000,
      callback: () => this.combat.spawnEnemy(),
      callbackScope: this,
      loop: true
    });
  }

  update(_time: number, _delta: number) {
    if (this.combat.isGameOver()) {
      this.gameOverText.setText('GAME OVER\nPress R to restart');
      if (this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.R).isDown) {
        this.scene.restart();
      }
      return;
    }

    // Player movement
    const speed = 300;
    if (this.cursors.left.isDown) {
      this.combat.movePlayer(-speed * _delta / 1000);
    } else if (this.cursors.right.isDown) {
      this.combat.movePlayer(speed * _delta / 1000);
    }

    // Fire
    if (this.spaceKey.isDown) {
      this.combat.fireBullet();
    }

    // Update combat system
    this.combat.update(_delta);

    // Update UI
    this.scoreText.setText(`Score: ${this.combat.getScore()}`);
    this.livesText.setText(`Lives: ${this.combat.getLives()}`);
  }

  private combat!: CombatSystem;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private spaceKey!: Phaser.Input.Keyboard.Key;
  private scoreText!: Phaser.GameObjects.Text;
  private livesText!: Phaser.GameObjects.Text;
  private gameOverText!: Phaser.GameObjects.Text;

  constructor() {
    super('GameScene');
  }

  

  

  
}