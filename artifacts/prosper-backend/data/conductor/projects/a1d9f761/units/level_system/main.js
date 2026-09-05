import Phaser from 'phaser';
import LevelSystem from './level_system.js';

class GameScene extends Phaser.Scene {  preload() {
    // Load tilemap and tileset (adjust paths as needed)
    this.load.tilemapTiledJSON('level1', 'assets/levels/level1.json');
    this.load.image('tiles', 'asset_manifest/assets/downloaded/hint_background_layer/template-floor-layer-hole.png');
    // Placeholder player sprite
    this.load.image('player', 'asset_manifest/assets/downloaded/hint_background_layer/template-floor-layer-hole.png');
  }

  create() {
    // Create level system instance
    this.levelSystem = new LevelSystem(this, {
      mapKey: 'level1',
      tilesetKey: 'tiles',
      collisionLayer: 'collision',
      startPosition: { x: 100, y: 300 },
      checkpoints: [
        { x: 200, y: 300 },
        { x: 400, y: 300 }
      ],
      nextLevel: 'level2' // placeholder for transition
    });

    // Initialize level (loads map, sets collisions, camera bounds, checkpoints)
    this.levelSystem.init();

    // Create player (simple rectangle for demonstration)
    this.player = this.add.rectangle(
      this.levelSystem.startPosition.x,
      this.levelSystem.startPosition.y,
      32,
      32,
      0x66ccff
    );
    this.physics.add.existing(this.player);
    this.player.body.setCollideWorldBounds(true);

    // Set camera to follow player
    this.cameras.main.startFollow(this.player);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Game state
    this.score = 0;
    this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    // Player movement (simple placeholder; actual controller in player_controller unit)
    const speed = 200;
    if (this.cursors.left.isDown) {
      this.player.body.setVelocityX(-speed);
    } else if (this.cursors.right.isDown) {
      this.player.body.setVelocityX(speed);
    } else {
      this.player.body.setVelocityX(0);
    }

    // Jump (simple)
    if (this.cursors.up.isDown && this.player.body.blocked.down) {
      this.player.body.setVelocityY(-400);
    }

    // Checkpoint / respawn logic
    this.levelSystem.updateCheckpoint(this.player);

    // Level transition check
    if (this.levelSystem.shouldTransition(this.player)) {
      this.levelSystem.transitionToNextLevel();
    }
  }

  constructor() {
    super('GameScene');
  }

  

  

  
}

// Phaser configuration
const config = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  parent: 'game-container',
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 800 },
      debug: false
    }
  },
  scene: [GameScene]
};

// Start game
new Phaser.Game(config);