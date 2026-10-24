// KITCHEN RUSH: wiring. The kitchen rules (kitchen/Kitchen.js) and the kitchen view (world/KitchenView.js) are units;
// this file owns input (walk, grab/put, hold to chop), the fixed three-quarter camera, the order tickets, sounds,
// the end of the shift and its stars, and the attract-mode bot chef cooking behind the menu.
import * as THREE from 'three';
import { Game, defineKnobs } from '../runtime/index.js';
import { AddonHost, AddonRunner } from '../addons/host.js';
import { ADDONS } from '../addons/index.js';
import { Kitchen, KITCHENS, RECIPES, botChef } from '../kitchen/Kitchen.js';
import { KitchenView, TS } from '../world/KitchenView.js';

const MENUS = { burgers: ['burger', 'tburger', 'deluxe'], salads: ['salad', 'onion'], mixed: ['salad', 'burger', 'tburger', 'deluxe'], everything: Object.keys(RECIPES) };
const SHORT = { 'bun:raw': 'bun', 'meat:cooked': 'patty', 'tomato:chopped': 'tomato', 'lettuce:chopped': 'lettuce', 'onion:chopped': 'onion' };

async function main() {
  const CFG = await fetch('asset_manifest/config.json').then((r) => r.json()).catch(() => ({}));
  const K = defineKnobs({ id: 'cooking3d', title: 'KITCHEN RUSH', kitchen: 'diner', menu: 'mixed', shift: 180, orderEvery: 22, ticket: 70, chef: 'character-female-a', look: 'day', seed: 0, accent: '#ff7a3c', accent2: '#3cc8a8', ...CFG },
    { kitchen: { choices: Object.keys(KITCHENS) }, menu: { choices: Object.keys(MENUS) }, shift: { min: 60, max: 600, int: true }, orderEvery: { min: 8, max: 60 }, ticket: { min: 30, max: 150 },
      chef: { choices: ['character-female-a', 'character-male-e'] }, look: { choices: ['day', 'dusk', 'night', 'pastel'] }, seed: { min: 0, max: 999999, int: true } });

  const game = new Game({
    title: K.title, subtitle: `Chop, cook, plate and serve before the tickets run out. A ${Math.round(K.shift / 60)}-minute shift.`,
    help: [['WASD / ARROWS / STICK', 'walk'], ['SPACE', 'grab · put down · plate · serve'], ['E (hold)', 'chop at a board'], ['ESC', 'pause']],
    theme: { accent: K.accent, accent2: K.accent2, bg: '#24160e' }, bestKey: 'cooking3d', bloom: 0.18,
  });
  const I = game.input;
  I.bindings.grab = ['Space', 'Pad0']; I.bindings.chop = ['KeyE', 'ShiftLeft', 'Pad2', 'Pad1'];
  I.setTouchButtons([{ label: 'GRAB', action: 'grab' }, { label: 'CHOP', action: 'chop' }], { stick: true });

  const C = 'asset_manifest/assets3d/', AU = 'asset_manifest/audio/', models = {};
  for (const n of ['character-female-a', 'character-male-e']) models[n] = C + 'chars/' + n + '.glb';
  for (const n of ['tomato', 'tomato-slice', 'cabbage', 'onion', 'onion-half', 'meat-patty', 'loaf-round', 'plate', 'salad', 'burger', 'burger-cheese', 'burger-cheese-double', 'cutting-board', 'cooking-knife', 'frying-pan', 'pot-stew', 'carton', 'bag']) models[n] = C + 'food/' + n + '.glb';
  for (const n of ['kitchenCabinet', 'kitchenStove', 'kitchenSink', 'kitchenFridge', 'kitchenBar', 'kitchenBarEnd', 'kitchenCabinetUpper', 'trashcan', 'wall', 'wallWindow', 'kitchenCoffeeMachine', 'kitchenMicrowave']) models[n] = C + 'furniture/' + n + '.glb';
  const sounds = { chop: 'knifeSlice', chop2: 'knifeSlice2', coins: 'handleCoins', pan: 'metalPot1', grab: 'cloth1', bell: 'impactBell_heavy_000', put: 'impactPlate_light_000', pick: 'pepSound1', burnt: 'lowDown', wrong: 'error_004', bin: 'drop_002', win: 'jingles_PIZZI00', lose: 'jingles_PIZZI08' };
  for (const k of Object.keys(sounds)) sounds[k] = AU + sounds[k] + '.ogg';
  await game.boot({ models, sounds });
  game.applyLook(K.look, { fog: 0 });
  // warm kitchen lights
  const fill = new THREE.PointLight(0xffd9a8, K.look === 'night' ? 30 : 14, 18); fill.position.set(0, 5, 1); game.scene.add(fill);

  let kitchen = null, view = null, demo = true, botSt = {}, chopT = 0;
  function reset(isDemo) {
    demo = isDemo; if (view) view.dispose();
    kitchen = new Kitchen({ layout: K.kitchen, seed: K.seed || (isDemo ? 7 : Math.floor(Math.random() * 99999) + 1), shift: K.shift, recipes: MENUS[K.menu] || MENUS.mixed, orderEvery: K.orderEvery, ticket: K.ticket });
    view = new KitchenView(game, kitchen, { chef: K.chef }); botSt = {};
    for (const t of tickets.values()) t.el.remove(); tickets.clear();
  }
  // camera: fixed three-quarter view over the whole kitchen, pulled back on tall screens
  function frame() {
    const w = kitchen.w * TS, h = kitchen.h * TS, aspect = innerWidth / Math.max(1, innerHeight), fit = Math.max(w / aspect, h) * 1.0;
    game.camera.fov = 45; game.camera.position.set(0, fit * 1.0 + 1.5, fit * 0.72 + 2.2); game.camera.lookAt(0, 0, 0.3); game.camera.updateProjectionMatrix();
  }
  const tickets = new Map();
  reset(true); frame(); addEventListener('resize', frame);

  const hud = { score: game.ui.chip('tl', 'TIPS', '$0'), served: game.ui.chip('tl', 'SERVED', '0'), time: game.ui.chip('tr', 'SHIFT', '3:00'), stars: game.ui.chip('tr', 'STARS', '☆☆☆') };
  const host = new AddonHost({}), addons = new AddonRunner(host);
  host.provide(game.addonCaps()); host.provide({ kitchen: () => kitchen, addScore: (n) => { game.score += n; } }); addons.installAll(ADDONS); window.__prosperAddonTest = () => addons.selfTestAll();
  game.hooks.start.push(() => host.emit('start')); game.hooks.over.push((won) => host.emit(won ? 'won' : 'lost'));
  game.hooks.update.push((dt) => addons.update(dt)); game.hooks.state.push(() => ({ addons: addons.report() }));

  game.onStart = () => { reset(false); frame(); game.audio.play('bell'); game.ui.banner('SERVICE!', 1100); };

  function syncTickets() {
    const live = new Set();
    for (const o of kitchen.orders) {
      live.add(o.id); let t = tickets.get(o.id);
      if (!t) { const r = RECIPES[o.recipe]; t = game.ui.bar('tc', `${r.name.toUpperCase()} · ${r.items.map((x) => SHORT[x] || x).join(' + ')}`); tickets.set(o.id, t); }
      t.set(o.left / o.time); t.el.style.opacity = o.left < 15 ? String(0.55 + 0.45 * Math.abs(Math.sin(performance.now() * 0.01))) : '1';
    }
    for (const [id, t] of tickets) if (!live.has(id)) { t.el.remove(); tickets.delete(id); }
  }
  function events(live) {
    for (const e of kitchen.events.splice(0)) {
      const [kind] = e; if (!live && kind !== 'chopped') continue;
      if (kind === 'take' || kind === 'plate-take' || kind === 'pick') game.audio.play('grab', { volume: 0.5 });
      else if (kind === 'put' || kind === 'plate') game.audio.play('put', { volume: 0.45 });
      else if (kind === 'chopped') { if (live) game.audio.play('pick', { volume: 0.5 }); }
      else if (kind === 'cooked') game.audio.play('pan', { volume: 0.4 });
      else if (kind === 'burnt') { game.audio.play('burnt'); game.ui.toast('BURNT!', 900); }
      else if (kind === 'bin') game.audio.play('bin', { volume: 0.5 });
      else if (kind === 'order') game.audio.play('bell', { volume: 0.5 });
      else if (kind === 'served') { game.audio.play('coins'); game.ui.toast(`${RECIPES[e[1]].name.toUpperCase()} +$${e[2]}${e[3] ? ` (tip $${e[3]})` : ''}`, 1200); host.emit('served', e[1]); }
      else if (kind === 'wrong') { game.audio.play('wrong'); game.ui.toast('NOBODY ORDERED THAT', 1000); }
      else if (kind === 'missed') { game.audio.play('wrong', { volume: 0.6 }); game.ui.toast('AN ORDER WALKED OUT', 1000); }
      else if (kind === 'shift-over') {
        const s = kitchen.stars(), line = `${'★'.repeat(s)}${'☆'.repeat(3 - s)} · ${kitchen.served} dishes · $${kitchen.score}`;
        if (s >= 1) { game.audio.play('win'); game.win(line, kitchen.score + s * 100); } else { game.audio.play('lose'); game.lose(line + ' · not enough for a star', kitchen.score); }
      }
    }
  }

  let ctl = {};
  game.onUpdate = (dt) => {
    const mv = I.axis('move');
    kitchen.move({ x: mv.x, z: -mv.y }, dt);                // camera looks north: up on the stick walks away from it
    if (I.pressed('grab')) kitchen.interact();
    const working = I.down('chop') && kitchen.work(dt);
    if (working) { chopT -= dt; if (chopT <= 0) { chopT = 0.28; game.audio.play(Math.random() < 0.5 ? 'chop' : 'chop2', { volume: 0.5 }); } }
    ctl = { work: working };
    kitchen.step(dt); game.score = kitchen.score; events(true);
  };

  game.onRender = (dt) => {
    if (game.mode === 'menu' || game.mode === 'loading' || (game.mode === 'over' && demo)) {
      // attract mode: the bot chef runs a shift behind the menu
      const h = Math.min(dt, 1 / 30); botSt.dt = h; const c = botChef(kitchen, botSt);
      kitchen.move(c.move, h); if (c.interact) kitchen.interact(); const w = c.work && kitchen.work(h); ctl = { work: w };
      kitchen.step(h); events(false); if (kitchen.over) reset(true);
    }
    view.update(dt, ctl);
    if (game.mode === 'playing') {
      syncTickets();
      const left = Math.max(0, kitchen.shift - kitchen.t), s = kitchen.stars();
      hud.score.set('$' + kitchen.score); hud.served.set(kitchen.served); hud.time.set(`${Math.floor(left / 60)}:${String(Math.floor(left % 60)).padStart(2, '0')}`); hud.stars.set('★'.repeat(s) + '☆'.repeat(3 - s));
      hud.time.el.style.color = left < 20 ? '#ff6a6a' : '';
    }
  };
  game.state = () => ({ mode: game.mode, score: kitchen.score, served: kitchen.served, missed: kitchen.missed, orders: kitchen.orders.map((o) => o.recipe), holding: kitchen.chef.hold ? (kitchen.chef.hold.plate ? 'plate' : kitchen.chef.hold.kind) : null, x: +kitchen.chef.x.toFixed(2), z: +kitchen.chef.z.toFixed(2), t: +kitchen.t.toFixed(1), stars: kitchen.stars() });
  window.__cooking = { kitchen: () => kitchen, bot: () => botChef(kitchen, botSt) };
}
main().catch((e) => { console.error('[cooking] failed to start', e); const d = document.createElement('pre'); d.style.cssText = 'color:#f66;padding:16px;font:12px monospace'; d.textContent = 'failed to start: ' + (e && e.stack || e); document.body.append(d); });
