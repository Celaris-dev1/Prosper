// ../../../../../../tmp/tmp7uuihrzk/core_gameplay/src/main.ts
import Phaser2 from "phaser";

// ../../../../../../tmp/tmp7uuihrzk/core_gameplay/src/scenes/PongScene.ts
import Phaser from "phaser";
var PongScene = class extends Phaser.Scene {
  preload() {
  }
  create() {
    this.physics.world.setBounds(0, 0, this.game.config.width, this.game.config.height);
    this.leftPaddle = this.physics.add.sprite(50, this.game.config.height / 2, "paddle").setOrigin(0.5).setDisplaySize(20, 100).setImmovable(true).setCollideWorldBounds(true);
    this.leftPaddle.body.bounce.y = 0;
    this.rightPaddle = this.physics.add.sprite(this.game.config.width - 50, this.game.config.height / 2, "paddle").setOrigin(0.5).setDisplaySize(20, 100).setImmovable(true).setCollideWorldBounds(true);
    this.rightPaddle.body.bounce.y = 0;
    this.ball = this.physics.add.sprite(this.game.config.width / 2, this.game.config.height / 2, "ball").setOrigin(0.5).setDisplaySize(20, 20).setBounce(1, 1).setCollideWorldBounds(true);
    this.physics.add.collider(this.ball, this.leftPaddle, this.hitPaddle, void 0, this);
    this.physics.add.collider(this.ball, this.rightPaddle, this.hitPaddle, void 0, this);
    this.leftScoreText = this.add.text(this.game.config.width / 4, 50, "0", { fontSize: "48px", color: "#ffffff" }).setOrigin(0.5);
    this.rightScoreText = this.add.text(this.game.config.width * 3 / 4, 50, "0", { fontSize: "48px", color: "#ffffff" }).setOrigin(0.5);
    this.leftPaddleKeys = this.input.keyboard.addKeys({
      w: Phaser.Input.Keyboard.KeyCodes.W,
      s: Phaser.Input.Keyboard.KeyCodes.S
    });
    this.rightPaddleKeys = this.input.keyboard.createCursorKeys();
    this.serveBall();
  }
  update(_time, _delta) {
    if (this.leftPaddleKeys.w.isDown) {
      this.leftPaddle.setVelocityY(-this.PADDLE_SPEED);
    } else if (this.leftPaddleKeys.s.isDown) {
      this.leftPaddle.setVelocityY(this.PADDLE_SPEED);
    } else {
      this.leftPaddle.setVelocityY(0);
    }
    if (this.rightPaddleKeys.up.isDown) {
      this.rightPaddle.setVelocityY(-this.PADDLE_SPEED);
    } else if (this.rightPaddleKeys.down.isDown) {
      this.rightPaddle.setVelocityY(this.PADDLE_SPEED);
    } else {
      this.rightPaddle.setVelocityY(0);
    }
    if (this.ball.x < 0) {
      this.rightScore++;
      this.rightScoreText.setText(this.rightScore.toString());
      this.resetBall();
    } else if (this.ball.x > this.game.config.width) {
      this.leftScore++;
      this.leftScoreText.setText(this.leftScore.toString());
      this.resetBall();
    }
  }
  ball;
  leftPaddle;
  rightPaddle;
  leftScoreText;
  rightScoreText;
  leftScore = 0;
  rightScore = 0;
  leftPaddleKeys;
  rightPaddleKeys;
  PADDLE_SPEED = 300;
  BALL_SPEED = 300;
  constructor() {
    super("PongScene");
  }
  serveBall() {
    this.ball.setPosition(this.game.config.width / 2, this.game.config.height / 2);
    this.ball.setVelocity(0);
    const xVelocity = (Math.random() > 0.5 ? 1 : -1) * this.BALL_SPEED;
    const yVelocity = (Math.random() * 2 - 1) * this.BALL_SPEED;
    this.ball.setVelocity(xVelocity, yVelocity);
  }
  resetBall() {
    this.ball.setVelocity(0);
    this.ball.setPosition(this.game.config.width / 2, this.game.config.height / 2);
    this.time.delayedCall(1e3, this.serveBall, [], this);
  }
  hitPaddle(ball, paddle) {
    const diff = ball.y - paddle.y;
    let newYVelocity = diff * 5;
    const currentSpeed = Math.sqrt(ball.body.velocity.x * ball.body.velocity.x + ball.body.velocity.y * ball.body.velocity.y);
    const newXVelocity = (ball.body.velocity.x > 0 ? -1 : 1) * Math.sqrt(this.BALL_SPEED * this.BALL_SPEED - newYVelocity * newYVelocity);
    ball.setVelocity(newXVelocity, newYVelocity);
  }
};

// ../../../../../../tmp/tmp7uuihrzk/core_gameplay/src/main.ts
var config = {
  type: Phaser2.AUTO,
  width: 800,
  height: 600,
  parent: "game-container",
  physics: {
    default: "arcade",
    arcade: {
      debug: false,
      gravity: { y: 0 }
    }
  },
  scale: {
    mode: Phaser2.Scale.FIT,
    autoCenter: Phaser2.Scale.CENTER_BOTH
  },
  scene: [class _ProsperStep0 extends PongScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }]
};
var game = window.game = new Phaser2.Game(config);
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
