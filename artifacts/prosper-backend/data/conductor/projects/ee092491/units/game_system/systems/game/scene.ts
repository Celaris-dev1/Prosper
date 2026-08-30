import Phaser from 'phaser';
import { GAME_WIDTH, GAME_HEIGHT, DEFAULT_BACKGROUND } from './constants';
import { stateManager } from './state';
import { createPlayer, createEnemy } from './entities';
import { eventEmitter, GameEvents } from './events';

export class MainScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
        this.cameras.main.setBackgroundColor(DEFAULT_BACKGROUND);

        // Create initial entities
        const player = createPlayer(GAME_WIDTH / 2, GAME_HEIGHT - 50);
        stateManager.addEntity(player);

        // Spawn a few enemies
        for (let i = 0; i < 3; i++) {
            const enemy = createEnemy(100 + i * 200, 100);
            stateManager.addEntity(enemy);
        }

        // Listen for score changes
        eventEmitter.on(GameEvents.SCORE_CHANGED, (event) => {
            console.log('Score:', event.payload);
        });

        stateManager.startGame();
    }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

    constructor() {
        super({ key: 'MainScene' });
    }

    

    
}