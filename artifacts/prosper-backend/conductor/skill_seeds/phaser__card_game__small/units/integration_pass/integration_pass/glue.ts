import Phaser from 'phaser';
import { CardSystem, BattleSystem, HudUiSystem } from './systems';
import type { GameContext } from './scenes/GameScene';

let ENEMY_TURN_DELAY = 1200;

interface Run {
  card: CardSystem;
  battle: BattleSystem;
  hud: HudUiSystem;
  hand: ReturnType<CardSystem['draw']>;
  lastHandTextures: string[];
  enemyTurnRemaining: number;
  rewardChoices: ReturnType<BattleSystem['generateRewards']>;
  awaitingReward: boolean;
  hasPlayedThisTurn: boolean;
  enemyDefeated: boolean;
}

const runs = new WeakMap<GameContext, Run>();

function sfx(scene: Phaser.Scene, key: string, volume = 0.25): void {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}

function readBest(): number {
  try { return Number(localStorage.getItem('blade_deck_best')) || 0; } catch { return 0; }
}
function saveBest(score: number): void {
  try { if (score > readBest()) localStorage.setItem('blade_deck_best', String(score)); } catch {}
}

export async function setup(ctx: GameContext): Promise<void> {
  const { scene, width, height } = ctx;
  scene.physics.world.setBounds(0, 0, width, height);
  scene.cameras.main.setBackgroundColor('#0a1a0a');

  const card: CardSystem = ctx.sys.cardSystem ?? new CardSystem(scene);
  const battle: BattleSystem = ctx.sys.battleSystem ?? new BattleSystem(scene);
  const hud: HudUiSystem = ctx.sys.hudUiSystem ?? new HudUiSystem(scene);
  ctx.state.score = 0;
  ctx.state.fight = 0;

  hud.build(width, height);
  hud.onCardClick((index: number) => tryPlayCard(ctx, index));
  hud.onEndTurn(() => tryEndTurn(ctx));
  hud.onReward((index: number) => selectReward(ctx, index));

  const keys = scene.input.keyboard;
  const keyE = keys?.addKey('E');
  const keyEnter = keys?.addKey('ENTER');
  keys?.on('keydown-ONE', () => tryPlayCard(ctx, 0));
  keys?.on('keydown-TWO', () => tryPlayCard(ctx, 1));
  keys?.on('keydown-THREE', () => tryPlayCard(ctx, 2));
  keys?.on('keydown-FOUR', () => tryPlayCard(ctx, 3));
  keys?.on('keydown-FIVE', () => tryPlayCard(ctx, 4));
  keyE?.on('down', () => tryEndTurn(ctx));
  keyEnter?.on('down', () => tryEndTurn(ctx));
  keys?.on('keydown-SPACE', () => tryEndTurn(ctx));

  const run: Run = {
    card, battle, hud,
    hand: [],
    lastHandTextures: [],
    enemyTurnRemaining: 0,
    rewardChoices: [],
    awaitingReward: false,
    hasPlayedThisTurn: false,
    enemyDefeated: false,
  };
  runs.set(ctx, run);

  startFight(ctx);
}

function startFight(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run) return;
  const { battle, card, hud } = run;
  battle.startFight();
  card.discardPile.push(...run.hand.splice(0));
  card.discardPile.push(...card.drawPile.splice(0));
  card.shuffle();
  run.hand = card.draw(5);
  run.lastHandTextures = run.hand.map(c => c.def.texture);
   run.hasPlayedThisTurn = false;
   run.enemyTurnRemaining = 0;
   run.awaitingReward = false;
   run.enemyDefeated = false;
   hud.showEndTurn();
  hud.setEndTurnActive(true);
  hud.showHand(run.hand);
  hud.updatePiles(card.drawPile.length, card.discardPile.length);
  hud.showEnemyDisplay();
  if (battle.enemy) {
    hud.showEnemy(battle.enemy);
    hud.showEnemyHp(battle.enemy);
    hud.showIntent(battle.enemy.intent, battle.enemy.intentValue);
  }
  hud.showPhaseBanner('YOUR TURN');
  refreshHud(ctx);
  sfx(ctx.scene, 'sfx_select', 0.3);
}

