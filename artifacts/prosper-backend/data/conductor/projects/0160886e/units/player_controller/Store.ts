// Store scene – in-game shop for cosmetics and items.
export class Store extends Phaser.Scene {
    constructor() {
        super('Store');
    }

    create(): void {
        this.add.text(10, 10, 'Store', { fontSize: '20px', color: '#ffffff' });
        // Store UI.
    }

    update(): void {
        // Update store.
    }
}