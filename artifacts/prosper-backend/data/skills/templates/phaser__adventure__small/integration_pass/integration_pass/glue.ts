import Phaser from 'phaser';
import { PlayerController, EnemyAI, LevelSystem } from './systems';
import type { GameContext } from './scenes/GameScene';
import type { RoomData } from './systems';

const TILE_SIZE = 60;
let MAX_HEALTH = 10;
let HP_PER_POTION = 2;

interface Run {
  pc: PlayerController;
  enemies: EnemyAI;
  levelSystem: LevelSystem;
  keySprite: Phaser.GameObjects.Sprite | null;
  doorSprite: Phaser.Physics.Arcade.Sprite | null;
  doorOpen: boolean;
  chestSprites: { sprite: Phaser.GameObjects.Sprite; open: boolean }[];
  stairsSprite: Phaser.GameObjects.Sprite | null;
  coinSprites: Phaser.GameObjects.Sprite[];
  potionIcons: Phaser.GameObjects.Sprite[];
  scoreText: Phaser.GameObjects.Text;
  floorText: Phaser.GameObjects.Text;
  coinText: Phaser.GameObjects.Text;
  over: boolean;
  floor: number;
}

const runs = new WeakMap<GameContext, Run>();

function isOnFloor(room: RoomData, x: number, y: number): boolean {
  const offsetX = room.offsetX ?? 0;
  const offsetY = room.offsetY ?? 0;
  const tx = Math.floor((x - offsetX - TILE_SIZE / 2) / TILE_SIZE);
  const ty = Math.floor((y - offsetY - TILE_SIZE / 2) / TILE_SIZE);
  if (tx < 0 || tx >= room.width || ty < 0 || ty >= room.height) return true;
  return room.floor[ty]?.[tx] !== false;
}

function sfx(scene: Phaser.Scene, key: string, volume = 0.4): void {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}

function boom(scene: Phaser.Scene, x: number, y: number): void {
  const effect = scene.add.image(x, y, 'explosion').setDepth(20);
  effect.setScale(TILE_SIZE / 16);
  scene.tweens.add({
    targets: effect, alpha: 0, scale: (TILE_SIZE / 16) * 1.5,
    duration: 300, onComplete: () => effect.destroy(),
  });
}

function readBest(): number {
  try { return Number(localStorage.getItem('dungeon_delve_best')) || 0; } catch { return 0; }
}

function saveBest(score: number): void {
  try { if (score > readBest()) localStorage.setItem('dungeon_delve_best', String(score)); } catch {}
}

function refreshHud(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run) return;
  const hp = run.pc.health;
  run.potionIcons.forEach((h, i) => {
    const threshold = (i + 1) * HP_PER_POTION;
    const halfThreshold = i * HP_PER_POTION + HP_PER_POTION / 2;
    if (hp >= threshold) {
      h.setTexture('potion_life').clearTint().setAlpha(1);
    } else if (hp > halfThreshold) {
      h.setTexture('potion_life').clearTint().setAlpha(1);
    } else {
      h.setTexture('potion_empty').clearTint().setAlpha(1);
    }
  });
  run.scoreText.setText('SCORE ' + (run.pc.score || 0));
  run.floorText.setText('FLOOR ' + run.floor);
  run.coinText.setText('COINS ' + (run.pc.coins || 0));
}

