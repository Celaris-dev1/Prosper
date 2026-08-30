// Scoreboard scene – displays leaderboard and match results.
export class Scoreboard extends Phaser.Scene {
    constructor() {
        super('Scoreboard');
    }

    create(): void {
        this.add.text(10, 10, 'Scoreboard', { fontSize: '20px', color: '#ffffff' });
        // Scoreboard UI.
    }

    update(): void {
        // Update scoreboard.
    }
}