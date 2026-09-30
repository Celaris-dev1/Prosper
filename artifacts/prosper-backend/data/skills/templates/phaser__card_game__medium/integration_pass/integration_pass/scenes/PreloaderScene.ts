import Phaser from 'phaser';

export class PreloaderScene extends Phaser.Scene {
  constructor() {
    super('preloader');
  }

  preload() {
    const { width, height } = this.scale;
    const bar = this.add.rectangle(width / 2 - 150, height / 2, 4, 16, 0x7cfc00).setOrigin(0, 0.5);
    this.add.rectangle(width / 2, height / 2, 304, 20).setStrokeStyle(2, 0xffffff);
    this.load.on('progress', (p: number) => { bar.width = 4 + 296 * p; });
    this.load.on('loaderror', (f: any) => console.warn('[preloader] missing asset', f && f.key));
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

  create() {
    this.scene.start('main_menu');
  }

  update() {}
}
