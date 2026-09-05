import { Combatant } from './CombatTypes';

export function calculateDamage(attacker: Combatant, defender: Combatant): number {
  const base = attacker.attack * 2 - defender.defense;
  return Math.max(1, base);
}

export function isAlive(combatant: Combatant): boolean {
  return combatant.hp > 0;
}