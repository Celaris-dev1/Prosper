// src/phaser-shim.js
// Minimal Phaser shim for testing
export const Phaser = {
  Scene: class Scene {
    constructor() {}
    add() { return { sprite: () => {}, text: () => {} }; }
    input: { keyboard: { on: () => {} } }
  },
  Game: class Game {
    constructor(config) { this.config = config; }
  },
  AUTO: 0,
};