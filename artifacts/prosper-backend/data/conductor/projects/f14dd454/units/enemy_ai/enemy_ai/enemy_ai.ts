import { EnemyAI } from './EnemyAI';
import { SiblingModule } from './sibling_module';

class EnemyAIManager {
  private enemyAI: EnemyAI;
  private siblingModule: SiblingModule;

  constructor() {
    this.enemyAI = new EnemyAI();
    this.siblingModule = new SiblingModule();
    console.log(this.siblingModule.getDependency());
  }

  public manageAI(): void {
    this.enemyAI.updateAI();
  }
}

const manager = new EnemyAIManager();
manager.manageAI();