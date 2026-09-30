import Phaser from 'phaser';
import { SCENE_KEYS, ScreenFlow } from './ScreenFlow.js';

export class MenuScene extends Phaser.Scene {
  private flow!: ScreenFlow;
  private selected = false;
  private prompt?: Phaser.GameObjects.Text;
  private selectionCount = 0;

  constructor() {
    super(SCENE_KEYS.MENU);
  }

  preload(): void {}

  create(): void {
    this.selected = false;
    this.selectionCount = 0;
    this.flow = new ScreenFlow(this);

    const width = this.scale.width;
    const height = this.scale.height;
    this.add.rectangle(width / 2, height / 2, width, height, 0x153c35).setDepth(-2);
    this.add.text(width / 2, height * 0.3, 'CRYSTAL CAVERNS', {
      fontFamily: 'Arial, sans-serif',
      fontSize: '48px',
      color: '#b9f2d0',
      stroke: '#10251f',
      strokeThickness: 5,
      align: 'center',
    }).setOrigin(0.5);

    this.add.text(width / 2, height * 0.48, 'Three stages. One way out.', {
      fontFamily: 'Arial, sans-serif',
      fontSize: '22px',
      color: '#ffffff',
      align: 'center',
    }).setOrigin(0.5);

    this.prompt = this.add.text(width / 2, height * 0.68, 'PRESS SPACE OR TAP TO BEGIN', {
      fontFamily: 'Arial, sans-serif',
      fontSize: '20px',
      color: '#ffe47a',
      align: 'center',
    }).setOrigin(0.5);

    this.input.keyboard?.on('keydown-SPACE', this.startGame, this);
    this.input.keyboard?.on('keydown-ENTER', this.startGame, this);
    this.input.once('pointerdown', this.startGame, this);
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, this.onShutdown, this);
  }

  update(_time: number, _delta: number): void {
    if (!this.selected && this.prompt) {
      this.prompt.setAlpha(0.72 + Math.sin(_time / 350) * 0.28);
    }
  }

  private startGame(): void {
    if (this.selected) return;
    this.selected = true;
    this.selectionCount += 1;
    const sound = this.sound;
    if (this.cache.audio.exists('sfx_select')) sound.play('sfx_select');
    if (!this.flow.transitionTo(SCENE_KEYS.GAME)) {
      this.selected = false;
      this.flow.recoverToMenu();
    }
  }

  private onShutdown(): void {
    this.input.keyboard?.off('keydown-SPACE', this.startGame, this);
    this.input.keyboard?.off('keydown-ENTER', this.startGame, this);
    this.flow?.reset();
  }

  get menuState(): Readonly<{ selected: boolean; selectionCount: number }> {
    return { selected: this.selected, selectionCount: this.selectionCount };
  }
}