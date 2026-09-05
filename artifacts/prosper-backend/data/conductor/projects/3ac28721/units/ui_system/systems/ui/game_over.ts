import Phaser from 'phaser';
import { UI_ACTION } from './menu';

export class GameOverScene extends Phaser.Scene {  preload() {
    this.load.image('hint_enemy_hazard', 'assets/downloaded/hint_enemy_hazard/nightraiderfixed.png');
    this.load.image('hint_platform_tile', 'assets/downloaded/hint_platform_tile/platform-fortified.png');
    this.load.image('hint_background_sky', 'assets/downloaded/hint_background_sky/tilesetOpenGameBackground_3.png');
  }

  create() {
    const { width, height } = this.scale;
    this.add.rectangle(width / 2, height / 2, width, height, 0x000000).setOrigin(0.5);
    this.add.text(width / 2, height / 2 - 100, 'Game Over', {
      fontSize: '48px',
      color: '#ff0000',
    }).setOrigin(0.5);

    // Restart button
    this.restartButton = this.add.rectangle(width / 2 - 100, height / 2 + 50, 150, 50, 0x00ff00).setOrigin(0.5);
    this.add.text(width / 2 - 100, height / 2 + 50, 'Restart', {
      fontSize: '20px',
      color: '#000000',
    }).setOrigin(0.5);
    this.restartButton.setInteractive({ useHandCursor: true });
    this.restartButton.on('pointerdown', () => {
      this.emitAction(UI_ACTION.RESTART);
    });

    // Quit button
    this.quitButton = this.add.rectangle(width / 2 + 100, height / 2 + 50, 150, 50, 0xff0000).setOrigin(0.5);
    this.add.text(width / 2 + 100, height / 2 + 50, 'Quit', {
      fontSize: '20px',
      color: '#ffffff',
    }).setOrigin(0.5);
    this.quitButton.setInteractive({ useHandCursor: true });
    this.quitButton.on('pointerdown', () => {
      this.emitAction(UI_ACTION.QUIT);
    });
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  private restartButton?: Phaser.GameObjects.Rectangle;
  private quitButton?: Phaser.GameObjects.Rectangle;

  constructor() {
    super('GameOverScene');
  }

  

  

  

  private emitAction(action: UI_ACTION) {
    if (!Object.values(UI_ACTION).includes(action)) {
      console.warn('Invalid UI action:', action);
      return;
    }
    this.events.emit('ui-action', action);
  }
}