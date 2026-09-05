/**
 * LevelSystem — handles tilemap loading, collision layers, camera bounds,
 * checkpoint management, and level transitions.
 */
export default class LevelSystem {
  /**
   * @param {Phaser.Scene} scene - The scene this system belongs to.
   * @param {Object} config - Level configuration.
   * @param {string} config.mapKey - Key of the loaded tilemap (Tiled JSON).
   * @param {string} config.tilesetKey - Key of the tileset image.
   * @param {string} config.collisionLayer - Name of the collision layer in the map.
   * @param {{x: number, y: number}} config.startPosition - Player spawn point.
   * @param {Array<{x: number, y: number}>} config.checkpoints - Checkpoint positions.
   * @param {string} config.nextLevel - Key of the next scene/level to transition to.
   */
  constructor(scene, config) {
    this.scene = scene;
    this.config = config;
    this.map = null;
    this.collisionLayer = null;
    this.checkpoints = config.checkpoints || [];
    this.currentCheckpointIndex = -1; // -1 means start position
    this.startPosition = config.startPosition || { x: 0, y: 0 };
    this.nextLevel = config.nextLevel || null;
  }

  /**
   * Initialize the level: load map, set collisions, camera bounds, and checkpoints.
   */
  init() {
    this.loadMap();
    this.setCollisions();
    this.setCameraBounds();
    this.setupCheckpoints();
  }

  /**
   * Load the tilemap and create the collision layer.
   */
  loadMap() {
    this.map = this.scene.make.tilemap({ key: this.config.mapKey });
    const tileset = this.map.addTilesetImage(this.config.tilesetKey);
    if (!tileset) {
      console.error(`Tileset "${this.config.tilesetKey}" not found in map.`);
      return;
    }
    this.collisionLayer = this.map.createLayer(this.config.collisionLayer, tileset, 0, 0);
    if (!this.collisionLayer) {
      console.warn(`Collision layer "${this.config.collisionLayer}" not found.`);
    }
  }

  /**
   * Enable collision on the designated layer.
   */
  setCollisions() {
    if (this.collisionLayer) {
      this.collisionLayer.setCollisionByProperty({ collides: true });
    }
  }

  /**
   * Set camera bounds to the tilemap dimensions.
   */
  setCameraBounds() {
    if (this.map) {
      const width = this.map.widthInPixels;
      const height = this.map.heightInPixels;
      this.scene.cameras.main.setBounds(0, 0, width, height);
    }
  }

  /**
   * Initialize checkpoint list (could be extended to load from map objects).
   */
  setupCheckpoints() {
    // Checkpoints are provided in config; optionally read from map object layer.
    // For now, just store them.
    this.checkpoints = this.checkpoints.map(cp => ({ x: cp.x, y: cp.y }));
  }

  /**
   * Update the current checkpoint based on player position.
   * @param {Phaser.GameObjects.GameObject} player - The player object.
   */
  updateCheckpoint(player) {
    if (!player) return;
    const px = player.x;
    const py = player.y;
    // Find the furthest checkpoint the player has passed (based on x coordinate)
    let newIndex = -1;
    for (let i = 0; i < this.checkpoints.length; i++) {
      if (px >= this.checkpoints[i].x && i > this.currentCheckpointIndex) {
        newIndex = i;
      }
    }
    if (newIndex !== -1) {
      this.currentCheckpointIndex = newIndex;
      console.log(`Checkpoint reached: ${newIndex + 1}`);
    }
  }

  /**
   * Respawn the player at the last checkpoint or start position.
   * @param {Phaser.GameObjects.GameObject} player - The player object.
   */
  respawn(player) {
    const pos = this.currentCheckpointIndex >= 0
      ? this.checkpoints[this.currentCheckpointIndex]
      : this.startPosition;
    player.setPosition(pos.x, pos.y);
    player.body.setVelocity(0, 0);
  }

  /**
   * Check if the player has reached the level end (e.g., beyond map width).
   * @param {Phaser.GameObjects.GameObject} player - The player object.
   * @returns {boolean} True if transition should occur.
   */
  shouldTransition(player) {
    if (!this.map || !player) return false;
    // Transition when player passes the right edge of the map
    return player.x > this.map.widthInPixels;
  }

  /**
   * Transition to the next level (scene).
   */
  transitionToNextLevel() {
    if (this.nextLevel) {
      this.scene.scene.start(this.nextLevel);
    } else {
      console.warn('No next level defined.');
    }
  }
}