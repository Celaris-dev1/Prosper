import Phaser from './phaser-shim';
import { EnemyAI } from '../enemyAI/EnemyAI';

export class Game extends Phaser.Scene {
    constructor() {
        super('Game');
    }

    preload() {
        // Load assets here
    }

    create() {
        const enemy = new EnemyAI(this);
        // Initialize game objects and setup
    }

    update(time, delta) {
        // Game loop updates
    }
}