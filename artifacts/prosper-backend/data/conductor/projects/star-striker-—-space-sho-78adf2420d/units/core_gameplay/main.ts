import Phaser from 'phaser';

// Game configuration
const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    backgroundColor: '#000000',
    parent: document.body,
    scale: {
        mode: Phaser.Scale.FIT,
        autoCenter: Phaser.Scale.CENTER_BOTH
    },
    scene: [GameScene]
};

// Main game scene
class GameScene extends Phaser.Scene {
    private player!: Phaser.GameObjects.Rectangle;
    private bullets!: Phaser.Physics.Arcade.Group;
    private enemies!: Phaser.Physics.Arcade.Group;
    private asteroids!: Phaser.Physics.Arcade.Group;
    private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
    private spaceKey!: Phaser.Input.Keyboard.Key;
    private score: number = 0;
    private health: number = 100;
    private scoreText!: Phaser.GameObjects.Text;
    private healthText!: Phaser.GameObjects.Text;
    private gameOver: boolean = false;
    private wave: number = 1;
    private enemySpawnTimer!: Phaser.Time.TimerEvent;
    private asteroidSpawnTimer!: Phaser.Time.TimerEvent;
    private lastShot: number = 0;
    private readonly shootCooldown: number = 200; // ms

    constructor() {
        super('GameScene');
    }

    preload(): void {
        // Generate textures procedurally
        this.createPlayerTexture();
        this.createBulletTexture();
        this.createEnemyTexture();
        this.createAsteroidTexture();
    }

