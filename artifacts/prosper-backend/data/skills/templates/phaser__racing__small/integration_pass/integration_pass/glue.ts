import Phaser from 'phaser';
import { TrackSystem, CarController, AiDriver } from './systems';
import type { GameContext } from './scenes/GameScene';
import { CarFx, hudPanel } from './fx';

// Turbo Circuit: a top-down racer. Race across 3 tracks, 3 laps each, fighting
// 3 AI opponents for position. Arcade physics: weight-transfer steering, speed-
// scaled grip, off-road slowdown, and rubber-banding AI that catches up.

let TRACKS = 3;
let LAPS = 3;
const PLAYER_SCALE = 0.5;  // player car at ~60px (sprite is ~128px at scale 0.5)
const AI_SCALE = 0.5;     // AI car at ~60px too (same scale as player)
let AI_COUNT = 3;
const COUNTDOWN_DURATION = 2000;
const ENGINE_VOLUME = 0.25;
const CRASH_VOLUME = 0.35;
const PLAYER_MAX_SPEED = 280;

export interface RaceState {
  scene: Phaser.Scene;
  trackIndex: number;
  track: TrackSystem;
  player: CarController;
  actualCar: Phaser.Physics.Arcade.Image;
  aiDrivers: AiDriver[];
  aiCars: Phaser.Physics.Arcade.Image[];
  skidMarks: Phaser.GameObjects.Bitmapdata | null;
  fx: CarFx;
  smokeTimer: number;
  skidTimer: number;
  camera: Phaser.Cameras.Scene2D.Camera;
  hudLap: Phaser.GameObjects.Text;
  hudPosition: Phaser.GameObjects.Text;
  hudTimer: Phaser.GameObjects.Text;
  hudBestLap: Phaser.GameObjects.Text;
  minimap: Phaser.GameObjects.Graphics | null;
  minimapBg: Phaser.GameObjects.Image | null;
  minimapScale: number;
  raceStart: number;
  countdownUntil: number;
  bestLap: number;
  lastCheckpointTime: number;
  raceOver: boolean;
  won: boolean;
  rank: number;
  engineSound: Phaser.Sound.BaseSound | null;
}

const runs = new WeakMap<GameContext, RaceState>();

function sfx(scene: Phaser.Scene, key: string, volume = 0.3): void {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}

function formatTime(ms: number): string {
  const total = Math.max(0, Math.floor(ms / 1000));
  const m = Math.floor(total / 60);
  const s = total % 60;
  return m + ':' + String(s).padStart(2, '0');
}

function readBest(): number {
  try { return Number(localStorage.getItem('turbo_circuit_best')) || 0; } catch { return 0; }
}

function saveBest(score: number): void {
  try { if (score > readBest()) localStorage.setItem('turbo_circuit_best', String(score)); } catch { /* storage blocked */ }
}

function boom(scene: Phaser.Scene, x: number, y: number): void {
  const flash = scene.add.rectangle(x, y, 80, 80, 0xffffff).setDepth(20).setAlpha(0.6);
  scene.tweens.add({ targets: flash, alpha: 0, scale: 1.5, duration: 200, onComplete: () => flash.destroy() });
  sfx(scene, 'sfx_crash', CRASH_VOLUME);
}

function clamp(v: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, v));
}

