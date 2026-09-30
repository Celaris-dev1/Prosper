/**
 * Main menu scene: title, START button, HOW TO PLAY overlay, credits.
 * Button input is validated only in the active (non-transitioning) state;
 * clicks during scene transitions are ignored. Starting the game performs
 * a full state reset via the shared registry before launching the game scene.
 */

import Phaser from 'phaser';
import { SCENE_KEYS, MENU_STYLE, MENU_BG_TEXTURE, MENU_CREDITS } from './scene_keys';
import { createHowToPlayPanel, HowToPlayPanel } from './how_to_play';

interface MenuButton {
  text: Phaser.GameObjects.Text;
  setEnabled(enabled: boolean): void;
}

export class MainMenuScene extends Phaser.Scene {  preload() {
    // Menu textures are loaded by the preloader; guard against a cold boot
    // so the menu still renders if this scene is entered directly.
    if (!this.textures.exists(MENU_BG_TEXTURE)) {
      this.load.image(
        MENU_BG_TEXTURE,
        'asset_manifest/assets/downloaded/hint_mountain_background/Mountains.jpg'
      );
    }
  }

  create() {
    const { width, height } = this.scale;
    this.transitioning = false;
    this.buttons = [];

    this.bg = this.add.image(width / 2, height / 2, MENU_BG_TEXTURE);
    this.bg.setDisplaySize(width, height).setDepth(0);
    this.add.rectangle(width / 2, height / 2, width, height, 0x000000, 0.35).setDepth(1);

    this.titleGlow = this.add
      .text(width / 2, height * 0.26, 'BASTION PASS', {
        fontFamily: MENU_STYLE.FONT,
        fontSize: '64px',
        color: MENU_STYLE.TITLE_COLOR,
        stroke: '#1a1a1a',
        strokeThickness: 10,
      })
      .setOrigin(0.5)
      .setDepth(10);
    this.tweens.add({
      targets: this.titleGlow,
      scale: { from: 1, to: 1.04 },
      duration: 1400,
      yoyo: true,
      repeat: -1,
      ease: 'Sine.easeInOut',
    });

    this.add
      .text(width / 2, height * 0.36, 'Defend the keep. Hold the mountain pass.', {
        fontFamily: 'Arial, sans-serif',
        fontSize: '18px',
        color: MENU_STYLE.TEXT_COLOR,
      })
      .setOrigin(0.5)
      .setDepth(10);

    this.startBtn = this.makeButton(width / 2, height * 0.52, 'START GAME', () =>
      this.startGame()
    );
    this.howToBtn = this.makeButton(width / 2, height * 0.62, 'HOW TO PLAY', () =>
      this.toggleHowToPlay()
    );

    this.add
      .text(width / 2, height * 0.92, MENU_CREDITS, {
        fontFamily: 'Arial, sans-serif',
        fontSize: '14px',
        color: MENU_STYLE.TEXT_COLOR,
      })
      .setOrigin(0.5)
      .setDepth(10);

    this.howToPanel = createHowToPlayPanel(this);

    this.input.keyboard?.on('keydown-ESC', () => {
      if (this.howToPanel && this.howToPanel.isOpen()) {
        this.howToPanel.hide();
      }
    });
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  private transitioning: boolean = false;
  private bg!: Phaser.GameObjects.Image;
  private titleGlow!: Phaser.GameObjects.Text;
  private startBtn!: MenuButton;
  private howToBtn!: MenuButton;
  private howToPanel!: HowToPlayPanel;
  private buttons: MenuButton[] = [];

  

  

  /** Build a styled, interactive menu button. */
  private makeButton(x: number, y: number, label: string, onClick: () => void): MenuButton {
    const text = this.add
      .text(x, y, label, {
        fontFamily: MENU_STYLE.FONT,
        fontSize: '28px',
        color: MENU_STYLE.BUTTON_COLOR,
        backgroundColor: MENU_STYLE.BUTTON_BG,
        padding: { x: 24, y: 12 },
      })
      .setOrigin(0.5)
      .setDepth(10)
      .setInteractive({ useHandCursor: true });

    text.on('pointerover', () => {
      if (!this.transitioning) text.setStyle({ color: MENU_STYLE.BUTTON_HOVER_COLOR });
    });
    text.on('pointerout', () => {
      text.setStyle({ color: MENU_STYLE.BUTTON_COLOR });
    });
    text.on('pointerdown', () => {
      if (this.transitioning) return;
      onClick();
    });

    const button: MenuButton = {
      text,
      setEnabled: (enabled: boolean) => {
        if (enabled) {
          text.setInteractive({ useHandCursor: true });
          text.setAlpha(1);
        } else {
          text.disableInteractive();
          text.setAlpha(0.5);
        }
      },
    };
    this.buttons.push(button);
    return button;
  }

  /** Show or hide the how-to-play overlay. */
  private toggleHowToPlay(): void {
    if (!this.howToPanel) return;
    this.howToPanel.toggle();
  }

  /** Reset shared state and launch the game scene. */
  private startGame(): void {
    if (this.transitioning) return;
    this.transitioning = true;
    for (const button of this.buttons) {
      button.setEnabled(false);
    }

    // Full state reset so a returning player starts clean.
    this.registry.set('score', 0);
    this.registry.set('wave', 0);
    this.registry.set('lives', 0);
    this.registry.set('gameOver', false);

    this.cameras.main.fadeOut(400, 0, 0, 0);
    this.cameras.main.once('camerafadeoutcomplete', () => {
      this.scene.start(SCENE_KEYS.GAME);
    });
  }
}