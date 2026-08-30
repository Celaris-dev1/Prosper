import Phaser from 'phaser';

/**
 * The main game scene, handling level loading, player interaction, and camera.
 */
export class GameScene extends Phaser.Scene {  preload() {
    // Load the tilemap data from a Tiled JSON file
    this.load.tilemapTiledJSON('level1', 'assets/tilemaps/level1.json');
    // Load the tileset image used in the tilemap
    this.load.image('tiles', 'assets/tilesets/tiles.png');
  }

  create() {
    // Create the tilemap from the preloaded JSON data
    const map = this.make.tilemap({ key: 'level1' });
    // Add the tileset image to the map. 'platformer_tiles' is the name given to the tileset in Tiled.
    const tileset = map.addTilesetImage('platformer_tiles', 'tiles');

    // Create the 'Ground' layer from the tilemap. 'Ground' is the layer name in Tiled.
    // The '!' asserts that the layer will exist.
    this.groundLayer = map.createLayer('Ground', tileset, 0, 0)!;
    // Set collision for tiles in the ground layer that have a 'collides' property set to true in Tiled.
    this.groundLayer.setCollisionByProperty({ collides: true });

    // Create the player as a rectangle game object
    this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff) as any; // Initial position and size
    // Enable Arcade physics for the player rectangle
    this.physics.add.existing(this.player);
    // Cast to Phaser.Physics.Arcade.Body to access physics-specific properties
    this.player.body.setCollideWorldBounds(true); // Player cannot leave the game world bounds
    this.player.body.setBounce(0.2); // Player has a slight bounce

    // Set up collision between the player and the ground layer
    this.physics.add.collider(this.player, this.groundLayer);

    // Configure the camera to follow the player
    this.cameras.main.startFollow(this.player);
    // Set the camera's bounds to match the tilemap's dimensions
    this.cameras.main.setBounds(0, 0, map.widthInPixels, map.heightInPixels);

    // Create cursor keys for keyboard input
    this.cursors = this.input.keyboard!.createCursorKeys();
  }

  update(_time: number, _delta: number) {
    // Player horizontal movement
    if (this.cursors.left.isDown) {
      this.player.body.setVelocityX(-160); // Move left
    } else if (this.cursors.right.isDown) {
      this.player.body.setVelocityX(160); // Move right
    } else {
      this.player.body.setVelocityX(0); // Stop horizontal movement
    }

    // Player jump logic: only allow jumping if the 'up' key is down and the player is on the ground
    if (this.cursors.up.isDown && this.player.body.blocked.down) {
      this.player.body.setVelocityY(-330); // Jump upwards
    }
  }

  // Player object, represented as a rectangle with an Arcade physics body
  private player!: Phaser.GameObjects.Rectangle & { body: Phaser.Physics.Arcade.Body };
  // Keyboard cursor keys for player input
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  // The tilemap layer for the ground/collision
  private groundLayer!: Phaser.Tilemaps.TilemapLayer;

  constructor() {
    super('GameScene');
  }

  /**
   * Preload game assets like tilemaps and images.
   */
  

  /**
   * Create game objects, set up physics, and camera.
   */
  

  /**
   * Game loop update method, called every frame.
   * Handles player movement based on input.
   * @param time The current game time.
   * @param delta The time elapsed since the last frame.
   */
  
}