import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    this.player = this.add.rectangle(400, 550, 40, 40, 0x66ccff);
    this.physics.add.existing(this.player);
    this.player.body.setCollideWorldBounds(true);

    this.cursors = this.input.keyboard.createCursorKeys();

    this.score = 0;
    this.lives = 3;
    this.gameOver = false;

    this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', fill: '#fff' });
    this.livesText = this.add.text(16, 48, 'Lives: 3', { fontSize: '20px', fill: '#fff' });

    this.obstacles = this.physics.add.group();
    this.orbs = this.physics.add.group();

    this.physics.add.overlap(this.player, this.obstacles, this.hitObstacle, null, this);
    this.physics.add.overlap(this.player, this.orbs, this.collectOrb, null, this);

    this.spawnTimer = this.time.addEvent({
      delay: 1000,
      callback: this.spawnObstacle,
      callbackScope: this,
      loop: true
    });

    this.orbTimer = this.time.addEvent({
      delay: 1500,
      callback: this.spawnOrb,
      callbackScope: this,
      loop: true
    });
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    const speed = 300;
    if (this.cursors.left.isDown) {
      this.player.x -= speed * _delta / 1000;
    } else if (this.cursors.right.isDown) {
      this.player.x += speed * _delta / 1000;
    }

    // Keep player within bounds
    this.player.x = Phaser.Math.Clamp(this.player.x, 20, 780);

    // Rotate obstacles
    this.obstacles.children.iterate((obstacle) => {
      obstacle.rotation += 0.02;
    });

    // Remove off-screen objects
    this.obstacles.children.iterate((obstacle) => {
      if (obstacle.y > 620) {
        obstacle.destroy();
      }
    });
    this.orbs.children.iterate((orb) => {
      if (orb.y > 620) {
        orb.destroy();
      }
    });
  }

  constructor() {
    super('GameScene');
  }

  

  

  

  spawnObstacle() {
    const x = Phaser.Math.Between(30, 770);
    const obstacle = this.add.rectangle(x, -20, 60, 20, 0xff0000);
    this.physics.add.existing(obstacle);
    obstacle.body.setVelocityY(200);
    this.obstacles.add(obstacle);
  }

  spawnOrb() {
    const x = Phaser.Math.Between(30, 770);
    const orb = this.add.circle(x, -20, 15, 0xffff00);
    this.physics.add.existing(orb);
    orb.body.setVelocityY(150);
    this.orbs.add(orb);
  }

  collectOrb(player, orb) {
    orb.destroy();
    this.score += 10;
    this.scoreText.setText('Score: ' + this.score);
  }

  hitObstacle(player, obstacle) {
    obstacle.destroy();
    this.lives -= 1;
    this.livesText.setText('Lives: ' + this.lives);
    if (this.lives <= 0) {
      this.gameOver = true;
      this.physics.pause();
      this.add.text(400, 300, 'Game Over', { fontSize: '48px', fill: '#fff' }).setOrigin(0.5);
    }
  }
}