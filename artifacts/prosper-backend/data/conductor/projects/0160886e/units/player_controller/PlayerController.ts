// Player controller – handles input and movement for the player character.
export class PlayerController {
    private scene: Phaser.Scene;
    private sprite: Phaser.GameObjects.Sprite;
    private cursors: Phaser.Types.Input.Keyboard.CursorKeys;
    private speed: number = 200;

    constructor(scene: Phaser.Scene, sprite: Phaser.GameObjects.Sprite) {
        this.scene = scene;
        this.sprite = sprite;
        this.cursors = scene.input.keyboard!.createCursorKeys();
    }

    update(): void {
        if (!this.sprite || !this.sprite.active) return;

        let velocityX = 0;
        let velocityY = 0;

        if (this.cursors.left.isDown) velocityX = -this.speed;
        else if (this.cursors.right.isDown) velocityX = this.speed;

        if (this.cursors.up.isDown) velocityY = -this.speed;
        else if (this.cursors.down.isDown) velocityY = this.speed;

        this.sprite.setVelocity(velocityX, velocityY);
    }
}