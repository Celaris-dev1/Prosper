import Phaser from 'phaser';
import { FeedbackBus } from './systems';
import type { GameContext } from './scenes/GameScene';

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------
const ENERGY_PER_TURN = 3;
const DRAW_PER_TURN = 5;
const PLAYER_MAX_HP = 60;
const ENEMY_TURN_DELAY = 1100;

type CardKind = 'attack' | 'block' | 'heal' | 'strength';
type IntentKind = 'attack' | 'block' | 'buff';
type Phase = 'player_select' | 'enemy_turn' | 'reward' | 'victory' | 'defeat';

interface CardDef {
  id: string;
  name: string;
  kind: CardKind;
  cost: number;
  value: number;
  texture: string;
  description: string;
}

const CATALOG: Record<string, CardDef> = {
  strike: { id: 'strike', name: 'Strike', kind: 'attack', cost: 1, value: 6, texture: 'card_spade_a', description: 'Deal 6 damage.' },
  heavy_strike: { id: 'heavy_strike', name: 'Heavy Strike', kind: 'attack', cost: 2, value: 11, texture: 'card_spade_10', description: 'Deal 11 damage.' },
  jab: { id: 'jab', name: 'Quick Jab', kind: 'attack', cost: 0, value: 4, texture: 'card_spade_5', description: 'Deal 4 damage.' },
  bash: { id: 'bash', name: 'Crypt Bash', kind: 'attack', cost: 2, value: 9, texture: 'card_spade_k', description: 'Deal 9 damage.' },
  block: { id: 'block', name: 'Block', kind: 'block', cost: 1, value: 6, texture: 'card_club_5', description: 'Gain 6 block.' },
  wall: { id: 'wall', name: 'Bone Wall', kind: 'block', cost: 2, value: 11, texture: 'card_club_10', description: 'Gain 11 block.' },
  guard: { id: 'guard', name: 'Guard', kind: 'block', cost: 0, value: 4, texture: 'card_club_a', description: 'Gain 4 block.' },
  mend: { id: 'mend', name: 'Mend', kind: 'heal', cost: 1, value: 5, texture: 'card_heart_a', description: 'Heal 5 HP.' },
  heal_big: { id: 'heal_big', name: 'Dark Prayer', kind: 'heal', cost: 2, value: 10, texture: 'card_heart_10', description: 'Heal 10 HP.' },
  fury: { id: 'fury', name: 'Fury', kind: 'strength', cost: 1, value: 2, texture: 'card_diamond_k', description: 'Gain 2 strength.' },
};

const STARTING_DECK: string[] = [
  'strike', 'strike', 'strike', 'strike',
  'block', 'block', 'block',
  'guard', 'mend', 'heavy_strike',
];

const REWARD_POOL: string[] = [
  'strike', 'heavy_strike', 'jab', 'bash', 'block', 'wall', 'guard', 'mend', 'heal_big', 'fury',
];

interface EnemyDef {
  id: string;
  name: string;
  maxHp: number;
  texture: string;
  isBoss: boolean;
  pattern: { kind: IntentKind; value: number }[];
}

const ENEMIES: EnemyDef[] = [
  { id: 'crypt_rat', name: 'Crypt Rat', maxHp: 24, texture: 'enemy_die', isBoss: false,
    pattern: [{ kind: 'attack', value: 6 }, { kind: 'attack', value: 6 }, { kind: 'block', value: 5 }] },
  { id: 'bone_soldier', name: 'Bone Soldier', maxHp: 34, texture: 'enemy_die', isBoss: false,
    pattern: [{ kind: 'attack', value: 8 }, { kind: 'block', value: 6 }, { kind: 'attack', value: 10 }] },
  { id: 'ghoul', name: 'Grave Ghoul', maxHp: 42, texture: 'enemy_die', isBoss: false,
    pattern: [{ kind: 'attack', value: 7 }, { kind: 'buff', value: 2 }, { kind: 'attack', value: 9 }] },
  { id: 'wraith', name: 'Crypt Wraith', maxHp: 50, texture: 'enemy_die', isBoss: false,
    pattern: [{ kind: 'block', value: 8 }, { kind: 'attack', value: 11 }, { kind: 'attack', value: 11 }] },
  { id: 'crypt_horror', name: 'The Grave Hand', maxHp: 90, texture: 'enemy_die_boss', isBoss: true,
    pattern: [{ kind: 'attack', value: 9 }, { kind: 'buff', value: 2 }, { kind: 'attack', value: 12 }, { kind: 'block', value: 10 }] },
];

// ---------------------------------------------------------------------------
// Glue state
// ---------------------------------------------------------------------------
interface HandCard { def: CardDef; }

interface CardView {
  root: Phaser.GameObjects.Container;
  face: Phaser.GameObjects.Image;
  card: CardDef;
  setEnabled: (energy: number, isTurn: boolean) => void;
}

