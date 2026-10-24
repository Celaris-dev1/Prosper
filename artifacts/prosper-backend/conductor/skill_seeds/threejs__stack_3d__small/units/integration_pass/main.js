// TOWER STACK: wiring. The stacking rules (tower/Stack.js) and the tower view (world/TowerView.js) are units; this
// file owns the one-button input (key, click, tap), the camera that rises with the tower, combo sounds that climb in
// pitch, the score and the end, and the attract-mode bot stacking behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs, damp } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { Stack, botDrop, STACK } from '../tower/Stack.js';
import { TowerView, PALETTES } from '../world/TowerView.js';

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'stack3d', title: 'TOWER STACK', speed: STACK.speed, speedUp: STACK.speedUp, perfect: STACK.perfect, size: STACK.size, goal: 0, palette: 'sunset', look: 'pastel', accent: '#ffffff', accent2: '#ff8a5a', ...CFG },
    { speed: { min: 1, max: 6 }, speedUp: { min: 0, max: 0.1 }, perfect: { min: 0.02, max: 0.3 }, size: { min: 1.5, max: 5 }, goal: { min: 0, max: 500, int: true },
      palette: { choices: Object.keys(PALETTES) }, look: { choices: ['pastel', 'day', 'dusk', 'night'] } });

  const game = new Game({
    title: K.title, subtitle: K.goal ? `Stack ${K.goal} slabs.` : 'Drop each slab on the one below. Overhangs fall off. How high can you go?',
    help: [['SPACE / CLICK / TAP', 'drop the slab'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#2a1f3a' }, bestKey: 'stack3d', bloom: 0.2,
  });
  const I = game.input;
  I.bindings.drop = ['Space', 'Mouse0', 'KeyW', 'ArrowUp', 'Pad0'];
  I.setTouchButtons([{ label: 'DROP', action: 'drop' }], { stick: false });
  let tapped = false;
  addEventListener('pointerdown', (e) => { if (game.mode === 'playing' && e.target && e.target.tagName === 'CANVAS') tapped = true; });

  const AU = 'asset_manifest/audio/';
  const sounds = { place: 'tone1', perfect: 'pepSound3', grow: 'powerUp5', miss: 'lowDown', cut: 'impactPlate_medium_000', milestone: 'phaserUp3', goal: 'jingles_NES12' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ models: {}, sounds });
  game.applyLook(K.look, { fog: 0 });
  game.scene.traverse((o) => { if (o.name === 'sky_dome') o.visible = false; });     // the tower's own backdrop replaces the look's sky

  const opts = { speed: K.speed, speedUp: K.speedUp, perfect: K.perfect, size: K.size };
  const stack = new Stack(opts), view = new TowerView(game, { palette: K.palette });
  let demo = true, camY = 0, shake = 0, botRng = Math.random;
  function reset(isDemo) { demo = isDemo; stack.o = { ...STACK, ...opts }; stack.reset(); view.build(stack); camY = 0; }
  reset(true);

  const hud = { score: game.ui.chip('tc', 'HEIGHT', '0'), combo: game.ui.chip('tr', 'COMBO', '0') };
  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ stack: () => stack, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));

  let startedAt = 0;
  game.onStart = () => { reset(false); tapped = false; startedAt = performance.now(); game.audio.play('confirm'); };

  function handle(live) {
    for (const e of stack.events.splice(0)) {
      const [k] = e;
      if (k === 'perfect') { view.perfect(stack.top()); if (live) { game.audio.play(e[1] >= STACK.growAfter ? 'grow' : 'perfect', { volume: 0.55, pitch: Math.min(2, 1 + (e[1] - 1) * 0.07) }); if (e[1] >= 2) game.ui.toast(`PERFECT ×${e[1]}`, 700); } }
      else if (k === 'cut') { if (live) { game.audio.play('place', { volume: 0.4, pitch: 0.9 + Math.random() * 0.2 }); game.audio.play('cut', { volume: 0.25 }); } shake = 0.12; }
      else if (k === 'miss') { if (live) game.audio.play('miss'); shake = 0.3; }
    }
  }

  game.onUpdate = (dt) => {
    stack.step(dt);
    if ((I.pressed('drop') || tapped) && performance.now() - startedAt > 250) { tapped = false; stack.drop(); handle(true); game.score = stack.score;
      if (stack.score && stack.score % 25 === 0 && !stack.over) { game.audio.play('milestone', { volume: 0.5 }); game.ui.banner(String(stack.score), 800); host.emit('milestone', stack.score); }
      if (K.goal && stack.score >= K.goal) { game.audio.play('goal'); game.win(`${stack.score} slabs · ${stack.perfects} perfect`, stack.score + stack.perfects * 2); }
    }
    if (stack.over && game.mode === 'playing') game.lose(`${stack.score} slabs · ${stack.perfects} perfect`, stack.score);
  };

  game.onRender = (dt) => {
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) {
      // attract mode: a good (not perfect) bot stacks behind the menu
      const h = Math.min(dt, 1 / 30); stack.step(h);
      if (botDrop(stack, { err: 0.12, r: botRng })) { stack.drop(); handle(false); }
      if (stack.over || stack.score > 60) reset(true);
    }
    view.update(dt, stack);
    const topY = stack.top().y; camY = damp(camY, topY, 3, dt); shake = Math.max(0, shake - dt);
    const s = shake * (Math.random() - 0.5), aspect = innerWidth / Math.max(1, innerHeight), back = aspect < 0.8 ? 1.5 : 1;
    game.camera.fov = 35; game.camera.position.set(9 * back + s, camY + 7.5 * back, 9 * back + s); game.camera.lookAt(0, camY + 0.6, 0); game.camera.updateProjectionMatrix();
    if (game.mode === 'playing') { hud.score.set(stack.score); hud.combo.set(stack.combo); }
  };
  game.state = () => ({ mode: game.mode, score: stack.score, combo: stack.combo, perfects: stack.perfects, over: stack.over, top: stack.top(), axis: stack.moving && stack.moving.axis });
  window.__stack = { stack: () => stack, bot: (err = 0) => botDrop(stack, { err }) };
}
main().catch((e) => { console.error('[stack] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
