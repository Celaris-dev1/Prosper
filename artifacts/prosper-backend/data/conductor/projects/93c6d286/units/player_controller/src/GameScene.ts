import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {
    private player: Phaser.Physics.Arcade.Sprite | undefined;
    private platforms: Phaser.Physics.Arcade.StaticGroup | undefined;
    private cursors: Phaser.Types.Input.Keyboard.CursorKeys | undefined;

    constructor() {
        super({ key: 'GameScene' });
    }

    preload() {
        // Load player spritesheet
        this.load.spritesheet('player', 'assets/player_spritesheet.png', {
            frameWidth: 32,
            frameHeight: 48
        });
        // Load platform image
        this.load.image('platform', 'assets/platform.png');
        // Load coin image (placeholder)
        this.load.image('coin', 'assets/coin.png');

        // Placeholder for asset loading (e.g., background, enemies)
        console.log('GameScene preload complete.');
    }

    create() {
        // Create platforms
        this.platforms = this.physics.add.staticGroup();
        this.platforms.create(400, 568, 'platform').setScale(2).refreshBody(); // Ground
        this.platforms.create(600, 400, 'platform');
        this.platforms.create(50, 250, 'platform');
        this.platforms.create(750, 220, 'platform');

        // Create player
        this.player = this.physics.add.sprite(100, 450, 'player');
        this.player.setBounce(0.2);
        this.player.setCollideWorldBounds(true);

        // Define player animations
        this.anims.create({
            key: 'left',
            frames: this.anims.generateFrameNumbers('player', { start: 0, end: 3 }),
            frameRate: 10,
            repeat: -1
        });

        this.anims.create({
            key: 'turn',
            frames: [{ key: 'player', frame: 4 }],
            frameRate: 20
        });

        this.anims.create({
            key: 'right',
            frames: this.anims.generateFrameNumbers('player', { start: 5, end: 8 }),
            frameRate: 10,
            repeat: -1
        });

        // Add colliders
        if (this.player && this.platforms) {
            this.physics.add.collider(this.player, this.platforms);
        }

        // Input Cursors
        this.cursors = this.input.keyboard?.createCursorKeys();

        // Camera setup
        this.cameras.main.setBounds(0, 0, this.game.config.width as number, this.game.config.height as number);
        this.cameras.main.startFollow(this.player, true, 0.05, 0.05);

        console.log('GameScene create complete.');
    }

    update() {
        if (!this.player || !this.cursors) {
            return;
        }

        // Basic player movement (will be replaced by PlayerController logic)
        if (this.cursors.left.isDown) {
            this.player.setVelocityX(-160);
            this.player.anims.play('left', true);
        } else if (this.cursors.right.isDown) {
            this.player.setVelocityX(160);
            this.player.anims.play('right', true);
        } else {
            this.player.setVelocityX(0);
            this.player.anims.play('turn');
        }

        if (this.cursors.up.isDown && this.player.body?.touching.down) {
            this.player.setVelocityY(-330);
        }
    }
}