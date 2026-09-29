import Phaser from 'phaser';
import { SCENE_KEYS, ScreenFlow } from './ScreenFlow.js';

export class GameOverScene extends Phaser.Scene {
  private flow!: ScreenFlow;
  private acceptingInput = false;
  private prompt?: Phaser.GameObjects.Text;

  constructor() {
    super(SCENE_KEYS.GAME_OVER);
  }

  preload(): void {}

  create(): void {
    this.acceptingInput = true;
    this.flow = new ScreenFlow(this);
    const width = this.scale.width;
    const height = this.scale.height;
    this.add.rectangle(width / 2, height / 2, width, height, 0x382625).setDepth(-2);

    const result = this.registry.get('lastResult') as { score?: unknown } | undefined;
    const score = typeof result?.score === 'number' && Number.isFinite(result.score)
      ? Math.max(0, Math.floor(result.score))
      : 0;

    this.add.text(width / 2, height * 0.34, 'GAME OVER', {
      fontFamily: 'Arial, sans-serif',
      fontSize: '48px',
      color: '#ffb0a8',
      stroke: '#291917',
      strokeThickness: 5,
      align: 'center',
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.49, `CRYSTALS: ${score}`, {
      fontFamily: 'Arial, sans-serif',
      fontSize: '22px',
      color: '#ffffff',
      align: 'center',
    }).setOrigin(0.5);
    this.prompt = this.add.text(width / 2, height * 0.68, 'SPACE: TRY AGAIN   |   M: MENU', {
      fontFamily: 'Arial, sans-serif',
      fontSize: '18px',
      color: '#ffe47a',
      align: 'center',
    }).setOrigin(0.5);

    this.input.keyboard?.once('keydown-SPACE', this.restart, this);
    this.input.keyboard?.once('keydown-ENTER', this.restart, this);
    this.input.keyboard?.once('keydown-M', this.returnToMenu, this);
    this.input.once('pointerdown', this.restart, this);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => this.flow.reset());
  }

  update(time: number, _delta: number): void {
    if (this.acceptingInput && this.prompt) this.prompt.setAlpha(0.72 + Math.sin(time / 350) * 0.28);
  }

  private restart(): void {
    if (!this.acceptingInput) return;
    this.acceptingInput = false;
    if (!this.flow.transitionTo(SCENE_KEYS.GAME)) this.flow.recoverToMenu();
  }

  private returnToMenu(): void {
    if (!this.acceptingInput) return;
    this.acceptingInput = false;
    if (!this.flow.transitionTo(SCENE_KEYS.MENU)) this.flow.recoverToMenu();
  }
}