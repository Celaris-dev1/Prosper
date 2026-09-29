import Phaser from 'phaser';
import { EnemyAI, Mothership, PlayerController, CombatHud, SfxPlayer } from './systems';
import type { GameContext } from './scenes/GameScene';

// Void Runner integration glue. GameScene hands us a context; we build the
// playable run here (player, waves, boss, meteors, powerups, HUD, audio) and
// drive it every frame from tick().

const LIVES = 3;
const WAVES = 5;
const INVULNERABLE_MS = 1600;
const SHIP_SCALE = 0.6;

type Img = Phaser.Physics.Arcade.Image;

interface Run {
  pc: PlayerController;
  ship: Img;
  enemies: EnemyAI;
  combat: any;
  hud: CombatHud;
  sfx: SfxPlayer;
  boss: Mothership | null;
  bossSprite: Img | null;
  bossAlive: boolean;
  bossShots: Phaser.Physics.Arcade.Group;
  meteors: Phaser.Physics.Arcade.Group;
  playerShots: Img[];
  enemyShots: Img[];
  bg: Phaser.GameObjects.TileSprite;
  stars: Phaser.GameObjects.Image[];
  shield: Phaser.GameObjects.Image;
  wave: number;
  invulnerableUntil: number;
  nextMeteorAt: number;
  betweenWaves: boolean;
  over: boolean;
}

const runs = new WeakMap<GameContext, Run>();

// Overlap callbacks can receive their pair in either order; sort by predicate.
const isShot = (o: any) => /^laser_/.test(o?.texture?.key || '');
function sorted(a: any, b: any, first: (o: any) => boolean): [any, any] {
  return first(a) ? [a, b] : [b, a];
}

function boom(scene: Phaser.Scene, x: number, y: number, scale = 0.9): void {
  const fx = scene.add.image(x, y, 'explosion').setDepth(20).setScale(scale * 0.4).setAngle(Phaser.Math.Between(0, 359));
  scene.tweens.add({ targets: fx, scale, alpha: 0, duration: 380, ease: 'Quad.out', onComplete: () => fx.destroy() });
}

function banner(scene: Phaser.Scene, text: string, color = '#ffe47a'): void {
  const { width, height } = scene.scale;
  const t = scene.add.text(width / 2, height * 0.38, text, {
    fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '44px', color, stroke: '#0b0820', strokeThickness: 8,
  }).setOrigin(0.5).setDepth(40).setAlpha(0);
  scene.tweens.add({ targets: t, alpha: 1, yoyo: true, hold: 900, duration: 250, onComplete: () => t.destroy() });
}

function addScore(ctx: GameContext, pts: number): void {
  const run = runs.get(ctx);
  if (!run) return;
  run.hud.addScore(pts);
  ctx.state.score = run.hud.currentScore;
}