export async function setup(ctx: GameContext): Promise<void> {
  const { scene, width, height } = ctx;
  const track: TrackSystem = ctx.sys.trackSystem;
  ctx.state.trackIndex = (ctx.state.trackIndex ?? 0);
  ctx.state.lap = 1;
  ctx.state.position = 1;

  scene.cameras.main.setBounds(0, 0, track.mapPixelWidth, track.mapPixelHeight);
  scene.cameras.main.setZoom(1);
  const fx = new CarFx(scene);

  const startPositions = track.getStartGridPositions(AI_COUNT + 1);
  const playerStartPos = track.getStartPosition();
  const startX = playerStartPos.x;
  const startY = playerStartPos.y;
  const startRotation = playerStartPos.rotation;

  const pc = new CarController({
    scene, x: startX, y: startY, texture: 'player_car',
    maxSpeed: PLAYER_MAX_SPEED, acceleration: 450, braking: 260, steering: 300, grip: 0.96,
    offRoadMultiplier: 0.45, isPlayer: true,
  }) as any;
  pc.sprite.setTexture('player_car').setScale(PLAYER_SCALE);
  pc.sprite.setDepth(6);
  pc.sprite.setRotation(startRotation);
  pc.sprite.setCollideWorldBounds(true);
  (pc.sprite.body as Phaser.Physics.Arcade.Body).setCircle(Math.max(pc.sprite.width, pc.sprite.height) * 0.42, 0, 0);
  const actualCar = pc.sprite;
  pc.setRoadFactorCallback(() => track.getTileAt(actualCar.x, actualCar.y));
  // the track is painted into one texture, so tests ask the track itself whether a point is road
  (scene as any).roadAt = (x: number, y: number) => track.getTileAt(x, y) >= 1;
  fx.addShadow(actualCar, 'player_car');

  const aiDrivers: AiDriver[] = [];
  const aiCars: Phaser.Physics.Arcade.Image[] = [];
  const aiTextures = ['ai_car', 'ai_car2', 'ai_car3'];
  // AI speeds at 85-100% of player top speed
  const aiSpeeds = [238, 252, 266];
  for (let i = 0; i < AI_COUNT; i++) {
    const tex = aiTextures[i] || 'ai_car';
    const pos = startPositions[i + 1];
    const ai = new AiDriver({
      scene, track, texture: tex,
      maxSpeed: aiSpeeds[i], aggression: 0.8 - i * 0.15, skill: 0.6 + i * 0.1,
      startPosition: { x: pos.x, y: pos.y, rotation: pos.rotation },
      waypointOffset: i * 15,
    });
    ai.setPlayerTarget(actualCar);
    aiDrivers.push(ai);
    aiCars.push(ai.car);
    fx.addShadow(ai.car, tex);
  }

  track.startCountdown(() => {
    const r = runs.get(ctx);
    if (!r) return;
    r.raceStart = scene.time.now;
    r.countdownUntil = 0;
    r.lastCheckpointTime = scene.time.now;
    for (const ai of r.aiDrivers) {
      ai.setRaceActive(true);
    }
  });

  const crashCb = () => {
    sfx(scene, 'sfx_crash', CRASH_VOLUME);
  };
  track.barriers.children.iterate((b: any) => {
    if (b && b.body) {
      const img = b as Phaser.Physics.Arcade.Image;
      scene.physics.add.collider(actualCar, img, crashCb);
    }
  });
  track.cones.children.iterate((c: any) => {
    if (c && c.body) {
      const img = c as Phaser.Physics.Arcade.Image;
      scene.physics.add.collider(actualCar, img, crashCb);
    }
  });
  for (const ai of aiDrivers) {
    scene.physics.add.collider(actualCar, ai.car, crashCb);
    track.barriers.children.iterate((b: any) => { if (b && b.body) scene.physics.add.collider(ai.car, b); });
  }

  const engineSound = scene.sound.add('sfx_engine', { loop: true, volume: ENGINE_VOLUME }) as Phaser.Sound.BaseSound;
  engineSound.play();

  // HUD: dark panels with gold edges, text on top. Positions are screen-fixed.
  const hudFont = { fontFamily: 'Arial Black, Arial, sans-serif', color: '#ffffff', stroke: '#05080d', strokeThickness: 5 };
  hudPanel(scene, 10, 10, 178, 46);
  const hudLap = scene.add.text(22, 18, 'LAP 1/' + LAPS, { ...hudFont, fontSize: '22px' }).setDepth(30).setScrollFactor(0);
  hudPanel(scene, width / 2 - 72, 10, 144, 34);
  const hudTimer = scene.add.text(width / 2, 27, '0:00', {
    fontFamily: 'Arial, sans-serif', fontSize: '20px', color: '#eef4ff', stroke: '#05080d', strokeThickness: 4,
  }).setOrigin(0.5).setDepth(30).setScrollFactor(0);
  hudPanel(scene, width - 188, 10, 178, 62);
  const hudPosition = scene.add.text(width - 22, 16, '1st', { ...hudFont, fontSize: '34px' }).setDepth(30).setOrigin(1, 0).setScrollFactor(0);
  const hudBestLap = scene.add.text(width - 22, 54, 'BEST ' + formatTime(readBest()), {
    fontFamily: 'Arial, sans-serif', fontSize: '14px', color: '#9fd8ff', stroke: '#05080d', strokeThickness: 3,
  }).setDepth(30).setOrigin(1, 0).setScrollFactor(0);

  // Minimap: static track picture plus moving car dots (see minimapDraw).
  const mmX = 8, mmY = height - 112, mmW = 128, mmH = 104;
  hudPanel(scene, mmX, mmY, mmW, mmH);
  const ms = track.minimapScale;
  const minimapBg = scene.add.image(mmX + (mmW - track.mapPixelWidth * ms) / 2, mmY + (mmH - track.mapPixelHeight * ms) / 2, track.minimapKey)
    .setOrigin(0).setScale(0.5).setDepth(30).setScrollFactor(0);
  const minimap = scene.add.graphics().setDepth(31).setScrollFactor(0);

  const run: RaceState = {
    scene, trackIndex: ctx.state.trackIndex, track, player: pc, actualCar, aiDrivers, aiCars, skidMarks: null,
    fx, smokeTimer: 0, skidTimer: 0,
    camera: scene.cameras.main, hudLap, hudPosition, hudTimer, hudBestLap, minimap, minimapBg,
    minimapScale: ms, raceStart: 0, countdownUntil: 0,
    bestLap: readBest(), lastCheckpointTime: 0, raceOver: false, won: false, rank: 0, engineSound,
  };
  runs.set(ctx, run);
  ctx.state.score = 0;
  refreshHud(ctx);

  scene.cameras.main.startFollow(actualCar, false, 0.1, 0.1);
}

