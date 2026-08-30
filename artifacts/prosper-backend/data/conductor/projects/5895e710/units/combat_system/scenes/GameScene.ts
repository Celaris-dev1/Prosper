import { Scene } from 'phaser';
import { CombatSystem } from '../combat.ts';

export class GameScene extends Scene {
  private combatSystem: CombatSystem;

  preload(): void {
    // Load game assets here
  }

  create(): void {
    this.combatSystem = new CombatSystem(this);
    this.combatSystem.initCombat();
  }

  update(time: number, delta: number): void {
    // Game update logic
  }
}