export async function setup(ctx: GameContext): Promise<void> {
  const { scene, width, height } = ctx;
  scene.physics.world.setBounds(0, 0, width, height);
  scene.physics.world.gravity.y = 0;
  scene.cameras.main.setBackgroundColor('#0b0820');

  const bg = scene.add.tileSprite(0, 0, width, height, 'background').setOrigin(0).setDepth(-10);
  const stars = Array.from({ length: 26 }, () => scene.add.image(
    Phaser.Math.Between(0, width), Phaser.Math.Between(0, height), 'star_particle',
  ).setDepth(-9).setScale(Phaser.Math.FloatBetween(0.25, 0.7)).setAlpha(Phaser.Math.FloatBetween(0.3, 0.9)));

  const sfx = new SfxPlayer({
    sound: scene.sound,
    exists: (key: string) => scene.cache.audio.exists(key),
  });

  const combat = ctx.sys.combatSystem;
  if (combat) {
    Object.assign(combat.options ?? {}, { playerFireInterval: 170, enemyFireInterval: 240, projectileSpeed: 620 });
  }

  const pc = new PlayerController({
    scene,
    x: width / 2,
    y: height - 60,
    speed: 360,
    bounds: new Phaser.Geom.Rectangle(16, height * 0.45, width - 32, height * 0.55 - 8),
    fireCooldownMs: 170,
    onFire: (x: number, y: number) => {
      const run = runs.get(ctx);
      if (!run || run.over) return;
      const shot = combat ? combat.firePlayer(run.ship) : null;
      if (shot) run.playerShots.push(shot);
      const doubled = ctx.sys.playerEffects ? ctx.sys.playerEffects.hasDoubleShot() : false;
      if (doubled) {
        const twin = scene.physics.add.image(x + 16, y, 'laser_player').setDepth(5);
        (twin.body as Phaser.Physics.Arcade.Body).allowGravity = false;
        twin.setVelocity(0, -620);
        run.playerShots.push(twin);
      }
      sfx.play('sfx_laser');
    },
  });
  const ship = (pc as any).sprite as Img;
  ship.setScale(SHIP_SCALE);
  (ship.body as Phaser.Physics.Arcade.Body).setSize(ship.width * 0.7, ship.height * 0.6, true);
  scene.cameras.main.stopFollow();
  scene.cameras.main.setScroll(0, 0);
  if (combat) combat.setPlayer(ship);

  const enemies = new EnemyAI(scene, {
    width,
    height,
    maxEnemies: 40,
    baseFireIntervalMs: 1900,
    onShoot: (enemy: Img) => {
      const run = runs.get(ctx);
      if (!run || run.over || run.betweenWaves) return;
      const shot = combat ? combat.fireEnemy(enemy.x, enemy.y + enemy.displayHeight / 2, ship) : null;
      if (shot) {
        run.enemyShots.push(shot);
        sfx.play('sfx_enemy_laser');
      }
    },
    onDestroyed: (enemy: Img) => {
      const run = runs.get(ctx);
      if (!run) return;
      const kind = run.enemies.getEnemyKind(enemy);
      const pts = kind === 'ufo' ? 2000 : kind === 'heavy' ? 300 : kind === 'scout' ? 150 : 100;
      addScore(ctx, pts);
      boom(scene, enemy.x, enemy.y, kind === 'ufo' ? 1.6 : 0.9);
      sfx.play('sfx_explode');
      if (ctx.sys.dropSpawner && (kind === 'ufo' || Math.random() < 0.14)) {
        const type = (['bolt', 'shield', 'star'] as const)[Phaser.Math.Between(0, 2)];
        ctx.sys.dropSpawner.spawn(enemy.x, enemy.y, type as any);
      }
    },
  });
  enemies.setTarget(ship);

  const meteors = scene.physics.add.group({ allowGravity: false });
  const bossShots = scene.physics.add.group({ allowGravity: false });

  const hud = new CombatHud({ scene, lives: LIVES });
  hud.reset(LIVES, 0);

  const shield = scene.add.image(ship.x, ship.y, 'player_shield').setDepth(11).setScale(0.62).setVisible(false);

  const run: Run = {
    pc, ship, enemies, combat, hud, sfx,
    boss: null, bossSprite: null, bossAlive: false, bossShots, meteors,
    playerShots: [], enemyShots: [],
    bg, stars, shield,
    wave: 0, invulnerableUntil: 0, nextMeteorAt: scene.time.now + 2500,
    betweenWaves: true, over: false,
  };
  runs.set(ctx, run);
  ctx.state.score = 0;

  // Mothership signals its demise on the scene bus.
  scene.events.once('boss:destroyed', () => {
    const r = runs.get(ctx);
    if (!r) return;
    r.bossAlive = false;
    r.boss = null;
    r.bossSprite = null;
    addScore(ctx, 5000);
    banner(scene, 'BOSS DOWN!', '#7dffb0');
  });

  nextWave(ctx);
}

function nextWave(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  const { scene, width } = ctx;
  run.wave += 1;
  run.betweenWaves = true;
  banner(scene, run.wave === WAVES ? 'FINAL WAVE' : 'WAVE ' + run.wave);
  scene.time.delayedCall(1500, () => {
    if (!runs.has(ctx) || run.over) return;
    const rows = Math.min(2 + Math.floor(run.wave / 2), 4);
    const cols = Math.min(4 + run.wave, 8);
    run.enemies.setDifficulty(0.7 + run.wave * 0.12);
    const spawned = run.enemies.spawnWave(rows, cols, width / 2, 70, 84, 58);
    if (run.wave === WAVES) {
      const boss = new Mothership({
        scene, x: width / 2, y: 70,
        projectileGroup: run.bossShots,
        target: run.ship,
        maxHealth: 40,
      });
      boss.setTarget(run.ship);
      run.boss = boss;
      run.bossAlive = true;
      const bs = (boss as any).sprite ?? (boss as any).image ?? (boss as any).gameObject ?? null;
      run.bossSprite = bs && bs.active !== undefined ? bs : null;
      banner(scene, 'MOTHERSHIP INBOUND', '#ff8a8a');
    }
    spawned.forEach((e: Img, i: number) => {
      const s = e.getData('kind') === 'ufo' ? 0.9 : 0.55;
      e.setScale(s * 0.2).setAlpha(0);
      (e.body as Phaser.Physics.Arcade.Body).setSize(e.width * 0.8, e.height * 0.7, true);
      scene.tweens.add({ targets: e, scale: s, alpha: 1, duration: 500, delay: i * 30, ease: 'Back.out' });
    });
    scene.time.delayedCall(1100, () => { run.betweenWaves = false; });
  });
}

