import Phaser from 'phaser';
import type { RunStateData } from './MenuScene';

/**
 * Contract the battle scene expects from an injected battle controller
 * (integration_pass wires combat_logic/card_engine into this). If no
 * controller is provided, the scene runs a self-contained skirmish so the
 * scene graph still functions.
 */
export interface BattleController {
  startBattle(run: RunStateData): void;
  playCard(index: number): { applied: boolean; message: string };
  endTurn(): { playerHp: number; enemyHp: number; message: string; ended: 'none' | 'win' | 'lose' };
  getHand(): string[];
  getEnergy(): number;
  getPlayerHp(): number;
  getEnemyHp(): number;
  getEnemyMaxHp(): number;
  getIntent(): { kind: 'attack' | 'block' | 'buff'; value: number };
}

interface InternalBattle {
  hp: number;
  maxHp: number;
  enemyHp: number;
  enemyMaxHp: number;
  energy: number;
  hand: string[];
  intent: { kind: 'attack' | 'block' | 'buff'; value: number };
  turn: number;
  rng: Phaser.Math.RandomDataGenerator;
}

class SkirmishBattle implements BattleController {
  private st: InternalBattle;

  constructor(run: RunStateData) {
    const rng = new Phaser.Math.RandomDataGenerator([String(run.seed + run.battleIndex)]);
    this.st = {
      hp: run.playerHp, maxHp: run.maxHp,
      enemyHp: 30 + run.battleIndex * 10, enemyMaxHp: 30 + run.battleIndex * 10,
      energy: 3, hand: [], intent: { kind: 'attack', value: 6 },
      turn: 0, rng,
    } as InternalBattle;
    this.st.hand = this.drawHand();
    this.rollIntent();
  }

  private drawHand(): string[] {
    const pool = ['strike', 'strike', 'block', 'heal'];
    return Array.from({ length: 5 }, () => pool[Math.floor(this.st.rng.frac() * pool.length)]);
  }

  private rollIntent(): void {
    const r = this.st.rng.frac();
    if (r < 0.6) this.st.intent = { kind: 'attack', value: 5 + this.st.turn * 2 };
    else if (r < 0.85) this.st.intent = { kind: 'block', value: 6 };
    else this.st.intent = { kind: 'buff', value: 3 };
  }

  startBattle(_run: RunStateData): void { /* state initialized in constructor */ }

  getHand(): string[] { return this.st.hand; }
  getEnergy(): number { return this.st.energy; }
  getPlayerHp(): number { return this.st.hp; }
  getEnemyHp(): number { return this.st.enemyHp; }
  getEnemyMaxHp(): number { return this.st.enemyMaxHp; }
  getIntent() { return this.st.intent; }

  playCard(index: number): { applied: boolean; message: string } {
    if (index < 0 || index >= this.st.hand.length) {
      return { applied: false, message: 'Invalid card.' };
    }
    if (this.st.energy <= 0) {
      return { applied: false, message: 'Not enough energy.' };
    }
    const card = this.st.hand[index];
    this.st.hand.splice(index, 1);
    this.st.energy -= 1;
    if (card === 'strike') {
      this.st.enemyHp = Math.max(0, this.st.enemyHp - 6);
      return { applied: true, message: 'Strike for 6!' };
    }
    if (card === 'block') {
      return { applied: true, message: 'You brace (block 5).' };
    }
    if (card === 'heal') {
      this.st.hp = Math.min(this.st.maxHp, this.st.hp + 4);
      return { applied: true, message: 'Heal 4.' };
    }
    return { applied: false, message: 'Unknown card.' };
  }

  endTurn(): { playerHp: number; enemyHp: number; message: string; ended: 'none' | 'win' | 'lose' } {
    if (this.st.intent.kind === 'attack') {
      this.st.hp = Math.max(0, this.st.hp - this.st.intent.value);
    }
    if (this.st.enemyHp <= 0) {
      return { playerHp: this.st.hp, enemyHp: 0, message: 'Enemy defeated!', ended: 'win' };
    }
    if (this.st.hp <= 0) {
      return { playerHp: 0, enemyHp: this.st.enemyHp, message: 'You fall...', ended: 'lose' };
    }
    this.st.turn += 1;
    this.st.energy = 3;
    this.st.hand = this.drawHand();
    this.rollIntent();
    return { playerHp: this.st.hp, enemyHp: this.st.enemyHp, message: 'Enemy turn resolved.', ended: 'none' };
  }
}

