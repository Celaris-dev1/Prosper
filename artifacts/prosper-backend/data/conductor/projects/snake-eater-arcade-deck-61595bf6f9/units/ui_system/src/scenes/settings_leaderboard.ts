import Phaser from 'phaser';

export class SettingsLeaderboardScene extends Phaser.Scene {
    constructor() {
        super('settings_leaderboard');
    }

    create() {
        this.add.text(400, 300, 'Settings Leaderboard', { fontSize: '32px', color: '#fff' }).setOrigin(0.5);
    }
}