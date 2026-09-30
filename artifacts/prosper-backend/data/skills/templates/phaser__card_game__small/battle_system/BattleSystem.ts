import Phaser from 'phaser';
import { Card, CardDef, CARD_DEFS } from '../card_system/CardSystem';

export type IntentType = 'attack' | 'block' | 'heal' | 'buff';

export interface Enemy {
  id: string;
  health: number;
  maxHealth: number;
  intent: IntentType;
  intentValue: number;
  texture: string;
  isBoss: boolean;
}

export interface RewardChoice {
  card: CardDef;
  label: string;
}

export type TurnPhase = 'player_select' | 'enemy_turn' | 'reward' | 'victory' | 'defeat';

const RANK_NAME: Record<string, string> = { A: 'Ace', 5: 'Five', 10: 'Ten', K: 'King' };

export class BattleSystem {
  readonly scene: Phaser.Scene;
  readonly enemyTextures: string[];

  playerMaxHp = 50;
  playerHp = 50;
  playerBlock = 0;
  maxEnergy = 3;
  energy = 3;
  fightIndex = 0;
  totalFights = 4;
  phase: TurnPhase = 'player_select';
  enemy: Enemy | null = null;
  turnNumber = 0;
  defeatedEnemies = 0;
  playerWon = false;
  playerLost = false;