function refreshHud(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run) return;
  const lap = Math.min(run.track.lapCount + 1, LAPS);
  run.hudLap.setText('LAP ' + lap + '/' + LAPS);

  const players = [{ car: run.actualCar, progress: getCarProgress(run.actualCar, run.track) }];
  for (const ai of run.aiDrivers) {
    players.push({ car: ai.car, progress: getCarProgress(ai.car, run.track) });
  }
  players.sort((a, b) => b.progress - a.progress);
  const pos = players.findIndex(p => p.car === run.actualCar) + 1;
  run.rank = pos;
  const posText = ['1st', '2nd', '3rd', '4th'][pos - 1] || (String(pos) + 'th');
  run.hudPosition.setText(posText);
  run.hudPosition.setColor(['#ffd54a', '#e3eaf3', '#e8a878', '#ffffff'][pos - 1] || '#ffffff');

  if (run.raceStart > 0 && run.countdownUntil === 0 && !run.raceOver) {
    run.hudTimer.setText(formatTime(ctx.scene.time.now - run.raceStart));
  }
}

function getCarProgress(car: Phaser.Physics.Arcade.Image, track: TrackSystem): number {
  const wpCount = track.checkpoints.length;
  if (wpCount < 2) return 0;
  let bestProgress = 0;
  for (let i = 0; i < wpCount; i++) {
    const wp = track.checkpoints[i];
    if (!wp) continue;
    const dx = car.x - wp.x, dy = car.y - wp.y;
    const dist = Math.hypot(dx, dy);
    if (dist < wp.radius * 1.5) {
      bestProgress = Math.max(bestProgress, i + 1 + (wpCount - i - 1) * (1 - Math.min(1, dist / wp.radius)));
      break;
    }
  }
  return bestProgress;
}

function banner(scene: Phaser.Scene, text: string, color = '#7cfc00'): void {
  const { width, height } = scene.scale;
  const t = scene.add.text(width / 2, height * 0.38, text, {
    fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '44px', color, stroke: '#000', strokeThickness: 8,
  }).setOrigin(0.5).setDepth(40).setAlpha(0);
  scene.tweens.add({ targets: t, alpha: { from: 0, to: 1 }, y: -20, duration: 250, yoyo: true, repeat: 2, hold: 300, onComplete: () => { if (t.destroy) t.destroy(); } });
}

export function tick(ctx: GameContext, time: number, delta: number): void {
  const run = runs.get(ctx);
  if (!run) return;
  const { scene } = ctx;
  if (run.raceOver) return;

  const raceLive = run.raceStart > 0;
  run.player.update(delta);
  if (raceLive) {
    for (const ai of run.aiDrivers) ai.update(delta);
  }

  run.track.updateCheckpoint(
    { x: run.actualCar.x, y: run.actualCar.y, rotation: run.actualCar.rotation },
    () => onLapComplete(ctx)
  );

  if (run.countdownUntil > 0 && time >= run.countdownUntil) {
    run.countdownUntil = 0;
    run.raceStart = time;
    if (run.track.raceActive) {
      run.lastCheckpointTime = time;
    }
  }

  refreshHud(ctx);

  if (run.track.raceActive && run.track.lapCount >= LAPS) {
    finishRace(ctx, run.rank <= 3 ? 'win' : 'lose');
  }

  const cam = run.camera;
  if (run.actualCar.active) {
    cam.centerOn(run.actualCar.x, run.actualCar.y);
  }

  effectsTick(run, delta);
  minimapDraw(ctx);
}

