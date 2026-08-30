import { EnemyAIManager } from './enemy_ai/enemy_ai';

document.addEventListener('DOMContentLoaded', () => {
  const manager = new EnemyAIManager();
  manager.manageAI();
});