  private enemyPips = 1;
  private enemyBlock = 0;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
    this.enemyTextures = ['enemy_die'];
  }

  get isBossFight(): boolean {
    return this.fightIndex >= this.totalFights - 1;
  }

  startFight(): void {
    this.phase = 'player_select';
    this.energy = this.maxEnergy;
    this.playerBlock = 0;
    this.enemyBlock = 0;
    this.turnNumber = 0;
    this.enemyPips = this.isBossFight ? 2 : Math.min(1 + this.fightIndex, 6);

    const pips = this.enemyPips;
    const enemyHpByFight = [12, 18, 26, 22];    let health: number;
    if (this.isBossFight) {
      health = enemyHpByFight[3];
    } else {
      health = enemyHpByFight[Math.min(this.fightIndex, 2)];
    }

    this.enemy = {
      id: this.isBossFight ? 'boss' : `fight${this.fightIndex}`,
      health: health,
      maxHealth: health,
      intent: 'attack',
      intentValue: pips,
      texture: this.isBossFight ? 'enemy_die_boss' : 'enemy_die',
      isBoss: this.isBossFight,
    };
    // Roll the first intent immediately.
    this.rollIntent();
  }

  private rollIntent(): void {
    if (!this.enemy) return;
    const pips = this.enemyPips;
    // Enemy always attacks for normal fights (predictable threat); the boss
    // has mixed intents to showcase the intent display.
    const intent: IntentType = this.enemy.isBoss
      ? (['attack', 'attack', 'attack', 'attack', 'heal'][Math.floor(Math.random() * 5)] as IntentType)
      : 'attack';
    // Heal intent is small (<= 3) so fights can't be fully reset.
    const value = intent === 'attack' ? pips
      : intent === 'buff' ? 1
      : intent === 'heal' ? Math.min(3, Math.floor(Math.random() * 3) + 1)
      : 0;
    this.enemy.intent = intent;
    this.enemy.intentValue = value;
  }

  startPlayerTurn(): void {
    this.phase = 'player_select';
    this.energy = this.maxEnergy;
    this.playerBlock = 0;
    this.turnNumber += 1;
  }

  canPlayCard(card: Card): boolean {
    if (this.phase !== 'player_select') return false;
    return this.energy >= card.def.cost;
  }

  playCard(card: Card): { applied: boolean; damage?: number; isAttack: boolean } {
    if (!this.canPlayCard(card)) return { applied: false, isAttack: false };
    this.energy -= card.def.cost;
    const e = card.def;
    let damage = 0;
    let isAttack = false;

    switch (e.type) {
      case 'attack':
      case 'heavy_attack': {
        isAttack = true;
        damage = this.calculateAttackDamage(e);
        this.dealEnemyDamage(damage);
        break;
      }
      case 'heal': {
        const heal = e.value;
        this.playerHp = Math.min(this.playerMaxHp, this.playerHp + heal);
        break;
      }
      case 'block': {
        this.playerBlock += e.value;
        break;
      }
    }
    return { applied: true, damage, isAttack };
  }

  private calculateAttackDamage(card: CardDef): number {
    // Card value is already scaled by rank via cardValue(): ATK = 3 + rank/2.
    return card.value;
  }

  dealEnemyDamage(dmg: number): void {
    if (!this.enemy) return;
    const absorbed = Math.min(this.enemyBlock, dmg);
    this.enemyBlock = Math.max(0, this.enemyBlock - absorbed);
    this.enemy.health = Math.max(0, this.enemy.health - (dmg - absorbed));
  }

  endTurn(): void {
    if (this.phase !== 'player_select') return;
    this.phase = 'enemy_turn';
  }

  enemyAct(): { damage: number; intent: IntentType; value: number; blocked: boolean } {
    if (!this.enemy || this.phase !== 'enemy_turn') {
      return { damage: 0, intent: 'attack', value: 0, blocked: true };
    }
    const { intent, intentValue, isBoss } = this.enemy;
    let damage = 0;

    if (intent === 'attack') {
      const rawDamage = intentValue;
      damage = Math.max(0, rawDamage - this.playerBlock);
      this.playerBlock = Math.max(0, this.playerBlock - rawDamage);
      this.playerHp -= damage;
    } else if (intent === 'block') {
      // Boss gains block (reduces next player attack), not HP directly.
      this.enemyBlock = Math.min(8, this.enemyBlock + 4);
    } else if (intent === 'heal') {
      // Small heal, capped at max so the enemy never goes above full.
      this.enemy.health = Math.min(this.enemy.maxHealth, this.enemy.health + Math.min(2, intentValue));
    }

    if (this.enemy.health <= 0) {
      this.onEnemyDefeated();
      this.phase = 'reward';
    } else if (this.playerHp <= 0) {
      this.playerLost = true;
      this.phase = 'defeat';
    } else {
      // Roll a fresh intent for the next player turn so the enemy doesn't
      // repeat the same action every turn (which could stall fights).
      this.rollIntent();
    }

    return { damage, intent, value: intentValue, blocked: damage === 0 };
  }

  private onEnemyDefeated(): void {
    this.defeatedEnemies += 1;
    this.fightIndex += 1;
    if (this.fightIndex >= this.totalFights) {
      this.playerWon = true;
      this.phase = 'victory';
    }
  }

  generateRewards(n: number = 3): RewardChoice[] {
    const available = CARD_DEFS.filter(d => !this.isInStarterDeck(d.id));
    const choices: RewardChoice[] = [];
    const pool = [...available];
    for (let i = 0; i < n && pool.length > 0; i++) {
      const idx = Math.floor(Math.random() * pool.length);
      const card = pool.splice(idx, 1)[0];
      const rankName = RANK_NAME[card.rank] || card.rank;
      choices.push({ card, label: `${rankName} of ${card.suit}` });
    }
    return choices;
  }

  private isInStarterDeck(_id: string): boolean {
    return false;
  }

  getFightProgress(): { fight: number; total: number } {
    return { fight: this.fightIndex + 1, total: this.totalFights };
  }

  getPlayerStatus(): { hp: number; maxHp: number; block: number; energy: number; maxEnergy: number } {
    return { hp: this.playerHp, maxHp: this.playerMaxHp, block: this.playerBlock, energy: this.energy, maxEnergy: this.maxEnergy };
  }

  getEnemyStatus(): { enemy: Enemy | null } {
    return { enemy: this.enemy };
  }
}
