// Loadout scene – allows player to select weapons and equipment.
export class Loadout extends Phaser.Scene {
    constructor() {
        super('Loadout');
    }

    create(): void {
        this.add.text(10, 10, 'Loadout', { fontSize: '20px', color: '#ffffff' });
        // Loadout UI elements.
    }

    update(): void {
        // Update loadout UI.
    }
}