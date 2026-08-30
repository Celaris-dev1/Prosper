// ../../../../../../tmp/tmp7cifpzgg/ui_system/src/main.ts
import Phaser2 from "phaser";

// ../../../../../../tmp/tmp7cifpzgg/ui_system/src/scenes/BootScene.ts
import Phaser from "phaser";
var BootScene = class extends Phaser.Scene {
  constructor() {
    super("BootScene");
  }
  /**
   * Preload method is called first. Use it to load assets.
   * For this initial boot scene, we might not load much,
   * or just a loading bar background if we had one.
   */
  preload() {
    console.log("BootScene: Preloading assets...");
  }
  /**
   * Create method is called once preload is complete.
   * Here, we typically set up initial game objects or transition to the next scene.
   */
  create() {
    console.log("BootScene: Create method called. Game is ready to transition.");
    this.add.text(this.cameras.main.width / 2, this.cameras.main.height / 2, "Loading...", {
      fontSize: "32px",
      color: "#ffffff"
    }).setOrigin(0.5);
    this.time.delayedCall(1e3, () => {
      console.log("BootScene: Transitioning to the next scene (e.g., MenuScene).");
    }, [], this);
  }
};

// ../../../../../../tmp/tmp7cifpzgg/ui_system/src/main.ts
var gameConfig = {
  type: Phaser2.AUTO,
  // Automatically detect WebGL or Canvas
  width: 800,
  height: 600,
  scale: {
    mode: Phaser2.Scale.FIT,
    // Scale the game to fit the parent container
    autoCenter: Phaser2.Scale.CENTER_BOTH
    // Center the game canvas horizontally and vertically
  },
  backgroundColor: "#4488AA",
  // A default background color
  scene: [BootScene],
  // List of scenes in the game, starting with BootScene
  physics: {
    default: "arcade",
    // Use Arcade Physics
    arcade: {
      gravity: { y: 0 },
      // No global gravity initially
      debug: false
      // Set to true to see physics bodies
    }
  }
};
var game = new Phaser2.Game(gameConfig);
window.game = game;
console.log("Phaser Game initialized.");
