// player_controller.js
// Player movement, input handling, animation FSM, and camera follow.
import Phaser from 'phaser';

export default class PlayerController {
    /**
     * @param {Phaser.Scene} scene - The scene this controller belongs to.
     * @param {Phaser.Physics.Arcade.Sprite} player - The player sprite.
     */
    constructor(scene, player) {
        this.scene = scene;
        this.player = player;

        // Input: arrow keys and WASD
        this.cursors = scene.input.keyboard.createCursorKeys();
        this.wasd = scene.input.keyboard.addKeys('W,A,S,D');

        // Animation state machine
        this.animationState = 'idle';

        // Set up camera follow and bounds
        this.setupCamera();

        // Create animations (if not already defined)
        this.createAnimations();
    }

    /**
     * Configure the camera to follow the player.
     */
    setupCamera() {
        const cam = this.scene.cameras.main;
        cam.startFollow(this.player);
        // Set bounds to the game world size (adjust as needed)
        cam.setBounds(0, 0, this.scene.game.config.width, this.scene.game.config.height);
    }

    /**
     * Define player animations. Assumes a spritesheet with frames:
     * 0-3: idle, 4-7: up, 8-11: down, 12-15: left, 16-19: right
     * Adjust frame ranges to match your asset.
     */
    createAnimations() {
        const anims = this.scene.anims;

        if (!anims.exists('player-idle')) {
            anims.create({
                key: 'player-idle',
                frames: anims.generateFrameNumbers('player', { start: 0, end: 3 }),
                frameRate: 10,
                repeat: -1
            });
        }
        if (!anims.exists('player-up')) {
            anims.create({
                key: 'player-up',
                frames: anims.generateFrameNumbers('player', { start: 4, end: 7 }),
                frameRate: 10,
                repeat: -1
            });
        }
        if (!anims.exists('player-down')) {
            anims.create({
                key: 'player-down',
                frames: anims.generateFrameNumbers('player', { start: 8, end: 11 }),
                frameRate: 10,
                repeat: -1
            });
        }
        if (!anims.exists('player-left')) {
            anims.create({
                key: 'player-left',
                frames: anims.generateFrameNumbers('player', { start: 12, end: 15 }),
                frameRate: 10,
                repeat: -1
            });
        }
        if (!anims.exists('player-right')) {
            anims.create({
                key: 'player-right',
                frames: anims.generateFrameNumbers('player', { start: 16, end: 19 }),
                frameRate: 10,
                repeat: -1
            });
        }
    }

    /**
     * Called every frame from the scene's update loop.
     */
    update() {
        this.handleInput();
        this.updateAnimation();
    }

    /**
     * Read keyboard input and set player velocity.
     */
    handleInput() {
        const speed = 200;
        let velocityX = 0;
        let velocityY = 0;

        // Horizontal movement
        if (this.cursors.left.isDown || this.wasd.A.isDown) {
            velocityX = -speed;
        } else if (this.cursors.right.isDown || this.wasd.D.isDown) {
            velocityX = speed;
        }

        // Vertical movement
        if (this.cursors.up.isDown || this.wasd.W.isDown) {
            velocityY = -speed;
        } else if (this.cursors.down.isDown || this.wasd.S.isDown) {
            velocityY = speed;
        }

        this.player.setVelocity(velocityX, velocityY);
    }

    /**
     * Update the animation based on current velocity.
     */
    updateAnimation() {
        const velocity = this.player.body.velocity;
        let newState = 'idle';

        // Determine dominant direction
        if (Math.abs(velocity.x) > Math.abs(velocity.y)) {
            if (velocity.x > 0) newState = 'right';
            else if (velocity.x < 0) newState = 'left';
        } else if (Math.abs(velocity.y) > 0) {
            if (velocity.y > 0) newState = 'down';
            else if (velocity.y < 0) newState = 'up';
        }

        // Switch animation if state changed
        if (newState !== this.animationState) {
            this.animationState = newState;
            this.player.anims.play('player-' + newState, true);
        }
    }
}