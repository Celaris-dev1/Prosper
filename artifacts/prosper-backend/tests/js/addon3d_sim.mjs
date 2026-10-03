// Headless add-on check: the real host and runner with the real city and the three city-builder add-ons (a fake scene/assets stand in for three.js rendering).
import * as THREE from 'three';
import { AddonHost, AddonRunner } from '../../conductor/addons/runtime3d/host.js';
import { addon as dayNight, sample } from '../../conductor/addons/strategy_3d/day_night/index.js';
import { addon as events, EVENTS } from '../../conductor/addons/strategy_3d/random_events/index.js';
import { addon as ships, payout } from '../../conductor/addons/strategy_3d/trade_ships/index.js';
import { addon as extraWaves, build as buildWaves } from '../../conductor/addons/strategy_3d/extra_waves/index.js';
import { addon as airstrike, strike } from '../../conductor/addons/strategy_3d/airstrike/index.js';
import { WAVES, WaveSystem } from '../../conductor/skill_seeds/threejs__strategy_3d__small/units/wave_system/Waves.js';
import { addon as weather, plan as weatherPlan } from '../../conductor/addons/common_3d/weather/index.js';
import { addon as perf, overBudget } from '../../conductor/addons/common_3d/perf_overlay/index.js';
import { City } from '../../conductor/skill_seeds/threejs__city_builder__small/units/city_system/City.js';

function rig(extraCaps = {}) {
  const city = new City({ seed: 5 }), scene = new THREE.Scene(), sun = new THREE.DirectionalLight(0xffffff, 2.4); sun.position.set(-10, 20, 8); scene.add(sun);
  const log = { toasts: [], sounds: [], refreshed: 0 };
  const host = new AddonHost({});
  host.provide({ scene, sun, city, assets: { model: () => new THREE.Group() }, toWorld: (q, r) => ({ x: q * 2, z: r * 1.7 }), refresh: () => { log.refreshed++; }, toast: (t) => log.toasts.push(t), play: (n) => log.sounds.push(n), addScore: () => {}, ...extraCaps });
  return { city, scene, sun, host, log, runner: new AddonRunner(host) };
}
const dayLoop = (r, days) => { for (let i = 0; i < days; i++) { r.city.tick(); r.host.emit('day', r.city.day); for (let k = 0; k < 10; k++) r.runner.update(0.1); } };

const out = {};
// 1. the host contract
{ const h = new AddonHost({}); let n = 0; h.on('x', () => { n++; }); h.once('x', () => { n += 10; }); h.emit('x'); h.emit('x'); h.on('y', () => { throw new Error('boom'); }); h.emit('y');
  let threw = false; try { h.cap('nope'); } catch { threw = true; }
  h.provide({ a: 1, b: null, c: undefined }); out.host = { events: n === 12, throwsOnMissing: threw, hasA: h.has('a'), skipsNull: !h.has('b') && !h.has('c') }; }
// 2. a missing capability is reported, not fatal
{ const h = new AddonHost({}); h.provide({ city: new City({ seed: 1 }) }); const r = new AddonRunner(h); const rep = r.installAll([[dayNight, {}], [events, {}]]); out.missing = { dayNight: rep[0].installed, missing: rep[0].missing, events: rep[1].installed || rep[1].missing.length };
  out.missingReported = !rep[0].installed && rep[0].missing.includes('scene') && !rep[1].installed; }
// 2b. regression: the glue's city may not exist when add-ons install (the 3D gate caught day_night reading city.day on null)
{ let city = null; const view = new Proxy({}, { get: (_, k) => city[k] }); const h = new AddonHost({}); const scene = new THREE.Scene(), sun = new THREE.DirectionalLight(); scene.add(sun);
  h.provide({ scene, sun, city: view, toast() {}, play() {}, refresh() {}, assets: {}, toWorld: () => ({ x: 0, z: 0 }) }); const r = new AddonRunner(h); const rep = r.installAll([[dayNight, {}], [events, {}], [ships, {}]]);
  out.earlyInstall = rep.every((x) => x.installed); city = new City({ seed: 2 }); h.emit('start'); for (let i = 0; i < 5; i++) { city.tick(); h.emit('day', city.day); r.update(0.1); } out.earlyThenPlays = true; }
