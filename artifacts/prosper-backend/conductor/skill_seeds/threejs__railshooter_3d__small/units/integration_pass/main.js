// STAR LANCER: wiring. The stage, enemies, weapons, damage, boss and the bot pilot (rail/Rail.js), deep space
// (world/Space.js) and the music (world/Music.js) are units; this file owns the controls (steer, lasers, hold-and-release
// lock-on missiles, barrel rolls, boost and brake), turning the run's events into explosions, flashes, score pops,
// sounds and banners, the chase camera with shake, the HUD (shield, boost, missiles, progress, combo), the boss
// warning and stage-clear results, and the attract mode where the bot pilot flies behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { R, Run, botPilot, mulberry } from '../rail/Rail.js';
import { Space } from '../world/Space.js';
import { Theme } from '../world/Music.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'rail3d', title: 'STAR LANCER', length: 5000, density: 1, shield: 100, damage: 1, bossHp: 1, speed: 1, invertY: false, music: true, hull: '#3a8ae8', enemy: '#e8342a', laser: '#4aff8a', nebula1: '#5a1a8a', nebula2: '#0a6a8a', planet: '#c8784a', accent: '#4aff8a', accent2: '#ff5a3a', ...CFG },
    { length: { min: 1500, max: 12000, int: true }, density: { min: 0.5, max: 2 }, shield: { min: 30, max: 300, int: true }, damage: { min: 0.25, max: 3 }, bossHp: { min: 0.25, max: 4 }, speed: { min: 0.6, max: 1.6 } });

  const game = new Game({
    title: K.title, subtitle: 'Fly the rail through the asteroid belt, break the enemy squadrons and bring down the mothership. Hold LOCK to paint up to four targets, release to fire missiles.',
    help: [['W A S D / ARROWS', 'steer'], ['SPACE (hold)', 'lasers'], ['SHIFT hold · release', 'lock on · fire missiles'], ['Q / E', 'barrel roll (deflects shots)'], ['F · C', 'boost · brake'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#05040c' }, bestKey: 'rail3d', bloom: 0.9,
  });
  const I = game.input;
  I.bindings.fire = ['Space', 'Mouse0', 'KeyJ', 'Pad0']; I.bindings.lock = ['ShiftLeft', 'ShiftRight', 'KeyK', 'Mouse2', 'Pad1']; I.bindings.rollL = ['KeyQ', 'Pad4']; I.bindings.rollR = ['KeyE', 'Pad5']; I.bindings.boost = ['KeyF', 'Pad7']; I.bindings.brake = ['KeyC', 'Pad6'];
  I.setTouchButtons([{ label: 'FIRE', action: 'fire' }, { label: 'LOCK', action: 'lock' }, { label: 'ROLL', action: 'rollR' }, { label: 'BOOST', action: 'boost' }], { stick: true });

  const AU = 'asset_manifest/audio/', sounds = { laser: 'laser4', laser2: 'laser7', efire: 'laser9', boom: 'spaceTrash2', boom2: 'spaceTrash4', big: 'impactPunch_heavy_000', lock: 'pepSound2', missiles: 'phaserUp4', ring: 'powerUp3', pickup: 'powerUp10', hurt: 'lowRandom', roll: 'phaseJump1', deflect: 'zap2', core: 'threeTone1', boss: 'jingles_STEEL02', clear: 'jingles_HIT07', dead: 'jingles_NES14' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ sounds });
  game.scene.traverse((o) => { if (o.name === 'sky_dome' || o.isLight) o.visible = false; });
  game.scene.fog = null; game.scene.background = new THREE.Color(0x020208);
  game.camera.far = 3000; game.camera.updateProjectionMatrix();
  game.audio.stopMusic(); game.audio._wantMusic = null;
  const space = new Space(game, { hull: K.hull, enemy: K.enemy, laser: K.laser, nebula1: K.nebula1, nebula2: K.nebula2, planet: K.planet });
  const theme = new Theme(game.audio, { bpm: 132 });

  let run = null, demo = true, st = {}, rng = mulberry(9), shake = 0, overT = 0, bossWarned = false, popT = 0;
  function newRun(isDemo) { demo = isDemo; run = new Run({ seed: isDemo ? (Math.random() * 1e6) | 0 : 1 + ((Math.random() * 1e6) | 0), length: isDemo ? 2400 : K.length, density: K.density, shield: K.shield, damage: isDemo ? 0.5 : K.damage, bossHp: K.bossHp, speed: K.speed }); st = {}; overT = 0; bossWarned = false; }
  newRun(true);
  const snd = (k, o = {}) => game.audio.play(k, { volume: (o.volume ?? 0.5) * (demo ? 0.1 : 1), pitch: o.pitch ?? 1, pan: o.pan ?? 0 });

  // floating score pops
  const pops = []; function pop(text, x, y, z, big) { const d = document.createElement('div'); d.textContent = text; d.style.cssText = `position:fixed;pointer-events:none;z-index:6;font:900 ${big ? 26 : 15}px system-ui,sans-serif;color:${big ? K.accent2 : K.accent};text-shadow:0 0 8px #000,0 0 14px ${big ? K.accent2 : K.accent}88;transform:translate(-50%,-50%)`; document.body.append(d); pops.push({ d, p: new THREE.Vector3(x, y, z), t: 0 }); }

  function handleEvents() {
    for (const e of run.events) {
      const k = e[0];
      if (k === 'laser') snd(run.p.twin ? 'laser2' : 'laser', { volume: 0.12, pitch: 1.1 + Math.random() * 0.1 });
      else if (k === 'efire') snd('efire', { volume: 0.08, pitch: 0.7 });
      else if (k === 'hit') space.hitFlash(e[1]);
      else if (k === 'ping') { space.hitFlash(e[1]); snd('deflect', { volume: 0.08, pitch: 1.6 }); }
      else if (k === 'boom') { const [, kind, x, y, z, r] = e; space.explode(x, y, z, kind === 'bossCore' ? 4 : kind === 'bossTurret' ? 1.8 : Math.min(2, r)); snd(kind === 'bossCore' || kind === 'bossTurret' || kind === 'bomber' ? 'big' : Math.random() < 0.5 ? 'boom' : 'boom2', { volume: kind === 'rock' ? 0.25 : 0.45, pitch: kind === 'bossCore' ? 0.5 : 0.8 + Math.random() * 0.3 }); if (kind === 'bossCore') shake = 1.5; }
      else if (k === 'score') { const [, pts, x, y, z, m] = e; if (!demo && pts >= 100) pop(`${pts}${m > 1 ? ` x${m}` : ''}`, x, y + 1, z, pts >= 1000); }
      else if (k === 'lock') snd('lock', { volume: 0.3, pitch: 1 + run.p.lock.length * 0.12 });
      else if (k === 'missiles') { snd('missiles', { volume: 0.4 }); }
      else if (k === 'ring') { snd('ring', { volume: 0.4 }); if (!demo) game.ui.toast('Shield +8', 600); }
      else if (k === 'pickup') { snd('pickup', { volume: 0.5 }); if (!demo) game.ui.banner(e[1] === 'twin' ? 'TWIN LASERS' : e[1] === 'shield' ? 'SHIELD RESTORED' : 'MISSILES READY', 1100); }
      else if (k === 'hurt') { snd('hurt', { volume: 0.5 }); shake = Math.max(shake, 0.6); if (!demo) flashScreen(); }
      else if (k === 'roll') snd('roll', { volume: 0.3 });
      else if (k === 'deflect') snd('deflect', { volume: 0.35 });
      else if (k === 'boss') { snd('boss', { volume: 0.6 }); theme.intensity = 1; if (!demo) game.ui.banner('WARNING · MOTHERSHIP APPROACHING', 2200); }
      else if (k === 'coreOpen') { snd('core', { volume: 0.5 }); if (!demo) game.ui.banner('THE CORE IS EXPOSED', 1400); }
      else if (k === 'clear') { snd('clear', { volume: 0.7 }); if (!demo) game.ui.banner(`STAGE CLEAR · BONUS ${e[1].toLocaleString()}`, 2400); }
      else if (k === 'dead') { snd('dead', { volume: 0.6 }); space.explode(run.p.x, run.p.y, 0, 2.5); shake = 1.2; }
    }
    run.events.length = 0;
  }
  const flash = document.createElement('div'); flash.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:4;background:radial-gradient(ellipse at center, transparent 40%, #ff2a2a88);opacity:0;transition:opacity .25s'; document.body.append(flash);
  function flashScreen() { flash.style.transition = 'none'; flash.style.opacity = '1'; requestAnimationFrame(() => { flash.style.transition = 'opacity .45s'; flash.style.opacity = '0'; }); }

  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ run: () => run, addScore: (n) => { if (run) run.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));
  game.onStart = () => { newRun(false); game.score = 0; if (K.music) theme.start(); theme.intensity = 0.5; game.ui.banner('ALL SYSTEMS GO', 1100); };
  const hud = { score: game.ui.chip('tl', 'SCORE', '0'), shield: game.ui.bar('tc', 'SHIELD'), stage: game.ui.chip('tr', 'SECTOR', '0%'), info: game.ui.chip('bottom', 'MISSILES', 'READY') };

  function tick(dt, live) {
    if (!run) return;
    if (run.over) { overT += dt; run.step(0, {}); if (demo && overT > 3) newRun(true); else if (!demo && overT > 2.4 && game.mode === 'playing') { game.score = run.score; run.won ? game.win(`Stage clear · ${run.stats.kills} kills · hit ratio ${Math.round(run.stats.hits / Math.max(1, run.stats.fired) * 100)}%`, run.score) : game.lose(`Shot down at ${Math.round(run.progress() * 100)}% · ${run.stats.kills} kills`, run.score); } return; }
    let inp;
    if (demo || window.__railBot) inp = botPilot(run, { skill: 0.9, r: rng, state: st });
    else { const mv = I.axis('move'); inp = { mx: mv.x, my: K.invertY ? -mv.y : mv.y, fire: I.down('fire'), lock: I.down('lock'), roll: live && I.pressed('rollL') ? -1 : live && I.pressed('rollR') ? 1 : 0, boost: I.down('boost'), brake: I.down('brake') }; }
    run.step(dt, inp); handleEvents();
    if (!demo) game.score = run.score;
  }

  let fresh = true; const camPos = new THREE.Vector3(0, 2, 8), look = new THREE.Vector3(), v = new THREE.Vector3();
  game.onUpdate = (dt) => { tick(dt, fresh); fresh = false; };
  game.onRender = (dt) => {
    fresh = true;
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) tick(Math.min(dt, 1 / 30), false);
    if (!run) return;
    space.update(dt, run);
    // chase camera: behind and above, lagging the ship a little, rolling with its bank, shaking on hits
    const p = run.p, portrait = innerWidth / innerHeight < 0.8; shake = Math.max(0, shake - dt * 1.8);
    camPos.set(p.x * 0.72, p.y * 0.7 + 1.5, portrait ? 11 : 7.5 + (p.speed - run.cruise) * 0.05);
    look.set(p.x * 0.85, p.y * 0.85 + 0.2, -22);
    game.camera.position.lerp(camPos, Math.min(1, dt * 6)); game.camera.position.x += (Math.random() - 0.5) * shake * 0.5; game.camera.position.y += (Math.random() - 0.5) * shake * 0.5;
    game.camera.lookAt(look); game.camera.rotateZ(-p.vx * 0.006);
    const fov = (portrait ? 78 : 62) + (p.speed / run.cruise - 1) * 14; game.camera.fov += (fov - game.camera.fov) * Math.min(1, dt * 4); game.camera.updateProjectionMatrix();
    // score pops float up and fade
    for (const q of pops) { q.t += dt; q.p.z += p.speed * dt * 0.5; q.p.y += dt * 1.5; v.copy(q.p).project(game.camera); q.d.style.left = `${(v.x * 0.5 + 0.5) * innerWidth}px`; q.d.style.top = `${(-v.y * 0.5 + 0.5) * innerHeight}px`; q.d.style.opacity = String(Math.max(0, 1 - q.t)); }
    for (const q of pops.filter((q) => q.t > 1)) q.d.remove(); pops.splice(0, pops.length, ...pops.filter((q) => q.t <= 1));
    theme.intensity = run.boss ? 1 : 0.4 + run.progress() * 0.4; if (game.mode !== 'playing' && theme.on && game.mode !== 'paused') theme.stop();
    if (game.mode === 'playing' && !demo) {
      hud.score.set(run.score.toLocaleString() + (run.combo >= 2 ? `  x${1 + Math.floor(run.combo / 2) * 0.5}` : '')); hud.shield.set(p.shield / p.maxShield);
      hud.stage.set(run.boss ? 'BOSS' : `${Math.round(run.progress() * 100)}%`);
      hud.info.set(p.locking ? `LOCK ${p.lock.length}/4` : p.missileCd > 0 ? `MISSILES ${p.missileCd.toFixed(1)}s` : 'MISSILES READY' + (p.boost < 0.99 ? ` · BOOST ${Math.round(p.boost * 100)}%` : '') + (p.twin ? ' · TWIN' : ''));
    }
  };
  game.state = () => ({ mode: game.mode, demo, shield: run && Math.round(run.p.shield), score: run && run.score, progress: run && +run.progress().toFixed(3), kills: run && run.stats.kills, boss: !!(run && run.boss), over: run && run.over, won: run && run.won, ship: run && { x: +run.p.x.toFixed(2), y: +run.p.y.toFixed(2) } });
  window.__rail = { run: () => run, bot: (on = true) => { window.__railBot = on; }, skipTo: (f = 0.9) => { if (run) { run.d = run.stage.bossAt * f; const i = run.stage.ev.findIndex((e) => e.d > run.d); run.next = i < 0 ? run.stage.ev.length : i; } } };
  void R;
}
main().catch((e) => { console.error('[rail] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
