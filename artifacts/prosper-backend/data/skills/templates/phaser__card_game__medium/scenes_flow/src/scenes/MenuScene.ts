import Phaser from 'phaser';

/** Shared run-state shape passed between scenes in this unit. */
export interface RunStateData {
  seed: number;
  battleIndex: number;
  playerHp: number;
  maxHp: number;
  deckIds: string[];
}

export const NEW_RUN_STATE: RunStateData = {
  seed: 0,
  battleIndex: 0,
  playerHp: 50,
  maxHp: 50,
  deckIds: ['strike', 'strike', 'strike', 'strike', 'block', 'block', 'heal'],
};

const DEBOUNCE_MS = 350;

export class MenuScene extends Phaser.Scene {  preload() {
    if (!this.textures.exists('background')) {
      this.load.image('background', 'asset_manifest/assets/downloaded/background/cardBack_red1.png');
    }
    if (!this.textures.exists('card_joker') && this.cache.audio.exists === undefined) {
      // no-op guard: audio cache check kept minimal; textures are the visual dependency
    }
    if (!this.textures.exists('card_joker')) {
      this.load.image('card_joker', 'asset_manifest/assets/downloaded/card_joker/card_joker_black.png');
    }
  }

  create() {
    const { width, height } = this.scale;
    this.lastClickTime = 0;
    this.buttons = [];

    this.title = this.add.image(width / 2, height * 0.30, 'background');
    this.title.setDisplaySize(180, 244);
    this.title.setTint(0x552222);

    const joker = this.add.image(width / 2, height * 0.30, 'card_joker');
    joker.setDisplaySize(96, 96);

    this.subtitle = this.add.text(width / 2, height * 0.52, 'GRAVE HAND', {
      fontFamily: 'Georgia, serif',
      fontSize: '48px',
      color: '#e8d8b0',
    }).setOrigin(0.5);

    this.add.text(width / 2, height * 0.60, 'A crypt-delve deckbuilder', {
      fontFamily: 'Georgia, serif',
      fontSize: '16px',
      color: '#9a8a6a',
    }).setOrigin(0.5);

    this.makeButton(width / 2, height * 0.70, 'NEW RUN', () => this.startNewRun());
    this.makeButton(width / 2, height * 0.82, 'HOW TO PLAY', () => this.showHelp());

    this.input.keyboard?.on('keydown-ENTER', () => this.startNewRun());

    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => this.cleanup());
  }

  update(time: number, delta: number) {
    // Gentle title bob so the menu is visibly alive.
    if (this.title && this.subtitle) {
      const bob = Math.sin(time * 0.002) * 6;
      this.title.y = this.scale.height * 0.30 + bob * 0.5;
      this.subtitle.y = this.scale.height * 0.52 + bob;
    }
  }

  private lastClickTime = 0;
  private title!: Phaser.GameObjects.Image;
  private subtitle!: Phaser.GameObjects.Text;
  private buttons: Phaser.GameObjects.Container[] = [];

  constructor() {
    super({ key: 'main_menu' });
  }

  

  

  private makeButton(x: number, y: number, label: string, onClick: () => void): void {
    const btn = this.add.container(x, y);
    const bg = this.add.image(0, 0, 'card_slot').setDisplaySize(220, 48).setTint(0x334433);
    const txt = this.add.text(0, 0, label, {
      fontFamily: 'Georgia, serif',
      fontSize: '22px',
      color: '#e8d8b0',
    }).setOrigin(0.5);
    btn.add([bg, txt]);
    btn.setSize(220, 48);
    btn.setInteractive({ useHandCursor: true });
    btn.on('pointerover', () => bg.setTint(0x445544));
    btn.on('pointerout', () => bg.setTint(0x334433));
    btn.on('pointerdown', () => {
      // Debounce rapid double-clicks so we never double-start a scene.
      const now = this.time.now;
      if (now - this.lastClickTime < DEBOUNCE_MS) return;
      this.lastClickTime = now;
      if (this.cache.audio.exists('sfx_select')) {
        this.sound.play('sfx_select', { volume: 0.3 });
      }
      onClick();
    });
    this.buttons.push(btn);
  }

  private startNewRun(): void {
    const run: RunStateData = { ...NEW_RUN_STATE, seed: Date.now() & 0x7fffffff };
    this.scene.start('battle_field', { run });
  }

  private showHelp(): void {
    const { width, height } = this.scale;
    const help = this.add.container(0, 0).setDepth(50);
    const dim = this.add.rectangle(width / 2, height / 2, width, height, 0x000000, 0.75);
    const panel = this.add.text(width / 2, height / 2,
      'Draw 5 cards each turn.\nSpend 3 energy on attacks, blocks and heals.\nThe crypt monster telegraphs its next move — plan ahead.\n\nClick to close.',
      { fontFamily: 'Georgia, serif', fontSize: '20px', color: '#e8d8b0', align: 'center' },
    ).setOrigin(0.5);
    help.add([dim, panel]);
    dim.setInteractive();
    dim.on('pointerdown', () => help.destroy(true));
  }

  

  private cleanup(): void {
    this.buttons.length = 0;
    this.input.keyboard?.removeAllListeners();
  }
}