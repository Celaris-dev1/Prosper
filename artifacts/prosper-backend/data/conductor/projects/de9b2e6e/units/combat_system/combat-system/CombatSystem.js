import './CombatSystem.d.ts';
import Combatant from './Combatant.js';

class CombatSystem {
  constructor() {
    this.combatants = [];
  }

  addCombatant(combatant) {
    if (combatant instanceof Combatant) {
      this.combatants.push(combatant);
    } else {
      throw new Error('Only instances of Combatant can be added.');
    }
  }

  // Example method to ensure the class is not empty
  initCombat() {
    console.log('Combat System Initialized.');
    this.combatants.forEach(combatant => combatant.init());
  }
}

export default CombatSystem;