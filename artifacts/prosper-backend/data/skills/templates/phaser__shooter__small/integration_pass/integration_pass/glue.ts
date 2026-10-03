import Phaser from 'phaser';
import { CombatSystem, EnemyAI, PlayerController } from './systems';
import type { GameContext } from './scenes/GameScene';

// Star Lancer: a vertical space shooter. The ship holds the bottom band, waves
// of alien fighters come in formation and fire back, meteors drift through,
// and downed enemies sometimes drop power-ups. Clear the final wave to win.

let LIVES = 3;
let WAVES = 5;
const INVULNERABLE_MS = 1600;
const SHIP_SCALE = 0.6;
const ENEMY_SCALE = 0.55;

type Img = Phaser.Physics.Arcade.Image;

interface Run {
  pc: PlayerController;
  ship: Img;
  enemies: EnemyAI;
  combat: CombatSystem;
  meteors: Phaser.Physics.Arcade.Group;
  drops: Phaser.Physics.Arcade.Group;
  bg: Phaser.GameObjects.TileSprite;
  stars: Phaser.GameObjects.Image[];
  shield: Phaser.GameObjects.Image;
  lifeIcons: Phaser.GameObjects.Image[];
  scoreText: Phaser.GameObjects.Text;
  waveText: Phaser.GameObjects.Text;
  lives: number;
  wave: number;
  shielded: boolean;
  doubleShotUntil: number;
  invulnerableUntil: number;
  nextMeteorAt: number;
  betweenWaves: boolean;
  over: boolean;
}

const runs = new WeakMap<GameContext, Run>();

// Phaser hands an overlap callback its pair in either order (group-vs-array
// swaps them), so sort each pair by texture before acting on it.
const isShot = (o: any) => /^laser_/.test(o?.texture?.key || '');
function sorted(a: any, b: any, first: (o: any) => boolean): [any, any] {
  return first(a) ? [a, b] : [b, a];
}

function readBest(): number {
  try { return Number(localStorage.getItem('star_lancer_best')) || 0; } catch { return 0; }
}

function saveBest(score: number): void {
  try { if (score > readBest()) localStorage.setItem('star_lancer_best', String(score)); } catch { /* storage blocked */ }
}

function sfx(scene: Phaser.Scene, key: string, volume = 0.35): void {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}

function boom(scene: Phaser.Scene, x: number, y: number, scale = 0.9): void {
  const fx = scene.add.image(x, y, 'explosion').setDepth(20).setScale(scale * 0.4).setAngle(Phaser.Math.Between(0, 359));
  scene.tweens.add({ targets: fx, scale, alpha: 0, duration: 380, ease: 'Quad.out', onComplete: () => fx.destroy() });
}

