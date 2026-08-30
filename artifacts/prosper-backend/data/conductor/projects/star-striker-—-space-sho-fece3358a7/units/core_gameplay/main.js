import Phaser from 'phaser';
import { getHighScores, submitScore } from './api.js';

// Game configuration
const config = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  parent: 'game-container',
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { x: 0, y: 0 },
      debug: false
    }
  },
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  scene: [GameScene]
};

// Main game scene
class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
    this.score = 0;
    this.health = 100;
    this.wave = 1;
    this.enemiesSpawned = 0;
    this.enemiesKilled = 0;
    this.gameOver = false;
    this.win = false;
  }

  create() {
    // Background starfield
    this.stars = this.add.particles(0, 0, 'star', {
      speed: 50,
      scale: { min: 0.2, max: 0.5 },
      blendMode: 'ADD',
      frequency: 100,
      lifespan: 2000,
      gravityY: 100
    });
    this.stars.setDepth(-1);

    // Player
    this.player = this.physics.add.sprite(400, 550, 'player');
    this.player.setCollideWorldBounds(true);
    this.player.setScale(0.8);

    // Bullets group
    this.bullets = this.physics.add.group({
      defaultKey: 'bullet',
      maxSize: 20
    });

    // Enemies group
    this.enemies = this.physics.add.group();

    // Asteroids group
    this.asteroids = this.physics.add.group();

    // Collisions
    this.physics.add.overlap(this.bullets, this.enemies, this.hitEnemy, null, this);
    this.physics.add.overlap(this.bullets, this.asteroids, this.hitAsteroid, null, this);
    this.physics.add.overlap(this.player, this.enemies, this.hitPlayer, null, this);
    this.physics.add.overlap(this.player, this.asteroids, this.hitPlayer, null, this);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.keys = this.input.keyboard.addKeys('W,A,S,D,SPACE');

    // HUD
    this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', fill: '#fff' });
    this.healthText = this.add.text(16, 40, 'Health: 100', { fontSize: '20px', fill: '#fff' });
    this.waveText = this.add.text(16, 64, 'Wave: 1', { fontSize: '20px', fill: '#fff' });

    // Spawn timer
    this.spawnTimer = this.time.addEvent({
      delay: 2000,
      callback: this.spawnWave,
      callbackScope: this,
      loop: true
    });

    // Initial wave
    this.spawnWave();
  }

  update(time, delta) {
    if (this.gameOver) return;

    // Player movement
    const speed = 300;
    let vx = 0;
    let vy = 0;
    if (this.cursors.left.isDown || this.keys.A.isDown) vx = -speed;
    else if (this.cursors.right.isDown || this.keys.D.isDown) vx = speed;
    if (this.cursors.up.isDown || this.keys.W.isDown) vy = -speed;
    else if (this.cursors.down.isDown || this.keys.S.isDown) vy = speed;
    this.player.setVelocity(vx, vy);

    // Shooting
    if (Phaser.Input.Keyboard.JustDown(this.keys.SPACE)) {
      this.fireBullet();
    }

    // Remove off-screen bullets
    this.bullets.children.each((bullet) => {
      if (bullet.y < -10) bullet.destroy();
    });

    // Check win condition (survive 3 waves)
    if (this.wave > 3 && !this.gameOver) {
      this.win = true;
      this.endGame();
    }
  }

  fireBullet() {
    const bullet = this.bullets.get(this.player.x, this.player.y - 20);
    if (bullet) {
      bullet.setActive(true);
      bullet.setVisible(true);
      bullet.body.reset(this.player.x, this.player.y - 20);
      bullet.setVelocityY(-500);
    }
  }

  spawnWave() {
    if (this.gameOver) return;
    const enemyCount = 3 + this.wave;
    for (let i = 0; i < enemyCount; i++) {
      this.spawnEnemy();
    }
    const asteroidCount = 2 + this.wave;
    for (let i = 0; i < asteroidCount; i++) {
      this.spawnAsteroid();
    }
    this.wave++;
    this.waveText.setText(`Wave: ${this.wave}`);
  }

  spawnEnemy() {
    const x = Phaser.Math.Between(50, 750);
    const y = -30;
    const enemy = this.enemies.create(x, y, 'enemy');
    enemy.setVelocityY(Phaser.Math.Between(50, 100 + this.wave * 10));
    enemy.setScale(0.7);
    enemy.setCollideWorldBounds(false);
    enemy.setDepth(1);
  }

  spawnAsteroid() {
    const x = Phaser.Math.Between(50, 750);
    const y = -30;
    const asteroid = this.asteroids.create(x, y, 'asteroid');
    asteroid.setVelocityY(Phaser.Math.Between(30, 80 + this.wave * 5));
    asteroid.setAngularVelocity(Phaser.Math.Between(-100, 100));
    asteroid.setScale(Phaser.Math.FloatBetween(0.5, 1.2));
    asteroid.setCollideWorldBounds(false);
    asteroid.setDepth(1);
  }

  hitEnemy(bullet, enemy) {
    bullet.destroy();
    enemy.destroy();
    this.score += 10;
    this.enemiesKilled++;
    this.scoreText.setText(`Score: ${this.score}`);
  }

  hitAsteroid(bullet, asteroid) {
    bullet.destroy();
    asteroid.destroy();
    this.score += 5;
    this.scoreText.setText(`Score: ${this.score}`);
  }

  hitPlayer(player, object) {
    this.health -= 20;
    this.healthText.setText(`Health: ${this.health}`);
    object.destroy();
    if (this.health <= 0) {
      this.health = 0;
      this.gameOver = true;
      this.endGame();
    }
  }

  endGame() {
    this.physics.pause();
    this.spawnTimer.remove();
    const message = this.win ? 'You Win!' : 'Game Over';
    this.add.text(400, 300, message, { fontSize: '48px', fill: '#fff' }).setOrigin(0.5);
    this.add.text(400, 350, `Final Score: ${this.score}`, { fontSize: '24px', fill: '#fff' }).setOrigin(0.5);
    this.add.text(400, 400, 'Press R to restart', { fontSize: '20px', fill: '#fff' }).setOrigin(0.5);

    // Submit score to backend (best effort)
    submitScore(this.score).then(() => {
      console.log('Score submitted');
    });

    this.input.keyboard.once('keydown-R', () => {
      this.scene.restart();
    });
  }
}

// Start the game
new Phaser.Game(config);