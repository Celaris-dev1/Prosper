// The space-trader add-ons against a fake trader glue that uses the REAL Market: events shift real prices and then give them back; the captain only
// appears in open space and counts when shot down.
import { AddonHost, AddonRunner } from '../../conductor/addons/runtime3d/host.js';
import { Market } from '../../conductor/skill_seeds/threejs__space_trader__small/units/economy_system/Market.js';
import { addon as me, Scheduler, EVENTS } from '../../conductor/addons/space_trader/market_events/index.js';
import { addon as bh } from '../../conductor/addons/space_trader/bounty_hunter/index.js';

function world(opts = {}) {
  let market = new Market({ seed: 1 }), docked = false, playing = true; const toasts = [], list = [];
  const ship = { pos: { x: opts.x ?? 800, z: opts.z ?? 800 }, heading: 0, speed: 0 };
  const stations = [{ pos: { x: 0, z: 0 } }, { pos: { x: 520, z: -180 } }];
  const pirateSystem = { list, spawn(s, n, o) { for (let i = 0; i < n; i++) list.push({ ...o }); } };
  const host = new AddonHost({}), run = new AddonRunner(host);
  host.provide({ market: () => market, stations, ship, pirateSystem, pirates: () => list, isDocked: () => docked, isPlaying: () => playing, toast: (t) => toasts.push(t), play() {}, scene: {} });
  return { host, run, toasts, list, ship, get market() { return market; }, set docked(v) { docked = v; }, set playing(v) { playing = v; } };
}
const out = {};
{
  const w = world(); w.run.installAll([[me, { firstAt: 10, gapMin: 40, gapMax: 40, duration: 20 }]]); w.host.emit('start');
  const before = { ore: w.market.price('ferrous', 'ore'), lux: w.market.price('verdant', 'lux') };
  let ev = null, during = null, afterEnd = null, shocks = 0;
  for (let t = 0; t < 120; t++) {
    w.run.update(1);
    const a = w.run.report().market_events.active;
    if (a && !ev) { ev = a.id; const e = EVENTS.find((x) => x.id === a.id); during = { id: a.id, price: w.market.price(e.station, e.good), base: before[e.good] ?? null, e }; }
    for (const s of Object.values(w.market.book)) for (const g of Object.values(s)) if (g.shock) shocks++;
    if (ev && !a && !afterEnd) { const e = during.e; afterEnd = { price: w.market.price(e.station, e.good), shock: w.market.book[e.station][e.good].shock }; }
  }
  const e = during.e, noShock = (() => { const m = new Market({ seed: 1 }); return m.price(e.station, e.good); })();
  out.events = { first: ev, announced: w.toasts.some((t) => /STRIKE|FESTIVAL|BLOCKADE|GLUT|HARVEST/.test(t)), moved: e.shock > 0 ? during.price > noShock * 1.2 : during.price < noShock * 0.85, restored: afterEnd && afterEnd.shock === 0, fired: w.run.report().market_events.fired, backToNormalToast: w.toasts.includes('prices are back to normal') };
  const w2 = world(); w2.run.installAll([[me, { firstAt: 5, duration: 100 }]]); w2.host.emit('start'); w2.playing = false; for (let i = 0; i < 30; i++) w2.run.update(1); out.pausedNoEvents = w2.run.report().market_events.fired;
  const w3 = world(); w3.run.installAll([[me, { firstAt: 5, duration: 100 }]]); w3.host.emit('start'); for (let i = 0; i < 10; i++) w3.run.update(1); const had = w3.run.report().market_events.active !== null; w3.host.emit('start'); out.restart = { hadEvent: had, shocksCleared: Object.values(w3.market.book).every((s) => Object.values(s).every((g) => !g.shock)), fired: w3.run.report().market_events.fired };
  const s = new Scheduler(3); let n = 0; const ids = []; for (let i = 0; i < 3000; i++) { const x = s.tick(1); if (x) { n++; ids.push(x.id); } } out.scheduler = { n, noRepeat: ids.every((v, i) => !i || v !== ids[i - 1]) };
}
{
  const w = world(); w.run.installAll([[bh, { firstAt: 30, every: 60, bounty: 400, hp: 14 }]]); w.host.emit('start');
  for (let i = 0; i < 29; i++) w.run.update(1); const early = w.list.length;
  w.run.update(2); const spawned = w.list.slice(), toast = w.toasts.at(-1);
  // killed: the glue pays the bounty and emits it; the captain leaves the list
  w.list.length = 0; w.host.emit('bounty', 400); w.run.update(1); const rep = w.run.report().bounty_hunter;
  // near a station: it waits
  const w2 = world({ x: 30, z: 20 }); w2.run.installAll([[bh, { firstAt: 5 }]]); w2.host.emit('start'); for (let i = 0; i < 12; i++) w2.run.update(1); const near = w2.list.length;
  // docked: it waits; then it comes once undocked
  const w3 = world(); w3.run.installAll([[bh, { firstAt: 5 }]]); w3.host.emit('start'); w3.docked = true; for (let i = 0; i < 12; i++) w3.run.update(1); const dockedN = w3.list.length; w3.docked = false; for (let i = 0; i < 25; i++) w3.run.update(1);
  out.hunter = { early, spawned: spawned.length, hp: spawned[0] && spawned[0].hp, bounty: spawned[0] && spawned[0].bounty, named: !!(spawned[0] && spawned[0].name), toast, downed: rep.downed, hunting: rep.hunting, near, dockedN, afterUndock: w3.list.length };
}
{ const w = world(); w.run.installAll([[me, {}], [bh, {}]]); out.selfTests = await w.run.selfTestAll(); out.installed = w.run.reports.map((r) => r.installed); }
console.log(JSON.stringify(out));
