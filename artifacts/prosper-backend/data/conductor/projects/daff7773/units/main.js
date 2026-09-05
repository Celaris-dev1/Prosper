// ../../../../../tmp/tmpj7i2un5y/ui_system/src/main.ts
import Phaser2 from "phaser";

// ../../../../../tmp/tmpj7i2un5y/ui_system/src/scenes/GameScene.ts
import Phaser from "phaser";
var GameScene = class extends Phaser.Scene {
  preload() {
    this.load.image("player", "assets/player.png");
    this.load.image("coin", "assets/coin.png");
    this.load.image("bomb", "assets/bomb.png");
    this.load.audio("coinSound", "assets/coin.wav");
    this.load.audio("bombSound", "assets/bomb.wav");
  }
  create() {
    this.player = this.physics.add.sprite(this.scale.width / 2, this.scale.height - 50, "player");
    this.player.setCollideWorldBounds(true);
    this.cursors = this.input.keyboard.createCursorKeys();
    this.coins = this.physics.add.group();
    this.bombs = this.physics.add.group();
    this.physics.add.overlap(this.player, this.coins, this.collectCoin, void 0, this);
    this.physics.add.overlap(this.player, this.bombs, this.hitBomb, void 0, this);
    this.scoreText = this.add.text(10, 10, "Score: 0", { fontSize: "20px", color: "#ffffff" });
    this.timerText = this.add.text(this.scale.width - 110, 10, "Time: 60", { fontSize: "20px", color: "#ffffff" });
    this.timerEvent = this.time.addEvent({
      delay: 1e3,
      callback: this.updateTimer,
      callbackScope: this,
      loop: true
    });
    this.time.addEvent({
      delay: 800,
      callback: this.spawnCoin,
      callbackScope: this,
      loop: true
    });
    this.time.addEvent({
      delay: 2e3,
      callback: this.spawnBomb,
      callbackScope: this,
      loop: true
    });
  }
  update(_time, _delta) {
    if (this.gameOver) {
      return;
    }
    const speed = 300;
    if (this.cursors.left?.isDown) {
      this.player.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      this.player.setVelocityX(speed);
    } else {
      this.player.setVelocityX(0);
    }
    this.coins.children.iterate((child) => {
      const sprite = child;
      if (sprite.y > this.scale.height + 50) {
        sprite.destroy();
      }
    });
    this.bombs.children.iterate((child) => {
      const sprite = child;
      if (sprite.y > this.scale.height + 50) {
        sprite.destroy();
      }
    });
  }
  player;
  cursors;
  coins;
  bombs;
  score = 0;
  scoreText;
  timerText;
  timeLeft = 60;
  // seconds
  timerEvent;
  gameOver = false;
  gameOverOverlay;
  constructor() {
    super("GameScene");
  }
  spawnCoin() {
    if (this.gameOver) return;
    const x = Phaser.Math.Between(50, this.scale.width - 50);
    const coin = this.coins.create(x, -50, "coin");
    coin.setVelocityY(Phaser.Math.Between(100, 200));
    coin.setCollideWorldBounds(false);
  }
  spawnBomb() {
    if (this.gameOver) return;
    const x = Phaser.Math.Between(50, this.scale.width - 50);
    const bomb = this.bombs.create(x, -50, "bomb");
    bomb.setVelocityY(Phaser.Math.Between(150, 250));
    bomb.setCollideWorldBounds(false);
  }
  collectCoin(player, coin) {
    coin.destroy();
    this.sound.play("coinSound");
    this.score += 10;
    this.scoreText.setText(`Score: ${this.score}`);
  }
  hitBomb(player, bomb) {
    bomb.destroy();
    this.sound.play("bombSound");
    this.endGame();
  }
  updateTimer() {
    if (this.gameOver) return;
    this.timeLeft -= 1;
    this.timerText.setText(`Time: ${this.timeLeft}`);
    if (this.timeLeft <= 0) {
      this.endGame();
    }
  }
  endGame() {
    this.gameOver = true;
    this.player.setVelocity(0, 0);
    this.coins.clear(true, true);
    this.bombs.clear(true, true);
    this.timerEvent.remove(false);
    const overlay = this.add.rectangle(0, 0, this.scale.width, this.scale.height, 0, 0.7).setOrigin(0);
    const text = this.add.text(
      this.scale.width / 2,
      this.scale.height / 2,
      `Game Over
Score: ${this.score}`,
      { fontSize: "32px", color: "#ffffff", align: "center" }
    ).setOrigin(0.5);
    this.gameOverOverlay = this.add.container(0, 0, [overlay, text]);
  }
};

// ../../../../../tmp/tmpj7i2un5y/ui_system/src/main.ts
var config = {
  type: Phaser2.AUTO,
  width: 800,
  height: 600,
  backgroundColor: "#222222",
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
