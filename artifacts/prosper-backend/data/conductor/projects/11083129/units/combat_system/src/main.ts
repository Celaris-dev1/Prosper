import Phaser from 'phaser';
import { CombatSystem } from './combat/CombatSystem.js';

class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Enable arcade physics
    this.physics.world.setBounds(0, 0, 800, 600);

    // Player
    this.player = this.add.rectangle(400, 300, 32, 32, 0x66ccff);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Enemies group
    this.enemies = this.physics.add.group();
    for (let i = 0; i < 5; i++) {
      const enemy = this.add.rectangle(100 + i * 150, 100, 24, 24, 0xff6666);
      this.physics.add.existing(enemy);
      this.enemies.add(enemy);
    }

    // Combat system
    this.combatSystem = new CombatSystem(this, {
      player: this.player,
      enemies: this.enemies,
      onEnemyHit: (enemy, damage) => {
        enemy.destroy();
        this.score += 10;
      },
      onPlayerHit: (damage) => {
        this.score -= 5;
        if (this.score < 0) this.score = 0;
      }
    });

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.input.keyboard.on('keydown-SPACE', () => {
      this.combatSystem.fireWeapon(this.player, { speed: 400, damage: 20 });
    });

    // UI text
    this.add.text(16, 16, 'Score: 0', { fontSize: '20px', color: '#fff' }).setDepth(10);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Player movement
    const speed = 200;
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    body.setVelocity(0);

    if (this.cursors.left.isDown) body.setVelocityX(-speed);
    else if (this.cursors.right.isDown) body.setVelocityX(speed);
    if (this.cursors.up.isDown) body.setVelocityY(-speed);
    else if (this.cursors.down.isDown) body.setVelocityY(speed);

    // Update combat system
    this.combatSystem.update(time, delta);

    // Update score text
    const scoreText = this.children.list.find(child => child instanceof Phaser.GameObjects.Text) as Phaser.GameObjects.Text;
    if (scoreText) scoreText.setText(`Score: ${this.score}`);
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private combatSystem!: CombatSystem;
  private enemies!: Phaser.Physics.Arcade.Group;
  private score: number = 0;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  
}

const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  parent: document.body,
  scene: [GameScene],
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { x: 0, y: 0 },
      debug: false
    }
  }
};

new Phaser.Game(config);