// 3. day_night changes the sun
{ const r = rig(); r.runner.installAll([[dayNight, { cycleDays: 6 }]]); r.host.emit('start'); const seen = new Set(); for (let d = 0; d < 12; d++) { dayLoop(r, 1); seen.add(r.sun.intensity.toFixed(1)); }
  out.dayNight = { varied: seen.size >= 3, positive: r.sun.intensity > 0, sample: [sample(0.25).intensity, sample(0.75).intensity], report: r.runner.report().day_night }; }
// 4. random_events fire on schedule, deterministically, and never break the economy
{ const run = () => { const r = rig(); r.runner.installAll([[events, { every: 6 }]]); r.host.emit('start'); dayLoop(r, 60); return r; };
  const a = run(), b = run(); out.events = { fired: a.runner.report().random_events.fired, deterministic: JSON.stringify(a.city.res) === JSON.stringify(b.city.res) && a.log.toasts.join() === b.log.toasts.join(), toasts: a.log.toasts.length, nonNegative: Object.values(a.city.res).every((v) => v >= 0), eventsDefined: EVENTS.length };
  const f = rig(); f.city.res = { wood: 99, stone: 99, food: 99, coins: 999 }; const g = [...f.city.cells.values()].find((c) => c.t === 'grass' && !c.b); f.city.build('house', g.q, g.r);
  const fire = EVENTS.find((e) => e.id === 'fire'); out.events.fireBurnsAHouse = fire.apply(f.city, () => 0) === true && f.city.owned('house') === 0;
  const nofire = rig(); nofire.runner.installAll([[events, { every: 3, fires: false }]]); nofire.host.emit('start'); dayLoop(nofire, 50); out.events.noFiresOption = nofire.log.toasts.length >= 3 && !nofire.log.toasts.some((t) => t.startsWith('FIRE')); }
// 5. trade_ships pay more with markets and a ship is added and removed
{ const r = rig(); r.runner.installAll([[ships, { every: 4 }]]); r.host.emit('start'); r.city.res = { wood: 99, stone: 99, food: 99, coins: 0 };
  const sail = () => { dayLoop(r, 4); let guard = 0; while (r.runner.report().trade_ships.state !== 'idle' && guard++ < 400) r.runner.update(0.1); };
  const c0 = r.city.res.coins; sail(); const afterOne = r.city.res.coins - c0 - r.city.rates().coins * 4; out.ships = { docked: r.runner.report().trade_ships.docked, paidAtLeastBase: r.runner.report().trade_ships.paid >= 20, payouts: [payout(0, {}), payout(3, {})], shipRemoved: !r.scene.children.some((o) => o.name === 'merchant'), afterOne: afterOne >= 0 }; }
