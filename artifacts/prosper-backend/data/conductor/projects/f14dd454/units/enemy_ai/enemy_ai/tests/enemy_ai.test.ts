import { EnemyAI } from '../EnemyAI';
import { SiblingModule } from '../sibling_module';

describe('EnemyAI', () => {
  it('should update AI', () => {
    const enemyAI = new EnemyAI();
    expect(enemyAI.updateAI()).toBeTruthy();
    console.log(SiblingModule.getDependency());
  });
});