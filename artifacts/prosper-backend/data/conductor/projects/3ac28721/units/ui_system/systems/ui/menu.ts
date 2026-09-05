import Phaser from 'phaser';

export enum UI_ACTION {
  START_GAME = 'START_GAME',
  RESTART = 'RESTART',
  QUIT = 'QUIT',
}

export class MenuScene extends Phaser.Scene {  preload() {
    this.load.image('hint_enemy_hazard', 'assets/downloaded/hint_enemy_hazard/nightraiderfixed.png');
    this.load.image('hint_platform_tile', 'assets/downloaded/hint_platform_tile/platform-fortified.png');
    this.load.image('hint_background_sky', 'assets/downloaded/hint_background_sky/tilesetOpenGameBackground_3.png');
  }

  create() {
    const { width, height } = this.scale;
    // Background
    this.add.rectangle(width / 2, height / 2, width, height, 0x000000).setOrigin(0.5);
    // Title
    this.titleText = this.add.text(width / 2, height / 2 - 100, 'My Game', {
      fontSize: '48px',
      color: '#ffffff',
    }).setOrigin(0.5);
    // Start button
    this.startButton = this.add.rectangle(width / 2, height / 2 + 50, 200, 60, 0x00ff00).setOrigin(0.5);
    this.add.text(width / 2, height / 2 + 50, 'Start', {
      fontSize: '24px',
      color: '#000000',
    }).setOrigin(0.5);
    this.startButton.setInteractive({ useHandCursor: true });
    this.startButton.on('pointerdown', () => {
      this.emitAction(UI_ACTION.START_GAME);
    });
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  private startButton?: Phaser.GameObjects.Rectangle;
  private titleText?: Phaser.GameObjects.Text;

  constructor() {
    super('MenuScene');
  }

  

  

  

  private emitAction(action: UI_ACTION) {
    // Validate action to ensure only expected enum values are emitted.
    if (!Object.values(UI_ACTION).includes(action)) {
      console.warn('Invalid UI action:', action);
      return;
    }
    this.events.emit('ui-action', action);
  }
}