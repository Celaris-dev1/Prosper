// ../../../../../tmp/tmplsqlgrjs/ui_system/main.ts
import Phaser from "phaser";
var GameScene = class extends Phaser.Scene {
  preload() {
  }
  create() {
    const { width, height } = this.scale;
    this.player = this.add.rectangle(100, height / 2, 32, 32, 6737151);
    this.physics.add.existing(this.player);
    this.player.body.setCollideWorldBounds(true);
    this.cursors = this.input.keyboard.createCursorKeys();
    this.scoreText = this.add.text(10, 10, "Score: 0", { fontSize: "18px", color: "#fff" });
    this.livesText = this.add.text(10, 30, "Lives: 3", { fontSize: "18px", color: "#fff" });
    this.obstacles = this.add.group();
    this.time.addEvent({
      delay: 1500,
      callback: this.spawnObstacle,
      callbackScope: this,
      loop: true
    });
  }
  update(_time, _delta) {
    if (this.gameOver) return;
    const speed = 200;
    const body = this.player.body;
    if (this.cursors.left?.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(speed);
    } else {
      body.setVelocityX(0);
    }
    if (this.cursors.up?.isDown) {
      body.setVelocityY(-speed);
    } else if (this.cursors.down?.isDown) {
      body.setVelocityY(speed);
    } else {
      body.setVelocityY(0);
    }
    this.score += _delta * 0.01;
    this.scoreText.setText("Score: " + Math.floor(this.score));
    this.obstacles.getChildren().forEach((obs) => {
      const rect = obs;
      rect.x -= 150 * _delta / 1e3;
      if (rect.x + rect.width < 0) {
        this.obstacles.remove(rect, true, true);
      }
      if (Phaser.Geom.Intersects.RectangleToRectangle(this.player.getBounds(), rect.getBounds())) {
        this.handlePlayerHit();
      }
    });
  }
  player;
  cursors;
  obstacles;
  scoreText;
  livesText;
  score = 0;
  lives = 3;
  gameOver = false;
  constructor() {
    super("GameScene");
  }
  spawnObstacle() {
    const { height } = this.scale;
    const size = Phaser.Math.Between(20, 60);
    const yPos = Phaser.Math.Between(size / 2, height - size / 2);
    const obstacle = this.add.rectangle(this.scale.width + size, yPos, size, size, 16729156);
    this.physics.add.existing(obstacle);
    this.obstacles.add(obstacle);
  }
  handlePlayerHit() {
    this.lives -= 1;
    this.livesText.setText("Lives: " + this.lives);
    if (this.lives <= 0) {
      this.endGame();
    }
  }
  endGame() {
    this.gameOver = true;
    this.add.text(this.scale.width / 2, this.scale.height / 2, "GAME OVER", {
      fontSize: "48px",
      color: "#ff0000"
    }).setOrigin(0.5);
    this.time.removeAllEvents();
  }
};
var config = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  backgroundColor: "#000000",
  parent: "game-container",
  physics: {
    default: "arcade",
    arcade: {
      debug: false
    }
  },
  scene: [class _ProsperStep0 extends GameScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }],
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  }
};
window.game = new Phaser.Game(config);
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
