export interface EnemyAIConfig {
  speed: number;
  patrolLimit: number;
  startPosition: number;
}

export const DefaultEnemyAIConfig: EnemyAIConfig = {
  speed: 100,
  patrolLimit: 500,
  startPosition: 0
};