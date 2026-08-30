// ../../../../../../tmp/tmp8st_jqbe/ui_system/main.ts
import Phaser2 from "phaser";

// ../../../../../../tmp/tmp8st_jqbe/ui_system/scenes/GameScene.ts
import Phaser from "phaser";
var GameScene = class extends Phaser.Scene {
  constructor() {
    super("GameScene");
  }
  preload() {
  }
  create() {
    this.add.text(this.cameras.main.width / 2, this.cameras.main.height / 2, "Hello Snake Eater!", {
      fontSize: "32px",
      color: "#ffffff",
      backgroundColor: "#00000080",
      // Semi-transparent black background for readability
      padding: { x: 20, y: 10 }
    }).setOrigin(0.5);
  }
  update(time, delta) {
  }
};

// ../../../../../../tmp/tmp8st_jqbe/ui_system/main.ts
var gameConfig = {
  type: Phaser2.AUTO,
  // Automatically detect WebGL or Canvas
  width: 800,
  height: 600,
  scale: {
    mode: Phaser2.Scale.FIT,
    // Scale the game to fit the screen
    autoCenter: Phaser2.Scale.CENTER_BOTH,
    // Center the game canvas horizontally and vertically
    parent: "game-container"
    // ID of the DOM element to add the game canvas to (optional, Phaser creates one if not found)
  },
  backgroundColor: "#333333",
  // Dark background for the game
  scene: [GameScene],
  // Array of scenes to be included in the game
  physics: {
    default: "arcade",
    // Use Arcade Physics for simple collision detection
    arcade: {
      debug: false,
      // Set to true to show physics bodies
      gravity: { y: 0 }
      // No gravity for a top-down snake game
    }
  }
};
var game = new Phaser2.Game(gameConfig);
window.game = game;
