// ../../../../../tmp/tmp92rsd4gg/ui_system/src/main.ts
import Phaser2 from "phaser";

// ../../../../../tmp/tmp92rsd4gg/ui_system/src/GameUI.ts
import Phaser from "phaser";
var GameUI = class extends Phaser.Scene {
  preload() {
    this.load.image('hint_player_paddle', 'asset_manifest/assets/downloaded/hint_player_paddle/glasspaddle2.png');
    this.load.image('hint_brick_set', 'asset_manifest/assets/downloaded/hint_brick_set/Brick_01.png');
    this.load.image('hint_background', 'asset_manifest/assets/downloaded/hint_background/bg5.jpg');
    this.load.image('hint_powerup', 'asset_manifest/assets/downloaded/hint_powerup/Power_template_1.png');
  }
  create() {
    const initialScore = this.registry.get("score") ?? 0;
    const initialLives = this.registry.get("lives") ?? 3;
    this.scoreText = this.add.text(10, 10, `Score: ${initialScore}`, {
      fontFamily: "Arial",
      fontSize: "20px",
      color: "#ffffff"
    }).setDepth(10);
    this.livesText = this.add.text(10, 40, `Lives: ${initialLives}`, {
      fontFamily: "Arial",
      fontSize: "20px",
      color: "#ffaaaa"
    }).setDepth(10);
    this.gameOverText = this.add.text(
      this.cameras.main.centerX,
      this.cameras.main.centerY,
      "GAME OVER\nPress SPACE to Restart",
      {
        fontFamily: "Arial",
        fontSize: "32px",
        color: "#ff4444",
        align: "center"
      }
    ).setOrigin(0.5).setDepth(20).setVisible(false);
    this.cursors = this.input.keyboard.createCursorKeys();
    this.registry.events.on("changedata", (parent, key, data) => {
      if (key === "score") {
        this.scoreText.setText(`Score: ${data}`);
      } else if (key === "lives") {
        this.livesText.setText(`Lives: ${data}`);
      } else if (key === "gameOver") {
        this.gameOver = !!data;
        this.gameOverText.setVisible(this.gameOver);
      }
    });
  }
  update(_time, _delta) {
    if (this.gameOver) {
      if (Phaser.Input.Keyboard.JustDown(this.cursors.space)) {
        this.registry.set("score", 0);
        this.registry.set("lives", 3);
        this.registry.set("gameOver", false);
        this.scene.stop("GameUI");
        this.scene.start("GameUI");
      }
      return;
    }
    const lives = this.registry.get("lives") ?? 3;
    if (lives <= 1) {
      const t = Math.sin(_time / 200) * 0.5 + 0.5;
      this.livesText.setAlpha(t);
    } else {
      this.livesText.setAlpha(1);
    }
  }
  scoreText;
  livesText;
  gameOverText;
  cursors;
  gameOver = false;
  constructor() {
    super("GameUI");
  }
};

// ../../../../../tmp/tmp92rsd4gg/ui_system/src/main.ts
var config = {
  type: Phaser2.AUTO,
  width: 800,
  height: 600,
  backgroundColor: "#111111",
  parent: "game-container",
  scale: {
    mode: Phaser2.Scale.FIT,
    autoCenter: Phaser2.Scale.CENTER_BOTH
  },
  scene: [class _ProsperStep0 extends GameUI { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }],
  physics: {
    default: "arcade",
    arcade: {
      debug: false
    }
  }
};
window.addEventListener("load", () => {
  const game = window.game = new Phaser2.Game(config);
  game.registry.set("score", 0);
  game.registry.set("lives", 3);
  game.registry.set("gameOver", false);
});
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
