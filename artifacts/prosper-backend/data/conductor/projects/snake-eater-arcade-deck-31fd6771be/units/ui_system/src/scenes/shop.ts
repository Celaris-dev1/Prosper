import Phaser from 'phaser';

export class ShopScene extends Phaser.Scene {
    constructor() {
        super('shop');
    }

    create() {
        this.add.text(400, 300, 'Shop', { fontSize: '32px', color: '#fff' }).setOrigin(0.5);
    }
}