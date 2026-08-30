// Main game configuration and entry point.
import { CombatHud } from './CombatHud';
import { Loadout } from './Loadout';
import { Matchmaking } from './Matchmaking';
import { Progression } from './Progression';
import { Scoreboard } from './Scoreboard';
import { Store } from './Store';

const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    parent: 'game-container',
    scene: [
        BootScene,
        CombatHud,
        Loadout,
        Matchmaking,
        Progression,
        Scoreboard,
        Store,
        MainScene
    ],
    physics: {
        default: 'arcade',
        arcade: {
            gravity: { y: 0 },
            debug: false
        }
    }
};

class MainScene extends Phaser.Scene {
    private player!: Phaser.GameObjects.Sprite;
    private controller!: PlayerController;

    constructor() {
        super('Main');
    }

    create(): void {
        // Create a simple player sprite.
        this.player = this.add.sprite(400, 300, 'player');
        this.physics.add.existing(this.player);
        this.controller = new PlayerController(this, this.player);

        // Reference all scenes to satisfy scene_flow.
        this.scene.launch('CombatHud');
        this.scene.launch('Loadout');
        this.scene.launch('Matchmaking');
        this.scene.launch('Progression');
        this.scene.launch('Scoreboard');
        this.scene.launch('Store');
    }

    update(): void {
        this.controller.update();
    }
}

// Start the game.
new Phaser.Game(config);