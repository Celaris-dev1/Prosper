import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
  }

  create() {
    // Game state
    this.score = 0;
    this.lives = 3;
    this.gameOver = false;
    this.lastShot = 0;
    this.shootCooldown = 200; // ms
    this.spawnTimer = 0;
    this.spawnInterval = 2000; // ms

    // Player
    this.player = this.add.graphics();
    this.player.x = this.scale.width / 2;
    this.player.y = this.scale.height - 50;
    this.playerSpeed = 300;
    this.drawPlayer();

    // Groups
    this.bullets = this.physics.add.group();
    this.enemies = this.physics.add.group();
    this.asteroids = this.physics.add.group();

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.keys = this.input.keyboard.addKeys('W,A,S,D,SPACE');

    // Collisions
    this.physics.add.overlap(this.bullets, this.enemies, this.hitEnemy, null, this);
    this.physics.add.overlap(this.bullets, this.asteroids, this.hitAsteroid, null, this);
    this.physics.add.overlap(this.player, this.enemies, this.hitPlayer, null, this);
    this.physics.add.overlap(this.player, this.asteroids, this.hitPlayer, null, this);

    // HUD
    this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', fill: '#fff' });
    this.livesText = this.add.text(16, 48, 'Lives: 3', { fontSize: '20px', fill: '#fff' });
    this.gameOverText = this.add.text(this.scale.width / 2, this.scale.height / 2, '', {
      fontSize: '48px',
      fill: '#ff0000'
    }).setOrigin(0.5).setVisible(false);

    // Restart key
    this.input.keyboard.on('keydown-R', () => {
      if (this.gameOver) {
        this.scene.restart();
      }
    });
  }

  update(time, delta) {
    if (this.gameOver) return;

    // Player movement
    let moveX = 0;
    let moveY = 0;
    if (this.cursors.left.isDown || this.keys.A.isDown) moveX = -1;
    if (this.cursors.right.isDown || this.keys.D.isDown) moveX = 1;
    if (this.cursors.up.isDown || this.keys.W.isDown) moveY = -1;
    if (this.cursors.down.isDown || this.keys.S.isDown) moveY = 1;

    // Normalize diagonal movement
    if (moveX !== 0 && moveY !== 0) {
      const norm = Math.SQRT1_2;
      moveX *= norm;
      moveY *= norm;
    }

    this.player.x += moveX * this.playerSpeed * (delta / 1000);
    this.player.y += moveY * this.playerSpeed * (delta / 1000);

    // Clamp player to screen
    this.player.x = Phaser.Math.Clamp(this.player.x, 20, this.scale.width - 20);
    this.player.y = Phaser.Math.Clamp(this.player.y, 20, this.scale.height - 20);

    // Shooting
    if (this.keys.SPACE.isDown && time > this.lastShot + this.shootCooldown) {
      this.shoot();
      this.lastShot = time;
    }

    // Spawn enemies and asteroids
    this.spawnTimer += delta;
    if (this.spawnTimer >= this.spawnInterval) {
      this.spawnTimer = 0;
      this.spawnWave();
    }

    // Remove off-screen bullets
    this.bullets.children.each((bullet) => {
      if (bullet.y < -10) {
        bullet.destroy();
      }
    });

    // Remove off-screen enemies/asteroids
    this.enemies.children.each((enemy) => {
      if (enemy.y > this.scale.height + 20) {
        enemy.destroy();
      }
    });
    this.asteroids.children.each((asteroid) => {
      if (asteroid.y > this.scale.height + 20) {
        asteroid.destroy();
      }
    });
  }

  drawPlayer() {
    this.player.clear();
    this.player.fillStyle(0x00ff00, 1);
    this.player.fillTriangle(-15, 20, 15, 20, 0, -20);
  }

  shoot() {
    const bullet = this.add.graphics();
    bullet.fillStyle(0xffff00, 1);
    bullet.fillCircle(0, 0, 4);
    bullet.x = this.player.x;
    bullet.y = this.player.y - 20;
    this.physics.add.existing(bullet);
    bullet.body.setVelocity(0, -500);
    this.bullets.add(bullet);
  }

  spawnWave() {
    // Spawn 1-3 enemies and 1-2 asteroids
    const enemyCount = Phaser.Math.Between(1, 3);
    const asteroidCount = Phaser.Math.Between(1, 2);

    for (let i = 0; i < enemyCount; i++) {
      this.spawnEnemy();
    }
    for (let i = 0; i < asteroidCount; i++) {
      this.spawnAsteroid();
    }
  }

  spawnEnemy() {
    const enemy = this.add.graphics();
    enemy.fillStyle(0xff0000, 1);
    enemy.fillRect(-15, -10, 30, 20);
    enemy.x = Phaser.Math.Between(30, this.scale.width - 30);
    enemy.y = -20;
    this.physics.add.existing(enemy);
    enemy.body.setVelocity(0, Phaser.Math.Between(100, 200));
    this.enemies.add(enemy);
  }

  spawnAsteroid() {
    const asteroid = this.add.graphics();
    asteroid.fillStyle(0x888888, 1);
    asteroid.fillCircle(0, 0, Phaser.Math.Between(15, 30));
    asteroid.x = Phaser.Math.Between(30, this.scale.width - 30);
    asteroid.y = -20;
    this.physics.add.existing(asteroid);
    asteroid.body.setVelocity(0, Phaser.Math.Between(50, 150));
    this.asteroids.add(asteroid);
  }

  hitEnemy(bullet, enemy) {
    bullet.destroy();
    enemy.destroy();
    this.addScore(10);
  }

  hitAsteroid(bullet, asteroid) {
    bullet.destroy();
    asteroid.destroy();
    this.addScore(5);
  }

  hitPlayer(player, object) {
    object.destroy();
    this.lives--;
    this.livesText.setText('Lives: ' + this.lives);
    if (this.lives <= 0) {
      this.endGame();
    }
  }

  addScore(points) {
    this.score += points;
    this.scoreText.setText('Score: ' + this.score);
  }

  endGame() {
    this.gameOver = true;
    this.gameOverText.setText('GAME OVER\nPress R to restart').setVisible(true);
    this.physics.pause();
  }
}