export interface Combatant {
  id: string;
  name: string;
  hp: number;
  maxHp: number;
  attack: number;
  defense: number;
  speed: number;
}

export interface CombatAction {
  type: 'attack' | 'defend' | 'skill';
  targetId?: string;
  skillId?: string;
}

export interface CombatResult {
  winnerId: string | null;
  log: string[];
}