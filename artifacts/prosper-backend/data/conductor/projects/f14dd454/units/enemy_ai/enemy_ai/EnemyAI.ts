import { EnemyAIConfig } from './enemy_ai';

export class EnemyAI {
  private config: EnemyAIConfig;

  constructor(config: EnemyAIConfig) {
    this.config = config;
  }

  update() {
    // Example update logic, replace with actual implementation
    console.log('Enemy AI updated with config:', this.config);
  }
}