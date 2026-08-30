import { EnemyAI } from './EnemyAI';

describe('EnemyAI', () => {
  it('should create an instance', () => {
    const enemyAI = new EnemyAI();
    expect(enemyAI).toBeTruthy();
  });

  it('should update without errors', () => {
    const enemyAI = new EnemyAI();
    expect(() => enemyAI.update()).not.toThrow();
  });
});