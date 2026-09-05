// ../../../../../tmp/tmp90o2vkcx/enemy_ai/phaser-shim.js
var Phaser = class _Phaser {
  static AUTO = 0;
  static CANVAS = 1;
  static WEBGL = 2;
  static Game = class {
    constructor(config) {
      this.config = config;
      this.scene = new config.scene();
      this.scene.game = this;
      this.scene.init && this.scene.init();
      this.scene.preload && this.scene.preload();
      this.scene.create && this.scene.create();
      this.time = { now: 0 };
      this.loop();
    }
    loop() {
      setInterval(() => {
        this.time.now += 16;
        this.scene.update && this.scene.update();
      }, 16);
    }
  };
  static Scene = class {
    constructor() {
      this.add = {
        sprite: (x, y, texture) => new _Phaser.GameObjects.Sprite(this, x, y, texture),
        text: (x, y, content) => ({ x, y, content }),
        image: (x, y, texture) => ({ x, y, texture }),
        group: () => ({ children: [], add: (obj) => this.children.push(obj) })
      };
      this.physics = {
        add: {
          sprite: (x, y, texture) => new _Phaser.GameObjects.Sprite(this, x, y, texture),
          group: () => ({ children: [], add: (obj) => this.children.push(obj) })
        }
      };
      this.input = {
        keyboard: {
          on: () => {
          }
        }
      };
      this.cameras = {
        main: { setBackgroundColor: () => {
        } }
      };
      this.time = { now: 0 };
    }
  };
  static GameObjects = {
    Sprite: class {
      constructor(scene, x, y, texture) {
        this.scene = scene;
        this.x = x;
        this.y = y;
        this.texture = texture;
        this.vx = 0;
        this.vy = 0;
      }
      setPosition(x, y) {
        this.x = x;
        this.y = y;
      }
      setVelocity(x, y) {
        this.vx = x;
        this.vy = y;
      }
      setScale(s) {
        this.scale = s;
      }
    }
  };
};
var phaser_shim_default = Phaser;
export {
  phaser_shim_default as default
};
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
