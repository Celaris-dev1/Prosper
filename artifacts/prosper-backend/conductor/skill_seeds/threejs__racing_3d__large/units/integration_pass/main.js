// NEON CIRCUIT: wiring. Everything gameplay-specific lives in the units; this file builds the shell, loads assets,
// creates cars and the race, and runs the frame. Knobs come from asset_manifest/config.json (and ?name=value).
import * as THREE from 'three';
import { Game, ChaseCam, Net, RemoteAvatars, defineKnobs, difficulty, clamp } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { Track } from '../track_system/Track.js';
import { Car } from '../vehicle_controller/Car.js';
import { AIDriver } from '../opponent_ai/AIDriver.js';
import { Race } from '../race_logic/Race.js';
import { Hud } from '../hud_ui/Hud.js';

async function main() {
const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
const K = defineKnobs({ id: 'racing', title: 'NEON CIRCUIT', track: 'oval', laps: 3, aiCount: 3, difficulty: 'normal', timeOfDay: 'sunset', accent: '#35e0ff', accent2: '#ff2e9a', carColor: 'Red', ...CFG },
  { track: { choices: ['oval', 'twisty', 'figure'] }, laps: { min: 1, max: 10, int: true }, aiCount: { min: 0, max: 7, int: true },
    difficulty: { choices: ['easy', 'normal', 'hard'] }, timeOfDay: { choices: ['day', 'sunset', 'night'] }, carColor: { choices: ['Red', 'Green', 'Orange', 'White'] } });
const SKY = { day: { bg: 0x9cc9ff, sun: 0xfff3dd, fog: 0xbfd8f5, hemi: [0xbfd8ff, 0x445533], intensity: 2.6, ground: '#4d7a45', hill: '#46607a' },
  sunset: { bg: 0xf29a6a, sun: 0xffb27a, fog: 0xe9a07c, hemi: [0xffd2b0, 0x3a3050], intensity: 2.2, ground: '#3f6b3a', hill: '#3a3550' },
  night: { bg: 0x070b1e, sun: 0x8fa8ff, fog: 0x0a1030, hemi: [0x30407a, 0x080a18], intensity: 1.1, ground: '#1f3a2a', hill: '#10182c' } }[K.timeOfDay];
const D = difficulty(K);

const game = new Game({
  title: K.title, subtitle: 'Three laps. Beat the pack.',
  help: [['W / UP', 'accelerate'], ['S / DOWN', 'brake, reverse'], ['A D / LEFT RIGHT', 'steer'], ['SPACE', 'handbrake drift'], ['SHIFT', 'boost'], ['ESC', 'pause']],
  theme: { accent: K.accent, accent2: K.accent2, bg: '#05060f' }, bestKey: 'racing-' + K.track, background: SKY.bg, fog: { color: SKY.fog, density: 0.0028 },
  bloom: K.timeOfDay === 'night' ? 0.55 : 0.22,
});
game.input.bindings.jump = []; game.input.bindings.brake = ['KeyS', 'ArrowDown']; game.input.bindings.drift = ['Space']; game.input.bindings.boost = ['ShiftLeft', 'ShiftRight'];
game.input.setTouchButtons([{ label: 'BOOST', action: 'boost' }, { label: 'DRIFT', action: 'drift' }, { label: 'BRAKE', action: 'brake' }]);
game.addSun({ color: SKY.sun, intensity: SKY.intensity, sky: SKY.hemi[0], ground: SKY.hemi[1], size: 70, dir: [-0.6, 0.8, 0.5] });

const COLORS = ['Red', 'Green', 'Orange', 'White'];
const KIT = 'asset_manifest/assets3d/';
const models = {};
for (const n of ['raceCarRed', 'raceCarGreen', 'raceCarOrange', 'raceCarWhite', 'lightPostLarge', 'flagRed', 'grandStandCovered', 'overheadLights']) models[n] = KIT + n + '.glb';
const AU = 'asset_manifest/audio/', sounds = {
  click: 'click_001', confirm: 'confirmation_001', powerup: 'powerUp3', coin: 'handleCoins', hit: 'impactMetal_heavy_000', win: 'jingles_HIT03', lose: 'jingles_HIT00' };
for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
await game.boot({ models, sounds });

const track = new Track(game.scene, game.assets, { name: K.track, theme: { ground: SKY.ground, hill: SKY.hill } });
const cars = [];
const player = new Car(game, track, { model: 'raceCar' + K.carColor, name: 'player', player: true });
cars.push(player);
const others = COLORS.filter((c) => c !== K.carColor);
const drivers = [];
for (let i = 0; i < K.aiCount; i++) {
  const car = new Car(game, track, { model: 'raceCar' + others[i % others.length], name: 'rival' + (i + 1) });
  cars.push(car); drivers.push(new AIDriver(car, track, { skill: clamp(0.86 + i * 0.045, 0.82, 1), lane: (i % 2 ? 1 : -1) * (1.5 + i), difficulty: D.enemySpeed }));
}
for (const c of cars) game.scene.add(c.object);
const race = new Race(track, cars, { laps: K.laps }); race.player = player;
const hud = new Hud(game, track);
const cam = new ChaseCam(game.camera, { distance: 11, height: 4.2, lookHeight: 1.2, stiffness: 7, fov: 62 });
const engine = { v: null };

// multiplayer: ?online=1 puts everyone in one room as ghost cars (no collisions between humans)
const params = new URLSearchParams(location.search);
let net = null;
const ghosts = new RemoteAvatars(game.scene, () => { const g = game.assets.model('raceCarWhite', { length: 4.6 }); g.userData.body = true; g.traverse((o) => { if (o.isMesh) { o.material = o.material.clone(); o.material.transparent = true; o.material.opacity = 0.7; } }); return g; });
async function goOnline() {
  net = new Net({ room: params.get('room') || 'race1', name: params.get('guest') || '' });
  try { await net.connect(); game.ui.toast('online: ' + net.room); } catch (e) { net = null; game.ui.setStatus('online play needs the game server'); }
}
if (params.get('online')) goOnline();

function placeGrid() {
  cars.forEach((c, i) => { c.reset(track.gridSlot(cars.length - 1 - i)); });
  race.reset();
}
// add-ons (weather, performance overlay, ...) reach the game only through this host; the common capabilities come from the runtime
const host = new AddonHost({}), runner = new AddonRunner(host);
host.provide(game.addonCaps()); host.provide({ track, player, cars, racePhase: () => race.phase, rank: (c) => race.position(c) }); runner.installAll(ADDONS); window.__prosperAddonTest = () => runner.selfTestAll();
game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
game.hooks.update.push((dt) => runner.update(dt)); game.hooks.state.push(() => ({ addons: runner.report() }));

game.onStart = () => {
  placeGrid(); game.audio.play('confirm');
  if (!engine.v) engine.v = game.audio.loop('engine', { base: 70, volume: 0.12 });
};
game.onUpdate = (dt) => {
  const inp = game.input, mv = inp.axis('move');
  player.input.throttle = Math.max(0, mv.y); player.input.brake = Math.max(0, -mv.y) || (inp.down('brake') ? 1 : 0);
  player.input.steer = -mv.x; player.input.drift = inp.down('drift'); player.input.boost = inp.down('boost');
  race.update(dt, (kind, a, b) => {
    if (kind === 'lap') host.emit('lap', a, b);
    if (kind === 'count') { game.ui.banner(String(a), 450); game.audio.play('click', { pitch: 1.2 }); }
    if (kind === 'go') { game.ui.banner('GO!', 700); game.audio.play('powerup'); }
    if (kind === 'lap' && a === player) { game.ui.toast(`LAP ${a.lap}: ${hud.fmt(b)}`); game.audio.play('coin'); }
    if (kind === 'finish' && a === player) { const p = race.position(player); game.ui.banner(p === 1 ? 'YOU WIN' : `FINISHED P${p}`, 2500); }
  });
  const racing = race.phase === 'racing';
  for (const c of cars) { if (!racing) { c.input.throttle = c.input.brake = 0; c.input.steer = 0; c.input.boost = false; } }
  for (const d of drivers) d.update(dt, player.progress);
  for (const c of cars) c.update(dt);
  // cars push each other apart
  for (let i = 0; i < cars.length; i++) for (let j = i + 1; j < cars.length; j++) {
    const a = cars[i], b = cars[j], dx = b.pos.x - a.pos.x, dz = b.pos.z - a.pos.z, d = Math.hypot(dx, dz), min = 3.4;
    if (d < min && d > 1e-4) { const k = (min - d) / 2 / d; a.pos.x -= dx * k; a.pos.z -= dz * k; b.pos.x += dx * k; b.pos.z += dz * k; if (a === player || b === player) { cam.shake.add(0.12); game.audio.play('hit', { volume: 0.5 }); } }
  }
  if (player.wall > 6) { cam.shake.add(clamp(player.wall / 40, 0, 0.5)); game.audio.play('hit', { volume: 0.6 }); }
  if (race.phase === 'finished' && game.mode === 'playing') {
    const p = race.position(player), won = p === 1;
    game.score = Math.max(0, Math.round((cars.length - p + 1) * 1000 + (isFinite(player.bestLap) ? Math.max(0, 90 - player.bestLap) * 20 : 0)));
    game.ui.showOver({ won, title: won ? 'VICTORY' : `FINISHED P${p}`, line: `Best lap ${hud.fmt(player.bestLap)} · total ${hud.fmt(player.finishTime)}`, score: game.score });
    game.mode = 'over'; game.audio.stopMusic(); game.audio.play(won ? 'win' : 'lose'); if (engine.v) { engine.v.stop(); engine.v = null; }
  }
  if (net) {
    net.sendPose(player.pos, player.heading, player.speed > 3 ? 'drive' : 'idle', 'lap=' + player.lap);
    ghosts.update(net);
  }
};
game.onRender = (dt) => {
  if (game.mode === 'menu' || game.mode === 'loading') {            // the menu orbits the grid
    const t = performance.now() / 6000, c = track.pts[0];
    game.camera.position.set(c.x + Math.sin(t) * 30, 11, c.z + Math.cos(t) * 30); game.camera.lookAt(c.x, 1.5, c.z);
    return;
  }
  if (game.mode !== 'playing' && game.mode !== 'over') return;
  cam.update(dt, player.pos, player.heading + Math.PI);
  game.camera.fov += (62 + clamp(player.speed - 40, 0, 50) * 0.35 + (player.boostLeft > 0 ? 8 : 0) - game.camera.fov) * Math.min(1, dt * 4);
  game.camera.updateProjectionMatrix();
  hud.update(race, player, cars);
  if (engine.v) engine.v.set(60 + player.speed * 3.2, game.mode === 'playing' ? 0.1 + clamp(player.speed / 120, 0, 0.14) : 0);
};
game.state = () => ({ mode: game.mode, score: game.score, lap: player.lap + 1, position: race.position(player), speed: player.kmh(), phase: race.phase, track: K.track });
}
main().catch((e) => { console.error('[racing] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
