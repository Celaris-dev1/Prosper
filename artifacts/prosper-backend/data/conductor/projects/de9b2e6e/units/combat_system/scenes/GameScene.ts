import Phaser from 'phaser';
import CombatSystem from '../combat-system/CombatSystem.js';
import Combatant from '../combat-system/Combatant.js';

export class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
  }

  preload() {
    // Example preload, adjust according to your needs
    this.load.image('sky', 'assets/sky.png');
  }

  create() {
    this.add.image(400, 300, 'sky');

    // Initialize Combat System
    const combatSystem = new CombatSystem();
    const player = new Combatant('Player', 100);
    const enemy = new Combatant('Enemy', 50);

    combatSystem.addCombatant(player);
    combatSystem.addCombatant(enemy);

    combatSystem.initCombat();
    player.attack(enemy); // Demonstrate combat functionality

    // Example of using Phaser's text to display combat info
    const combatLog = this.add.text(10, 10, 'Combat Log:', { fontSize: '24px' });
    combatLog.setText(`Combat Log:\n${player.name} vs ${enemy.name}\n${enemy.name}'s Health: ${enemy.health}`);
  }
}