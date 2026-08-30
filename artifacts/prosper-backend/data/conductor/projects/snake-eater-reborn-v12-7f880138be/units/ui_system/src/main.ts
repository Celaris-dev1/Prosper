import Phaser from 'phaser';
import UIScene from './ui/UIScene';

// Core gameplay scene is expected to be registered globally by the core_gameplay unit.
// If not present, we use a placeholder to allow UI development/testing.
const coreSceneKey = 'GameScene';
let coreScene = null;

// Check for a global registration (e.g., window.CoreGameScene)
if (typeof window !== 'undefined' && (window as any).CoreGameScene) {
  coreScene = (window as any).CoreGameScene;
} else {
  // Placeholder scene that does nothing (for UI-only testing)
  coreScene = class extends Phaser.Scene {
    constructor() {
      super(coreSceneKey);
    }
    create() {
      // Emit a fake score update for testing
      this.events.emit('score-updated', 0);
    }
  };
}

const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: 960,
  height: 540,
  parent: 'game-container',
  backgroundColor: '#1a1a2e',
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  scene: [UIScene, coreScene],
  physics: {
    default: 'arcade',
    arcade: {
      debug: false
    }
  }
};

new Phaser.Game(config);