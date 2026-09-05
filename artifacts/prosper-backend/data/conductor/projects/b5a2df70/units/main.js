// ../../../../../tmp/tmplh3jiren/ui_system/src/main.ts
import Phaser2 from "phaser";

// ../../../../../tmp/tmplh3jiren/ui_system/src/GameScene.ts
import Phaser from "phaser";
var GameScene = class extends Phaser.Scene {
  preload() {
  }
  create() {
    const { width, height } = this.scale;
    this.player = this.physics.add.image(width / 2, height - 50, "").setDisplaySize(40, 40).setTint(6737151).setCollideWorldBounds(true);
    const gfx = this.add.graphics();
    gfx.fillStyle(6737151, 1);
    gfx.fillRect(0, 0, 40, 40);
    gfx.generateTexture("playerTex", 40, 40);
    gfx.destroy();
    this.player.setTexture("playerTex");
    this.cursors = this.input.keyboard.createCursorKeys();
    this.obstacles = this.physics.add.group();
    this.physics.add.overlap(this.player, this.obstacles, this.handleCollision, void 0, this);
    this.scoreText = this.add.text(10, 10, "Score: 0", {
      font: "20px Arial",
      color: "#ffffff"
    }).setDepth(1);
    this.gameOverText = this.add.text(width / 2, height / 2, "Game Over\nClick to Restart", {
      font: "32px Arial",
      color: "#ff4444",
      align: "center"
    }).setOrigin(0.5).setVisible(false).setDepth(2);
    this.spawnTimer = this.time.addEvent({
      delay: 1e3,
      callback: this.spawnObstacle,
      callbackScope: this,
      loop: true
    });
    this.time.addEvent({
      delay: 500,
      callback: () => {
        if (!this.gameOver) {
          this.score += 1;
          this.scoreText.setText(`Score: ${this.score}`);
        }
      },
      loop: true
    });
    this.input.once("pointerdown", () => {
      if (this.gameOver) {
        this.scene.restart();
      }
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
    this.obstacles.getChildren().forEach((obs) => {
      const body = obs.body;
      if (body.y > this.scale.height + 50) {
        this.obstacles.killAndHide(obs);
        this.obstacles.remove(obs);
      }
    });
  }
  player;
  cursors;
  obstacles;
  scoreText;
  gameOverText;
  score = 0;
  spawnTimer;
  gameOver = false;
  constructor() {
    super("GameScene");
  }
  spawnObstacle() {
    const { width } = this.scale;
    const x = Phaser.Math.Between(20, width - 20);
    const obstacle = this.obstacles.create(x, -20, "").setDisplaySize(30, 30).setTint(16729156);
    const gfx = this.add.graphics();
    gfx.fillStyle(16729156, 1);
    gfx.fillRect(0, 0, 30, 30);
    gfx.generateTexture("obstacleTex", 30, 30);
    gfx.destroy();
    obstacle.setTexture("obstacleTex");
    obstacle.setVelocityY(200);
    obstacle.setCollideWorldBounds(false);
  }
  handleCollision(_player, _obstacle) {
    this.gameOver = true;
    this.spawnTimer.remove(false);
    this.player.setTint(10066329);
    this.gameOverText.setVisible(true);
    this.obstacles.setVelocityY(0);
  }
};

// ../../../../../tmp/tmplh3jiren/ui_system/src/main.ts
var config = {
  type: Phaser2.AUTO,
  width: 480,
  height: 640,
  backgroundColor: "#222222",
  parent: "game-container",
  physics: {
    default: "arcade",
    arcade: {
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
