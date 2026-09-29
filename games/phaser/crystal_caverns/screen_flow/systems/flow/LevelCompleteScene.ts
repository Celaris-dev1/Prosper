import Phaser from 'phaser';
import { SCENE_KEYS, ScreenFlow } from './ScreenFlow.js';

export class LevelCompleteScene extends Phaser.Scene {
  private flow!: ScreenFlow;
  private advancing = false;
  private nextStage = SCENE_KEYS.GAME;
  private status?: Phaser.GameObjects.Text;

  constructor() {
    super(SCENE_KEYS.VICTORY);
  }

  preload(): void {}

  init(data: { nextStage?: unknown } = {}): void {
    this.nextStage = data.nextStage === SCENE_KEYS.GAME ? SCENE_KEYS.GAME : SCENE_KEYS.GAME;
  }

  create(): void {
    this.advancing = false;
    this.flow = new ScreenFlow(this);
    const width = this.scale.width;
    const height = this.scale.height;

    this.add.rectangle(width / 2, height / 2, width, height, 0x193b31).setDepth(-2);
    this.add.text(width / 2, height * 0.35, 'CAVERNS CLEARED', {
      fontFamily: 'Arial, sans-serif',
      fontSize: '42px',
      color: '#b9f2d0',
      stroke: '#10251f',
      strokeThickness: 5,
      align: 'center',
    }).setOrigin(0.5);
    this.status = this.add.text(width / 2, height * 0.62, 'PRESS ENTER TO RETURN TO THE CAVERNS', {
      fontFamily: 'Arial, sans-serif',
      fontSize: '18px',
      color: '#ffe47a',
      align: 'center',
    }).setOrigin(0.5);

    this.input.keyboard?.once('keydown-ENTER', this.continueGame, this);
    this.input.keyboard?.once('keydown-SPACE', this.continueGame, this);
    this.input.once('pointerdown', this.continueGame, this);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => this.flow.reset());
  }

  update(time: number, _delta: number): void {
    if (!this.advancing && this.status) this.status.setAlpha(0.75 + Math.sin(time / 350) * 0.25);
  }

  private continueGame(): void {
    if (this.advancing) return;
    this.advancing = true;
    if (!this.flow.transitionTo(this.nextStage)) {
      this.status?.setText('RETURNING TO MENU');
      this.flow.recoverToMenu();
    }
  }
}