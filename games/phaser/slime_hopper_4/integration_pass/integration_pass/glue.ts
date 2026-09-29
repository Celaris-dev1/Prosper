import Phaser from 'phaser';
import { CollectibleManager } from './systems';
import { PlayerController } from './systems';
import type { GameContext } from './scenes/GameScene';

// Module-scoped wiring state (rebuilt on every setup()).
let ctxRef: GameContext | null = null;
let player: PlayerController | null = null;
let collectibles: CollectibleManager | null = null;
let lives = 3;
let bonusScore = 0;
let finished = false;
let worldHeight = 0;
let hud: { updateHud(state: Partial<{ gems: number; lives: number; score: number; playerName?: string }>): void } | null = null;

const START_LIVES = 3;

function totalScore(c: CollectibleManager | null): number {
  return (c ? c.currentScore : 0) + bonusScore;
}

function pushHud(): void {
  if (!ctxRef || !hud) return;
  ctxRef.state.score = totalScore(collectibles);
  hud.updateHud({
    gems: collectibles ? collectibles.gemCount : 0,
    lives,
    score: ctxRef.state.score,
    playerName: 'Slime',
  });
}

function endRun(won: boolean): void {
  if (finished || !ctxRef) return;
  finished = true;
  if (ctxRef.sys.audioManager) {
    ctxRef.sys.audioManager.playSfx(won ? 'sfx_select' : 'sfx_hurt');
  }
  ctxRef.state.score = totalScore(collectibles);
  ctxRef.gameOver({ won });
}

function hurtPlayer(sourceX: number): void {
  if (!ctxRef || !player || finished) return;
  const accepted = player.hurt(sourceX);
  if (!accepted) return; // invulnerable or already dead
  lives -= 1;
  if (ctxRef.sys.audioManager) ctxRef.sys.audioManager.playSfx('sfx_hurt');
  ctxRef.scene.cameras.main.shake(150, 0.006);
  pushHud();
  if (lives <= 0) {
    endRun(false);
  }
}

export async function setup(ctx: GameContext): Promise<void> {
  ctxRef = ctx;
  lives = START_LIVES;
  bonusScore = 0;
  finished = false;
  collectibles = null;
  player = null;
  hud = null;

  const scene = ctx.scene;

  // HUD overlay scene (already launched) — reach it for updateHud.
  const hudKey = (ctx.siblingScenes as Record<string, string | undefined>).HudOverlay;
  if (hudKey) {
    const hudScene = scene.scene.get(hudKey) as unknown as
      { updateHud(state: Partial<{ gems: number; lives: number; score: number; playerName?: string }>): void } | undefined;
    if (hudScene && typeof hudScene.updateHud === 'function') hud = hudScene;
  }

  // World gravity (controller does not set it).
  scene.physics.world.gravity.y = 900;

  // Build the current level through the level manager.
  const level = ctx.sys.levelManager.loadCurrentLevel();
  worldHeight = level.worldHeight;
  scene.physics.world.setBounds(0, 0, level.worldWidth, level.worldHeight + 256);
  scene.cameras.main.setBounds(0, 0, level.worldWidth, level.worldHeight);
  scene.physics.world.checkCollision.down = false; // pits are lethal

  // Player (PlayerController creates its own sprite from 'player_idle').
  player = new PlayerController(scene, { x: level.spawn.x, y: level.spawn.y });
  player.sprite.setCollideWorldBounds(true);
  scene.cameras.main.startFollow(player.sprite, true, 0.1, 0.1);

  // Solid + one-way platform collision.
  scene.physics.add.collider(player.sprite, level.solids);
  scene.physics.add.collider(player.sprite, level.oneWay);

  // Spikes hurt the player on contact.
  scene.physics.add.overlap(player.sprite, level.spikes, (_p, spikeObj) => {
    const src = (spikeObj as Phaser.GameObjects.GameObject & { x?: number }).x;
    hurtPlayer(typeof src === 'number' ? src : player!.sprite.x);
  });

  // Collectibles: the level's gems group is spawn markers only — read their
  // positions, then destroy the markers so no uncollectable duplicates remain.
  const spawnPoints = (level.gems.getChildren() as Phaser.GameObjects.Sprite[]).map((g, i) => ({
    x: g.x,
    y: g.y,
    id: `gem-${i}`,
  }));
  level.gems.clear(true, true);

  const levelId = `level-${ctx.sys.levelManager.getLevelIndex()}`;
  collectibles = new CollectibleManager(scene, spawnPoints, levelId, {
    onCollect: () => {
      if (ctx.sys.audioManager) ctx.sys.audioManager.playSfx('sfx_coin');
      pushHud();
    },
    onAllCollected: () => {
      bonusScore += 500;
      pushHud();
    },
  });
  collectibles.attach(player.sprite);

  // Enemies: spawn from the level data definitions via the manager.
  const data = ctx.sys.levelManager.getCurrentLevel();
  const defs = (data && Array.isArray((data as { enemies?: unknown[] }).enemies))
    ? ((data as { enemies: Array<Record<string, number | string>> }).enemies).map((e) => ({
        type: 'beetle' as const,
        x: Number(e.x),
        y: Number(e.y),
        minX: e.minX !== undefined ? Number(e.minX) : Number(e.x) - 128,
        maxX: e.maxX !== undefined ? Number(e.maxX) : Number(e.x) + 128,
        speed: e.speed !== undefined ? Number(e.speed) : 60,
      }))
    : [];
  ctx.sys.enemyManager.spawn(defs);
  ctx.sys.enemyManager.attach(player.sprite, level.solids, {
    onStomp: (points: number) => {
      bonusScore += points;
      if (ctx.sys.audioManager) ctx.sys.audioManager.playSfx('sfx_bump');
      pushHud();
    },
    onPlayerHurt: (sourceX: number) => hurtPlayer(sourceX),
  });

  // Exit flag: touching it wins the level.
  scene.physics.add.overlap(player.sprite, level.flag, () => endRun(true));
  if (level.goal) {
    scene.physics.add.overlap(player.sprite, level.goal, () => endRun(true));
  }

  pushHud();
}

export function tick(ctx: GameContext, time: number, _delta: number): void {
  if (finished || !player) return;
  ctxRef = ctx;

  player.update(time);
  if (ctx.sys.enemyManager) ctx.sys.enemyManager.update();

  // Keep the reported score current.
  ctx.state.score = totalScore(collectibles);

  // Fell into a pit (below the world) — lose a life and respawn.
  if (player.sprite.y > worldHeight + 128) {
    lives -= 1;
    pushHud();
    if (lives <= 0) {
      endRun(false);
      return;
    }
    const spawn = ctx.sys.levelManager.getSpawn();
    player.respawn(spawn.x, spawn.y);
  }

  if (player.isDead) {
    endRun(false);
  }
}