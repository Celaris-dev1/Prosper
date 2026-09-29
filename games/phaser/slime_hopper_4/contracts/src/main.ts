import Phaser from 'phaser';
import { GameScene } from './GameScene';

class Preloader extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'asset_manifest/assets/downloaded/player_idle/character_beige_idle.png');
  }

  create() {
    // Deterministic scaffold (v1.txt §1.2). Replace with scene wiring.
    // Example: this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    //          this.cursors = this.input.keyboard.createCursorKeys();
    //          this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  constructor() {
    super('preloader');
  }
  preload(): void {}
  create(): void {
    this.scene.start('main_menu');
  }
}

class MainMenu extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'asset_manifest/assets/downloaded/player_idle/character_beige_idle.png');
  }

  create() {
    // Deterministic scaffold (v1.txt §1.2). Replace with scene wiring.
    // Example: this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    //          this.cursors = this.input.keyboard.createCursorKeys();
    //          this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  constructor() {
    super('main_menu');
  }
  create(): void {
    this.add.text(400, 300, 'Main Menu - Press SPACE', { color: '#ffffff' }).setOrigin(0.5);
    this.input.keyboard!.once('keydown-SPACE', () => {
      this.scene.start('game');
    });
  }
}

class GameOver extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'asset_manifest/assets/downloaded/player_idle/character_beige_idle.png');
  }

  create() {
    // Deterministic scaffold (v1.txt §1.2). Replace with scene wiring.
    // Example: this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    //          this.cursors = this.input.keyboard.createCursorKeys();
    //          this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  constructor() {
    super('game_over');
  }
  create(data: { score?: number; won?: boolean }): void {
    this.add.text(400, 280, 'Game Over', { color: '#ffffff', fontSize: '32px' }).setOrigin(0.5);
    this.add.text(400, 320, `Score: ${data?.score ?? 0}`, { color: '#ffffff' }).setOrigin(0.5);
    this.add.text(400, 350, 'Press SPACE for Menu, R to Retry', { color: '#ffffff', fontSize: '14px' }).setOrigin(0.5);
    this.input.keyboard!.once('keydown-SPACE', () => {
      this.scene.start('main_menu');
    });
    this.input.keyboard!.once('keydown-R', () => {
      this.scene.start('game');
    });
  }
}

const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { x: 0, y: 800 },
    },
  },
  scene: [Preloader, MainMenu, GameScene, GameOver],
};

new Phaser.Game(config);