import Phaser from 'phaser';
import { api } from '../api';
import { boot } from '../boot';

class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
  }

  preload() {
    this.load.image('background', 'assets/background.png');
    // Add other load calls as needed
  }

  create() {
    const background = this.add.image(0, 0, 'background').setOrigin(0, 0);
    // Initialize combat system with API
    api.initCombatSystem(this);
    boot.initialize(this); // Ensure boot is properly initialized
  }

  update(time, delta) {
    // Update combat system logic here
    api.updateCombatSystem(time, delta);
  }
}

export default GameScene;