// Cooking: every kitchen has every station reachable; the bot chef runs whole shifts well; idling earns nothing.
import { Kitchen, KITCHENS, botChef, RECIPES, COOK } from '../../conductor/skill_seeds/threejs__cooking_3d__small/units/kitchen/Kitchen.js';

function shift(layout, seed, { bot = true, recipes } = {}) {
  const k = new Kitchen({ layout, seed, ...(recipes ? { recipes } : {}) }), st = {}, dt = 1 / 30, ev = {};
  while (!k.over) {
    if (bot) { st.dt = dt; const c = botChef(k, st); k.move(c.move, dt); if (c.interact) k.interact(); if (c.work) k.work(dt); }
    k.step(dt); for (const e of k.events.splice(0)) ev[e[0]] = (ev[e[0]] || 0) + 1;
  }
  return { layout, seed, score: k.score, served: k.served, missed: k.missed, stars: k.stars(), ev };
}
const out = { kitchens: [], bot: [], idle: [], rules: {} };
for (const [name, rows] of Object.entries(KITCHENS)) {
  const k = new Kitchen({ layout: name }); const need = ['T', 'L', 'M', 'B', 'C', 'S', 'P', 'W', 'X'];
  const reach = need.filter((c) => k.find(c).some((t) => k.standSpots(t.i, t.j).length && k.route(k.standSpots(t.i, t.j))));
  out.kitchens.push({ name, w: k.w, h: k.h, rect: rows.every((r) => r.length === rows[0].length), start: !!k.start, reach: reach.length, of: need.length });
}
for (const layout of Object.keys(KITCHENS)) for (const seed of [1, 2]) out.bot.push(shift(layout, seed));
out.bot.push(shift('diner', 3, { recipes: ['salad', 'onion'] }));
{ const k = new Kitchen({ layout: 'galley', recipes: ['onion', 'salad'] }); out.rules.galleyRecipes = k.recipes; }
for (const layout of Object.keys(KITCHENS)) out.idle.push(shift(layout, 1, { bot: false }));
// rules: raw food cannot be plated, a wrong dish is refused, meat burns if left
{ const k = new Kitchen({ layout: 'diner' }); k.chef.hold = { plate: [] }; const A = { i: 6, j: 0 }; k.chef.x = 6; k.chef.z = 1; k.chef.fx = 0; k.chef.fz = -1;
  k.interact(); const placed = !!k.slot(6, 0).plate; k.chef.hold = { kind: 'tomato', state: 'raw' }; const rawOk = k.interact(); out.rules.plateHolds = placed; out.rules.rawRefused = !rawOk; }
{ const k = new Kitchen({ layout: 'diner' }); const s = k.find('S')[0]; k.slot(s.i, s.j).item = { kind: 'meat', state: 'raw' }; let st = []; for (let t = 0; t < COOK.cook + COOK.burn + 1; t += 0.1) { k.step(0.1); st.push(k.slot(s.i, s.j).item.state); } out.rules.cookSeq = [...new Set(st)]; }
console.log(JSON.stringify(out));
