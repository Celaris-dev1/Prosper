import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Player
    this.player = this.add.rectangle(400, 550, 64, 24, 0x66ccff);
    this.player.setDepth(10);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Game state
    this.score = 0;
    this.timeLeft = 60;
    this.gameOver = false;
    this.spawnTimer = 0;

    // UI
    this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', fill: '#fff' });
    this.timerText = this.add.text(16, 48, 'Time: 60', { fontSize: '20px', fill: '#fff' });

    // Falling objects group
    this.fallingObjects = this.add.group();

    // Timer event
    this.timerEvent = this.time.addEvent({
      delay: 1000,
      callback: this.updateTimer,
      callbackScope: this,
      loop: true
    });
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Player movement
    const speed = 300;
    if (this.cursors.left.isDown) {
      this.player.x -= speed * (_delta / 1000);
    } else if (this.cursors.right.isDown) {
      this.player.x += speed * (_delta / 1000);
    }
    this.player.x = Phaser.Math.Clamp(this.player.x, 32, 768);

    // Spawn falling objects
    this.spawnTimer += _delta;
    if (this.spawnTimer > 1000) {
      this.spawnTimer = 0;
      this.spawnObject();
    }

    // Move falling objects and check collisions
    this.fallingObjects.getChildren().forEach((obj) => {
      obj.y += obj.speed * (_delta / 1000);
      if (obj.y > 600) {
        obj.destroy();
        return;
      }
      // Collision with player
      if (Phaser.Geom.Intersects.RectangleToRectangle(
        this.player.getBounds(),
        obj.getBounds()
      )) {
        if (obj.isCoin) {
          this.score += 10;
          this.scoreText.setText('Score: ' + this.score);
        } else {
          this.endGame();
        }
        obj.destroy();
      }
    });
  }

  constructor() {
    super('GameScene');
  }

  

  

  

  spawnObject() {
    const x = Phaser.Math.Between(32, 768);
    const isCoin = Math.random() < 0.7;
    let obj;
    if (isCoin) {
      obj = this.add.circle(x, 0, 12, 0xffd700);
      obj.isCoin = true;
    } else {
      obj = this.add.rectangle(x, 0, 20, 20, 0xff0000);
      obj.isCoin = false;
    }
    obj.speed = Phaser.Math.Between(100, 250);
    this.fallingObjects.add(obj);
  }

  updateTimer() {
    this.timeLeft--;
    this.timerText.setText('Time: ' + this.timeLeft);
    if (this.timeLeft <= 0) {
      this.endGame();
    }
  }

  endGame() {
    this.gameOver = true;
    this.timerEvent.remove();
    this.add.text(400, 300, 'GAME OVER\nScore: ' + this.score, {
      fontSize: '32px',
      fill: '#fff',
      align: 'center'
    }).setOrigin(0.5);
  }
}