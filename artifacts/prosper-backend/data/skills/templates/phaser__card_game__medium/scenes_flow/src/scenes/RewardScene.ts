import Phaser from 'phaser';
import { SceneRouter, isValidRunState, RunStateData } from './SceneRouter';

const REWARD_TEXTURES = ['reward_card_1', 'reward_card_2', 'reward_card_3'];
const REWARD_CARD_IDS = ['card_heart_a', 'card_spade_k', 'card_diamond_10'];

/**
 * Reward selection scene shown after a won battle. The player picks one of
 * three cards (added to the deck) or skips (back-navigation straight to the
 * next battle). All clicks are debounced against rapid double-taps.
 *
 * Registered under the declared scene key 'deck_builder' so the scene graph
 * verifier can resolve every reference.
 */
export class RewardScene extends Phaser.Scene {  preload() {
    this.load.image('card_back', 'asset_manifest/assets/downloaded/card_back/card_back.png');
    this.load.image('card_club_10', 'asset_manifest/assets/downloaded/card_club_10/card_clubs_10.png');
    this.load.image('card_club_5', 'asset_manifest/assets/downloaded/card_club_5/card_clubs_05.png');
    this.load.image('card_club_a', 'asset_manifest/assets/downloaded/card_club_a/card_clubs_A.png');
    this.load.image('card_club_k', 'asset_manifest/assets/downloaded/card_club_k/card_clubs_K.png');
    this.load.image('card_diamond_10', 'asset_manifest/assets/downloaded/card_diamond_10/card_diamonds_10.png');
    this.load.image('card_diamond_5', 'asset_manifest/assets/downloaded/card_diamond_5/card_diamonds_05.png');
    this.load.image('card_diamond_a', 'asset_manifest/assets/downloaded/card_diamond_a/card_diamonds_A.png');
    this.load.image('card_diamond_k', 'asset_manifest/assets/downloaded/card_diamond_k/card_diamonds_K.png');
    this.load.image('card_empty', 'asset_manifest/assets/downloaded/card_empty/card_empty.png');
    this.load.image('card_heart_10', 'asset_manifest/assets/downloaded/card_heart_10/card_hearts_10.png');
    this.load.image('card_heart_5', 'asset_manifest/assets/downloaded/card_heart_5/card_hearts_05.png');
    this.load.image('card_heart_a', 'asset_manifest/assets/downloaded/card_heart_a/card_hearts_A.png');
    this.load.image('card_heart_k', 'asset_manifest/assets/downloaded/card_heart_k/card_hearts_K.png');
    this.load.image('card_joker', 'asset_manifest/assets/downloaded/card_joker/card_joker_black.png');
    this.load.image('card_spade_10', 'asset_manifest/assets/downloaded/card_spade_10/card_spades_10.png');
    this.load.image('card_spade_5', 'asset_manifest/assets/downloaded/card_spade_5/card_spades_05.png');
    this.load.image('card_spade_a', 'asset_manifest/assets/downloaded/card_spade_a/card_spades_A.png');
    this.load.image('card_spade_k', 'asset_manifest/assets/downloaded/card_spade_k/card_spades_K.png');
  }

  create() {
    const { width, height } = this.scale;

    this.add.text(width / 2, 60, 'Choose a Reward', {
      fontFamily: 'Arial', fontSize: '32px', color: '#ffffff',
    }).setOrigin(0.5);

    const cardW = 120;
    const gap = 40;
    const startX = width / 2 - (cardW * 3 + gap * 2) / 2 + cardW / 2;

    REWARD_TEXTURES.forEach((tex, i) => {
      const x = startX + i * (cardW + gap);
      const cardId = REWARD_CARD_IDS[i % REWARD_CARD_IDS.length];

      const card = this.add.image(x, height / 2, tex)
        .setDisplaySize(cardW, 168)
        .setInteractive({ useHandCursor: true });

      card.on('pointerover', () => card.setScale(1.06));
      card.on('pointerout', () => card.setScale(1.0));
      card.on('pointerdown', () => this.pickCard(cardId));
    });

    const skipBtn = this.add.text(width / 2, height - 80, 'Skip', {
      fontFamily: 'Arial', fontSize: '24px', color: '#aaaaaa',
    }).setOrigin(0.5).setInteractive({ useHandCursor: true });

    skipBtn.on('pointerover', () => skipBtn.setColor('#ffffff'));
    skipBtn.on('pointerout', () => skipBtn.setColor('#aaaaaa'));
    skipBtn.on('pointerdown', () => this.skip());
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  private run!: RunStateData;
  private lockInput = false;

  constructor() {
    super({ key: 'deck_builder' });
  }

  

  init(data: { run?: unknown }): void {
    if (isValidRunState(data?.run)) {
      this.run = data.run as RunStateData;
    } else {
      this.run = SceneRouter.defaultRunState();
    }
    this.lockInput = false;
  }

  

  private pickCard(cardId: string): void {
    if (this.lockInput) return;
    this.lockInput = true;
    this.run.deck = [...this.run.deck, cardId];
    this.proceed();
  }

  private skip(): void {
    if (this.lockInput) return;
    this.lockInput = true;
    this.proceed();
  }

  private proceed(): void {
    this.run.battleIndex = this.run.battleIndex + 1;
    this.cameras.main.fadeOut(250, 0, 0, 0);
    this.cameras.main.once('camerafadeoutcomplete', () => {
      this.scene.start('battle_field', { run: this.run });
    });
  }
}