function refreshHud(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run) return;
  const st = run.battle.getPlayerStatus();
  const fp = run.battle.getFightProgress();
  run.hud.updateStats(
    st.hp, st.maxHp, st.block, st.energy, st.maxEnergy,
    fp.fight, fp.total, run.battle.turnNumber,
  );
}

function tryPlayCard(ctx: GameContext, index: number): void {
  const run = runs.get(ctx);
  if (!run || run.awaitingReward || run.enemyTurnRemaining > 0) return;
  if (run.battle.phase !== 'player_select') return;
  const card = run.hand[index];
  if (!card) return;
  if (!run.battle.canPlayCard(card)) {
    sfx(ctx.scene, 'sfx_lose', 0.2);
    return;
  }
  const result = run.battle.playCard(card);
  if (!result.applied) return;
  run.hasPlayedThisTurn = true;
  sfx(ctx.scene, 'sfx_card_play', 0.3);
  run.hand.splice(index, 1);
  run.hud.showHand(run.hand);
  run.hud.updatePiles(run.card.drawPile.length, run.card.discardPile.length);
  refreshHud(ctx);

  if (result.isAttack && result.damage) {
    sfx(ctx.scene, 'sfx_attack', 0.25);
    const { width, height } = ctx;
    run.hud.showDamage(width / 2, height * 0.42, result.damage, false);
  }
  if (result.isAttack) {
    run.hud.showEnemyHp(run.battle.enemy!);
    if (run.battle.enemy!.health <= 0) {
      defeatEnemy(ctx);
    }
  } else if (card.def.type === 'heal') {
    sfx(ctx.scene, 'sfx_heal', 0.2);
  } else if (card.def.type === 'block') {
    sfx(ctx.scene, 'sfx_block', 0.2);
  }
}

function defeatEnemy(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run || !run.battle.enemy) return;
  const enemy = run.battle.enemy;
  const { width, height } = ctx;
  run.hud.showPhaseBanner(enemy.isBoss ? 'BOSS DEFEATED!' : 'ENEMY DEFEATED!');
  sfx(ctx.scene, 'sfx_win', 0.4);
  // onEnemyDefeated (called by enemyAct) already advanced fightIndex when the
  // enemy died during the enemy's turn. Only advance here when the enemy died
  // during the player's turn (via card play).
  if (!run.enemyDefeated) {
    run.battle.fightIndex += 1;
    run.battle.defeatedEnemies += 1;
    run.enemyDefeated = true;
  }
  if (run.battle.fightIndex >= run.battle.totalFights || run.battle.playerWon) {
    ctx.state.score = run.battle.fightIndex;
    saveBest(ctx.state.score);
    ctx.gameOver({ score: ctx.state.score, won: true, message: 'Sector Clear!' });
    return;
  }
  ctx.state.score = run.battle.fightIndex;
  run.awaitingReward = true;
  run.rewardChoices = run.battle.generateRewards(3);
  run.hud.hideHand();
  run.hud.hideEndTurn();
  run.hud.showPhaseBanner('REWARD: Choose a card', '#7fd8ff');
  run.hud.showRewards(run.rewardChoices.map(r => ({ card: { texture: r.card.texture, suit: r.card.suit }, label: r.label })));
}

function selectReward(ctx: GameContext, index: number): void {
  const run = runs.get(ctx);
  if (!run || !run.awaitingReward) return;
  const choice = run.rewardChoices[index];
  if (!choice) return;
  sfx(ctx.scene, 'sfx_select', 0.3);
  run.card.addToDeck(choice.card);
  run.hud.hideRewards();
  run.hud.hidePhaseBanner();
  ctx.state.score = run.battle.fightIndex;
  startFight(ctx);
}

function tryEndTurn(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run || run.awaitingReward || run.enemyTurnRemaining > 0) return;
  if (run.battle.phase !== 'player_select') return;
  run.battle.endTurn();
  run.enemyTurnRemaining = ENEMY_TURN_DELAY;
  run.hud.setEndTurnActive(false);
  run.hud.showPhaseBanner('ENEMY TURN', '#ff8a8a');
  sfx(ctx.scene, 'sfx_end_turn', 0.3);
  run.hud.hideHand();
}

