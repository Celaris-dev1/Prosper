// Progression scene – shows player level, XP, and unlocks.
export class Progression extends Phaser.Scene {
    constructor() {
        super('Progression');
    }

    create(): void {
        this.add.text(10, 10, 'Progression', { fontSize: '20px', color: '#ffffff' });
        // Progression UI.
    }

    update(): void {
        // Update progression display.
    }
}