interface G {
  scene: Phaser.Scene;
  bus: FeedbackBus;
  width: number;
  height: number;
  player: Phaser.Physics.Arcade.Sprite;
  enemy: Phaser.GameObjects.Image | null;
  enemyBaseY: number;
  enemyName: string;
  enemyId: string;
  enemyIsBoss: boolean;
  cursors: Phaser.Types.Input.Keyboard.CursorKeys;
  wasd: Record<string, Phaser.Input.Keyboard.Key>;
  hp: number;
  maxHp: number;
  block: number;
  energy: number;
  strength: number;
  enemyHp: number;
  enemyMaxHp: number;
  enemyBlock: number;
  enemyStrength: number;
  pattern: { kind: IntentKind; value: number }[];
  patternIdx: number;
  drawPile: string[];
  discardPile: string[];
  hand: HandCard[];
  handViews: CardView[];
  rewardViews: CardView[];
  rewardSkip: Phaser.GameObjects.Text | null;
  fight: number;
  totalFights: number;
  phase: Phase;
  turn: number;
  enemyTimer: number;
  score: number;
  banner: Phaser.GameObjects.Text | null;
  endTurnBtn: Phaser.GameObjects.Container | null;
  specFactory: ((fightIndex: number, isBoss: boolean) => Record<string, unknown> | null) | null;
  shutdown: boolean;
  playerInfo: Record<string, unknown>;
  battleInfo: Record<string, unknown>;
  enemyInfo: Record<string, unknown>;
  deckInfo: Record<string, unknown>;
  hudInfo: Record<string, unknown>;
}

interface HostApi {
  provide: (caps: Record<string, unknown>) => void;
  emit: (event: string, ...args: unknown[]) => void;
}

const runs = new WeakMap<GameContext, G>();

/** provide() stores values, not bindings, so the live capabilities are pushed again on every state change. */
let liveCaps: (() => Record<string, unknown>) | null = null;

function host(ctx: GameContext): HostApi | null {
  const h = (ctx as unknown as { host?: HostApi }).host;
  return h && typeof h.provide === 'function' && typeof h.emit === 'function' ? h : null;
}

function emit(g: G, ctx: GameContext, event: string, ...args: unknown[]): void {
  const h = host(ctx);
  if (h) h.emit(event, ...args);
}

function shuffle<T>(arr: T[]): T[] {
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    const t = arr[i]; arr[i] = arr[j]; arr[j] = t;
  }
  return arr;
}

// ---------------------------------------------------------------------------
// Add-on options
// ---------------------------------------------------------------------------
/** The passive relics the design calls for: +1 energy on turn 1, a heal after
 *  each fight, and +3 damage on the first attack of every turn. */
const RELIC_IDS = ['energy_turn1', 'heal_after_fight', 'first_attack_bonus'];

/** The generated add-on list hands `relics` an empty option set, which leaves it
 *  with no relics at all (it then reports "no relics loaded" and its passive
 *  bonuses never fire). Fill in the option every other generation already
 *  carries, before the runner installs the add-ons. */
function configureAddons(scene: Phaser.Scene): void {
  const runner = (scene as unknown as {
    addons?: { entries?: Array<{ mod?: { id?: string }; opts?: Record<string, unknown> }> };
  }).addons;
  const entries = runner && runner.entries;
  if (!Array.isArray(entries)) return;
  for (const e of entries) {
    if (!e || !e.opts || !e.mod || e.mod.id !== 'relics') continue;
    if (!Array.isArray(e.opts.relics) || e.opts.relics.length === 0) e.opts.relics = RELIC_IDS.slice();
    if (!(Number(e.opts.maxRelics) > 0)) e.opts.maxRelics = RELIC_IDS.length;
  }
}

