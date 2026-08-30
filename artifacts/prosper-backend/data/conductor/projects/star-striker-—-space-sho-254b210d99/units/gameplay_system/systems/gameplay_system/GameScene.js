import Phaser from 'phaser';
import Spaceship from './spaceship.js';
import EnemyAI from './enemy_ai.js';

export default class GameScene extends Phaser.Scene {
    constructor() {
        super('GameScene');
        this.lives = 3;
        this.score = 0;
    }

    preload() {
        this.load.image('spaceship', 'assets/spaceship.png');
        this.load.image('enemy', 'assets/enemy.png');
        this.load.image('asteroid', 'assets/asteroid.png');
    }

    create() {
        this.spaceship = new Spaceship(this, 400, 500);
        this.enemyAI = new EnemyAI(this);

        this.cursors = this.input.keyboard.createCursorKeys();
        this.spaceBar = this.input.keyboard.addKey(Phaser.Input.Keyboard.SPACE);

        this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '24px' });
        this.livesText = this.add.text(10, 40, 'Lives: 3', { fontSize: '24px' });

        this.physics.world.setBounds(0, 0, 800, 600, true, true, true, true);
    }

    update(time, delta) {
        this.spaceship.update(this.cursors, this.spaceBar);
        this.enemyAI.update();
    }

    handleCollision() {
        // TO DO: Implement collision logic
    }
}