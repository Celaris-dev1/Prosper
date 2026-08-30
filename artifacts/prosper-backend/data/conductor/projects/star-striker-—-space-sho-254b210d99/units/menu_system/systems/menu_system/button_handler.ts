import Phaser from 'phaser';

export class ButtonHandler {
    private scene: Phaser.Scene;

    constructor(scene: Phaser.Scene) {
        this.scene = scene;
    }

    createStartButton(x: number, y: number, callback: Function) {
        const button = this.scene.add.rectangle(x, y, 200, 50, 0xffffff);
        const text = this.scene.add.text(x, y, 'Start Game', { fontSize: '24px' });
        this.scene.input.addInteractive(button).on('pointerdown', callback);
    }
}