export async function setup(ctx: GameContext): Promise<void> {
  const { scene } = ctx;
  const level = ctx.sys.levelSystem;
  const room = level.getCurrentRoom();

  scene.cameras.main.setBackgroundColor('#2b1a14');

  const pc = new PlayerController({
    scene, x: room.playerStart.x, y: room.playerStart.y,
    speed: 160, tileSize: TILE_SIZE,
  });
  scene.physics.add.collider(pc.sprite, level.wallGroup);
  pc.maxHealth = MAX_HEALTH; pc.health = MAX_HEALTH;
  pc.invulnerableUntil = scene.time.now + 2000;   // spawn grace: enemies cannot hurt the player in the first two seconds

  const enemies = new EnemyAI({ scene, tileSize: TILE_SIZE });
  enemies.setTarget(pc.sprite);
  scene.physics.add.collider(enemies.group, level.wallGroup);

  // Spawn enemies - only on floor cells
  for (const spawn of room.enemySpawns) {
    if (!isOnFloor(room, spawn.x, spawn.y)) continue;
    const enemy = enemies.spawn(spawn.x, spawn.y, spawn.kind as any);
    if (enemy) enemy.setVelocity(0, 0);
  }

  // Create collectibles
  let keySprite: Phaser.GameObjects.Sprite | null = null;
  let doorSprite: Phaser.Physics.Arcade.Sprite | null = null;
  let stairsSprite: Phaser.GameObjects.Sprite | null = null;
  const chestSprites: { sprite: Phaser.GameObjects.Sprite; open: boolean }[] = [];
  const coinSprites: Phaser.GameObjects.Sprite[] = [];
  let doorOpen = false;

  for (const item of room.collectibles) {
    if (item.type === 'key') {
      keySprite = scene.add.sprite(item.x, item.y, 'key').setDepth(1).setScale(TILE_SIZE / 16);
    } else if (item.type === 'door') {
      doorSprite = scene.physics.add.sprite(item.x, item.y, 'door_closed').setDepth(1).setScale(TILE_SIZE / 16);
      doorSprite.setImmovable(true);
      scene.physics.add.collider(pc.sprite, doorSprite);
    } else if (item.type === 'chest') {
      const chest = scene.add.sprite(item.x, item.y, 'chest').setDepth(1).setScale(TILE_SIZE / 16);
      chestSprites.push({ sprite: chest, open: false });
     } else if (item.type === 'stairs') {
       stairsSprite = scene.add.sprite(item.x, item.y, 'stairs').setDepth(1).setScale(TILE_SIZE / 16);
     } else if (item.type === 'coin') {
       const coin = scene.add.sprite(item.x, item.y, 'coin').setDepth(1).setScale(TILE_SIZE / 16);
       coinSprites.push(coin);
       scene.physics.add.overlap(pc.sprite, coin, () => {
         coin.destroy();
         pc.addCoin();
         sfx(scene, 'sfx_pickup', 0.3);
       });
     }
   }

  const isLastFloor = level.isLastFloor();
  if (isLastFloor && stairsSprite) stairsSprite.setVisible(false);

  // HUD - potions for health (one per HP)
  const potionIcons: Phaser.GameObjects.Sprite[] = [];
  for (let i = 0; i < MAX_HEALTH; i++) {
    const h = scene.add.sprite(30 + i * 32, 20, 'potion_life').setScale(2).setDepth(30).setScrollFactor(0);
    potionIcons.push(h);
  }
  const style = { fontFamily: 'Arial, sans-serif', fontSize: '18px', color: '#ffffff', stroke: '#000000', strokeThickness: 4 };
  const scoreText = scene.add.text(16, 50, '', style).setDepth(30).setScrollFactor(0);
  const floorText = scene.add.text(16, 80, '', style).setDepth(30).setScrollFactor(0);
  const coinText = scene.add.text(900, 50, '', style).setOrigin(1, 0).setDepth(30).setScrollFactor(0);

  const run: Run = {
    pc, enemies, levelSystem: level, keySprite, doorSprite, doorOpen, chestSprites, stairsSprite,
    coinSprites, potionIcons, scoreText, floorText, coinText, over: false, floor: level.getRoomIndex() + 1,
  };
  runs.set(ctx, run);
  ctx.state.score = 0;

  // Set up overlap handlers (using closure over `run`)
  // Sword vs enemies
  scene.physics.add.overlap(pc.attackGroup, enemies.group, (sword: any, enemy: any) => {
    if (!sword.active || !enemy.active) return;
    sword.destroy();
    const kind = String(enemy.getData('kind'));
    const killed = enemies.damage(enemy, 1);
    if (killed) {
      pc.addScore(kind === 'boss' ? 500 : kind === 'spider' ? 80 : kind === 'slime' ? 50 : 30);
      if (kind === 'boss') {
        if (stairsSprite) stairsSprite.setVisible(true);
        boom(scene, enemy.x, enemy.y);
        sfx(scene, 'sfx_win', 0.5);
      }
    } else {
      sfx(scene, 'sfx_hit', 0.3);
    }
  });

  // Sword vs walls
  scene.physics.add.overlap(pc.attackGroup, level.wallGroup, (sword: any) => {
    if (sword) sword.destroy();
  });

  // Enemies vs player
  scene.physics.add.overlap(enemies.group, pc.sprite, (enemy: any) => {
    if (scene.time.now < pc.invulnerableUntil) return;
    if (pc.takeDamage(1)) {
      boom(scene, pc.sprite.x, pc.sprite.y);
      sfx(scene, 'sfx_death', 0.5);
      run.over = true;
      saveBest(pc.score);
      ctx.gameOver({ won: false, score: pc.score, message: 'You were defeated!' });
    } else {
      sfx(scene, 'sfx_hit', 0.3);
    }
  });

  // Player vs key
  if (keySprite) {
    scene.physics.add.overlap(pc.sprite, keySprite, () => {
      keySprite.destroy();
      pc.pickupKey();
      pc.addScore(50);
      sfx(scene, 'sfx_pickup', 0.4);
    });
  }

  // Player vs door
  if (doorSprite) {
    scene.physics.add.overlap(pc.sprite, doorSprite, () => {
      if (pc.hasKey && !run.doorOpen) {
        run.doorOpen = true;
        doorSprite.setTexture('door_open');
        doorSprite.body!.enable = false;
        pc.hasKey = false;
        sfx(scene, 'sfx_door', 0.4);
        if (stairsSprite) stairsSprite.setVisible(true);
      }
    });
  }

  // Player vs chests
  for (const chest of chestSprites) {
    scene.physics.add.overlap(pc.sprite, chest.sprite, () => {
      if (chest.open) return;
      chest.open = true;
      if (Math.random() < 0.5) {
        pc.heal(2);
        pc.addScore(30);
      } else {
        pc.addCoin();
        pc.addScore(20);
      }
      sfx(scene, 'sfx_pickup', 0.3);
      chest.sprite.setTexture('chest_open');
    });
  }

  // Player vs stairs
  if (stairsSprite) {
    scene.physics.add.overlap(pc.sprite, stairsSprite, () => {
      if (stairsSprite.visible && !run.over) {
        advanceFloor(ctx, run);
      }
    });
  }

  scene.events.once('shutdown', () => { runs.delete(ctx); });
  refreshHud(ctx);
}

