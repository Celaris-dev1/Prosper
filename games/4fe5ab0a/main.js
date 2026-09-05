// ../../../../../tmp/tmpphckzzg_/core_gameplay/main.ts
import Phaser2 from "phaser";

// ../../../../../tmp/tmpphckzzg_/core_gameplay/GameScene.ts
import Phaser from "phaser";
var GameScene = class extends Phaser.Scene {
  preload() {
    this.load.image("coin", "https://cdn.jsdelivr.net/gh/photonstorm/phaser3-examples/public/assets/sprites/coin.png");
    this.load.image("bomb", "https://cdn.jsdelivr.net/gh/photonstorm/phaser3-examples/public/assets/sprites/bomb.png");
  }
  create() {
    const { width, height } = this.scale;
    this.player = this.add.rectangle(width / 2, height - 30, 50, 20, 6737151);
    this.physics.add.existing(this.player);
    this.player.body.setCollideWorldBounds(true);
    this.cursors = this.input.keyboard.createCursorKeys();
    this.coins = this.physics.add.group();
    this.bombs = this.physics.add.group();
    this.physics.add.overlap(this.player, this.coins, this.collectCoin, void 0, this);
    this.physics.add.overlap(this.player, this.bombs, this.hitBomb, void 0, this);
    this.scoreText = this.add.text(10, 10, "Score: 0", { fontSize: "20px", color: "#fff" });
    this.timerText = this.add.text(width - 110, 10, "Time: 60", { fontSize: "20px", color: "#fff" });
    this.time.addEvent({
      delay: 800,
      callback: this.spawnObjects,
      callbackScope: this,
      loop: true
    });
    this.time.addEvent({
      delay: 1e3,
      callback: () => {
        this.timeLeft--;
        this.timerText.setText(`Time: ${this.timeLeft}`);
        if (this.timeLeft <= 0) {
          this.endGame();
        }
      },
      loop: true
    });
  }
  update(_time, _delta) {
    if (this.gameOver) return;
    const speed = 300;
    const body = this.player.body;
    if (this.cursors.left?.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(speed);
    } else {
      body.setVelocityX(0);
    }
  }
  player;
  cursors;
  coins;
  bombs;
  score = 0;
  scoreText;
  timerText;
  timeLeft = 60;
  gameOver = false;
  constructor() {
    super("GameScene");
  }
  spawnObjects() {
    const { width } = this.scale;
    const x = Phaser.Math.Between(20, width - 20);
    const isCoin = Phaser.Math.Between(0, 1) === 0;
    const texture = isCoin ? "coin" : "bomb";
    const group = isCoin ? this.coins : this.bombs;
    const obj = group.create(x, -20, texture);
    obj.setVelocityY(Phaser.Math.Between(100, 200));
    obj.setData("isCoin", isCoin);
    obj.setCollideWorldBounds(false);
    obj.body.checkCollision.up = false;
    obj.body.checkCollision.left = false;
    obj.body.checkCollision.right = false;
    obj.body.checkCollision.down = true;
    obj.body.onWorldBounds = true;
    this.physics.world.on("worldbounds", (body) => {
      if (body.gameObject === obj) {
        obj.destroy();
      }
    });
  }
  collectCoin(_player, coin) {
    coin.destroy();
    this.score += 10;
    this.scoreText.setText(`Score: ${this.score}`);
  }
  hitBomb(_player, bomb) {
    bomb.destroy();
    this.endGame();
  }
  endGame() {
    this.gameOver = true;
    const { width, height } = this.scale;
    this.add.text(width / 2, height / 2, "Game Over", {
      fontSize: "48px",
      color: "#ff0000"
    }).setOrigin(0.5);
    this.physics.pause();
  }
};

// ../../../../../tmp/tmpphckzzg_/core_gameplay/main.ts
var config = {
  type: Phaser2.AUTO,
  width: 800,
  height: 600,
  backgroundColor: "#222222",
  parent: "game-container",
  physics: {
    default: "arcade",
    arcade: {
      gravity: { y: 0 },
      debug: false
    }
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
