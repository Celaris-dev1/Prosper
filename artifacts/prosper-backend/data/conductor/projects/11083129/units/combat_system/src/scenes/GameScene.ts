import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
        // --- Player ---
        this.player = this.add.rectangle(400, 300, 32, 32, 0x66ccff);
        this.physics.add.existing(this.player);
        const playerBody = this.player.body as Phaser.Physics.Arcade.Body;
        playerBody.setCollideWorldBounds(true);

        // --- Input ---
        this.cursors = this.input.keyboard!.createCursorKeys();
        this.fireKey = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

        // --- Projectiles ---
        this.projectiles = this.physics.add.group({
            defaultKey: 'projectile',
            maxSize: 50
        });

        // --- Enemies ---
        this.enemies = this.physics.add.group();

        // --- Collisions ---
        this.physics.add.overlap(this.projectiles, this.enemies, this.hitEnemy, undefined, this);
        this.physics.add.overlap(this.player, this.enemies, this.hitPlayer, undefined, this);

        // --- HUD ---
        this.healthText = this.add.text(16, 16, `HP: ${this.health}  Shield: ${this.shield}`, {
            font: '16px monospace',
            color: '#ffffff'
        });
        this.scoreText = this.add.text(16, 40, `Score: ${this.score}`, {
            font: '16px monospace',
            color: '#ffffff'
        });

        // --- Enemy spawning ---
        this.enemySpawnTimer = this.time.addEvent({
            delay: 1000,
            callback: this.spawnEnemy,
            callbackScope: this,
            loop: true
        });

        // --- Game state ---
        this.gameOver = false;
        this.score = 0;
        this.health = 100;
        this.shield = 50;
    }

  update(_time: number, _delta: number) {
        if (this.gameOver) {
            return;
        }

        // --- Player movement ---
        const speed = 200;
        const playerBody = this.player.body as Phaser.Physics.Arcade.Body;
        playerBody.setVelocity(0);

        if (this.cursors.left.isDown) {
            playerBody.setVelocityX(-speed);
        } else if (this.cursors.right.isDown) {
            playerBody.setVelocityX(speed);
        }

        if (this.cursors.up.isDown) {
            playerBody.setVelocityY(-speed);
        } else if (this.cursors.down.isDown) {
            playerBody.setVelocityY(speed);
        }

        // --- Firing ---
        if (this.fireKey.isDown && time > this.lastFired + this.fireRate) {
            this.fireProjectile();
            this.lastFired = time;
        }

        // --- Update HUD ---
        this.healthText.setText(`HP: ${this.health}  Shield: ${this.shield}`);
        this.scoreText.setText(`Score: ${this.score}`);

        // --- Check game over ---
        if (this.health <= 0) {
            this.gameOver = true;
            this.enemySpawnTimer?.remove();
            this.add.text(400, 300, 'GAME OVER', { font: '48px monospace', color: '#ff0000' }).setOrigin(0.5);
            this.add.text(400, 360, 'Press R to restart', { font: '24px monospace', color: '#ffffff' }).setOrigin(0.5);
            this.input.keyboard!.once('keydown-R', () => this.scene.restart());
        }
    }

    private player!: Phaser.GameObjects.Rectangle;
    private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
    private fireKey!: Phaser.Input.Keyboard.Key;
    private projectiles!: Phaser.Physics.Arcade.Group;
    private enemies!: Phaser.Physics.Arcade.Group;
    private healthText!: Phaser.GameObjects.Text;
    private scoreText!: Phaser.GameObjects.Text;
    private score: number = 0;
    private health: number = 100;
    private shield: number = 50;
    private gameOver: boolean = false;
    private lastFired: number = 0;
    private fireRate: number = 200; // ms between shots
    private enemySpawnTimer: Phaser.Time.TimerEvent | null = null;

    constructor() {
        super('GameScene');
    }

    

    

    

    private fireProjectile() {
        const x = this.player.x;
        const y = this.player.y;
        const projectile = this.projectiles.create(x, y, 'projectile') as Phaser.GameObjects.Rectangle;
        if (!projectile) return;

        projectile.setFillStyle(0xffff00);
        projectile.setSize(8, 8);
        const body = projectile.body as Phaser.Physics.Arcade.Body;
        body.setVelocity(0, -400); // fire upward
        body.setAllowGravity(false);
        body.setCollideWorldBounds(true);
        body.onWorldBounds = true;
        this.physics.world.on('worldbounds', (body: Phaser.Physics.Arcade.Body) => {
            if (body.gameObject === projectile) {
                projectile.destroy();
            }
        });
    }

    private spawnEnemy() {
        const x = Phaser.Math.Between(50, 750);
        const y = 0;
        const enemy = this.enemies.create(x, y, 'enemy') as Phaser.GameObjects.Rectangle;
        if (!enemy) return;

        enemy.setFillStyle(0xff0000);
        enemy.setSize(32, 32);
        const body = enemy.body as Phaser.Physics.Arcade.Body;
        body.setVelocity(0, Phaser.Math.Between(50, 150));
        body.setAllowGravity(false);
        body.setCollideWorldBounds(true);
        body.onWorldBounds = true;
        this.physics.world.on('worldbounds', (body: Phaser.Physics.Arcade.Body) => {
            if (body.gameObject === enemy) {
                enemy.destroy();
            }
        });
    }

    private hitEnemy(projectile: Phaser.GameObjects.GameObject, enemy: Phaser.GameObjects.GameObject) {
        const proj = projectile as Phaser.GameObjects.Rectangle;
        const en = enemy as Phaser.GameObjects.Rectangle;
        proj.destroy();
        en.destroy();
        this.score += 10;
    }

    private hitPlayer(player: Phaser.GameObjects.GameObject, enemy: Phaser.GameObjects.GameObject) {
        const en = enemy as Phaser.GameObjects.Rectangle;
        en.destroy();
        // Damage: shield absorbs first, then health
        const damage = 20;
        if (this.shield > 0) {
            const absorbed = Math.min(this.shield, damage);
            this.shield -= absorbed;
            damage -= absorbed;
        }
        this.health -= damage;
        if (this.health < 0) this.health = 0;
    }
}