import { Phaser } from './phaser-shim';
import { CombatSystem } from './src/systems/CombatSystem';
import { Combatant } from './src/systems/CombatTypes';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_player_sprite', 'asset_manifest/assets/downloaded/hint_player_sprite/Walk_1.gif');
    this.load.image('hint_bullet_sprite', 'asset_manifest/assets/downloaded/hint_bullet_sprite/preview.gif');
    this.load.image('hint_background_starfield', 'asset_manifest/assets/downloaded/hint_background_starfield/bg_1_1.png');
  }

  create() {
    const hero: Combatant = { id: 'hero', name: 'Hero', hp: 100, maxHp: 100, attack: 10, defense: 5, speed: 7 };
    const enemy: Combatant = { id: 'enemy', name: 'Enemy', hp: 80, maxHp: 80, attack: 8, defense: 3, speed: 5 };
    this.combatSystem.addCombatant(hero);
    this.combatSystem.addCombatant(enemy);
    this.combatSystem.executeTurn({ type: 'attack', targetId: 'hero' });
    const result = this.combatSystem.getResult();
    console.log(result.log);
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  private combatSystem: CombatSystem;

  constructor() {
    super('GameScene');
    this.combatSystem = new CombatSystem();
  }

  
}