function spawnMeteor(ctx: GameContext, size: 'big' | 'med' | 'small', x?: number, y?: number): void {
  const run = runs.get(ctx);
  if (!run) return;
  const { width } = ctx;
  const m = run.meteors.create(x ?? Phaser.Math.Between(40, width - 40), y ?? -40, 'meteor_' + size) as Img;
  m.setDepth(4).setData('size', size).setData('hp', size === 'big' ? 3 : 1);
  m.setVelocity(Phaser.Math.Between(-60, 60), Phaser.Math.Between(90, 150));
  m.setAngularVelocity(Phaser.Math.Between(-90, 90));
  (m.body as Phaser.Physics.Arcade.Body).setCircle(m.width * 0.4, m.width * 0.1, m.height / 2 - m.width * 0.4);
}

function hurt(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run || run.over || ctx.scene.time.now < run.invulnerableUntil) return;
  const { scene } = ctx;
  const effects = ctx.sys.playerEffects;
  if (effects && effects.hasShield()) {
    effects.reset(); // shield consumed
    run.shield.setVisible(false);
    run.invulnerableUntil = scene.time.now + 600;
    sfxPlay(run, 'sfx_hurt');
    return;
  }
  const dead = run.combat ? run.combat.takeDamage(1) : false;
  run.hud.loseLife();
  ctx.state.score = run.hud.currentScore;
  run.invulnerableUntil = scene.time.now + INVULNERABLE_MS;
  run.pc.takeDamage(INVULNERABLE_MS);
  scene.cameras.main.shake(180, 0.008);
  sfxPlay(run, 'sfx_hurt');
  boom(scene, run.ship.x, run.ship.y, 0.7);
  if (dead || run.hud.currentLives <= 0) {
    run.over = true;
    if (run.boss) run.boss.cleanup();
    run.pc.kill();
    run.ship.setVisible(false);
    boom(scene, run.ship.x, run.ship.y, 1.8);
    sfxPlay(run, 'sfx_lose');
    ctx.state.score = run.hud.currentScore;
    scene.time.delayedCall(1300, () => ctx.gameOver({ won: false }));
    return;
  }
  scene.tweens.add({ targets: run.ship, alpha: 0.25, yoyo: true, repeat: 6, duration: 110, onComplete: () => run.ship.setAlpha(1) });
}

function sfxPlay(run: Run, key: string): void {
  run.sfx.play(key);
}

