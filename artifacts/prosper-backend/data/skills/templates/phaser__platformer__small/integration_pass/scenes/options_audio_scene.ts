import Phaser from 'phaser';
import { GAME_WIDTH, GAME_HEIGHT, SCENE_KEYS } from '../../core_config/systems/core/config';
import { isMuted, setMuted, playSfx } from '../../asset_system/systems/assets/audio';
import { addBackdrop } from '../../level_system/systems/level/parallax';

const STYLE: Phaser.Types.GameObjects.Text.TextStyle = {
  fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '36px', color: '#ffffff',
  stroke: '#2b2b44', strokeThickness: 7, align: 'center',
};

// Sound options: toggle mute (persisted), then back to the menu.
export class OptionsAudioScene extends Phaser.Scene {
  private label!: Phaser.GameObjects.Text;

  constructor() {
    super(SCENE_KEYS.OPTIONS_AUDIO);
  }

  create(): void {
    addBackdrop(this);
    this.add.text(GAME_WIDTH / 2, 140, 'SOUND', { ...STYLE, fontSize: '56px', color: '#ffd23f' }).setOrigin(0.5);
    this.label = this.add.text(GAME_WIDTH / 2, 270, '', STYLE).setOrigin(0.5).setInteractive({ useHandCursor: true });
    this.add.text(GAME_WIDTH / 2, 380, 'M or click to toggle   ESC / ENTER to go back', { ...STYLE, fontSize: '20px' }).setOrigin(0.5);
    this.refresh();

    this.label.on('pointerdown', () => this.toggle());
    const kb = this.input.keyboard!;
    kb.on('keydown-M', () => this.toggle());
    kb.once('keydown-ESC', () => this.scene.start(SCENE_KEYS.MAIN_MENU));
    kb.once('keydown-ENTER', () => this.scene.start(SCENE_KEYS.MAIN_MENU));
  }

  private toggle(): void {
    setMuted(this, !isMuted());
    this.refresh();
    playSfx(this, 'sfx_select');
  }

  private refresh(): void {
    this.label.setText(isMuted() ? 'Sound: OFF' : 'Sound: ON');
  }
}