function advanceFloor(ctx: GameContext, run: Run): void {
  const { scene } = ctx;
  run.over = true;
  run.pc.addScore(200);
  sfx(scene, 'sfx_win', 0.4);
  saveBest(run.pc.score);

  scene.cameras.main.fadeOut(400);
  scene.cameras.main.once('camerafadeoutcomplete', () => {
    if (!runs.has(ctx)) return;
    const next = run.levelSystem.advanceToNextFloor();
    if (next) {
      const room = run.levelSystem.getCurrentRoom();
      run.pc.sprite.setPosition(room.playerStart.x, room.playerStart.y);
      run.pc.hasKey = false;
      run.pc.health = MAX_HEALTH;

      if (run.keySprite) run.keySprite.destroy();
      if (run.doorSprite) run.doorSprite.destroy();
      for (const c of run.chestSprites) c.sprite.destroy();
      run.chestSprites = [];
      for (const c of run.coinSprites) c.destroy();
      run.coinSprites = [];
      if (run.stairsSprite) run.stairsSprite.destroy();

      for (const item of room.collectibles) {
        if (item.type === 'key') {
          run.keySprite = scene.add.sprite(item.x, item.y, 'key').setDepth(1).setScale(TILE_SIZE / 16);
          scene.physics.add.overlap(run.pc.sprite, run.keySprite, () => {
            run.keySprite!.destroy(); run.pc.pickupKey(); run.pc.addScore(50);
            sfx(scene, 'sfx_pickup', 0.4);
          });
        } else if (item.type === 'door') {
          run.doorSprite = scene.physics.add.sprite(item.x, item.y, 'door_closed').setDepth(1).setScale(TILE_SIZE / 16);
          run.doorSprite.setImmovable(true);
          run.doorOpen = false;
          scene.physics.add.collider(run.pc.sprite, run.doorSprite);
          scene.physics.add.overlap(run.pc.sprite, run.doorSprite, () => {
            if (run.pc.hasKey && !run.doorOpen) {
              run.doorOpen = true;
              run.doorSprite!.setTexture('door_open');
              run.doorSprite!.body!.enable = false;
              run.pc.hasKey = false;
              sfx(scene, 'sfx_door', 0.4);
              if (run.stairsSprite) run.stairsSprite.setVisible(true);
            }
          });
        } else if (item.type === 'chest') {
          const c = scene.add.sprite(item.x, item.y, 'chest').setDepth(1).setScale(TILE_SIZE / 16);
          run.chestSprites.push({ sprite: c, open: false });
          scene.physics.add.overlap(run.pc.sprite, c, () => {
            const chest = run.chestSprites.find(ch => ch.sprite === c);
            if (!chest || chest.open) return;
            chest.open = true;
            if (Math.random() < 0.5) { run.pc.heal(2); run.pc.addScore(30); }
            else { run.pc.addCoin(); run.pc.addScore(20); }
            sfx(scene, 'sfx_pickup', 0.3);
            c.setTexture('chest_open');
          });
        } else if (item.type === 'stairs') {
          run.stairsSprite = scene.add.sprite(item.x, item.y, 'stairs').setDepth(1).setScale(TILE_SIZE / 16);
          if (run.levelSystem.isLastFloor()) run.stairsSprite.setVisible(false);
          scene.physics.add.overlap(run.pc.sprite, run.stairsSprite, () => {
            if (run.stairsSprite!.visible && !run.over) {
              advanceFloor(ctx, run);
            }
          });
        } else if (item.type === 'coin') {
          const coin = scene.add.sprite(item.x, item.y, 'coin').setDepth(1).setScale(TILE_SIZE / 16);
          run.coinSprites.push(coin);
          scene.physics.add.overlap(run.pc.sprite, coin, () => {
            coin.destroy();
            run.pc.addCoin();
            sfx(scene, 'sfx_pickup', 0.3);
          });
        }
      }

      run.enemies.destroy();
      run.enemies = new EnemyAI({ scene, tileSize: TILE_SIZE });
      run.enemies.setTarget(run.pc.sprite);
      scene.physics.add.collider(run.enemies.group, run.levelSystem.wallGroup);
      for (const spawn of room.enemySpawns) {
        if (!isOnFloor(room, spawn.x, spawn.y)) continue;
        const enemy = run.enemies.spawn(spawn.x, spawn.y, spawn.kind as any);
        if (enemy) enemy.setVelocity(0, 0);
      }

      run.over = false;
      run.floor = run.levelSystem.getRoomIndex() + 1;
      refreshHud(ctx);
    } else {
      ctx.gameOver({ won: true, score: run.pc.score, message: 'Dungeon Cleared!' });
    }
  });
}

