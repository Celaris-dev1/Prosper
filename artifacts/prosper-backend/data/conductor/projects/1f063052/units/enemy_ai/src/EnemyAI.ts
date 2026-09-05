import Phaser from 'phaser';

export interface EnemyAIConfig {
    textureKey: string;
    poolSize: number;
    spawnInterval: number;
    initialSpeed: number;
    speedIncrementPerLevel: number;
    aggroRadius: number;
    bulletTextureKey?: string;
    bulletSpeed?: number;
    fireRate?: number;
}

export class EnemyAI {
    private scene: Phaser.Scene;
    private config: EnemyAIConfig;
    private enemies: Phaser.Physics.Arcade.Group;
    private bullets: Phaser.Physics.Arcade.Group;
    private spawnTimer: number;
    private difficultyLevel: number;
    private player: Phaser.GameObjects.Sprite | Phaser.GameObjects.Rectangle | null = null;

    constructor(scene: Phaser.Scene, config: EnemyAIConfig) {
        this.scene = scene;
        this.config = config;
        this.enemies = this.scene.physics.add.group({
            classType: Phaser.Physics.Arcade.Sprite,
            maxSize: config.poolSize,
            runChildUpdate: true
        });
        this.bullets = this.scene.physics.add.group({
            classType: Phaser.Physics.Arcade.Sprite,
            maxSize: 50,
            runChildUpdate: true
        });
        this.spawnTimer = 0;
        this.difficultyLevel = 1;

        this.enemies.createCallback = (enemy: Phaser.Physics.Arcade.Sprite) => {
            enemy.setData('speed', this.config.initialSpeed);
            enemy.setData('aggro', false);
            enemy.setData('patrolOffset', Math.random() * Math.PI * 2);
            enemy.setData('fireTimer', 0);
            enemy.setActive(false);
            enemy.setVisible(false);
        };
    }

    setPlayer(player: Phaser.GameObjects.Sprite | Phaser.GameObjects.Rectangle) {
        this.player = player;
    }

    setDifficulty(level: number) {
        this.difficultyLevel = level;
        this.config.spawnInterval = Math.max(200, 1000 - (level - 1) * 100);
        this.config.initialSpeed = this.config.initialSpeed + (level - 1) * this.config.speedIncrementPerLevel;
    }

    spawnEnemy() {
        if (this.enemies.countActive(true) >= this.config.poolSize) return;
        const enemy = this.enemies.get(this.scene.scale.width / 2, -50, this.config.textureKey) as Phaser.Physics.Arcade.Sprite;
        if (enemy) {
            enemy.setActive(true);
            enemy.setVisible(true);
            enemy.setData('speed', this.config.initialSpeed);
            enemy.setData('aggro', false);
            enemy.setData('patrolOffset', Math.random() * Math.PI * 2);
            enemy.setData('fireTimer', 0);
            enemy.setVelocity(0, 0);
            enemy.x = Phaser.Math.Between(50, this.scene.scale.width - 50);
            enemy.y = -50;
        }
    }

    update(time: number, delta: number) {
        this.spawnTimer += delta;
        if (this.spawnTimer >= this.config.spawnInterval) {
            this.spawnTimer = 0;
            this.spawnEnemy();
        }

        this.enemies.children.each((enemy: Phaser.Physics.Arcade.Sprite) => {
            if (enemy.active) {
                this.updateEnemy(enemy, time, delta);
            }
            return true;
        }, this);

        // Clean up enemy bullets off screen
        this.bullets.children.each((bullet: Phaser.Physics.Arcade.Sprite) => {
            if (bullet.active && (bullet.y > this.scene.scale.height + 50 || bullet.y < -50)) {
                this.bullets.killAndHide(bullet);
            }
            return true;
        }, this);
    }

    private updateEnemy(enemy: Phaser.Physics.Arcade.Sprite, time: number, delta: number) {
        const speed = enemy.getData('speed') as number;
        const aggro = enemy.getData('aggro') as boolean;
        const patrolOffset = enemy.getData('patrolOffset') as number;
        const fireTimer = enemy.getData('fireTimer') as number;

        if (this.player) {
            const dist = Phaser.Math.Distance.Between(enemy.x, enemy.y, this.player.x, this.player.y);
            if (dist < this.config.aggroRadius) {
                enemy.setData('aggro', true);
            }
        }

        if (aggro && this.player) {
            const angle = Phaser.Math.Angle.Between(enemy.x, enemy.y, this.player.x, this.player.y);
            const vx = Math.cos(angle) * speed;
            const vy = Math.sin(angle) * speed;
            enemy.setVelocity(vx, vy);
            this.handleAttack(enemy, time, delta);
        } else {
            const vy = speed;
            const vx = Math.sin(time * 0.001 + patrolOffset) * 50;
            enemy.setVelocity(vx, vy);
        }

        if (enemy.y > this.scene.scale.height + 100) {
            this.enemies.killAndHide(enemy);
        }
    }

    private handleAttack(enemy: Phaser.Physics.Arcade.Sprite, time: number, delta: number) {
        let fireTimer = enemy.getData('fireTimer') as number;
        fireTimer += delta;
        if (fireTimer >= (this.config.fireRate || 1000)) {
            fireTimer = 0;
            if (this.config.bulletTextureKey) {
                const bullet = this.bullets.get(enemy.x, enemy.y, this.config.bulletTextureKey) as Phaser.Physics.Arcade.Sprite;
                if (bullet) {
                    bullet.setActive(true);
                    bullet.setVisible(true);
                    bullet.setVelocity(0, this.config.bulletSpeed || 200);
                }
            }
        }
        enemy.setData('fireTimer', fireTimer);
    }

    getEnemyGroup(): Phaser.Physics.Arcade.Group {
        return this.enemies;
    }

    getBulletGroup(): Phaser.Physics.Arcade.Group {
        return this.bullets;
    }
}