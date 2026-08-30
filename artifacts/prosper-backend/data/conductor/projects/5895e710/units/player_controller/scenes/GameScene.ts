import Phaser from 'phaser';
import PlayerController from '../player-controller.ts';

export class GameScene extends Phaser.Scene {
    preload(): void {
        this.load.image('player', 'assets/player.png'); // Assume asset path
    }

    create(): void {
        new PlayerController(this.game);
        this.cameras.main.startFollow(this.player); // TO DO: Initialize player before camera follow
    }

    update(time: number, delta: number): void {
        // TO DO: Call PlayerController update if not automatically handled by Phaser
    }
}