export async function setup(ctx: GameContext): Promise<void> {
  const { scene, width, height } = ctx;
  scene.physics.world.setBounds(0, 0, width, height);
  scene.cameras.main.setBackgroundColor('#0b0820');

  const bg = scene.add.tileSprite(0, 0, width, height, 'background').setOrigin(0).setDepth(-10);
  const stars = Array.from({ length: 26 }, () => scene.add.image(
    Phaser.Math.Between(0, width), Phaser.Math.Between(0, height), 'star_particle',
  ).setDepth(-9).setScale(Phaser.Math.FloatBetween(0.25, 0.7)).setAlpha(Phaser.Math.FloatBetween(0.3, 0.9)));

  // GameScene builds the CombatSystem (ctx.sys.combatSystem); tune it here.
  const combat: CombatSystem = ctx.sys.combatSystem ?? new CombatSystem(scene);
  Object.assign(combat.options, { playerFireInterval: 170, enemyFireInterval: 240, projectileSpeed: 620 });

  const pc = new PlayerController({
    scene,
    x: width / 2,
    y: height - 60,
    speed: 360,
    // keep the ship in the lower band so it always has room to dodge
    bounds: new Phaser.Geom.Rectangle(16, height * 0.45, width - 32, height * 0.55 - 8),
    fireCooldownMs: 170,
    onFire: () => {
      const run = runs.get(ctx);
      if (!run || run.over) return;
      const shot = combat.firePlayer(run.ship);
      if (!shot) return;
      if (scene.time.now < run.doubleShotUntil) {
        shot.x -= 14;
        const twin = scene.physics.add.image(shot.x + 28, shot.y, 'laser_player').setDepth(5);
        combat.playerProjectiles.add(twin);
        (twin.body as Phaser.Physics.Arcade.Body).allowGravity = false;
        twin.setVelocity(0, -620);
      }
      sfx(scene, 'sfx_laser', 0.18);
    },
  });
  const ship = pc.sprite;
  ship.setScale(SHIP_SCALE);
  (ship.body as Phaser.Physics.Arcade.Body).setSize(ship.width * 0.7, ship.height * 0.6, true);
  pc.thruster.setScale(0.6);
  // a fixed arena: the controller's camera follow would scroll the starfield
  scene.cameras.main.stopFollow();
  scene.cameras.main.setScroll(0, 0);
  combat.setPlayer(ship);

  const enemies = new EnemyAI(scene, {
    width,
    height,
    maxEnemies: 40,
    baseFireIntervalMs: 1900,
    onShoot: (enemy) => {
      const run = runs.get(ctx);
      if (!run || run.over || run.betweenWaves) return;
      const shot = combat.fireEnemy(enemy.x, enemy.y + enemy.displayHeight / 2, ship);
      if (shot) {
        shot.setRotation(Math.atan2(shot.body.velocity.y, shot.body.velocity.x) - Math.PI / 2);
        sfx(scene, 'sfx_enemy_laser', 0.1);
      }
    },
    onDestroyed: (enemy) => {
      const kind = String(enemy.getData('kind'));
      const pts = kind === 'ufo' ? 2000 : kind === 'heavy' ? 300 : kind === 'scout' ? 150 : 100;
      addScore(ctx, pts);
      boom(scene, enemy.x, enemy.y, kind === 'ufo' ? 1.6 : 0.9);
      sfx(scene, 'sfx_explode', 0.3);
      if (kind === 'ufo' || Math.random() < 0.14) dropPowerup(ctx, enemy.x, enemy.y);
    },
  });
  enemies.setTarget(ship);

  const meteors = scene.physics.add.group({ allowGravity: false });
  const drops = scene.physics.add.group({ allowGravity: false });

  const shield = scene.add.image(ship.x, ship.y, 'player_shield').setDepth(11).setScale(0.62).setVisible(false);

  const style = { fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '22px', color: '#ffffff', stroke: '#0b0820', strokeThickness: 5 };
  const scoreText = scene.add.text(16, 12, '', style).setDepth(30);
  const waveText = scene.add.text(width - 16, 12, '', style).setOrigin(1, 0).setDepth(30);
  const lifeIcons = Array.from({ length: LIVES }, (_, i) =>
    scene.add.image(20 + i * 40, height - 22, 'hud_life').setDepth(30).setScale(0.9));
  scene.add.text(width - 16, 40, 'BEST ' + readBest(), { ...style, fontSize: '14px', strokeThickness: 3 }).setOrigin(1, 0).setDepth(30);

  const run: Run = {
    pc, ship, enemies, combat, meteors, drops, bg, stars, shield, lifeIcons, scoreText, waveText,
    lives: LIVES, wave: 0, shielded: false, doubleShotUntil: 0, invulnerableUntil: 0,
    nextMeteorAt: scene.time.now + 2500, betweenWaves: true, over: false,
  };
  runs.set(ctx, run);
  ctx.state.score = 0;
  refreshHud(ctx);
  nextWave(ctx);

  // The scene frees its own display/physics objects on shutdown; tearing the
  // enemy pool down here as well crashed (its group was already cleared).
  scene.events.once('shutdown', () => { runs.delete(ctx); });
}

function addScore(ctx: GameContext, pts: number): void {
  ctx.state.score = (ctx.state.score || 0) + pts;
  refreshHud(ctx);
}

