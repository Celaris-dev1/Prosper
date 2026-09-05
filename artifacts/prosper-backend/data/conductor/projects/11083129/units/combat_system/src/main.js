import Phaser from 'phaser';
import CombatSystem from './combat/CombatSystem.js';

class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
        // Player setup
        this.player = this.add.rectangle(400, 300, 32, 32, 0x66ccff);
        this.player.setDepth(10);
        this.player.health = 100;
        this.player.maxHealth = 100;
        this.player.shield = 50;
        this.player.maxShield = 50;

        // Enemies (simple rectangles)
        this.enemies = [];
        for (let i = 0; i < 5; i++) {
            const enemy = this.add.rectangle(100 + i * 150, 100 + (i % 2) * 200, 32, 32, 0xff6666);
            enemy.health = 30;
            enemy.maxHealth = 30;
            enemy.setDepth(5);
            this.enemies.push(enemy);
        }

        // Combat system
        this.combatSystem = new CombatSystem(this, this.player, this.enemies);

        // Input
        this.cursors = this.input.keyboard.createCursorKeys();
        this.fireKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

        // Game state
        this.gameOver = false;
        this.score = 0;

        // UI text
        this.infoText = this.add.text(10, 10, '', { font: '16px monospace', fill: '#fff' });
    }

  update(_time: number, _delta: number) {
        if (this.gameOver) return;

        // Player movement (simple WASD/arrows)
        const speed = 200;
        if (this.cursors.left.isDown) {
            this.player.x -= speed * (delta / 1000);
        } else if (this.cursors.right.isDown) {
            this.player.x += speed * (delta / 1000);
        }
        if (this.cursors.up.isDown) {
            this.player.y -= speed * (delta / 1000);
        } else if (this.cursors.down.isDown) {
            this.player.y += speed * (delta / 1000);
        }

        // Clamp player to world bounds
        this.player.x = Phaser.Math.Clamp(this.player.x, 16, 784);
        this.player.y = Phaser.Math.Clamp(this.player.y, 16, 584);

        // Fire weapon on space
        if (Phaser.Input.Keyboard.JustDown(this.fireKey)) {
            this.combatSystem.fireWeapon();
        }

        // Update combat system
        this.combatSystem.update(time, delta);

        // Update UI
        this.infoText.setText(
            `HP: ${this.player.health}/${this.player.maxHealth}  Shield: ${this.player.shield}/${this.player.maxShield}  Score: ${this.score}`
        );

        // Check game over
        if (this.player.health <= 0) {
            this.gameOver = true;
            this.infoText.setText('GAME OVER - Press R to restart');
        }

        // Restart on R
        if (this.gameOver && this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.R).isDown) {
            this.scene.restart();
        }
    }

    constructor() {
        super('GameScene');
    }

    

    

    
}

const config = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    backgroundColor: '#1a1a2e',
    parent: 'game-container',
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH
    },
    scene: [GameScene]
};

new Phaser.Game(config);