import Phaser from 'phaser';
import { SceneRouter, isValidRunState } from './SceneRouter';

/**
 * Defeat scene. Shows the run summary and offers a debounced restart that
 * performs full state cleanup (stale HUD registry refs are cleared by the
 * router) before returning to the main menu.
 */
export class GameOverScene extends Phaser.Scene {  preload() {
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
    this.load.image('background', 'asset_manifest/assets/downloaded/background/cardBack_red1.png');
    this.load.image('card_slot', 'asset_manifest/assets/downloaded/card_slot/cardBack_blue1.png');
    this.load.image('enemy_die', 'asset_manifest/assets/downloaded/enemy_die/dieRed1.png');
    this.load.image('enemy_die_boss', 'asset_manifest/assets/downloaded/enemy_die_boss/dieRed_border6.png');
    this.load.image('intent_attack', 'asset_manifest/assets/downloaded/intent_attack/dieWhite1.png');
    this.load.image('intent_block', 'asset_manifest/assets/downloaded/intent_block/dieWhite_border1.png');
    this.load.image('intent_buff', 'asset_manifest/assets/downloaded/intent_buff/dieWhite_border3.png');
    this.load.image('player_energy', 'asset_manifest/assets/downloaded/player_energy/chipBlue.png');
    this.load.image('player_health', 'asset_manifest/assets/downloaded/player_health/chipRedWhite.png');
    this.load.image('reward_card_1', 'asset_manifest/assets/downloaded/reward_card_1/cardBack_green1.png');
    this.load.image('reward_card_2', 'asset_manifest/assets/downloaded/reward_card_2/cardBack_red2.png');
    this.load.image('reward_card_3', 'asset_manifest/assets/downloaded/reward_card_3/cardBack_blue2.png');
    this.load.audio('sfx_attack', 'asset_manifest/assets/downloaded/sfx_attack/dieThrow1.ogg');
    this.load.audio('sfx_block', 'asset_manifest/assets/downloaded/sfx_block/chipsCollide1.ogg');
    this.load.audio('sfx_card_play', 'asset_manifest/assets/downloaded/sfx_card_play/cardSlide1.ogg');
    this.load.audio('sfx_draw', 'asset_manifest/assets/downloaded/sfx_draw/cardSlide2.ogg');
    this.load.audio('sfx_enemy_hit', 'asset_manifest/assets/downloaded/sfx_enemy_hit/chipsCollide2.ogg');
    this.load.audio('sfx_heal', 'asset_manifest/assets/downloaded/sfx_heal/cardPlace1.ogg');
    this.load.audio('sfx_select', 'asset_manifest/assets/downloaded/sfx_select/dieShuffle1.ogg');
    this.load.audio('sfx_end_turn', 'asset_manifest/assets/downloaded/sfx_end_turn/confirmation_001.ogg');
    this.load.audio('sfx_lose', 'asset_manifest/assets/downloaded/sfx_lose/error_008.ogg');
    this.load.audio('sfx_win', 'asset_manifest/assets/downloaded/sfx_win/confirmation_004.ogg');
    this.load.image('hint_background_crypt', 'asset_manifest/assets/downloaded/hint_background_crypt/dannorder-crypt_of_dracula-cc0_0.png');
    this.load.image('hint_energy_icon', 'asset_manifest/assets/downloaded/hint_energy_icon/icon_repeat_outline.png');
  }

  create(data: unknown) {
    this.restartClicked = false;
    this.router = new SceneRouter(this);

    const { width, height } = this.scale;
    this.overlay = this.add
      .image(width / 2, height / 2, 'hint_background_crypt')
      .setDisplaySize(width, height);
    this.overlay.setTint(0x552222);
    this.overlay.setAlpha(0.9);

    this.add
      .text(width / 2, height * 0.35, 'YOU DIED', {
        fontFamily: 'Georgia, serif',
        fontSize: '56px',
        color: '#c0392b',
      })
      .setOrigin(0.5);

    let summary = 'The crypt claims another soul.';
    if (isValidRunState(data)) {
      summary = `You fell in battle ${data.battleIndex + 1} of ${data.totalBattles}.`;
    }
    this.add
      .text(width / 2, height * 0.5, summary, {
        fontFamily: 'Georgia, serif',
        fontSize: '22px',
        color: '#cfcfcf',
      })
      .setOrigin(0.5);

    const restart = this.add
      .text(width / 2, height * 0.68, '[ RETURN TO MENU ]', {
        fontFamily: 'Georgia, serif',
        fontSize: '26px',
        color: '#e8d5a3',
      })
      .setOrigin(0.5)
      .setInteractive({ useHandCursor: true });
    restart.on('pointerdown', () => this.restart());

    this.input.keyboard?.once('keydown-R', () => this.restart());

    if (this.cache.audio.exists('sfx_lose')) {
      this.sound.play('sfx_lose', { volume: 0.5 });
    }
  }

  update(time: number, _delta: number) {
    // Slow darkening pulse on the defeat overlay for a sombre, live feel.
    this.overlay.setAlpha(0.8 + 0.15 * Math.sin(time / 600));
  }

  private router!: SceneRouter;
  private restartClicked = false;
  private overlay!: Phaser.GameObjects.Image;

  constructor() {
    super('game_over');
  }

  

  

  private restart(): void {
    if (this.restartClicked) return;
    this.restartClicked = true;
    // Router clears stale HUD registry refs before starting the menu.
    this.router.goTo('main_menu');
  }

  
}