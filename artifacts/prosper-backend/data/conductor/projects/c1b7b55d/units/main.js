// ../../../../../../tmp/tmpdg0sx6c1/player_controller/main.ts
import Phaser2 from "phaser";

// ../../../../../../tmp/tmpdg0sx6c1/player_controller/scenes/GameScene.ts
import Phaser from "phaser";
var GameScene = class extends Phaser.Scene {
  player;
  platforms;
  cursors;
  constructor() {
    super("GameScene");
  }
  preload() {
    this.load.image("background", "assets/background.png");
    this.load.image("platform", "assets/platform.png");
    this.load.spritesheet("player", "assets/player.png", { frameWidth: 32, frameHeight: 48 });
  }
  create() {
    this.add.image(400, 300, "background");
    this.platforms = this.physics.add.staticGroup();
    this.platforms.create(400, 568, "platform").setScale(2).refreshBody();
    this.platforms.create(600, 400, "platform");
    this.platforms.create(50, 250, "platform");
    this.platforms.create(750, 220, "platform");
    this.player = this.physics.add.sprite(100, 450, "player");
    this.player.setBounce(0.2);
    this.player.setCollideWorldBounds(true);
    this.anims.create({
      key: "left",
      frames: this.anims.generateFrameNumbers("player", { start: 0, end: 3 }),
      frameRate: 10,
      repeat: -1
      // Loop indefinitely
    });
    this.anims.create({
      key: "turn",
      frames: [{ key: "player", frame: 4 }],
      frameRate: 20
    });
    this.anims.create({
      key: "right",
      frames: this.anims.generateFrameNumbers("player", { start: 5, end: 8 }),
      frameRate: 10,
      repeat: -1
    });
    this.physics.add.collider(this.player, this.platforms);
    this.cursors = this.input.keyboard.createCursorKeys();
    this.cameras.main.startFollow(this.player, true, 0.05, 0.05);
    this.cameras.main.setBounds(0, 0, this.physics.world.bounds.width, this.physics.world.bounds.height);
  }
  update() {
    if (this.cursors.left.isDown) {
      this.player.setVelocityX(-160);
      this.player.anims.play("left", true);
    } else if (this.cursors.right.isDown) {
      this.player.setVelocityX(160);
      this.player.anims.play("right", true);
    } else {
      this.player.setVelocityX(0);
      this.player.anims.play("turn");
    }
    if (this.cursors.up.isDown && this.player.body.touching.down) {
      this.player.setVelocityY(-330);
    }
  }
};

// ../../../../../../tmp/tmpdg0sx6c1/player_controller/main.ts
var gameConfig = {
  type: Phaser2.AUTO,
  // Use WebGL if available, otherwise Canvas
  width: 800,
  height: 600,
  parent: "game-container",
  // ID of the DOM element to add the game canvas to
  physics: {
    default: "arcade",
    // Use Arcade Physics
    arcade: {
      gravity: { y: 300 },
      // Global gravity for the game world
      debug: false
      // Set to true to see physics bodies and collision lines
    }
  },
  scene: [GameScene],
  // Array of scenes to be included in the game
  scale: {
    mode: Phaser2.Scale.FIT,
    // Scale the game to fit the parent container
    autoCenter: Phaser2.Scale.CENTER_BOTH
    // Center the game canvas horizontally and vertically
  },
  backgroundColor: "#1a1a1a"
  // A default background color
};
new Phaser2.Game(gameConfig);
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