function refreshHud(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run) return;
  run.scoreText.setText('SCORE ' + (ctx.state.score || 0));
  run.waveText.setText('WAVE ' + Math.max(1, run.wave) + '/' + WAVES);
  run.lifeIcons.forEach((icon, i) => icon.setAlpha(i < run.lives ? 1 : 0.2));
}

function banner(scene: Phaser.Scene, text: string, color = '#ffe47a'): void {
  const { width, height } = scene.scale;
  const t = scene.add.text(width / 2, height * 0.38, text, {
    fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '44px', color, stroke: '#0b0820', strokeThickness: 8,
  }).setOrigin(0.5).setDepth(40).setAlpha(0);
  scene.tweens.add({ targets: t, alpha: 1, yoyo: true, hold: 900, duration: 250, onComplete: () => t.destroy() });
}

function nextWave(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run || run.over) return;
  const { scene, width } = ctx;
  run.wave += 1;
  run.betweenWaves = true;
  refreshHud(ctx);
  banner(scene, run.wave === WAVES ? 'FINAL WAVE' : 'WAVE ' + run.wave);
  scene.time.delayedCall(1500, () => {
    if (!runs.has(ctx) || run.over) return;
    const rows = Math.min(2 + Math.floor(run.wave / 2), 4);
    const cols = Math.min(4 + run.wave, 8);
    run.enemies.setDifficulty(0.7 + run.wave * 0.12);
    const spawned = run.enemies.spawnWave(rows, cols, width / 2, 70, 84, 58);
    if (run.wave === WAVES) {
      const boss = run.enemies.spawn({ x: width / 2, y: 60, kind: 'ufo', health: 30 });
      if (boss) spawned.push(boss);
    }
    // warp the formation in: fade and grow at its patrol post
    spawned.forEach((e, i) => {
      const s = e.getData('kind') === 'ufo' ? 0.9 : ENEMY_SCALE;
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

function dropPowerup(ctx: GameContext, x: number, y: number): void {
  const run = runs.get(ctx);
  if (!run) return;
  const key = Phaser.Utils.Array.GetRandom(['powerup_bolt', 'powerup_shield', 'powerup_star']);
  const p = run.drops.create(x, y, key) as Img;
  p.setDepth(6).setVelocity(0, 110);
  ctx.scene.tweens.add({ targets: p, angle: 360, duration: 2400, repeat: -1 });
}

function hurt(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run || run.over || ctx.scene.time.now < run.invulnerableUntil) return;
  const { scene } = ctx;
  if (run.shielded) {
    run.shielded = false;
    run.shield.setVisible(false);
    run.invulnerableUntil = scene.time.now + 600;
    sfx(scene, 'sfx_hurt', 0.35);
    return;
  }
  run.lives -= 1;
  refreshHud(ctx);
  run.pc.takeDamage(INVULNERABLE_MS);
  run.invulnerableUntil = scene.time.now + INVULNERABLE_MS;
  scene.cameras.main.shake(180, 0.008);
  sfx(scene, 'sfx_hurt', 0.45);
  boom(scene, run.ship.x, run.ship.y, 0.7);
  if (run.lives <= 0) {
    run.over = true;
    run.pc.kill();
    run.ship.setVisible(false);
    boom(scene, run.ship.x, run.ship.y, 1.8);
    sfx(scene, 'sfx_lose', 0.5);
    saveBest(ctx.state.score || 0);
    scene.time.delayedCall(1300, () => ctx.gameOver({ won: false }));
    return;
  }
  scene.tweens.add({ targets: run.ship, alpha: 0.25, yoyo: true, repeat: 6, duration: 110, onComplete: () => run.ship.setAlpha(1) });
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
  run.combat.update(time, delta);
  run.shield.setPosition(run.ship.x, run.ship.y);

  const live = run.enemies.getEnemies();

  // player shots vs enemies / meteors
  scene.physics.overlap(run.combat.playerProjectiles, live, (a: any, b: any) => {
    const [shot, enemy] = sorted(a, b, isShot);
    if (!shot.active || !enemy.active) return;
    shot.destroy();
    const hit = scene.add.image(shot.x, shot.y, 'laser_hit').setDepth(21).setScale(0.6);
    scene.tweens.add({ targets: hit, alpha: 0, duration: 120, onComplete: () => hit.destroy() });
    run.enemies.damage(enemy, 1);
  });
  scene.physics.overlap(run.combat.playerProjectiles, run.meteors, (a: any, b: any) => {
    const [shot, m] = sorted(a, b, isShot);
    if (!shot.active || !m.active) return;
    shot.destroy();
    const hp = Number(m.getData('hp')) - 1;
    m.setData('hp', hp);
    if (hp > 0) { m.setTint(0xffb0b0); scene.time.delayedCall(60, () => m.active && m.clearTint()); return; }
    boom(scene, m.x, m.y, m.getData('size') === 'big' ? 1.2 : 0.6);
    sfx(scene, 'sfx_explode', 0.2);
    addScore(ctx, m.getData('size') === 'big' ? 80 : 40);
    if (m.getData('size') === 'big') {
      spawnMeteor(ctx, 'med', m.x - 14, m.y);
      spawnMeteor(ctx, 'med', m.x + 14, m.y);
    }
    m.destroy();
  });

  // threats vs the ship
  scene.physics.overlap(run.ship, run.combat.enemyProjectiles, (a: any, b: any) => {
    const shot = a === run.ship ? b : a;
    if (!shot.active) return;
    shot.destroy();
    hurt(ctx);
  });
  scene.physics.overlap(run.ship, live, (a: any, b: any) => {
    const enemy = a === run.ship ? b : a;
    if (!enemy.active || scene.time.now < run.invulnerableUntil) return;
    run.enemies.damage(enemy, 99);
    hurt(ctx);
  });
  scene.physics.overlap(run.ship, run.meteors, (a: any, b: any) => {
    const m = a === run.ship ? b : a;
    if (!m.active || scene.time.now < run.invulnerableUntil) return;
    boom(scene, m.x, m.y, 0.8);
    m.destroy();
    hurt(ctx);
  });
  scene.physics.overlap(run.ship, run.drops, (a: any, b: any) => {
    const p = a === run.ship ? b : a;
    if (!p.active) return;
    const key = p.texture.key;
    p.destroy();
    sfx(scene, 'sfx_powerup', 0.4);
    if (key === 'powerup_shield') { run.shielded = true; run.shield.setVisible(true); banner(scene, 'SHIELD', '#7dffb0'); }
    else if (key === 'powerup_bolt') { run.doubleShotUntil = scene.time.now + 9000; banner(scene, 'DOUBLE SHOT', '#7fd8ff'); }
    else addScore(ctx, 250);
  });

  // meteors drift in between (and during) waves
  if (time >= run.nextMeteorAt) {
    spawnMeteor(ctx, Math.random() < 0.45 ? 'big' : Math.random() < 0.5 ? 'med' : 'small');
    run.nextMeteorAt = time + Phaser.Math.Between(2600, 4200) - run.wave * 200;
  }
  for (const g of [run.meteors, run.drops]) {
    for (const o of g.getChildren() as Img[]) if (o.active && o.y > height + 80) o.destroy();
  }

  if (!run.betweenWaves && live.length === 0) {
    addScore(ctx, 500 * run.wave);
    if (run.wave >= WAVES) {
      run.over = true;
      saveBest(ctx.state.score || 0);
      banner(scene, 'SECTOR CLEAR!', '#7dffb0');
      scene.time.delayedCall(1600, () => ctx.gameOver({ won: true, message: 'Sector Clear!' }));
    } else {
      nextWave(ctx);
    }
  }
}

/** Knobs from asset_manifest/config.json (called by the preloader before the first scene; see skill_seeds/add_knobs.py). */
export function applyKnobs(c: Record<string, any>): void {
  const n = (v: any, lo: number, hi: number, d: number) => (typeof v === 'number' && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d);
  LIVES = Math.round(n(c.lives, 1, 9, LIVES));
  WAVES = Math.round(n(c.waves, 1, 5, WAVES));
}
