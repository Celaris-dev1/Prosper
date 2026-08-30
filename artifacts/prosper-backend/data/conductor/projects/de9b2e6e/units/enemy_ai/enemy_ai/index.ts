import { EnemyAIConfig } from './config';
import { Behavior } from './behaviors';

export class EnemyAI {
  behavior: Behavior;

  constructor(private config: EnemyAIConfig) {}

  update(delta: number) {
    if (this.behavior) {
      this.behavior.update(this, delta); // Pass 'this' as the enemy object
    }
  }
}