    create(): void {
        // Player
        this.player = this.add.rectangle(400, 550, 40, 30, 0x00ff00);
        this.physics.add.existing(this.player);
        (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

        // Groups
        this.bullets = this.physics.add.group();
        this.enemies = this.physics.add.group();
        this.asteroids = this.physics.add.group();

        // Input
        this.cursors = this.input.keyboard.createCursorKeys();
        this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

        // Text
        this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', color: '#fff' });
        this.healthText = this.add.text(16, 48, 'Health: 100', { fontSize: '20px', color: '#fff' });

        // Collisions
        this.physics.add.overlap(this.bullets, this.enemies, this.hitEnemy, undefined, this);
        this.physics.add.overlap(this.bullets, this.asteroids, this.hitAsteroid, undefined, this);
        this.physics.add.overlap(this.player, this.enemies, this.hitPlayer, undefined, this);
        this.physics.add.overlap(this.player, this.asteroids, this.hitPlayer, undefined, this);

        // Spawn timers
        this.enemySpawnTimer = this.time.addEvent({
            delay: 1000,
            callback: this.spawnEnemy,
            callbackScope: this,
            loop: true
        });
        this.asteroidSpawnTimer = this.time.addEvent({
            delay: 1500,
            callback: this.spawnAsteroid,
            callbackScope: this,
            loop: true
        });

        // Start wave
        this.startWave();
    }

    update(time: number, delta: number): void {
        if (this.gameOver) return;

        // Player movement
        const speed = 300;
        if (this.cursors.left.isDown) {
            this.player.x -= speed * delta / 1000;
        } else if (this.cursors.right.isDown) {
            this.player.x += speed * delta / 1000;
        }
        if (this.cursors.up.isDown) {
            this.player.y -= speed * delta / 1000;
        } else if (this.cursors.down.isDown) {
            this.player.y += speed * delta / 1000;
        }

        // Shooting
        if (this.spaceKey.isDown && time > this.lastShot + this.shootCooldown) {
            this.shoot();
            this.lastShot = time;
        }

        // Remove off-screen objects
        this.bullets.children.each((bullet: Phaser.GameObjects.GameObject) => {
            const b = bullet as Phaser.GameObjects.Rectangle;
            if (b.y < -20) {
                b.destroy();
            }
            return true;
        });
        this.enemies.children.each((enemy: Phaser.GameObjects.GameObject) => {
            const e = enemy as Phaser.GameObjects.Rectangle;
            if (e.y > 620) {
                e.destroy();
                this.health -= 10;
                this.updateHealth();
            }
            return true;
        });
        this.asteroids.children.each((asteroid: Phaser.GameObjects.GameObject) => {
            const a = asteroid as Phaser.GameObjects.Rectangle;
            if (a.y > 620) {
                a.destroy();
                this.health -= 5;
                this.updateHealth();
            }
            return true;
        });

        // Check win condition
        if (this.score >= 1000) {
            this.endGame(true);
        }
    }

    private createPlayerTexture(): void {
        const graphics = this.make.graphics({ x: 0, y: 0 }, false);
        graphics.fillStyle(0x00ff00, 1);
        graphics.fillTriangle(0, -15, 20, 15, -20, 15);
        graphics.generateTexture('player', 40, 30);
        graphics.destroy();
    }

    private createBulletTexture(): void {
        const graphics = this.make.graphics({ x: 0, y: 0 }, false);
        graphics.fillStyle(0xffff00, 1);
        graphics.fillRect(0, 0, 4, 12);
        graphics.generateTexture('bullet', 4, 12);
        graphics.destroy();
    }

    private createEnemyTexture(): void {
        const graphics = this.make.graphics({ x: 0, y: 0 }, false);
        graphics.fillStyle(0xff0000, 1);
        graphics.fillTriangle(0, 15, 15, -15, -15, -15);
        graphics.generateTexture('enemy', 30, 30);
        graphics.destroy();
    }

    private createAsteroidTexture(): void {
        const graphics = this.make.graphics({ x: 0, y: 0 }, false);
        graphics.fillStyle(0x888888, 1);
        graphics.fillCircle(0, 0, 15);
        graphics.generateTexture('asteroid', 30, 30);
        graphics.destroy();
    }

    private shoot(): void {
        const bullet = this.add.rectangle(this.player.x, this.player.y - 20, 4, 12, 0xffff00);
        this.physics.add.existing(bullet);
        (bullet.body as Phaser.Physics.Arcade.Body).setVelocityY(-500);
        this.bullets.add(bullet);
    }

    private spawnEnemy(): void {
        const x = Phaser.Math.Between(30, 770);
        const enemy = this.add.rectangle(x, -20, 30, 30, 0xff0000);
        this.physics.add.existing(enemy);
        (enemy.body as Phaser.Physics.Arcade.Body).setVelocityY(100 + this.wave * 20);
        this.enemies.add(enemy);
    }

    private spawnAsteroid(): void {
        const x = Phaser.Math.Between(30, 770);
        const asteroid = this.add.rectangle(x, -20, 30, 30, 0x888888);
        this.physics.add.existing(asteroid);
        (asteroid.body as Phaser.Physics.Arcade.Body).setVelocityY(80 + this.wave * 10);
        this.asteroids.add(asteroid);
    }

    private hitEnemy(bullet: Phaser.GameObjects.GameObject, enemy: Phaser.GameObjects.GameObject): void {
        bullet.destroy();
        enemy.destroy();
        this.score += 10;
        this.updateScore();
    }

    private hitAsteroid(bullet: Phaser.GameObjects.GameObject, asteroid: Phaser.GameObjects.GameObject): void {
        bullet.destroy();
        asteroid.destroy();
        this.score += 5;
        this.updateScore();
    }

    private hitPlayer(player: Phaser.GameObjects.GameObject, enemy: Phaser.GameObjects.GameObject): void {
        enemy.destroy();
        this.health -= 20;
        this.updateHealth();
        if (this.health <= 0) {
            this.endGame(false);
        }
    }

    private updateScore(): void {
        this.scoreText.setText(`Score: ${this.score}`);
    }

    private updateHealth(): void {
        this.healthText.setText(`Health: ${this.health}`);
    }

    private startWave(): void {
        // Increase difficulty per wave
        this.wave++;
        this.enemySpawnTimer.delay = Math.max(200, 1000 - this.wave * 50);
        this.asteroidSpawnTimer.delay = Math.max(300, 1500 - this.wave * 50);
    }

    private endGame(win: boolean): void {
        this.gameOver = true;
        this.physics.pause();
        this.add.text(400, 300, win ? 'YOU WIN!' : 'GAME OVER', {
            fontSize: '48px',
            color: win ? '#0f0' : '#f00'
        }).setOrigin(0.5);
        this.add.text(400, 350, `Score: ${this.score}`, {
            fontSize: '24px',
            color: '#fff'
        }).setOrigin(0.5);
        this.add.text(400, 400, 'Press R to restart', {
            fontSize: '20px',
            color: '#fff'
        }).setOrigin(0.5);
        this.input.keyboard.once('keydown-R', () => {
            this.scene.restart();
        });
    }
}

// Boot the game
new Phaser.Game(config);