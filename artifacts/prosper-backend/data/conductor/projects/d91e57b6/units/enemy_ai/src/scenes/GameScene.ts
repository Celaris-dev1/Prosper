import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {
    private player: Phaser.Physics.Arcade.Sprite | undefined;
    private platforms: Phaser.Physics.Arcade.StaticGroup | undefined;
    private cursors: Phaser.Types.Input.Keyboard.CursorKeys | undefined;

    constructor() {
        super('GameScene');
    }

    preload() {
        // Load assets for the game scene
        this.load.image('sky', 'https://labs.phaser.io/assets/skies/sky4.png');
        this.load.image('ground', 'https://labs.phaser.io/assets/platform.png');
        this.load.image('star', 'https://labs.phaser.io/assets/star.png');
        this.load.image('bomb', 'https://labs.phaser.io/assets/bomb.png');
        this.load.spritesheet('dude',
            'https://labs.phaser.io/assets/sprites/dude.png',
            { frameWidth: 32, frameHeight: 48 }
        );

        // Placeholder for enemy assets (will be implemented in later chunks)
        this.load.image('enemy_patrol', 'https://labs.phaser.io/assets/sprites/slime.png');
    }

    create() {
        // Add a sky background
        this.add.image(400, 300, 'sky');

        // Create platforms group
        this.platforms = this.physics.add.staticGroup();

        // Create the ground
        this.platforms.create(400, 568, 'ground').setScale(2).refreshBody();

        // Create ledges
        this.platforms.create(600, 400, 'ground');
        this.platforms.create(50, 250, 'ground');
        this.platforms.create(750, 220, 'ground');

        // Create the player
        this.player = this.physics.add.sprite(100, 450, 'dude');
        this.player.setBounce(0.2);
        this.player.setCollideWorldBounds(true);

        // Player animations
        this.anims.create({
            key: 'left',
            frames: this.anims.generateFrameNumbers('dude', { start: 0, end: 3 }),
            frameRate: 10,
            repeat: -1
        });

        this.anims.create({
            key: 'turn',
            frames: [{ key: 'dude', frame: 4 }],
            frameRate: 20
        });

        this.anims.create({
            key: 'right',
            frames: this.anims.generateFrameNumbers('dude', { start: 5, end: 8 }),
            frameRate: 10,
            repeat: -1
        });

        // Add collision between player and platforms
        this.physics.add.collider(this.player, this.platforms);

        // Input cursors
        this.cursors = this.input.keyboard?.createCursorKeys();

        // Placeholder for enemy creation (will be moved to EnemyManager later)
        const enemy = this.physics.add.sprite(400, 450, 'enemy_patrol');
        enemy.setCollideWorldBounds(true);
        this.physics.add.collider(enemy, this.platforms);
        enemy.setVelocityX(50); // Simple patrol for now

        // Add a simple text to confirm the scene is running
        this.add.text(16, 16, 'Game Scene Running!', { fontSize: '32px', color: '#fff' });
    }

    update() {
        // Player movement logic
        if (this.cursors) {
            if (this.cursors.left.isDown) {
                this.player?.setVelocityX(-160);
                this.player?.anims.play('left', true);
            } else if (this.cursors.right.isDown) {
                this.player?.setVelocityX(160);
                this.player?.anims.play('right', true);
            } else {
                this.player?.setVelocityX(0);
                this.player?.anims.play('turn');
            }

            if (this.cursors.up.isDown && this.player?.body?.touching.down) {
                this.player.setVelocityY(-330);
            }
        }

        // Basic enemy patrol logic (will be refactored)
        this.children.each((child) => {
            if (child instanceof Phaser.Physics.Arcade.Sprite && child.texture.key === 'enemy_patrol') {
                if (child.body?.velocity.x > 0 && child.body.blocked.right) {
                    child.setVelocityX(-50);
                    child.setFlipX(true);
                } else if (child.body?.velocity.x < 0 && child.body.blocked.left) {
                    child.setVelocityX(50);
                    child.setFlipX(false);
                }
            }
        });
    }
}