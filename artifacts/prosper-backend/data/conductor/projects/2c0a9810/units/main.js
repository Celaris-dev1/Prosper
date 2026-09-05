// ../../../../../tmp/tmputl7t_zz/ui_system/boot.ts
import Phaser2 from "phaser";

// ../../../../../tmp/tmputl7t_zz/ui_system/GameScene.ts
import Phaser from "phaser";
var GameScene = class extends Phaser.Scene {
  preload() {
    this.load.image("player", "https://cdn.jsdelivr.net/gh/photonstorm/phaser3-examples/public/assets/sprites/phaser-dude.png");
    this.load.image("key", "https://cdn.jsdelivr.net/gh/photonstorm/phaser3-examples/public/assets/sprites/key.png");
    this.load.image("door", "https://cdn.jsdelivr.net/gh/photonstorm/phaser3-examples/public/assets/sprites/door.png");
  }
  create() {
    this.player = this.add.rectangle(100, 300, 32, 32, 6737151);
    this.physics.add.existing(this.player);
    this.player.body.setCollideWorldBounds(true);
    this.cursors = this.input.keyboard.createCursorKeys();
    this.scoreText = this.add.text(10, 10, `Score: ${this.score}`, {
      font: "16px Arial",
      color: "#ffffff"
    }).setScrollFactor(0);
    this.timerText = this.add.text(10, 30, `Time: ${this.timeLeft}`, {
      font: "16px Arial",
      color: "#ffffff"
    }).setScrollFactor(0);
    this.time.addEvent({
      delay: 1e3,
      callback: () => {
        if (!this.gameOver) {
          this.timeLeft--;
          this.timerText.setText(`Time: ${this.timeLeft}`);
          if (this.timeLeft <= 0) {
            this.endGame(false);
          }
        }
      },
      loop: true
    });
  }
  update(_time, _delta) {
    if (this.gameOver) return;
    const speed = 200;
    const body = this.player.body;
    body.setVelocity(0);
    if (this.cursors.left?.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(speed);
    }
    if (this.cursors.up?.isDown) {
      body.setVelocityY(-speed);
    } else if (this.cursors.down?.isDown) {
      body.setVelocityY(speed);
    }
    if (body.velocity.x !== 0 || body.velocity.y !== 0) {
      this.score += Math.round(_delta / 100);
      this.scoreText.setText(`Score: ${this.score}`);
    }
    if (this.player.x > this.scale.width - 20) {
      this.endGame(true);
    }
  }
  player;
  cursors;
  scoreText;
  timerText;
  score = 0;
  timeLeft = 60;
  // seconds
  gameOver = false;
  constructor() {
    super("GameScene");
  }
  endGame(victory) {
    this.gameOver = true;
    const message = victory ? "You escaped!" : "Time up!";
    const color = victory ? "#00ff00" : "#ff0000";
    this.add.text(this.scale.width / 2, this.scale.height / 2, message, {
      font: "32px Arial",
      color
    }).setOrigin(0.5);
    const body = this.player.body;
    body.setVelocity(0);
  }
};

// ../../../../../tmp/tmputl7t_zz/ui_system/boot.ts
var config = {
  type: Phaser2.AUTO,
  width: 800,
  height: 600,
  parent: "game-container",
  backgroundColor: "#222222",
  physics: {
      default: "arcade",
      arcade: { gravity: { y: 0 }, debug: false }
    },
    scale: {
    mode: Phaser2.Scale.FIT,
    autoCenter: Phaser2.Scale.CENTER_BOTH
  },
  scene: [class _ProsperStep0 extends GameScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }]
};
window.game = new Phaser2.Game(config);
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
