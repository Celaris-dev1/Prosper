import { EnemyAI } from './index';
import { PatrolBehavior } from './behaviors';

export class EnemyAI_Module {
  private aiInstances: EnemyAI[] = [];

  addAI(instance: EnemyAI) {
    this.aiInstances.push(instance);
    // Optionally assign a behavior here, or in a separate method
    instance.behavior = new PatrolBehavior({ /* config */ });
  }

  update(delta: number) {
    this.aiInstances.forEach(ai => ai.update(delta));
  }
}

export default EnemyAI_Module;