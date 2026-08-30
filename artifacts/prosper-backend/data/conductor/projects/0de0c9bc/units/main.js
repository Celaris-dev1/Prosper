// ../../../../../../tmp/tmp3hdx3h6y/ui_system/main.ts
import Phaser from "phaser";

// ../../../../../../tmp/tmp3hdx3h6y/ui_system/utils/constants.ts
var GAME_WIDTH = 800;
var GAME_HEIGHT = 600;
var COLOR_PRIMARY = 5025616;
var COLOR_ACCENT = 16761095;
var COLOR_TEXT_DEFAULT = 16777215;
var FONT_STYLE_DEFAULT = {
  fontFamily: "Arial",
  fontSize: "24px",
  color: `#${COLOR_TEXT_DEFAULT.toString(16)}`,
  align: "center"
};
var FONT_STYLE_TITLE = {
  fontFamily: "Arial Black",
  fontSize: "48px",
  color: `#${COLOR_ACCENT.toString(16)}`,
  stroke: `#${COLOR_PRIMARY.toString(16)}`,
  strokeThickness: 8,
  shadow: {
    offsetX: 0,
    offsetY: 0,
    color: "#000",
    blur: 10,
    stroke: true,
    fill: true
  }
};
var FONT_STYLE_BUTTON = {
  fontFamily: "Arial",
  fontSize: "32px",
  color: `#${COLOR_TEXT_DEFAULT.toString(16)}`,
  backgroundColor: `#${COLOR_PRIMARY.toString(16)}`,
  padding: { x: 20, y: 10 }
};
var SCENE_BOOT = "BootScene";
var SCENE_MENU = "MenuScene";
var SCENE_GAME = "GameScene";
var SCENE_GAME_OVER = "GameOverScene";

// ../../../../../../tmp/tmp3hdx3h6y/ui_system/main.ts
var BootScene = class extends Phaser.Scene {
  constructor() {
    super(SCENE_BOOT);
  }
  preload() {
    console.log("BootScene: Preloading assets...");
  }
  create() {
    console.log("BootScene: Assets loaded. Starting MenuScene...");
    this.scene.start(SCENE_MENU);
  }
};
var MenuScene = class extends Phaser.Scene {
  constructor() {
    super(SCENE_MENU);
  }
  create() {
    console.log("MenuScene: Displaying main menu.");
  }
};
var GameScene = class extends Phaser.Scene {
  constructor() {
    super(SCENE_GAME);
  }
  create() {
    console.log("GameScene: Starting game.");
  }
};
var GameOverScene = class extends Phaser.Scene {
  constructor() {
    super(SCENE_GAME_OVER);
  }
  create() {
    console.log("GameOverScene: Displaying game over screen.");
  }
};
var config = {
  type: Phaser.AUTO,
  width: GAME_WIDTH,
  height: GAME_HEIGHT,
  backgroundColor: "#000000",
  parent: "game-container",
  // ID of the DOM element to add the game canvas to
  physics: {
    default: "arcade",
    arcade: {
      debug: false
      // Set to true for debugging physics bodies
    }
  },
  scale: {
    mode: Phaser.Scale.FIT,
    // Scale the game to fit the parent container
    autoCenter: Phaser.Scale.CENTER_BOTH
    // Center the game canvas horizontally and vertically
  },
  scene: [
    BootScene,
    MenuScene,
    GameScene,
    GameOverScene
  ]
};
new Phaser.Game(config);
console.log(`API Base URL: ${window.API_BASE_URL}`);
