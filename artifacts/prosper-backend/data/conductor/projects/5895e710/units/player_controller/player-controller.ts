import { Scene } from 'phaser';

export class PlayerController {
    private game: Phaser.Game;
    private player: Phaser.GameObjects.Sprite;
    private cursors: Phaser.Input.Keyboard.CursorKeys;

    constructor(game: Phaser.Game) {
        this.game = game;
        this.cursors = this.game.input.keyboard.createCursorKeys();
        this.initPlayer();
    }

    private initPlayer(): void {
        this.player = this.game.scene.get('GameScene').add.sprite(100, 100, 'player'); // Assume 'player' asset loaded in GameScene
        this.player.setCollideWorldBounds(true);
    }

    update(time: number, delta: number): void {
        if (this.cursors.left.isDown) {
            this.player.x -= 5;
        } else if (this.cursors.right.isDown) {
            this.player.x += 5;
        }
        if (this.cursors.up.isDown) {
            this.player.y -= 5;
        } else if (this.cursors.down.isDown) {
            this.player.y += 5;
        }
    }
}