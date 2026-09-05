import { Combatant, CombatAction, CombatResult } from './CombatTypes';
import { calculateDamage, isAlive } from './CombatUtils';

export class CombatSystem {
  private combatants: Combatant[] = [];
  private log: string[] = [];

  addCombatant(combatant: Combatant): void {
    this.combatants.push(combatant);
  }

  executeTurn(action: CombatAction): void {
    const actor = this.combatants.find(c => c.id === action.targetId);
    if (!actor) return;
    // Simple logic: if attack, damage first enemy
    if (action.type === 'attack') {
      const target = this.combatants.find(c => c.id !== actor.id && isAlive(c));
      if (target) {
        const dmg = calculateDamage(actor, target);
        target.hp -= dmg;
        this.log.push(`${actor.name} attacks ${target.name} for ${dmg} damage.`);
      }
    }
  }

  getResult(): CombatResult {
    const alive = this.combatants.filter(isAlive);
    const winnerId = alive.length === 1 ? alive[0].id : null;
    return { winnerId, log: this.log };
  }
}