// ---------------------------------------------------------------------------
// setup — runs once in GameScene.create()
// ---------------------------------------------------------------------------
export async function setup(ctx: GameContext): Promise<void> {
  const scene = ctx.scene;
  const width = ctx.width;
  const height = ctx.height;
  const sys = ctx.sys;

  // Runs before the host installs the add-ons.
  configureAddons(scene);

  scene.physics.world.setBounds(0, 0, width, height);
  scene.cameras.main.setBounds(0, 0, width, height);
  scene.cameras.main.setBackgroundColor('#120a14');

  const bg = scene.add.image(width / 2, height / 2, 'background');
  const bgScale = Math.max(width / bg.width, height / bg.height);
  bg.setScale(bgScale).setAlpha(0.35).setDepth(-10);

  const bus = new FeedbackBus(scene, sys.audioManager, false);

  const player = scene.physics.add.sprite(width * 0.22, height * 0.52, 'player_health');
  player.setCollideWorldBounds(true);
  player.setDepth(5);
  player.setScale(1.2);

  const g: G = {
    scene, bus, width, height, player,
    enemy: null, enemyBaseY: height * 0.42, enemyName: '', enemyId: '', enemyIsBoss: false,
    cursors: scene.input.keyboard!.createCursorKeys(),
    wasd: scene.input.keyboard!.addKeys('W,A,S,D') as Record<string, Phaser.Input.Keyboard.Key>,
    hp: PLAYER_MAX_HP, maxHp: PLAYER_MAX_HP, block: 0, energy: ENERGY_PER_TURN, strength: 0,
    enemyHp: 0, enemyMaxHp: 1, enemyBlock: 0, enemyStrength: 0,
    pattern: [], patternIdx: 0,
    drawPile: shuffle(STARTING_DECK.slice()), discardPile: [],
    hand: [], handViews: [], rewardViews: [], rewardSkip: null,
    fight: 1, totalFights: ENEMIES.length,
    phase: 'player_select', turn: 1, enemyTimer: 0, score: 0,
    banner: null, endTurnBtn: null, specFactory: null, shutdown: false,
    playerInfo: {}, battleInfo: {}, enemyInfo: {}, deckInfo: {}, hudInfo: {},
  };
  runs.set(ctx, g);
  bindCtx(g, ctx);

  // HUD
  sys.statBars.build(width, height);
  sys.statBars.buildEnemyBar(width * 0.72, height * 0.26);
  sys.pileCounters.build(width, height);
  sys.intentIcon.build(width * 0.72, height * 0.26 - 78);

  // End turn button
  const btnRoot = scene.add.container(width - 90, height - 60);
  const btnFace = scene.add.image(0, 0, 'card_slot').setScale(0.55, 0.28).setTint(0x3a5a3a);
  const btnText = scene.add.text(0, 0, 'END TURN\n[E]', { fontFamily: 'monospace', fontSize: '14px', color: '#ffffff', align: 'center' }).setOrigin(0.5);
  btnRoot.add([btnFace, btnText]);
  btnRoot.setSize(120, 48).setInteractive({ useHandCursor: true }).setDepth(20);
  btnRoot.on('pointerdown', () => endPlayerTurn(g, ctx));
  g.endTurnBtn = btnRoot;

  // Keyboard
  const keys = scene.input.keyboard;
  keys?.on('keydown-ONE', () => tryPlayCard(g, ctx, 0));
  keys?.on('keydown-TWO', () => tryPlayCard(g, ctx, 1));
  keys?.on('keydown-THREE', () => tryPlayCard(g, ctx, 2));
  keys?.on('keydown-FOUR', () => tryPlayCard(g, ctx, 3));
  keys?.on('keydown-FIVE', () => tryPlayCard(g, ctx, 4));
  keys?.on('keydown-E', () => endPlayerTurn(g, ctx));
  keys?.on('keydown-SPACE', () => endPlayerTurn(g, ctx));

  // Unlock audio on first gesture
  scene.input.once('pointerdown', () => sys.audioManager.unlock());
  scene.input.keyboard?.once('keydown', () => sys.audioManager.unlock());

  // Cleanup on scene shutdown (own objects only — sibling managers clean themselves)
  scene.events.once('shutdown', () => {
    g.shutdown = true;
    g.handViews.forEach(v => { try { v.root.destroy(); } catch {} });
    g.rewardViews.forEach(v => { try { v.root.destroy(); } catch {} });
    g.handViews = [];
    g.rewardViews = [];
    g.banner = null;
    g.endTurnBtn = null;
    g.enemy = null;
  });

  provideHostCaps(g, ctx);
  startFight(g, ctx, 1);
}

