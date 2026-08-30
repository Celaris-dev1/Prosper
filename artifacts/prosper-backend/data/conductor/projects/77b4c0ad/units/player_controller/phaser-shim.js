// Minimal Phaser shim for unit testing
window.Phaser = {
  AUTO: 0,
  Game: class {
    constructor(config) {
      this.config = config;
    }
  },
  Scene: class {
    constructor(key) {
      this.key = key;
    }
    add: {
      existing: () => {}
    }
  },
  GameObjects: {
    Sprite: class {
      constructor(scene, x, y, texture) {
        this.scene = scene;
        this.x = x;
        this.y = y;
        this.texture = texture;
      }
    }
  },
  Types: {
    Core: {
      GameConfig: class {}
    }
  }
};