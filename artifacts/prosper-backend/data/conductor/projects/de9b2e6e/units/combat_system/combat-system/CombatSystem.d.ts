/// <reference types="phaser" />
import Phaser from '../phaser-shim.js';
import Combatant from './Combatant.js';

declare class CombatSystem {
  constructor(scene: Phaser.Scene);
  addCombatant(combatant: Combatant): void;
  update(time: number, delta: number): void;
}

export default CombatSystem;