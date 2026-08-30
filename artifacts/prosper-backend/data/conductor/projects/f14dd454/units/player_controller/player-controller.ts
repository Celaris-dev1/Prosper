import Phaser from 'phaser';

export class PlayerController {
    private scene: Phaser.Scene;
    private player: Phaser.GameObjects.Sprite;
    private cursors: Phaser.Input.Keyboard.CursorKeys;

    constructor(scene: Phaser.Scene) {
        this.scene = scene;
        this.cursors = this.scene.input.keyboard.createCursorKeys();
    }

    create() {
        this.player = this.scene.physics.add.sprite(400, 500, 'player'); // Assume 'player' asset is loaded
        this.scene.physics.add.collider(this.player, this.scene.enemies, this.handleCollision, null, this);
    }

    update(time: number, delta: number) {
        if (this.cursors.left.isDown) {
            this.player.setVelocityX(-200);
        } else if (this.cursors.right.isDown) {
            this.player.setVelocityX(200);
        } else {
            this.player.setVelocityX(0);
        }

        if (this.cursors.space.isDown) {
            this.shoot();
        }
    }

    private shoot() {
        // TO DO: Implement shooting logic in next chunk
        console.log('Shoot');
    }

    private handleCollision(player: Phaser.GameObjects.Sprite, enemy: Phaser.GameObjects.Sprite) {
        // TO DO: Implement collision logic in next chunk
        console.log('Collision');
    }
}