export function tick(ctx: GameContext, time: number, delta: number): void {
  const run = runs.get(ctx);
  if (!run || run.over) return;

  run.pc.update(delta);
  run.enemies.update(time, delta);

  run.pc.attackGroup.children.iterate((child: any) => {
    if (child && child.active) {
      if (child.body && child.body.velocity.x === 0 && child.body.velocity.y === 0) {
        child.destroy();
      }
    }
    return true;
  });

  refreshHud(ctx);
}

export function teardown(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run) return;
  run.pc.destroy();
  run.enemies.destroy();
  run.levelSystem.destroy();
  for (const c of run.chestSprites) c.sprite.destroy();
  run.keySprite?.destroy();
  run.doorSprite?.destroy();
  run.stairsSprite?.destroy();
  runs.delete(ctx);
}

/** Knobs from asset_manifest/config.json (called by the preloader before the first scene; see skill_seeds/add_knobs.py). */
export function applyKnobs(c: Record<string, any>): void {
  const n = (v: any, lo: number, hi: number, d: number) => (typeof v === 'number' && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d);
  MAX_HEALTH = Math.round(n(c.maxHealth, 3, 20, MAX_HEALTH));
  HP_PER_POTION = Math.round(n(c.potionHeal, 1, 10, HP_PER_POTION));
}
