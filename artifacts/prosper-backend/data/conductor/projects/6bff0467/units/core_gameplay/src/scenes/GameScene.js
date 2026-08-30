import Phaser from 'phaser';
import Player from '../entities/Player.js';
import Enemy from '../entities/Enemy.js';
import Bullet from '../entities/Bullet.js';
import Asteroid from '../entities/Asteroid.js';
import ScoreManager from '../systems/ScoreManager.js';

export default class GameScene extends Phaser.Scene {
    constructor() {
        super('GameScene');
        this.score = 0;
        this.lives = 3;
        this.level = 1;
        this.enemiesSpawned = 0;
        this.enemiesKilled = 0;
        this.totalEnemies = 10; // win condition
        this.gameOver = false;
        this.win = false;
    }

    preload() {
        // Generate textures procedurally
        const graphics = this.add.graphics();

        // Player (green triangle)
        graphics.fillStyle(0x00ff00, 1);
        graphics.fillTriangle(0, -20, -15, 15, 15, 15);
        graphics.generateTexture('player', 30, 35);
        graphics.clear();

        // Bullet (yellow rectangle)
        graphics.fillStyle(0xffff00, 1);
        graphics.fillRect(-3, -10, 6, 20);
        graphics.generateTexture('bullet', 6, 20);
        graphics.clear();

        // Enemy (red square)
        graphics.fillStyle(0xff0000, 1);
        graphics.fillRect(-15, -15, 30, 30);
        graphics.generateTexture('enemy', 30, 30);
        graphics.clear();

        // Asteroid (gray circle)
        graphics.fillStyle(0x888888, 1);
        graphics.fillCircle(0, 0, 20);
        graphics.generateTexture('asteroid', 40, 40);
        graphics.clear();

        // Background (dark blue)
        graphics.fillStyle(0x000033, 1);
        graphics.fillRect(0, 0, 800, 600);
        graphics.generateTexture('background', 800, 600);
        graphics.clear();
    }

    create() {
        // Set background
        this.add.image(400, 300, 'background').setDisplaySize(800, 600);
        // Create player
        this.player = new Player(this, 400, 500);
        this.add.existing(this.player);
        this.physics.add.existing(this.player);
        this.player.setCollideWorldBounds(true);

        // Create groups
        this.enemies = this.physics.add.group();
        this.bullets = this.physics.add.group();
        this.asteroids = this.physics.add.group();

        // Input
        this.cursors = this.input.keyboard.createCursorKeys();
        this.keys = this.input.keyboard.addKeys('W,A,S,D,SPACE');

        // Collisions
        this.physics.add.collider(this.player, this.enemies, this.hitEnemy, null, this);
        this.physics.add.collider(this.player, this.asteroids, this.hitAsteroid, null, this);
        this.physics.add.overlap(this.bullets, this.enemies, this.bulletHitEnemy, null, this);
        this.physics.add.overlap(this.bullets, this.asteroids, this.bulletHitAsteroid, null, this);

        // Score manager
        this.scoreManager = new ScoreManager(this);

        // UI
        this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', fill: '#fff' });
        this.livesText = this.add.text(16, 40, 'Lives: 3', { fontSize: '20px', fill: '#fff' });
        this.levelText = this.add.text(16, 64, 'Level: 1', { fontSize: '20px', fill: '#fff' });

        // Start spawning
        this.time.addEvent({
            delay: 1000,
            callback: this.spawnEnemy,
            callbackScope: this,
            loop: true
        });
        this.time.addEvent({
            delay: 2000,
            callback: this.spawnAsteroid,
            callbackScope: this,
            loop: true
        });

        // Win/lose text
        this.resultText = this.add.text(400, 300, '', { fontSize: '48px', fill: '#fff' }).setOrigin(0.5);
    }

    update(time, delta) {
        if (this.gameOver || this.win) return;

        // Player movement
        const speed = 200;
        let moveX = 0;
        let moveY = 0;
        if (this.cursors.left.isDown || this.keys.A.isDown) moveX = -1;
        else if (this.cursors.right.isDown || this.keys.D.isDown) moveX = 1;
        if (this.cursors.up.isDown || this.keys.W.isDown) moveY = -1;
        else if (this.cursors.down.isDown || this.keys.S.isDown) moveY = 1;
        this.player.setVelocity(moveX * speed, moveY * speed);

        // Shooting
        if (Phaser.Input.Keyboard.JustDown(this.keys.SPACE)) {
            this.player.shoot(this.bullets);
        }

        // Update score display
        this.scoreText.setText('Score: ' + this.score);
        this.livesText.setText('Lives: ' + this.lives);
        this.levelText.setText('Level: ' + this.level);

        // Check win condition
        if (this.enemiesKilled >= this.totalEnemies) {
            this.win = true;
            this.resultText.setText('YOU WIN!');
            this.scene.pause();
        }
    }

    spawnEnemy() {
        if (this.gameOver || this.win) return;
        const x = Phaser.Math.Between(50, 750);
        const y = 0;
        const enemy = new Enemy(this, x, y);
        this.enemies.add(enemy);
        this.enemiesSpawned++;
    }

    spawnAsteroid() {
        if (this.gameOver || this.win) return;
        const x = Phaser.Math.Between(50, 750);
        const y = 0;
        const asteroid = new Asteroid(this, x, y);
        this.asteroids.add(asteroid);
    }

    hitEnemy(player, enemy) {
        this.lives--;
        enemy.destroy();
        if (this.lives <= 0) {
            this.gameOver = true;
            this.resultText.setText('GAME OVER');
            this.scene.pause();
        }
    }

    hitAsteroid(player, asteroid) {
        this.lives--;
        asteroid.destroy();
        if (this.lives <= 0) {
            this.gameOver = true;
            this.resultText.setText('GAME OVER');
            this.scene.pause();
        }
    }

    bulletHitEnemy(bullet, enemy) {
        bullet.destroy();
        enemy.destroy();
        this.score += 10;
        this.enemiesKilled++;
    }

    bulletHitAsteroid(bullet, asteroid) {
        bullet.destroy();
        asteroid.destroy();
        this.score += 5;
    }
}