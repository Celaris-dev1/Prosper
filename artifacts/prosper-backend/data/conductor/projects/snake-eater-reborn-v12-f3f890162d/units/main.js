// ../../../../../../tmp/tmpf7910cff/ui_system/ui.js
import Phaser from "phaser";

// ../../../../../../tmp/tmpf7910cff/ui_system/api.js
var API_BASE_URL = window.API_BASE_URL || "http://localhost:8000";

// ../../../../../../tmp/tmpf7910cff/ui_system/ui.js
var UIScene = class extends Phaser.Scene {
  constructor() {
    super("UIScene");
  }
  create() {
    this.scoreText = this.add.text(16, 16, "Score: 0", { fontSize: "32px", fill: "#fff" });
    this.livesText = this.add.text(16, 48, "Lives: 3", { fontSize: "32px", fill: "#fff" });
    this.menuOverlay = this.add.container(0, 0);
    this.menuOverlay.setDepth(100);
    this.menuTitle = this.add.text(this.scale.width / 2, this.scale.height / 2 - 100, "SNAKE EATER REBORN", { fontSize: "64px", fill: "#fff" }).setOrigin(0.5);
    this.menuStart = this.add.text(this.scale.width / 2, this.scale.height / 2, "Press SPACE to start", { fontSize: "32px", fill: "#fff" }).setOrigin(0.5);
    this.menuOverlay.add([this.menuTitle, this.menuStart]);
    this.gameOverOverlay = this.add.container(0, 0);
    this.gameOverOverlay.setDepth(100);
    this.gameOverText = this.add.text(this.scale.width / 2, this.scale.height / 2 - 100, "GAME OVER", { fontSize: "64px", fill: "#f00" }).setOrigin(0.5);
    this.gameOverScore = this.add.text(this.scale.width / 2, this.scale.height / 2, "Score: 0", { fontSize: "32px", fill: "#fff" }).setOrigin(0.5);
    this.gameOverRestart = this.add.text(this.scale.width / 2, this.scale.height / 2 + 100, "Press R to restart", { fontSize: "32px", fill: "#fff" }).setOrigin(0.5);
    this.gameOverOverlay.add([this.gameOverText, this.gameOverScore, this.gameOverRestart]);
    this.menuOverlay.setVisible(true);
    this.gameOverOverlay.setVisible(false);
    this.game.events.on("score-updated", this.updateScore, this);
    this.game.events.on("lives-updated", this.updateLives, this);
    this.game.events.on("game-over", this.showGameOver, this);
    this.game.events.on("game-started", this.hideMenu, this);
    this.game.events.on("game-restarted", this.hideGameOver, this);
    this.input.keyboard.on("keydown-SPACE", this.startGame, this);
    this.input.keyboard.on("keydown-R", this.restartGame, this);
  }
  updateScore(score) {
    this.scoreText.setText(`Score: ${score}`);
  }
  updateLives(lives) {
    this.livesText.setText(`Lives: ${lives}`);
  }
  showGameOver(finalScore) {
    this.gameOverScore.setText(`Score: ${finalScore}`);
    this.gameOverOverlay.setVisible(true);
    this.menuOverlay.setVisible(false);
  }
  hideMenu() {
    this.menuOverlay.setVisible(false);
  }
  hideGameOver() {
    this.gameOverOverlay.setVisible(false);
  }
  startGame() {
    if (this.menuOverlay.visible) {
      this.game.events.emit("start-game");
    }
  }
  restartGame() {
    if (this.gameOverOverlay.visible) {
      this.game.events.emit("restart-game");
    }
  }
};
var DummyCoreScene = class extends Phaser.Scene {
  constructor() {
    super("DummyCoreScene");
  }
  create() {
    this.time.delayedCall(1e3, () => {
      this.game.events.emit("score-updated", 10);
      this.game.events.emit("lives-updated", 2);
    });
    this.time.delayedCall(2e3, () => {
      this.game.events.emit("game-over", 10);
    });
  }
};
function createGame() {
  const config = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    backgroundColor: "#000",
    scale: {
      mode: Phaser.Scale.FIT,
      autoCenter: Phaser.Scale.CENTER_BOTH
    },
    scene: [DummyCoreScene, UIScene]
  };
  return new Phaser.Game(config);
}
if (typeof window !== "undefined" && !window.__UI_SYSTEM_LOADED__) {
  window.__UI_SYSTEM_LOADED__ = true;
  createGame();
}
export {
  UIScene,
  createGame
};
