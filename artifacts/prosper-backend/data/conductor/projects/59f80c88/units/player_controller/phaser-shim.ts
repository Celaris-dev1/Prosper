export default class Phaser {
  static AUTO = 0;
  static CANVAS = 1;
  static WEBGL = 2;

  static Game = class {
    constructor(config: any) {
      this.config = config;
    }
    config: any;
  };

  static Scene = class {
    constructor() {
      this.add = {
        image: () => {},
        text: () => {},
        sprite: () => {},
        existing: () => {},
      };
      this.input = {
        keyboard: {
          addKeys: () => ({}),
        },
      };
      this.physics = {
        add: {
          existing: () => {},
        },
      };
    }
    add: any;
    input: any;
    physics: any;
    create() {}
    update() {}
  };
}