// 6. self tests and the combined state for the play gate
{ const r = rig(); r.runner.installAll([[dayNight, {}], [events, {}], [ships, {}]]); r.host.emit('start'); out.selfTests = null; out.reportKeys = Object.keys(r.runner.report()).sort(); out.allInstalled = Object.values(r.runner.report()).every((x) => x.installed); }
out.selfTests = await (async () => { const r = rig(); r.runner.installAll([[dayNight, {}], [events, {}], [ships, {}]]); return await r.runner.selfTestAll(); })();
// 7. tower defense add-ons against the real wave table and wave system
{ const table = WAVES, n0 = table.length;   // the real shared table, restored at the end of this block
  const fake = { total: 10 }; const h = new AddonHost({}); const toasts = []; h.provide({ waves: fake, waveData: table, toast: (t) => toasts.push(t) });
  const r = new AddonRunner(h); r.installAll([[extraWaves, { count: 5, growth: 0.22 }]]); h.emit('start');
  const extra = table.slice(n0); const sumN = (w) => w.reduce((n, g) => n + g[1], 0);
  out.extraWaves = { added: table.length - n0, total: fake.total, harder: sumN(extra[4]) > sumN(table[n0 - 1]), bossEveryThird: extra.map((w, i) => w.some((g) => g[0] === 'boss') === ((i + 1) % 3 === 0)).every(Boolean), toast: toasts[0], validKinds: extra.every((w) => w.every(([k, c, g]) => ['scout', 'grunt', 'heavy', 'boss'].includes(k) && c >= 1 && g > 0)) };
  const board = { walker: { length: 50, at: (d, o) => (o || new THREE.Vector3()).set(d, 1.5, 0) }, };
  const wsys = new WaveSystem({ scene: new THREE.Scene(), assets: { model: () => new THREE.Group() } }, board, { waves: 10 }); wsys.total = fake.total; let waves = 0; while (wsys.startNext()) { waves++; wsys.running = false; }
  out.extraWaves.systemPlaysAll = waves === 15 && wsys.index === 14;
  h.emit('start'); out.extraWaves.noDoubleAdd = fake.total === 15 && table.length === n0 + 5; table.length = n0; }
{ const keys = {}; globalThis.addEventListener = (t, f) => { keys[t] = f; }; globalThis.removeEventListener = () => {};
  const sc = new THREE.Scene(); let playing = true, shakes = 0; const toasts = []; const mk = (hp) => ({ hp, dead: false, pos: new THREE.Vector3(3, 1.5, 4), hurt(d) { this.hp -= d; if (this.hp <= 0) this.dead = true; return this.dead; } });
  const enemies = [mk(100), mk(500)]; const h = new AddonHost({}); h.provide({ scene: sc, waves: { enemies }, isPlaying: () => playing, shake: () => { shakes++; }, toast: (t) => toasts.push(t), play() {} });
  const r = new AddonRunner(h); r.installAll([[airstrike, { cooldown: 10, damage: 240 }]]); h.emit('start'); const inst = r.items[0].inst;
  const first = (keys.keydown({ code: 'KeyB' }), r.report().airstrike.uses === 1), second = inst.fire(); const ringsAfter = sc.children.length; for (let i = 0; i < 12; i++) r.update(0.1);
  const ringsGone = sc.children.length === 0; const cooling = r.report().airstrike.cooldownLeft > 8; r.update(10); const ready = r.report().airstrike.ready;
  playing = false; const whilePaused = inst.fire(); playing = true; enemies.push(mk(50)); const third = inst.fire();
  out.airstrike = { first, installed: r.report().airstrike.installed, secondBlockedByCooldown: second === false, ringsSpawned: ringsAfter === 2, ringsCleaned: ringsGone, killedOne: enemies[0].dead && !enemies[1].dead, cooling, ready, notWhilePaused: whilePaused === false, third, shakes, report: r.report().airstrike, toastCooldown: toasts.some((t) => t.startsWith('AIRSTRIKE IN')) };
  out.strikeCounts = strike([{ dead: true, hurt() { throw new Error('x'); } }, mk(10), mk(1000)], 100); }