/** Visual only: tyre smoke while drifting, dust while off the road, skid marks while drifting. */
function effectsTick(run: RaceState, delta: number): void {
  const car = run.actualCar;
  run.fx.update(delta);
  if (!car.active) return;
  const a = car.rotation - Math.PI / 2;
  const fx = Math.cos(a), fy = Math.sin(a);
  const px = -fy, py = fx;
  const speed = run.player.getSpeed();
  if (speed < 60) return;
  const drifting = run.player.isDrifting;
  const offRoad = run.track.getTileAt(car.x, car.y) < 1;
  run.smokeTimer -= delta;
  run.skidTimer -= delta;
  if (drifting && run.smokeTimer <= 0) {
    run.smokeTimer = 70;
    run.fx.emit(car.x - fx * 24 + px * 12, car.y - fy * 24 + py * 12, 0xf4f4f4, 0.9, 0.45, 520);
    run.fx.emit(car.x - fx * 24 - px * 12, car.y - fy * 24 - py * 12, 0xf4f4f4, 0.9, 0.45, 520);
  }
  if (drifting && run.skidTimer <= 0) {
    run.skidTimer = 60;
    run.track.stampSkid(car.x - fx * 24 + px * 12, car.y - fy * 24 + py * 12, car.rotation);
    run.track.stampSkid(car.x - fx * 24 - px * 12, car.y - fy * 24 - py * 12, car.rotation);
  }
  if (offRoad && run.smokeTimer <= 0) {
    run.smokeTimer = 55;
    run.fx.emit(car.x - fx * 26, car.y - fy * 26, 0xd9c28f, 1.1, 0.5, 700);
  }
}

function minimapDraw(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run || !run.minimap || !run.minimapBg) return;
  const ms = run.minimapScale;
  const g = run.minimap;
  const ox = run.minimapBg.x, oy = run.minimapBg.y;
  g.clear();
  for (const ai of run.aiDrivers) {
    if (!ai.car.active) continue;
    g.fillStyle(0x05080d, 0.8).fillCircle(ox + ai.car.x * ms, oy + ai.car.y * ms, 3.6);
    g.fillStyle(0xffffff, 1).fillCircle(ox + ai.car.x * ms, oy + ai.car.y * ms, 2.4);
  }
  if (run.actualCar.active) {
    const px = ox + run.actualCar.x * ms, py = oy + run.actualCar.y * ms;
    g.fillStyle(0x05080d, 0.9).fillCircle(px, py, 4.6);
    g.fillStyle(0xffd54a, 1).fillCircle(px, py, 3.4);
  }
}

function onLapComplete(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run || run.raceOver) return;
  const lapTime = ctx.scene.time.now - run.lastCheckpointTime;
  if (lapTime > 1000) {
    if (run.bestLap === 0 || lapTime < run.bestLap) {
      run.bestLap = lapTime;
      run.hudBestLap.setText('BEST ' + formatTime(lapTime));
      saveBest(lapTime);
    }
    ctx.state.score = lapTime;
  }
  run.lastCheckpointTime = ctx.scene.time.now;
  banner(ctx.scene, 'LAP ' + (run.track.lapCount + 1) + '/' + LAPS);
}

function finishRace(ctx: GameContext, result: 'win' | 'lose'): void {
  const run = runs.get(ctx);
  if (!run || run.raceOver) return;
  run.raceOver = true;
  run.won = result === 'win';
  run.track.resetRace();
  if (run.engineSound) run.engineSound.stop();

  if (run.won && run.trackIndex + 1 < TRACKS) {
    // Advance to next track
    banner(ctx.scene, 'TRACK ' + (run.trackIndex + 1) + ' COMPLETE!', '#7cfc00');
    ctx.scene.time.delayedCall(1200, () => {
      ctx.scene.scene.start('game', { trackIndex: run.trackIndex + 1 });
    });
  } else {
    // Final result
    if (run.won) {
      banner(ctx.scene, 'CHAMPION!', '#7cfc00');
    } else {
      banner(ctx.scene, 'FINISHED ' + rankText(run.rank), '#ffe47a');
    }
    ctx.scene.time.delayedCall(1200, () => {
      ctx.gameOver({ score: ctx.state.score, won: run.won, message: run.won ? 'Champion!' : 'Finished ' + rankText(run.rank) });
    });
  }
}

function rankText(rank: number): string {
  return ['1st', '2nd', '3rd', '4th'][rank - 1] || (String(rank) + 'th');
}

export function teardown(ctx: GameContext): void {
  const run = runs.get(ctx);
  if (!run) return;
  if (run.engineSound) { try { run.engineSound.stop(); } catch {} }
  try { run.fx.destroy(); } catch {}
  // Do NOT destroy ctx.sys managers — the scene owns them.
  runs.delete(ctx);
}

/** Knobs from asset_manifest/config.json (called by the preloader before the first scene; see skill_seeds/add_knobs.py). */
export function applyKnobs(c: Record<string, any>): void {
  const n = (v: any, lo: number, hi: number, d: number) => (typeof v === 'number' && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d);
  LAPS = Math.round(n(c.laps, 1, 9, LAPS));
  AI_COUNT = Math.round(n(c.aiCount, 0, 3, AI_COUNT));
  TRACKS = Math.round(n(c.tracks, 1, 3, TRACKS));
}