// ---------------------------------------------------------------------------
// Host capability wiring
// ---------------------------------------------------------------------------
function provideHostCaps(g: G, ctx: GameContext): void {
  const h = host(ctx);
  if (!h) return;

  // The installed add-ons read the player's live numbers through CALLS
  // (player.hp(), player.energy()); expose them as accessors so they never
  // go stale between turns, and keep the documented getHp()/getMaxHp() too.
  g.playerInfo = {
    get hp() { return g.hp; },
    get maxHp() { return g.maxHp; },
    get block() { return g.block; },
    get energy() { return g.energy; },
    get maxEnergy() { return ENERGY_PER_TURN; },
    hp: () => g.hp,
    maxHp: () => g.maxHp,
    block: () => g.block,
    energy: () => g.energy,
    maxEnergy: () => ENERGY_PER_TURN,
    getHp: () => g.hp,
    getMaxHp: () => g.maxHp,
  };
  g.enemyInfo = {
    id: g.enemyId, health: g.enemyHp, maxHealth: g.enemyMaxHp,
    intent: 'attack', intentValue: 0, texture: 'enemy_die', isBoss: false, pips: 0,
  };
  g.battleInfo = {
    fight: g.fight, totalFights: g.totalFights, phase: g.phase,
    enemy: g.enemyInfo, turnNumber: g.turn,
  };
  g.deckInfo = {
    size: g.drawPile.length + g.discardPile.length,
    drawPile: g.drawPile.length, discardPile: g.discardPile.length,
    addToDeck: (cardDef: { id?: string }) => {
      const id = cardDef && typeof cardDef.id === 'string' && CATALOG[cardDef.id] ? cardDef.id : 'strike';
      g.discardPile.push(id);
    },
    shuffle: () => { shuffle(g.drawPile); },
  };
  g.hudInfo = {
    showEnemyHp: () => refresh(g),
    showIntent: (kind: IntentKind, value: number) => ctx.sys.intentIcon.setIntent(kind, value),
    // Add-ons pass the colour as either a CSS string or a 0xRRGGBB number.
    showPhaseBanner: (text: string, color?: string | number) =>
      showBanner(g, text, typeof color === 'string' ? color : (typeof color === 'number' ? '#' + color.toString(16).padStart(6, '0') : '#ffffff')),
    hidePhaseBanner: () => hideBanner(g),
    updateStats: () => refresh(g),
  };

  h.provide({
    scene: g.scene,
    state: ctx.state,
    width: g.width,
    height: g.height,
    addScore: (n: number) => { g.score += n; ctx.state.score = g.score; },
    player: g.playerInfo,
    hurtPlayer: (amount: number) => { damagePlayer(g, ctx, Math.max(0, amount | 0)); },
    healPlayer: (amount: number) => { healPlayer(g, ctx, Math.max(0, amount | 0)); },
    gainBlock: (amount: number) => { g.block += Math.max(0, amount | 0); refresh(g); },
    gainEnergy: (amount: number) => { g.energy += Math.max(0, amount | 0); refresh(g); },
    maxEnergy: ENERGY_PER_TURN,
    battle: g.battleInfo,
    setEnemyIntent: (kind: IntentKind, value: number) => {
      g.pattern = [{ kind, value }];
      g.patternIdx = 0;
      ctx.sys.intentIcon.setIntent(kind, value);
    },
    dealEnemyDamage: (damage: number) => {
      const dealt = damageEnemy(g, ctx, Math.max(0, damage | 0));
      if (g.enemyHp <= 0) onEnemyDefeated(g, ctx);
      return dealt;
    },
    setEnemyHp: (hp: number, maxHp?: number) => {
      g.enemyHp = Math.max(0, hp | 0);
      if (maxHp && maxHp > 0) g.enemyMaxHp = maxHp | 0;
      refresh(g);
    },
    enemySprite: g.enemy,
    enemies: g.enemy ? [g.enemy] : [],
    deck: g.deckInfo,
    setEnemySpec: (factory: (fightIndex: number, isBoss: boolean) => Record<string, unknown> | null) => {
      g.specFactory = typeof factory === 'function' ? factory : null;
    },
    setTotalFights: (n: number) => {
      if (n && n > 0) { g.totalFights = n | 0; refresh(g); }
    },
    // Add-ons index fights from ZERO (startFight(totalFights - 1) is the boss),
    // the game's own fight counter is 1-based: convert and clamp.
    startFight: (fightIndex: number) => startFight(g, ctx, Phaser.Math.Clamp((fightIndex | 0) + 1, 1, g.totalFights)),
    endTurn: () => endPlayerTurn(g, ctx),
    startPlayerTurn: () => startPlayerTurn(g, ctx),
    isPlayerTurn: g.phase === 'player_select',
    turnPhase: g.phase,
    totalFights: () => g.totalFights,
    currentFight: () => g.fight,
    isBossFight: g.enemyIsBoss,
    hud: g.hudInfo,
    enemyDefeated: g.enemyHp <= 0 && g.enemyName !== '',
    playerWon: g.phase === 'victory',
    playerLost: g.phase === 'defeat',
    turnNumber: g.turn,
  });
  liveCaps = (): Record<string, unknown> => ({
    enemySprite: g.enemy,
    enemies: g.enemy ? [g.enemy] : [],
    isPlayerTurn: g.phase === 'player_select',
    turnPhase: g.phase,
    totalFights: () => g.totalFights,
    currentFight: () => g.fight,
    isBossFight: g.enemyIsBoss,
    enemyDefeated: g.enemyHp <= 0 && g.enemyName !== '',
    playerWon: g.phase === 'victory',
    playerLost: g.phase === 'defeat',
    turnNumber: g.turn,
  });
}

