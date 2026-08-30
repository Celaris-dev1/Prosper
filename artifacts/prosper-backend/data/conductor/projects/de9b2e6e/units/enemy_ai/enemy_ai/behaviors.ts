import { EnemyAIConfig } from './config';

interface Behavior {
  update(enemy: any, delta: number): void;
}

class PatrolBehavior implements Behavior {
  private targets: number[];

  constructor(private config: EnemyAIConfig) {
    this.targets = config.patrolTargets;
  }

  update(enemy: any, delta: number) {
    // Implementation
    console.log('Patrolling...', enemy, delta);
  }
}

export { Behavior, PatrolBehavior };