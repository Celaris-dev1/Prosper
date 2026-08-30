import { Phaser } from 'phaser';
import { CoreGameplay } from '../core_gameplay/CoreGameplay';
import { UiSystem } from '../ui_system/UiSystem';
import { ScorePersistence } from '../score_persistence/ScorePersistence';
import { GameplaySystem } from '../gameplay_system/GameplaySystem';
import { CollisionSystem } from '../collision_system/CollisionSystem';
import { GameOverSystem } from '../game_over_system/GameOverSystem';

export class Game extends Phaser.Game {
  constructor() {
    super({
      type: Phaser.CANVAS,
      parent: 'game-container',
      width: 800,
      height: 600,
      scene: [CoreGameplay, UiSystem, ScorePersistence, GameplaySystem, CollisionSystem, GameOverSystem],
      physics: {
        default: 'arcade',
        arcade: {
          gravity: { y: 0 } // No gravity in space
        }
      }
    });
    
    // Initialize systems
    new CoreGameplay(this);
    new UiSystem(this);
    new ScorePersistence(this);
    new GameplaySystem(this);
    new CollisionSystem(this);
    new GameOverSystem(this);
  }
}