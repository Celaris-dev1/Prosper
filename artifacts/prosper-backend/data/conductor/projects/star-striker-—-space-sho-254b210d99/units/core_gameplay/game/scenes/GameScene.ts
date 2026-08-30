import Phaser from 'phaser';
import PlayerShip from '../ships/PlayerShip';

export default class GameScene extends Phaser.Scene {
    private playerShip: PlayerShip;

    preload() {
        this.load.image('playerShip', 'assets/player_ship.png');
        // Load other assets here
    }

    create() {
        this.playerShip = new PlayerShip(this, this.sys.game.config.width / 2, this.sys.game.config.height - 50);
        this.add.existing(this.playerShip);

        // Initialize other game elements here
    }

    update(time, delta) {
        this.playerShip.update(time, delta);
        // Update other game logic here
    }
}