// ---------------------------------------------------------------------------
// Fight lifecycle
// ---------------------------------------------------------------------------
function startFight(g: G, ctx: GameContext, fightIndex: number): void {
  if (g.shutdown) return;
  clearHand(g);
  clearRewards(g);
  if (g.enemy) { try { g.enemy.destroy(); } catch {} g.enemy = null; }

  g.fight = fightIndex;
  const isBoss = fightIndex >= g.totalFights;
  let def = ENEMIES[Math.min(fightIndex, ENEMIES.length) - 1] || ENEMIES[ENEMIES.length - 1];
  let texture = def.texture;
  let tint: number | undefined;

  if (g.specFactory) {
    try {
      const spec = g.specFactory(fightIndex, isBoss);
      if (spec) {
        const hp = Number(spec.health) || Number(spec.maxHealth) || def.maxHp;
        g.enemyMaxHp = Number(spec.maxHealth) || hp;
        g.enemyHp = hp;
        g.enemyId = String(spec.id || def.id);
        g.enemyName = String(spec.name || def.name);
        g.enemyIsBoss = Boolean(spec.isBoss);
        texture = String(spec.texture || def.texture);
        if (typeof spec.tint === 'number') tint = spec.tint;
        const pips = Array.isArray(spec.pips) ? spec.pips : null;
        g.pattern = pips && pips.length
          ? pips.map((p: { kind?: string; value?: number }) => ({
              kind: (['attack', 'block', 'buff'].includes(String(p.kind)) ? p.kind : 'attack') as IntentKind,
              value: Number(p.value) || 0,
            }))
          : def.pattern.slice();
      } else {
        applyDefaultEnemy(g, def, isBoss);
      }
    } catch { applyDefaultEnemy(g, def, isBoss); }
  } else {
    applyDefaultEnemy(g, def, isBoss);
  }
  if (!g.pattern.length) g.pattern = [{ kind: 'attack', value: 6 }];
  g.patternIdx = 0;

  const enemy = g.scene.physics.add.image(g.width * 0.72, g.height * 0.42, texture);
  enemy.setDepth(4);
  if (g.enemyIsBoss) enemy.setScale(2.2); else enemy.setScale(1.6);
  if (tint !== undefined) enemy.setTint(tint);
  g.enemy = enemy;
  g.enemyBaseY = enemy.y;

  // Reset per-fight combat state (player HP persists across the run)
  g.block = 0;
  g.enemyBlock = 0;
  g.enemyStrength = 0;
  g.energy = ENERGY_PER_TURN;
  g.turn = 1;
  g.phase = 'player_select';
  g.patternIdx = 0;

  shuffle(g.drawPile.concat(g.discardPile.splice(0)));
  drawCards(g, DRAW_PER_TURN);

  const intent = g.pattern[0];
  ctx.sys.intentIcon.setIntent(intent.kind, intent.value);
  showBanner(g, `FIGHT ${g.fight}/${g.totalFights}: ${g.enemyName}`, '#e8d8b0');
  ctx.sys.audioManager.play('sfx_select');
  emit(g, ctx, 'fight_start', g.fight, g.enemyIsBoss);
  emit(g, ctx, 'turn_start', 'player', g.turn);
  refresh(g);
}

function applyDefaultEnemy(g: G, def: EnemyDef, isBoss: boolean): void {
  g.enemyMaxHp = def.maxHp;
  g.enemyHp = def.maxHp;
  g.enemyId = def.id;
  g.enemyName = def.name;
  g.enemyIsBoss = def.isBoss || isBoss;
  g.pattern = def.pattern.slice();
}

function startPlayerTurn(g: G, ctx: GameContext): void {
  if (g.shutdown || g.phase === 'defeat' || g.phase === 'victory' || g.phase === 'reward') return;
  g.block = 0;
  g.energy = ENERGY_PER_TURN;
  g.turn += 1;
  g.phase = 'player_select';
  drawCards(g, DRAW_PER_TURN);
  const intent = g.pattern[g.patternIdx % g.pattern.length];
  ctx.sys.intentIcon.setIntent(intent.kind, intent.value);
  showBanner(g, 'YOUR TURN', '#9fe89f');
  ctx.sys.audioManager.play('sfx_draw');
  emit(g, ctx, 'turn_start', 'player', g.turn);
  refresh(g);
}

function endPlayerTurn(g: G, ctx: GameContext): void {
  if (g.shutdown || g.phase !== 'player_select') return;
  emit(g, ctx, 'turn_end', 'player', g.turn);
  g.discardPile.push(...g.hand.splice(0).map(c => c.def.id));
  clearHand(g);
  g.phase = 'enemy_turn';
  g.enemyTimer = ENEMY_TURN_DELAY;
  if (g.endTurnBtn) g.endTurnBtn.setAlpha(0.4);
  showBanner(g, 'ENEMY TURN', '#ff9f9f');
  ctx.sys.audioManager.play('sfx_end_turn');
  refresh(g);
}

function resolveEnemyTurn(g: G, ctx: GameContext): void {
  if (g.shutdown) return;
  emit(g, ctx, 'turn_start', 'enemy', g.turn);
  g.enemyBlock = 0; // enemy block decays at the start of its turn
  const intent = g.pattern[g.patternIdx % g.pattern.length];
  g.patternIdx += 1;

  if (intent.kind === 'attack') {
    const dmg = intent.value + g.enemyStrength;
    damagePlayer(g, ctx, dmg);
    showBanner(g, `${g.enemyName} ATTACKS FOR ${dmg}!`, '#ff9f9f');
  } else if (intent.kind === 'block') {
    g.enemyBlock += intent.value;
    ctx.sys.audioManager.play('sfx_block');
    showBanner(g, `${g.enemyName} GAINS ${intent.value} BLOCK`, '#9fd8ff');
  } else {
    g.enemyStrength += intent.value;
    ctx.sys.audioManager.play('sfx_enemy_hit');
    showBanner(g, `${g.enemyName} GROWS STRONGER (+${intent.value})`, '#ff9f9f');
    emit(g, ctx, 'enemy_buff', 'strength', intent.value);
  }

  emit(g, ctx, 'turn_end', 'enemy', g.turn);
  refresh(g);

  if (g.hp <= 0) {
    g.phase = 'defeat';
    showBanner(g, 'DEFEAT...', '#ff6f6f');
    ctx.sys.audioManager.play('sfx_lose');
    emit(g, ctx, 'level_lost', g.score);
    g.scene.time.delayedCall(1100, () => {
      if (!g.shutdown) ctx.gameOver({ score: g.score, won: false, message: 'The crypt claims you.' });
    });
    return;
  }
  startPlayerTurn(g, ctx);
}

