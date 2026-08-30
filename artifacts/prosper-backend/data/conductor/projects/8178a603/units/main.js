// ../../../../../../tmp/tmpy9yti3i5/ui_system/src/main.ts
import Phaser2 from "phaser";

// ../../../../../../tmp/tmpy9yti3i5/ui_system/src/scenes/BootScene.ts
import Phaser from "phaser";
var BootScene = class extends Phaser.Scene {
  progressBar;
  progressBox;
  loadingText;
  percentText;
  constructor() {
    super("BootScene");
  }
  preload() {
    this.createLoadingBar();
    this.load.on("progress", this.onLoadProgress, this);
    this.load.on("fileprogress", this.onFileProgress, this);
    this.load.on("complete", this.onLoadComplete, this);
    for (let i = 0; i < 5; i++) {
      this.load.image(`placeholder_asset_${i}`, `data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=`);
    }
  }
  create() {
    console.log("BootScene: Assets loaded. Starting GameScene (placeholder).");
    this.scene.start("GameScene");
  }
  createLoadingBar() {
    const { width, height } = this.sys.game.canvas;
    this.progressBox = this.add.graphics();
    this.progressBox.fillStyle(2236962, 0.8);
    this.progressBox.fillRect(width / 2 - 160, height / 2 - 30, 320, 50);
    this.progressBar = this.add.graphics();
    this.loadingText = this.make.text({
      x: width / 2,
      y: height / 2 - 50,
      text: "Loading Game...",
      style: {
        font: "20px monospace",
        color: "#ffffff"
      }
    });
    this.loadingText.setOrigin(0.5, 0.5);
    this.percentText = this.make.text({
      x: width / 2,
      y: height / 2 - 5,
      text: "0%",
      style: {
        font: "18px monospace",
        color: "#ffffff"
      }
    });
    this.percentText.setOrigin(0.5, 0.5);
  }
  onLoadProgress(value) {
    this.percentText.setText(`${Math.round(value * 100)}%`);
    this.progressBar.clear();
    this.progressBar.fillStyle(16777215, 1);
    this.progressBar.fillRect(this.sys.game.canvas.width / 2 - 150, this.sys.game.canvas.height / 2 - 20, 300 * value, 30);
  }
  onFileProgress(file) {
  }
  onLoadComplete() {
    console.log("BootScene: Loading complete.");
    this.progressBar.destroy();
    this.progressBox.destroy();
    this.loadingText.destroy();
    this.percentText.destroy();
  }
};

// ../../../../../../tmp/tmpy9yti3i5/ui_system/src/main.ts
var config = {
  type: Phaser2.AUTO,
  width: 800,
  height: 600,
  backgroundColor: "#2d2d2d",
  parent: "game-container",
  // ID of the DOM element to add the canvas to
  physics: {
    default: "arcade",
    arcade: {
      gravity: { y: 0 },
      // No gravity by default, specific scenes can override
      debug: false
      // Set to true for physics debugging
    }
  },
  scale: {
    mode: Phaser2.Scale.FIT,
    // Scale the game to fit the parent container
    autoCenter: Phaser2.Scale.CENTER_BOTH,
    // Center the game canvas horizontally and vertically
    zoom: 1
    // No initial zoom
  },
  scene: [
    BootScene
    // GameScene, // Will be added here in a later chunk
    // ... other scenes
  ]
};
var Game = class extends Phaser2.Game {
  constructor(config2) {
    super(config2);
  }
};
window.addEventListener("load", () => {
  new Game(config);
});
export {
  Game
};