// 8. common 3D add-ons: weather and the performance overlay run against fake capabilities
{ const p1 = weatherPlan(3600, { clearSeconds: 55, fallSeconds: 35, kind: 'auto', seed: 7 }), p2 = weatherPlan(3600, { clearSeconds: 55, fallSeconds: 35, kind: 'auto', seed: 7 });
  const run = (reduced) => { const scene = new THREE.Scene(); scene.fog = new THREE.FogExp2(0x9fd0f0, 0.01); const camera = new THREE.PerspectiveCamera(); camera.position.set(5, 3, 5);
    const h = new AddonHost({}); h.provide({ scene, camera, a11y: { reducedMotion: reduced } }); const r = new AddonRunner(h); r.installAll([[weather, { kind: 'rain', clearSeconds: 5, fallSeconds: 20, particles: 300 }]]); h.emit('start');
    let maxFog = 0, sawParticles = false, minY = 1e9, maxY = -1e9; const pts = scene.children.find((c) => c.name === 'weather');
    for (let i = 0; i < 1500; i++) { r.update(0.05); maxFog = Math.max(maxFog, scene.fog.density); if (pts.visible) { sawParticles = true; const a = pts.geometry.attributes.position.array; for (let k = 1; k < a.length; k += 3) { minY = Math.min(minY, a[k]); maxY = Math.max(maxY, a[k]); } } }
    return { installed: r.report().weather.installed, falls: r.report().weather.falls, maxFog, sawParticles, inBox: minY >= -1 && maxY <= 19, follows: pts.position.x === 5, report: r.report().weather }; };
  const normal = run(false), calm = run(true);
  out.weather = { planDeterministic: JSON.stringify(p1) === JSON.stringify(p2), planOrdered: p1.every((x, i) => x.to > x.from && (i === 0 || x.from > p1[i - 1].to)), spells: p1.length, normal, calm,
    fogThickens: normal.maxFog > 0.01 * 1.5, calmKeepsFog: calm.maxFog > 0.01 * 1.5, calmNoParticles: calm.sawParticles === false, noFogOk: (() => { const sc = new THREE.Scene(); const h = new AddonHost({}); h.provide({ scene: sc, camera: new THREE.PerspectiveCamera(), a11y: { reducedMotion: false } }); const r = new AddonRunner(h); r.installAll([[weather, {}]]); for (let i = 0; i < 400; i++) r.update(0.1); return r.report().weather.installed; })() }; }
{ // fps counts animation frames, not update steps: 15 animation frames in half a (fake) second is 30 fps even though 30 fixed steps ran
  const cbs = []; globalThis.requestAnimationFrame = (f) => { cbs.push(f); return cbs.length; }; let clock = 0;
  globalThis.document = { createElement: () => ({ style: {}, setAttribute() {}, remove() {}, textContent: '' }) };
  const info = { render: { calls: 5, triangles: 5 }, autoReset: true, reset() {} }; const h = new AddonHost({}); h.provide({ renderer: { info }, uiRoot: { append() {} } });
  const r = new AddonRunner(h); r.installAll([[perf, { now: () => clock }]]);
  for (let i = 0; i < 32; i++) { clock += 1000 / 60; if (i % 2 === 0) { const f = cbs.splice(0); f.forEach((c) => c()); } r.update(1 / 60); }
  const f1 = r.report().perf_overlay.fps; delete globalThis.requestAnimationFrame; out.perfFps = { fps: f1 }; }
{ const made = []; globalThis.document = { createElement: () => { const e = { style: {}, attrs: {}, setAttribute(k, v) { this.attrs[k] = v; }, remove() { this.removed = true; }, textContent: '' }; made.push(e); return e; } };
  const root = { append(e) { (root.kids ||= []).push(e); } }; const info = { render: { calls: 120, triangles: 50000 }, autoReset: true, reset() { this.resets = (this.resets || 0) + 1; } };
  const h = new AddonHost({}); h.provide({ renderer: { info }, uiRoot: root }); const r = new AddonRunner(h); r.installAll([[perf, { maxDrawCalls: 100, maxTriangles: 600000, minFps: 30 }]]);
  for (let i = 0; i < 40; i++) r.update(1 / 60); const rep = r.report().perf_overlay;
    { const info2 = { render: { calls: 0, triangles: 0 }, autoReset: true, reset() { this.render.calls = 0; this.render.triangles = 0; } };   // a real renderer: reset zeroes the counters
    const h2 = new AddonHost({}); h2.provide({ renderer: { info: info2 }, uiRoot: root }); const r2 = new AddonRunner(h2); r2.installAll([[perf, {}]]);
    for (let i = 0; i < 60; i++) { if (i % 4 === 0) { info2.render.calls = 77; info2.render.triangles = 12345; } r2.update(1 / 60); }       // one frame drawn per four updates
    const rp = r2.report().perf_overlay; out.perfLowFps = { drawCalls: rp.drawCalls, triangles: rp.triangles }; }
  out.perf = { installed: rep.installed, autoResetOff: info.autoReset === false, resetEachUpdate: info.resets === 40, drawCalls: rep.drawCalls, triangles: rep.triangles, overBudget: rep.overBudget, fps: rep.fps, text: made[0].textContent.includes('draw calls') && made[0].textContent.includes('OVER'),
    budget: [overBudget({ drawCalls: 10, triangles: 10, fps: 60 }, { maxDrawCalls: 100, maxTriangles: 100, minFps: 30 }).length, overBudget({ drawCalls: 999, triangles: 999, fps: 5 }, { maxDrawCalls: 100, maxTriangles: 100, minFps: 30 }).length] }; }
console.log(JSON.stringify(out));