export function tick(ctx: GameContext, time: number, delta: number): void {
  const run = runs.get(ctx);
  if (!run) return;
  const { scene, width, height } = ctx;

  run.bg.tilePositionY -= delta * 0.04;
  for (const s of run.stars) {
    s.y += delta * 0.06 * s.scale;
    if (s.y > height + 4) { s.y = -4; s.x = Phaser.Math.Between(0, width); }
  }
  if (run.over) return;

  run.pc.update(delta);
  run.enemies.update(time, delta);
  if (run.combat) run.combat.update(time, delta);
  run.hud.update(time);
  if (run.boss) run.boss.update(time, delta);
  const effects = ctx.sys.playerEffects;
  if (effects) effects.update(time);
  run.shield.setPosition(run.ship.x, run.ship.y);
  run.shield.setVisible(!!(effects && effects.hasShield()));

  // prune dead projectiles from our tracking arrays
  run.playerShots = run.playerShots.filter((p) => p.active);
  run.enemyShots = run.enemyShots.filter((p) => p.active);

  const live = run.enemies.getActiveEnemies();

  // player shots vs enemies
  if (run.playerShots.length && live.length) {
    scene.physics.overlap(run.playerShots, live, (a: any, b: any) => {
      const [shot, enemy] = sorted(a, b, isShot);
      if (!shot.active || !enemy.active) return;
      shot.destroy();
      const hit = scene.add.image(shot.x, shot.y, 'laser_hit').setDepth(21).setScale(0.6);
      scene.tweens.add({ targets: hit, alpha: 0, duration: 120, onComplete: () => hit.destroy() });
      run.enemies.damage(enemy, 1);
    });
  }
  // player shots vs boss
  if (run.playerShots.length && run.bossSprite && run.boss) {
    const bs: any = run.bossSprite;
    scene.physics.overlap(run.playerShots, bs, (a: any, b: any) => {
      const [shot, bossObj] = sorted(a, b, isShot);
      if (!shot.active) return;
      shot.destroy();
      const hit = scene.add.image(shot.x, shot.y, 'laser_hit').setDepth(21).setScale(0.8);
      scene.tweens.add({ targets: hit, alpha: 0, duration: 120, onComplete: () => hit.destroy() });
      run.boss!.takeDamage(1);
      sfxPlay(run, 'sfx_explode');
    });
  }
  // player shots vs meteors
  if (run.playerShots.length) {
    scene.physics.overlap(run.playerShots, run.meteors, (a: any, b: any) => {
      const [shot, m] = sorted(a, b, isShot);
      if (!shot.active || !m.active) return;
      shot.destroy();
      const hp = Number(m.getData('hp')) - 1;
      m.setData('hp', hp);
      if (hp > 0) { m.setTint(0xffb0b0); scene.time.delayedCall(60, () => m.active && m.clearTint()); return; }
      boom(scene, m.x, m.y, m.getData('size') === 'big' ? 1.2 : 0.6);
      sfxPlay(run, 'sfx_explode');
      addScore(ctx, m.getData('size') === 'big' ? 80 : 40);
      if (m.getData('size') === 'big') {
        spawnMeteor(ctx, 'med', m.x - 14, m.y);
        spawnMeteor(ctx, 'med', m.x + 14, m.y);
      }
      m.destroy();
    });
  }

  // threats vs the ship
  if (run.enemyShots.length) {
    scene.physics.overlap(run.ship, run.enemyShots, (a: any, b: any) => {
      const shot = a === run.ship ? b : a;
      if (!shot.active) return;
      shot.destroy();
      hurt(ctx);
    });
  }
  scene.physics.overlap(run.ship, run.bossShots, (a: any, b: any) => {
    const shot = a === run.ship ? b : a;
    if (!shot.active) return;
    shot.destroy();
    hurt(ctx);
  });
  if (live.length) {
    scene.physics.overlap(run.ship, live, (a: any, b: any) => {
      const enemy = a === run.ship ? b : a;
      if (!enemy.active || scene.time.now < run.invulnerableUntil) return;
      run.enemies.damage(enemy, 99);
      hurt(ctx);
    });
  }
  scene.physics.overlap(run.ship, run.meteors, (a: any, b: any) => {
    const m = a === run.ship ? b : a;
    if (!m.active || scene.time.now < run.invulnerableUntil) return;
    boom(scene, m.x, m.y, 0.8);
    m.destroy();
    hurt(ctx);
  });
  if (ctx.sys.dropSpawner) {
    scene.physics.overlap(run.ship, ctx.sys.dropSpawner.drops, (a: any, b: any) => {
      const p = a === run.ship ? b : a;
      if (!p.active) return;
      const key = p.texture.key;
      p.destroy();
      sfxPlay(run, 'sfx_powerup');
      if (key === 'powerup_shield') {
        if (effects) effects.apply('shield' as any, time);
        banner(scene, 'SHIELD', '#7dffb0');
      } else if (key === 'powerup_bolt') {
        if (effects) effects.apply('bolt' as any, time);
        banner(scene, 'DOUBLE SHOT', '#7fd8ff');
      } else {
        addScore(ctx, 250);
      }
    });
    ctx.sys.dropSpawner.cull(time);
  }

  // meteors drift in
  if (time >= run.nextMeteorAt) {
    spawnMeteor(ctx, Math.random() < 0.45 ? 'big' : Math.random() < 0.5 ? 'med' : 'small');
    run.nextMeteorAt = time + Phaser.Math.Between(2600, 4200) - run.wave * 200;
  }
  for (const o of run.meteors.getChildren() as Img[]) if (o.active && o.y > height + 80) o.destroy();

  // wave / win progression
  if (!run.betweenWaves && live.length === 0 && !run.bossAlive) {
    addScore(ctx, 500 * run.wave);
    if (run.wave >= WAVES) {
      run.over = true;
      ctx.state.score = run.hud.currentScore;
      banner(scene, 'SECTOR CLEAR!', '#7dffb0');
      scene.time.delayedCall(1600, () => ctx.gameOver({ won: true }));
    } else {
      nextWave(ctx);
    }
  }
}