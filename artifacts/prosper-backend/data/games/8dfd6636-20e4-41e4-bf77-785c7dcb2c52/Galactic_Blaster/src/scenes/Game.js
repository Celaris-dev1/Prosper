import Phaser from 'phaser';
import Player from '../entities/Player';
import Enemy from '../entities/Enemy';
import Constants from '../utils/Constants';

class Game extends Phaser.Scene {
    constructor() {
        super('Game');
    }

    create() {
        this.player = new Player(this);
        this.enemies = this.physics.add.group();
        this.powerUps = this.physics.add.group();
        this.score = 0;
        this.lives = 3;
        this.wave = 1;
        this.ui = new UI(this);
        this.ui.create();
        this.physics.add.collider(this.player, this.enemies);
        this.physics.add.collider(this.player, this.powerUps);
        this.physics.add.collider(this.enemies, this.powerUps);
        this.time.addEvent({
            delay: 1000,
            callback: () => {
                this.wave++;
                this.enemies.children.each((enemy) => {
                    enemy.destroy();
                });
                this.enemies = this.physics.add.group();
                for (let i = 0; i < this.wave * 5; i++) {
                    const enemy = new Enemy(this, 800, 600);
                    this.enemies.add(enemy);
                }
            },
            loop: true
        });
    }

    preload() {
        this.load.image('laser', 'assets/laser.png');
        this.load.image('explosion', 'assets/explosion.png');
    }

    update(time, delta) {
        this.player.update();
        this.enemies.children.each((enemy) => {
            enemy.update();
        });
        this.powerUps.children.each((powerUp) => {
            powerUp.update();
        });
        this.ui.update();
    }
}