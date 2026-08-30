import { CombatSystem } from './combat';

interface SiblingModuleDependencies {
  combatSystem: CombatSystem;
}

class SiblingModule {
  private combatSystem: CombatSystem;

  constructor({ combatSystem }: SiblingModuleDependencies) {
    this.combatSystem = combatSystem;
  }

  public updateCombatLogic(): void {
    // Example usage, replace with actual logic
    this.combatSystem.update();
    console.log("Sibling Module: Combat Logic Updated");
  }
}

export { SiblingModule };