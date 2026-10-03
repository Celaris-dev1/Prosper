// The dungeon add-ons against a fake dungeon glue: floors announce one rule each, the rules do what they say, combos chain and expire.
import { AddonHost, AddonRunner } from '../../conductor/addons/runtime3d/host.js';
import { addon as fm, modifierFor, MODIFIERS } from '../../conductor/addons/dungeon_3d/floor_modifiers/index.js';
import { addon as cc } from '../../conductor/addons/dungeon_3d/combo_counter/index.js';

function world(seed = 11) {
  const hero = { hp: 50, coins: 0, heal(n) { this.hp = Math.min(100, this.hp + n); } }; let enemies = [], floor = 0, score = 0, playing = true; const toasts = [];
  const host = new AddonHost({}), run = new AddonRunner(host), el = { appendChild() {} };
  host.provide({ hero, enemies: () => enemies, floorIndex: () => floor, addScore: (n) => { score += n; }, toast: (t) => toasts.push(t), play() {}, uiRoot: el, isPlaying: () => playing });
  return { hero, host, run, toasts, set enemies(v) { enemies = v; }, get score() { return score; }, set floor(v) { floor = v; } };
}
const out = {};
{
  const mods = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((i) => modifierFor(i, 11)), other = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((i) => modifierFor(i, 99));
  out.sequence = { first: mods[0], varied: new Set(mods.slice(1)).size >= 3, noRepeat: mods.every((m, i) => i < 2 || m !== mods[i - 1]), seedMatters: JSON.stringify(mods) !== JSON.stringify(other), valid: mods.slice(1).every((m) => m in MODIFIERS) };
}
{
  const results = {};
  for (const id of ['haste', 'brittle', 'vampiric', 'bounty']) {
    // find a floor whose modifier is this one
    let f = 1; while (modifierFor(f, 11) !== id && f < 60) f++;
    const w = world(); w.run.installAll([[fm, {}]]); w.host.emit('start');
    const es = [{ speed: 4, hp: 40, maxHp: 40 }, { speed: 4, hp: 40, maxHp: 40, boss: true }]; w.enemies = es; w.floor = f; w.host.emit('floor', f);
    const toast = w.toasts.at(-1); w.host.emit('kill', es[0]); w.host.emit('kill', es[1]);
    results[id] = { found: f < 60, toast: toast.startsWith(MODIFIERS[id].title), speed: es[0].speed, hp: es[0].hp, healed: w.hero.hp - 50, coins: w.hero.coins, score: w.score, rep: w.run.report().floor_modifiers };
  }
  const w = world(); w.run.installAll([[fm, {}]]); w.host.emit('start'); w.enemies = [{ speed: 4, hp: 40, maxHp: 40 }]; w.host.emit('floor', 0); results.first = { toasts: w.toasts.length, modifier: w.run.report().floor_modifiers.modifier };
  out.mods = results;
}
{
  const w = world(); w.run.installAll([[cc, { window: 3, bonus: 20 }]]); w.host.emit('start');
  w.host.emit('kill', {}); w.host.emit('kill', {}); w.host.emit('kill', {}); const mid = w.run.report().combo_counter, score = w.score;
  for (let i = 0; i < 40; i++) w.run.update(0.1); const gone = w.run.report().combo_counter;
  w.host.emit('kill', {}); const single = w.score - score;
  w.host.emit('start'); const reset = w.run.report().combo_counter;
  out.combo = { mid, score, gone, single, reset };
}
{ const w = world(); w.run.installAll([[fm, {}], [cc, {}]]); out.selfTests = await w.run.selfTestAll(); out.installed = w.run.reports.map((r) => r.installed); }
console.log(JSON.stringify(out));
