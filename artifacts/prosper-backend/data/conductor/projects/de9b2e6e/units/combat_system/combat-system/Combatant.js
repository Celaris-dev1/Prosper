import './CombatSystem.d.ts'; // Ensure type definitions are available

class Combatant {
  constructor(name, health) {
    this.name = name;
    this.health = health;
  }

  init() {
    console.log(`${this.name} is ready for combat with ${this.health} health.`);
  }

  // Basic attack method for demonstration
  attack(target) {
    if (target instanceof Combatant) {
      target.health -= 10;
      console.log(`${this.name} attacks ${target.name}. ${target.name}'s health: ${target.health}`);
    } else {
      console.error('Invalid target for attack.');
    }
  }
}

export default Combatant;