// ---------------------------------------------------------------------------
// Card play
// ---------------------------------------------------------------------------
function tryPlayCard(g: G, ctx: GameContext, index: number): void {
  if (g.shutdown || g.phase !== 'player_select') return;
  const card = g.hand[index];
  if (!card) return;
  if (card.def.cost > g.energy) {
    ctx.sys.audioManager.play('sfx_lose');
    return;
  }
  g.energy -= card.def.cost;
  const def = card.def;
  ctx.sys.audioManager.play('sfx_card_play');

  if (def.kind === 'attack') {
    const dmg = def.value + g.strength;
    damageEnemy(g, ctx, dmg);
    ctx.sys.audioManager.play('sfx_attack');
    ctx.sys.screenShake.kickLight();
    emit(g, ctx, 'card_played', def.id, def.cost, def.kind, def.value, true);
  } else if (def.kind === 'block') {
    g.block += def.value;
    ctx.sys.audioManager.play('sfx_block');
    emit(g, ctx, 'card_played', def.id, def.cost, def.kind, def.value, false);
  } else if (def.kind === 'heal') {
    healPlayer(g, ctx, def.value);
    ctx.sys.audioManager.play('sfx_heal');
    emit(g, ctx, 'card_played', def.id, def.cost, def.kind, def.value, false);
  } else {
    g.strength += def.value;
    emit(g, ctx, 'card_played', def.id, def.cost, def.kind, def.value, false);
  }

  g.hand.splice(index, 1);
  g.discardPile.push(def.id);
  layoutHand(g);
  refresh(g);

  if (g.enemyHp <= 0) onEnemyDefeated(g, ctx);
}

function damageEnemy(g: G, ctx: GameContext, amount: number): number {
  const absorbed = Math.min(g.enemyBlock, amount);
  g.enemyBlock -= absorbed;
  const dealt = amount - absorbed;
  g.enemyHp = Math.max(0, g.enemyHp - dealt);
  if (g.enemy) {
    const ex = g.enemy.x;
    const ey = g.enemy.y - 40;
    if (absorbed > 0) ctx.sys.damagePopups.showBlock(ex, ey, absorbed);
    if (dealt > 0) ctx.sys.damagePopups.showDamage(ex, ey, dealt);
    ctx.sys.statBars.flashEnemyHit();
  }
  emit(g, ctx, 'enemy_hurt', dealt, g.enemyHp, g.enemyMaxHp);
  return dealt;
}

function damagePlayer(g: G, ctx: GameContext, amount: number): number {
  const absorbed = Math.min(g.block, amount);
  g.block -= absorbed;
  const dealt = amount - absorbed;
  g.hp = Math.max(0, g.hp - dealt);
  const px = g.player.x;
  const py = g.player.y - 40;
  if (absorbed > 0) ctx.sys.damagePopups.showBlock(px, py, absorbed);
  if (dealt > 0) {
    ctx.sys.damagePopups.showDamage(px, py, dealt);
    ctx.sys.audioManager.play('sfx_enemy_hit');
    ctx.sys.screenShake.kick(g.enemyIsBoss ? 1.5 : 1);
  } else {
    ctx.sys.audioManager.play('sfx_block');
  }
  emit(g, ctx, 'player_hurt', dealt, g.hp, g.maxHp);
  refresh(g);
  return dealt;
}

function healPlayer(g: G, ctx: GameContext, amount: number): number {
  const before = g.hp;
  g.hp = Math.min(g.maxHp, g.hp + amount);
  const healed = g.hp - before;
  if (healed > 0) ctx.sys.damagePopups.showHeal(g.player.x, g.player.y - 40, healed);
  emit(g, ctx, 'player_heal', healed, g.hp, g.maxHp);
  refresh(g);
  return healed;
}

