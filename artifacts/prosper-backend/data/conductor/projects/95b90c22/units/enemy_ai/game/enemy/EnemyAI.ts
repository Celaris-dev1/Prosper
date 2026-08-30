import { Scene } from 'phaser';
import { CombatSystem } from '../combatSystem';

export class EnemyAI {
    private scene: Scene;
    private combatSystem: CombatSystem;
    private enemy: any; // TO DO: Define Enemy Type

    constructor(scene: Scene, combatSystem: CombatSystem, enemy: any) {
        this.scene = scene;
        this.combatSystem = combatSystem;
        this.enemy = enemy;

        this.initPatrol();
        this.initAggroRadius();
    }

    private initPatrol() {
        // Basic Patrol Implementation (TO DO: Enhance with Pathfinding)
        this.scene.time.addEvent({
            delay: 1000,
            callback: () => {
                this.enemy.x += Math.random() * 2 - 1; // Simple Random Movement
            },
            loop: true
        });
    }

    private initAggroRadius() {
        // TO DO: Implement Aggro Radius Logic
        console.log('Aggro Radius Initiated (Placeholder)');
    }

    public attackPattern() {
        // TO DO: Implement Attack Patterns
        this.combatSystem.attack(this.enemy);
    }
}