/**
 * Battle scene registered under the declared key 'battle_field'. On a win it
 * routes to the reward/deck-builder scene ('deck_builder'); on a loss it
 * routes to 'game_over'.
 */
export class BattleScene extends Phaser.Scene {  preload() {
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
    const { width, height } = this.scale;

    this.hpText = this.add.text(20, 20, '', { fontFamily: 'Arial', fontSize: '20px', color: '#ff8888' });
    this.enemyText = this.add.text(width - 220, 20, '', { fontFamily: 'Arial', fontSize: '20px', color: '#88ff88' });
    this.energyText = this.add.text(width / 2, 20, '', { fontFamily: 'Arial', fontSize: '20px', color: '#ffee88' }).setOrigin(0.5, 0);
    this.logText = this.add.text(width / 2, height - 40, '', { fontFamily: 'Arial', fontSize: '18px', color: '#cccccc' }).setOrigin(0.5);

    this.handContainer = this.add.container(0, 0);

    const endTurnBtn = this.add.text(width - 120, height / 2, 'End Turn', {
      fontFamily: 'Arial', fontSize: '22px', color: '#aaaaff',
    }).setOrigin(0.5).setInteractive({ useHandCursor: true });

    endTurnBtn.on('pointerover', () => endTurnBtn.setColor('#ffffff'));
    endTurnBtn.on('pointerout', () => endTurnBtn.setColor('#aaaaff'));
    endTurnBtn.on('pointerdown', () => this.endTurn());

    this.refresh();
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  private run!: RunStateData;
  private ctrl!: BattleController;
  private hpText!: Phaser.GameObjects.Text;
  private enemyText!: Phaser.GameObjects.Text;
  private energyText!: Phaser.GameObjects.Text;
  private logText!: Phaser.GameObjects.Text;
  private handContainer!: Phaser.GameObjects.Container;
  private lockInput = false;

  constructor() {
    super({ key: 'battle_field' });
  }

  init(data: { run?: RunStateData; controller?: BattleController }): void {
    this.run = data?.run ?? {
      seed: 1234,
      battleIndex: 0,
      playerHp: 50,
      maxHp: 50,
      deck: ['strike', 'strike', 'block', 'heal'],
    };
    this.ctrl = data?.controller ?? new SkirmishBattle(this.run);
    this.ctrl.startBattle(this.run);
    this.lockInput = false;
  }

  

  private refresh(message?: string): void {
    this.hpText.setText(`HP: ${this.ctrl.getPlayerHp()}`);
    this.enemyText.setText(`Enemy: ${this.ctrl.getEnemyHp()} / ${this.ctrl.getEnemyMaxHp()}`);
    this.energyText.setText(`Energy: ${this.ctrl.getEnergy()}`);
    const intent = this.ctrl.getIntent();
    this.logText.setText(message ?? `Intent: ${intent.kind} ${intent.value}`);

    this.handContainer.removeAll(true);
    const hand = this.ctrl.getHand();
    const { width, height } = this.scale;
    hand.forEach((card, i) => {
      const x = width / 2 - (hand.length - 1) * 40 + i * 80;
      const label = this.add.text(x, height - 110, card, {
        fontFamily: 'Arial', fontSize: '18px', color: '#ffffff',
        backgroundColor: '#333366', padding: { x: 8, y: 6 },
      }).setOrigin(0.5).setInteractive({ useHandCursor: true });
      label.on('pointerdown', () => this.playCard(i));
      this.handContainer.add(label);
    });
  }

  private playCard(index: number): void {
    if (this.lockInput) return;
    const res = this.ctrl.playCard(index);
    this.refresh(res.message);
  }

  private endTurn(): void {
    if (this.lockInput) return;
    this.lockInput = true;
    const res = this.ctrl.endTurn();
    this.refresh(res.message);

    if (res.ended === 'win') {
      this.time.delayedCall(400, () => {
        this.run.playerHp = res.playerHp;
        this.scene.start('deck_builder', { run: this.run });
      });
      return;
    }
    if (res.ended === 'lose') {
      this.time.delayedCall(400, () => {
        this.scene.start('game_over', { run: this.run });
      });
      return;
    }
    this.lockInput = false;
  }
}