export function tick(ctx: GameContext, time: number, delta: number): void {
  const run = runs.get(ctx);
  if (!run) return;
  const { battle, hud } = run;

  if (run.enemyTurnRemaining > 0) {
    run.enemyTurnRemaining -= delta;
    if (run.enemyTurnRemaining <= 0) {
      run.enemyTurnRemaining = 0;
      enemyTakeTurn(ctx);
    }
  }
}

function enemyTakeTurn(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run || !run.battle.enemy) return;
  const result = run.battle.enemyAct();
  const { width, height } = ctx;

  if (result.intent === 'attack' && result.damage > 0) {
    sfx(ctx.scene, 'sfx_enemy_hit', 0.25);
    run.hud.showPlayerDamage(width / 2 - 40, height * 0.5, result.damage);
    run.hud.showPhaseBanner(`ENEMY ATTACKS FOR ${result.damage}!`, '#ff8a8a');
  } else if (result.intent === 'attack' && result.blocked) {
    sfx(ctx.scene, 'sfx_block', 0.15);
    run.hud.showPhaseBanner('BLOCKED!', '#7fd8ff');
  } else if (result.intent === 'block') {
    sfx(ctx.scene, 'sfx_block', 0.2);
    run.hud.showPhaseBanner('ENEMY GAINS BLOCK', '#7fd8ff');
  } else if (result.intent === 'buff') {
    sfx(ctx.scene, 'sfx_enemy_hit', 0.2);
    run.hud.showPhaseBanner('ENEMY GROWS STRONGER', '#ff8a8a');
  }

  refreshHud(ctx);

  if (run.battle.phase === 'defeat') {
    run.hud.showPhaseBanner('DEFEAT!');
    saveBest(ctx.state.score);
    sfx(ctx.scene, 'sfx_lose', 0.5);
    ctx.scene.time.delayedCall(1200, () => {
      ctx.gameOver({ score: ctx.state.score, won: false, message: 'Defeated!' });
    });
  } else if (run.battle.phase === 'reward' || run.battle.phase === 'victory') {
    if (run.battle.playerWon) {
      ctx.state.score = run.battle.fightIndex;
      ctx.gameOver({ score: ctx.state.score, won: true, message: 'Sector Clear!' });
    } else {
      run.enemyDefeated = true; // enemyAct already advanced fightIndex
      defeatEnemy(ctx);
    }
  } else {
    battleTurnStart(ctx);
  }
}

function battleTurnStart(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run) return;
  const { battle, card, hud } = run;
  battle.startPlayerTurn();
  card.discardPile.push(...run.hand.splice(0));
  run.hand = card.draw(5);
  run.lastHandTextures = run.hand.map(c => c.def.texture);
   run.hasPlayedThisTurn = false;
   run.awaitingReward = false;
   run.enemyDefeated = false;
   hud.showEndTurn();
  hud.setEndTurnActive(true);
  hud.showHand(run.hand);
  hud.updatePiles(card.drawPile.length, card.discardPile.length);
  if (battle.enemy) {
    hud.showEnemy(battle.enemy);
    hud.showEnemyHp(battle.enemy);
    hud.showIntent(battle.enemy.intent, battle.enemy.intentValue);
  }
  hud.showPhaseBanner('YOUR TURN');
  refreshHud(ctx);
  sfx(ctx.scene, 'sfx_draw', 0.2);
}

export function teardown(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run) return;
  try { run.hud.destroy(); } catch {}
  runs.delete(ctx);
}

/** Knobs from asset_manifest/config.json (called by the preloader before the first scene; see skill_seeds/add_knobs.py). */
export function applyKnobs(c: Record<string, any>): void {
  const n = (v: any, lo: number, hi: number, d: number) => (typeof v === 'number' && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d);
  ENEMY_TURN_DELAY = Math.round(n(c.enemyTurnDelay, 200, 3000, ENEMY_TURN_DELAY));
}
