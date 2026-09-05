import Phaser from 'phaser';
import { EnemyAI } from './EnemyAI';

export class GameScene extends Phaser.Scene {  preload() {
        const graphics = this.add.graphics();
        graphics.fillStyle(0x66ccff, 1);
        graphics.fillRect(0, 0, 32, 32);
        graphics.generateTexture('player', 32, 32);
        graphics.fillStyle(0xff6666, 1);
        graphics.fillRect(0, 0, 32, 32);
        graphics.generateTexture('enemy', 32, 32);
        graphics.fillStyle(0xffff00, 1);
        graphics.fillRect(0, 0, 8, 8);
        graphics.generateTexture('bullet', 8, 8);
        graphics.destroy();
    }

  create() {
        this.player = this.add.rectangle(400, 550, 32, 32, 0x66ccff);
        this.physics.add.existing(this.player);
        (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

        this.cursors = this.input.keyboard.createCursorKeys();

        this.bullets = this.physics.add.group({
            classType: Phaser.Physics.Arcade.Sprite,
            maxSize: 20,
            runChildUpdate: true
        });

        this.enemyAI = new EnemyAI(this, {
            textureKey: 'enemy',
            poolSize: 10,
            spawnInterval: 1000,
            initialSpeed: 50,
            speedIncrementPerLevel: 10,
            aggroRadius: 200,
            bulletTextureKey: 'bullet',
            bulletSpeed: 200,
            fireRate: 1000
        });
        this.enemyAI.setPlayer(this.player);

        this.physics.add.overlap(this.bullets, this.enemyAI.getEnemyGroup(), this.hitEnemy, undefined, this);
    }

  update(_time: number, _delta: number) {
        const speed = 200;
        let vx = 0;
        let vy = 0;
        if (this.cursors.left.isDown) vx = -speed;
        else if (this.cursors.right.isDown) vx = speed;
        if (this.cursors.up.isDown) vy = -speed;
        else if (this.cursors.down.isDown) vy = speed;
        (this.player.body as Phaser.Physics.Arcade.Body).setVelocity(vx, vy);

        if (this.cursors.space.isDown && _time > this.lastFired + this.fireRate) {
            this.lastFired = _time;
            const bullet = this.bullets.get(this.player.x, this.player.y - 20, 'bullet') as Phaser.Physics.Arcade.Sprite;
            if (bullet) {
                bullet.setActive(true);
                bullet.setVisible(true);
                bullet.setVelocity(0, -300);
            }
        }

        this.enemyAI.update(_time, _delta);

        this.bullets.children.each((bullet: Phaser.Physics.Arcade.Sprite) => {
            if (bullet.active && bullet.y < -50) {
                this.bullets.killAndHide(bullet);
            }
            return true;
        }, this);
    }

    private player!: Phaser.GameObjects.Rectangle;
    private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
    private enemyAI!: EnemyAI;
    private bullets!: Phaser.Physics.Arcade.Group;
    private lastFired: number = 0;
    private fireRate: number = 200;
    private score: number = 0;
    private gameOver: boolean = false;

    constructor() {
        super('GameScene');
    }

    

    

    

    private hitEnemy(bullet: Phaser.Physics.Arcade.Sprite, enemy: Phaser.Physics.Arcade.Sprite) {
        this.bullets.killAndHide(bullet);
        this.enemyAI.getEnemyGroup().killAndHide(enemy);
        this.score += 10;
    }
}

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    backgroundColor: '#000000',
    scene: [GameScene],
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH
    },
    physics: {
        default: 'arcade',
        arcade: {
            gravity: { y: 0 },
            debug: false
        }
    }
};

new Phaser.Game(config);