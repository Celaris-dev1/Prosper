import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {  preload() {
        // Load a simple white pixel texture for player and ground
        this.load.image('pixel', 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=');
    }

  create() {
        // Set world bounds
        this.physics.world.setBounds(0, 0, 1600, 600); // Example: double the width for a scrollable level

        // Create ground
        this.ground = this.physics.add.staticGroup();
        // Add a long ground platform
        this.ground.create(800, 580, 'pixel').setScale(1600, 40).refreshBody(); // 1600px wide, 40px tall

        // Create player
        this.player = this.physics.add.sprite(100, 450, 'pixel');
        this.player.setOrigin(0.5, 0.5);
        this.player.setDisplaySize(32, 32); // Player rectangle size
        this.player.setCollideWorldBounds(true);
        this.player.setBounce(0.2);

        // Add collider between player and ground
        this.physics.add.collider(this.player, this.ground);

        // Get keyboard input
        this.cursors = this.input.keyboard!.createCursorKeys();

        // Camera setup
        this.cameras.main.setBounds(0, 0, this.physics.world.bounds.width, this.physics.world.bounds.height);
        this.cameras.main.startFollow(this.player, true, 0.05, 0.05);
    }

  update(_time: number, _delta: number) {
        // Player horizontal movement
        if (this.cursors.left.isDown) {
            this.player.setVelocityX(-160);
        } else if (this.cursors.right.isDown) {
            this.player.setVelocityX(160);
        } else {
            this.player.setVelocityX(0);
        }

        // Player jump
        if (this.cursors.up.isDown && this.player.body!.touching.down) {
            this.player.setVelocityY(-330);
        }
    }

    private player!: Phaser.Physics.Arcade.Sprite;
    private ground!: Phaser.Physics.Arcade.StaticGroup;
    private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;

    constructor() {
        super('GameScene');
    }

    

    

    
}