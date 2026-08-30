// Combat HUD scene – displays health, ammo, and other combat info.
export class CombatHud extends Phaser.Scene {
    constructor() {
        super('CombatHud');
    }

    create(): void {
        this.add.text(10, 10, 'Combat HUD', { fontSize: '20px', color: '#ffffff' });
        // Additional HUD elements would be added here.
    }

    update(): void {
        // Update HUD elements.
    }
}