// ---------------------------------------------------------------------------
// Victory / defeat / rewards
// ---------------------------------------------------------------------------
function onEnemyDefeated(g: G, ctx: GameContext): void {
  if (g.shutdown || g.phase === 'victory' || g.phase === 'defeat' || g.phase === 'reward') return;
  emit(g, ctx, 'enemy_defeated', g.fight, g.enemyIsBoss);
  ctx.sys.audioManager.play('sfx_win');
  ctx.sys.screenShake.kickLight();
  g.score = g.fight;
  ctx.state.score = g.score;
  clearHand(g);
  ctx.sys.intentIcon.hide();

  if (g.fight >= g.totalFights) {
    g.phase = 'victory';
    showBanner(g, 'THE GRAVE HAND FALLS!', '#ffe89f');
    emit(g, ctx, 'level_won', g.score);
    // The banner holds the screen long enough to read before the victory card
    // takes over (also leaves the add-on self-tests room to finish on this scene).
    g.scene.time.delayedCall(4000, () => {
      if (!g.shutdown) ctx.gameOver({ score: g.score, won: true, message: 'Crypt cleared!' });
    });
    refresh(g);
    return;
  }

  g.phase = 'reward';
  showBanner(g, 'CHOOSE A REWARD', '#9fd8ff');
  offerRewards(g, ctx);
  refresh(g);
}

function offerRewards(g: G, ctx: GameContext): void {
  clearRewards(g);
  const pool = shuffle(REWARD_POOL.slice()).slice(0, 3);
  const choices = pool.map(id => ({ card: CATALOG[id], label: CATALOG[id].name }));
  const cx = g.width / 2;
  const cy = g.height * 0.42;
  pool.forEach((id, i) => {
    const x = cx + (i - 1) * 170;
    const view = makeCardView(g, CATALOG[id], x, cy, () => pickReward(g, ctx, i));
    view.setEnabled(999, true);
    g.rewardViews.push(view);
  });
  const skip = g.scene.add.text(cx, cy + 130, '[ SKIP ]', { fontFamily: 'monospace', fontSize: '18px', color: '#bbbbbb' })
    .setOrigin(0.5).setInteractive({ useHandCursor: true }).setDepth(20);
  skip.on('pointerdown', () => finishReward(g, ctx, null));
  g.rewardSkip = skip;
  emit(g, ctx, 'reward_offered', choices);
}

function pickReward(g: G, ctx: GameContext, index: number): void {
  if (g.phase !== 'reward') return;
  const view = g.rewardViews[index];
  if (!view) return;
  finishReward(g, ctx, view.card);
}

function finishReward(g: G, ctx: GameContext, card: CardDef | null): void {
  if (g.phase !== 'reward') return;
  if (card) {
    g.discardPile.push(card.id);
    emit(g, ctx, 'reward_selected', g.rewardViews.findIndex(v => v.card === card), card);
  }
  clearRewards(g);
  hideBanner(g);
  ctx.sys.audioManager.play('sfx_select');
  startFight(g, ctx, g.fight + 1);
}

// ---------------------------------------------------------------------------
// Deck / hand helpers
// ---------------------------------------------------------------------------
function drawCards(g: G, count: number): void {
  for (let i = 0; i < count; i++) {
    if (g.drawPile.length === 0) {
      if (g.discardPile.length === 0) break;
      g.drawPile = shuffle(g.discardPile.splice(0));
    }
    const id = g.drawPile.shift();
    if (!id) break;
    g.hand.push({ def: CATALOG[id] || CATALOG.strike });
  }
  layoutHand(g);
}

function clearHand(g: G): void {
  g.handViews.forEach(v => { try { v.root.destroy(); } catch {} });
  g.handViews = [];
}

function clearRewards(g: G): void {
  g.rewardViews.forEach(v => { try { v.root.destroy(); } catch {} });
  g.rewardViews = [];
  if (g.rewardSkip) { try { g.rewardSkip.destroy(); } catch {} g.rewardSkip = null; }
}

function layoutHand(g: G): void {
  clearHand(g);
  const n = g.hand.length;
  if (n === 0) return;
  const spacing = Math.min(110, (g.width - 120) / Math.max(1, n - 1) || 110);
  const startX = g.width / 2 - ((n - 1) * spacing) / 2;
  g.hand.forEach((card, i) => {
    const view = makeCardView(g, card.def, startX + i * spacing, g.height - 80, () => tryPlayCard(g, ctxFrom(g), i));
    g.handViews.push(view);
  });
  refreshHandAvailability(g);
}

// ctx lookup for the closure created in layoutHand
const ctxMap = new WeakMap<G, GameContext>();
function ctxFrom(g: G): GameContext {
  return ctxMap.get(g)!;
}
function bindCtx(g: G, ctx: GameContext): void {
  ctxMap.set(g, ctx);
}
function hostOf(g: G): HostApi | null {
  return host(ctxFrom(g));
}

function makeCardView(g: G, card: CardDef, x: number, y: number, onPick: () => void): CardView {
  const scene = g.scene;
  const root = scene.add.container(x, y);
  const face = scene.add.image(0, 0, card.texture).setScale(1.5);
  const cost = scene.add.text(-28, -42, String(card.cost), { fontFamily: 'monospace', fontSize: '18px', color: '#ffe89f', stroke: '#000000', strokeThickness: 3 }).setOrigin(0.5);
  const desc = scene.add.text(0, 6, card.description, { fontFamily: 'monospace', fontSize: '10px', color: '#ffffff', align: 'center', wordWrap: { width: 84 } }).setOrigin(0.5);
  const name = scene.add.text(0, 40, card.name, { fontFamily: 'monospace', fontSize: '11px', color: '#ffffff', stroke: '#000000', strokeThickness: 2 }).setOrigin(0.5);
  root.add([face, cost, desc, name]);
  root.setSize(96, 96).setInteractive({ useHandCursor: true }).setDepth(15);
  root.on('pointerdown', () => onPick());
  const view: CardView = {
    root, face, card,
    setEnabled: (energy: number, isTurn: boolean) => {
      const ok = isTurn && card.cost <= energy;
      face.setTint(ok ? 0xffffff : 0x777777);
      root.setAlpha(isTurn ? 1 : 0.6);
    },
  };
  return view;
}

function refreshHandAvailability(g: G): void {
  const isTurn = g.phase === 'player_select';
  g.handViews.forEach(v => v.setEnabled(g.energy, isTurn));
}

// ---------------------------------------------------------------------------
// HUD refresh
// ---------------------------------------------------------------------------
function refresh(g: G): void {
  const sys = (ctxFrom(g) || ({} as GameContext)).sys;
  if (!sys || g.shutdown) return;
  sys.statBars.setPlayerHp(g.hp, g.maxHp);
  sys.statBars.setBlock(g.block);
  sys.statBars.setEnergy(g.energy, ENERGY_PER_TURN);
  sys.statBars.setEnemyHp(g.enemyHp, g.enemyMaxHp);
  sys.pileCounters.setCounts(g.drawPile.length, g.discardPile.length);
  if (g.endTurnBtn) g.endTurnBtn.setAlpha(g.phase === 'player_select' ? 1 : 0.4);

  const pi = g.playerInfo as Record<string, unknown>;
  // playerInfo is accessor-backed (add-ons read player.hp()), nothing to write.
  void pi;
  const ei = g.enemyInfo as Record<string, unknown>;
  ei.id = g.enemyId; ei.health = g.enemyHp; ei.maxHealth = g.enemyMaxHp;
  ei.isBoss = g.enemyIsBoss; ei.texture = g.enemy ? g.enemy.texture.key : 'enemy_die';
  const bi = g.battleInfo as Record<string, unknown>;
  bi.fight = g.fight; bi.totalFights = g.totalFights; bi.phase = g.phase; bi.turnNumber = g.turn;
  const di = g.deckInfo as Record<string, unknown>;
  di.size = g.drawPile.length + g.discardPile.length + g.hand.length;
  di.drawPile = g.drawPile.length; di.discardPile = g.discardPile.length;

  refreshHandAvailability(g);

  if (liveCaps) {
    const hh = hostOf(g);
    if (hh) hh.provide(liveCaps());
  }
}

function showBanner(g: G, text: string, color = '#ffffff'): void {
  if (g.shutdown) return;
  if (!g.banner || !g.banner.active) {
    g.banner = g.scene.add.text(g.width / 2, g.height * 0.16, text, {
      fontFamily: 'monospace', fontSize: '26px', color, stroke: '#000000', strokeThickness: 4,
    }).setOrigin(0.5).setDepth(30);
  } else {
    g.banner.setText(text).setColor(color).setAlpha(1).setVisible(true);
  }
  g.scene.tweens.killTweensOf(g.banner);
  g.scene.tweens.add({ targets: g.banner, alpha: 0.25, delay: 1200, duration: 700 });
}

function hideBanner(g: G): void {
  if (g.banner) g.banner.setVisible(false);
}

// ---------------------------------------------------------------------------
// tick — every frame
// ---------------------------------------------------------------------------
export function tick(ctx: GameContext, time: number, delta: number): void {
  const g = runs.get(ctx);
  if (!g || g.shutdown) return;
  bindCtx(g, ctx);

  // Player avatar movement (live input every frame)
  const speed = 220;
  let vx = 0;
  let vy = 0;
  if (g.cursors.left?.isDown || g.wasd.A?.isDown) vx = -speed;
  else if (g.cursors.right?.isDown || g.wasd.D?.isDown) vx = speed;
  if (g.cursors.up?.isDown || g.wasd.W?.isDown) vy = -speed;
  else if (g.cursors.down?.isDown || g.wasd.S?.isDown) vy = speed;
  g.player.setVelocity(vx, vy);
  g.player.x = Phaser.Math.Clamp(g.player.x, 40, g.width * 0.45);
  g.player.y = Phaser.Math.Clamp(g.player.y, g.height * 0.3, g.height * 0.72);

  // Enemy idle bob
  if (g.enemy) {
    g.enemy.y = g.enemyBaseY + Math.sin(time / 320) * 7;
  }

  // Enemy turn resolution timer
  if (g.enemyTimer > 0) {
    g.enemyTimer -= delta;
    if (g.enemyTimer <= 0) {
      g.enemyTimer = 0;
      resolveEnemyTurn(g, ctx);
    }
  }
}