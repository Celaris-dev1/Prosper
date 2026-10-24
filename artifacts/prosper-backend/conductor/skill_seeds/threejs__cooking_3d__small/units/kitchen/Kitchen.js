// KITCHEN RUSH: the cooking game as pure logic. A kitchen is an ASCII grid of floor and counters; counters can be
// ingredient crates, chopping boards, stoves, a plate stack, the serving window or the bin. The chef walks the floor,
// carries one thing at a time (an ingredient or a plate), chops, cooks and plates dishes, and serves orders before
// their tickets run out. A planning bot chef proves a shift can be run well; standing still earns nothing.
//
// Tiles: . floor  @ chef start  # counter  T tomato  L lettuce  O onion  M meat  B buns  C chopping board
//        S stove  P plates  W serving window  X bin.   Positions are in tile units: tile (i, j) has centre (i, j).

export const KITCHENS = {
  diner: [
    '#TLOMB#WW#PS',
    'X..........S',
    '#..#CCC#...#',
    '#..#####...#',
    '#..........#',
    '#....@.....#',
    '############'],
  galley: [
    '#TLMB##WW###',
    '#..........#',
    'C....@.....P',
    'C..........P',
    '#..........#',
    '#SS##X######'],
  island: [
    '##TL#WW#MB##',
    'X..........#',
    '#..#CSSC#..P',
    '#..#####...P',
    '#.....@....#',
    '############'],
};

export const CROP = { T: 'tomato', L: 'lettuce', O: 'onion', M: 'meat', B: 'bun' };
export const RECIPES = {
  salad:   { name: 'Garden Salad',  items: ['lettuce:chopped', 'tomato:chopped'], value: 20 },
  burger:  { name: 'Burger',        items: ['bun:raw', 'meat:cooked'], value: 25 },
  tburger: { name: 'Tomato Burger', items: ['bun:raw', 'meat:cooked', 'tomato:chopped'], value: 32 },
  deluxe:  { name: 'Deluxe Burger', items: ['bun:raw', 'meat:cooked', 'tomato:chopped', 'lettuce:chopped'], value: 42 },
  onion:   { name: 'Onion Salad',   items: ['lettuce:chopped', 'onion:chopped'], value: 22 },
};
export const COOK = { chop: 1.4, cook: 4.5, burn: 9, speed: 4.2, radius: 0.32, reach: 0.75, ticket: 70 };
const CHOPPABLE = new Set(['tomato', 'lettuce', 'onion']);

export function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const key = (it) => `${it.kind}:${it.state}`;
const sameDish = (plate, recipe) => { const a = plate.map(key).sort().join(','), b = [...recipe.items].sort().join(','); return a === b; };

export class Kitchen {
  constructor({ layout = 'diner', seed = 1, shift = 180, recipes = ['salad', 'burger', 'tburger', 'deluxe'], orderEvery = 22, ticket = COOK.ticket } = {}) {
    this.rows = KITCHENS[layout] || KITCHENS.diner; this.h = this.rows.length; this.w = this.rows[0].length; this.r = rng(seed);
    // only dishes this kitchen has the crates for
    const has = new Set(this.rows.join('').split('').map((c) => CROP[c]).filter(Boolean));
    this.shift = shift; this.t = 0; this.recipes = recipes.filter((k) => RECIPES[k] && RECIPES[k].items.every((it) => has.has(it.split(':')[0])));
    if (!this.recipes.length) this.recipes = ['burger']; this.orderEvery = orderEvery; this.ticket = ticket;
    this.slots = new Map(); this.orders = []; this.events = []; this.score = 0; this.served = 0; this.missed = 0; this.nextOrder = 2; this.over = false; this.orderId = 1;
    for (let j = 0; j < this.h; j++) for (let i = 0; i < this.w; i++) {
      const c = this.at(i, j); if (c === '@') this.start = { x: i, z: j };
      if ('#CS'.includes(c)) this.slots.set(i + ',' + j, { item: null, plate: null, progress: 0 });
    }
    this.chef = { x: this.start.x, z: this.start.z, fx: 0, fz: -1, hold: null, moving: false };
  }
  at(i, j) { return (this.rows[j] && this.rows[j][i]) || '#'; }
  floor(i, j) { const c = this.at(i, j); return c === '.' || c === '@'; }
  slot(i, j) { return this.slots.get(i + ',' + j); }
  /** The counter tile the chef faces (the tile in front of them), or null if it is floor. */
  facing(ch = this.chef) { const i = Math.round(ch.x + ch.fx * COOK.reach), j = Math.round(ch.z + ch.fz * COOK.reach); return this.floor(i, j) ? null : { i, j, c: this.at(i, j) }; }

  /** Walk: dir {x, z} in -1..1 (world axes). Slides along counters. */
  move(dir, dt) {
    const ch = this.chef, m = Math.hypot(dir.x, dir.z); ch.moving = m > 0.1;
    if (!ch.moving) return;
    ch.fx = dir.x / m; ch.fz = dir.z / m;
    const sp = COOK.speed * Math.min(1, m) * dt, r = COOK.radius;
    for (const [ax, az] of [[dir.x / m * sp, 0], [0, dir.z / m * sp]]) {
      const nx = ch.x + ax, nz = ch.z + az;
      const blocked = [[-r, -r], [r, -r], [-r, r], [r, r]].some(([ox, oz]) => !this.floor(Math.round(nx + ox), Math.round(nz + oz)));
      if (!blocked) { ch.x = nx; ch.z = nz; }
    }
  }

  /** Pick up / put down / combine with whatever the chef faces. */
  interact() {
    const ch = this.chef, f = this.facing(); if (!f) return false;
    const { i, j, c } = f, s = this.slot(i, j), H = ch.hold, ev = (e) => { this.events.push(e); return true; };
    // crates hand out raw food; a plate in hand takes a bun straight from its crate
    if (CROP[c]) {
      if (!H) { ch.hold = { kind: CROP[c], state: 'raw' }; return ev(['take', CROP[c]]); }
      if (H.plate && c === 'B' && !H.plate.some((x) => x.kind === 'bun')) { H.plate.push({ kind: 'bun', state: 'raw' }); return ev(['plate', 'bun']); }
      return false;
    }
    if (c === 'P') { if (!H) { ch.hold = { plate: [] }; return ev(['plate-take']); } return false; }
    if (c === 'X') { if (!H) return false; if (H.plate) { if (!H.plate.length) return false; H.plate.length = 0; } else ch.hold = null; return ev(['bin']); }
    if (c === 'W') {
      if (!H || !H.plate || !H.plate.length) return false;
      const k = this.orders.findIndex((o) => sameDish(H.plate, RECIPES[o.recipe]));
      ch.hold = null;
      if (k < 0) { this.score = Math.max(0, this.score - 5); return ev(['wrong']); }
      const o = this.orders.splice(k, 1)[0], tip = Math.round(10 * o.left / o.time), pts = RECIPES[o.recipe].value + tip;
      this.score += pts; this.served++; return ev(['served', o.recipe, pts, tip]);
    }
    if (!s) return false;
    // counters, boards and stoves hold one thing: an item or a plate (a plate can be built up in place)
    if (!H) {
      if (s.plate) { ch.hold = { plate: s.plate }; s.plate = null; return ev(['pick']); }
      if (s.item) { ch.hold = s.item; s.item = null; s.progress = 0; return ev(['pick']); }
      return false;
    }
    if (H.plate) {
      if (s.item && s.item.state !== 'raw' || s.item && s.item.kind === 'bun') { if (s.item.state === 'burnt' || H.plate.some((x) => x.kind === s.item.kind)) return false; H.plate.push(s.item); s.item = null; s.progress = 0; return ev(['plate', H.plate[H.plate.length - 1].kind]); }
      if (!s.item && !s.plate && c === '#') { s.plate = H.plate; ch.hold = null; return ev(['put']); }
      return false;
    }
    // holding an item
    if (s.plate) { if (H.state === 'raw' && H.kind !== 'bun' || H.state === 'burnt' || s.plate.some((x) => x.kind === H.kind)) return false; s.plate.push(H); ch.hold = null; return ev(['plate', H.kind]); }
    if (s.item) return false;
    if (c === 'S' && H.kind !== 'meat') return false;           // only meat goes in the pan
    s.item = H; ch.hold = null; s.progress = H.state === 'cooked' ? COOK.cook : 0; return ev(['put', c]);
  }
  /** Hold the use key at a chopping board to chop what is on it. */
  work(dt) {
    const f = this.facing(); if (!f || f.c !== 'C' || this.chef.hold) return false;
    const s = this.slot(f.i, f.j); if (!s || !s.item || s.item.state !== 'raw' || !CHOPPABLE.has(s.item.kind)) return false;
    s.progress += dt; if (s.progress >= COOK.chop) { s.item.state = 'chopped'; s.progress = 0; this.events.push(['chopped', s.item.kind]); }
    return true;
  }

  step(dt) {
    if (this.over) return;
    this.t += dt;
    // stoves cook by themselves and burn if left
    for (const [k, s] of this.slots) {
      const [i, j] = k.split(',').map(Number); if (this.at(i, j) !== 'S' || !s.item || s.item.kind !== 'meat') continue;
      s.progress += dt;
      if (s.item.state === 'raw' && s.progress >= COOK.cook) { s.item.state = 'cooked'; this.events.push(['cooked', i, j]); }
      else if (s.item.state === 'cooked' && s.progress >= COOK.cook + COOK.burn) { s.item.state = 'burnt'; this.events.push(['burnt', i, j]); }
    }
    // orders arrive; their tickets run down
    this.nextOrder -= dt;
    if (this.nextOrder <= 0 && this.t < this.shift - 15) {
      if (this.orders.length < 4) { const rec = this.recipes[Math.floor(this.r() * this.recipes.length)]; this.orders.push({ id: this.orderId++, recipe: rec, time: this.ticket, left: this.ticket }); this.events.push(['order', rec]); }
      this.nextOrder = this.orderEvery * (0.75 + this.r() * 0.5);
    }
    for (const o of this.orders) o.left -= dt;
    for (const o of this.orders.filter((x) => x.left <= 0)) { this.missed++; this.score = Math.max(0, this.score - 10); this.events.push(['missed', o.recipe]); }
    this.orders = this.orders.filter((o) => o.left > 0);
    if (this.t >= this.shift) { this.over = true; this.events.push(['shift-over']); }
  }
  stars() { const per = this.shift / 180; return this.score >= 220 * per ? 3 : this.score >= 130 * per ? 2 : this.score >= 60 * per ? 1 : 0; }

  /** Tiles of each station kind, and the floor tiles next to a counter tile. */
  find(c) { const out = []; for (let j = 0; j < this.h; j++) for (let i = 0; i < this.w; i++) if (this.at(i, j) === c) out.push({ i, j }); return out; }
  standSpots(i, j) { return [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([di, dj]) => ({ i: i + di, j: j + dj, fx: -di, fz: -dj })).filter((p) => this.floor(p.i, p.j)); }
  /** Floor path (tile steps) from the chef's tile to any of the target spots. */
  route(spots) {
    const sx = Math.round(this.chef.x), sz = Math.round(this.chef.z), K = (i, j) => j * this.w + i, prev = new Map([[K(sx, sz), null]]), q = [[sx, sz]];
    const goal = new Set(spots.map((p) => K(p.i, p.j))); let end = null;
    while (q.length) { const [i, j] = q.shift(); if (goal.has(K(i, j))) { end = [i, j]; break; } for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const a = i + di, b = j + dj; if (this.floor(a, b) && !prev.has(K(a, b))) { prev.set(K(a, b), [i, j]); q.push([a, b]); } } }
    if (!end) return null; const out = []; for (let c = end; c; c = prev.get(K(...c))) out.unshift({ i: c[0], j: c[1] }); return out;
  }
}

/**
 * The bot chef: works the oldest ticket. It keeps one plate on the counter nearest the window, fetches and chops what
 * the dish needs, starts meat early, plates as things become ready, serves, and bins burnt food.
 * Returns the controls for this frame: { move: {x, z}, interact, work }.
 */
export function botChef(k, st) {
  const ch = k.chef, out = { move: { x: 0, z: 0 }, interact: false, work: false };
  if (!st.assembly) {
    const w = k.find('W')[0]; let best = null, bd = 1e9;
    for (const [key2] of k.slots) { const [i, j] = key2.split(',').map(Number); if (k.at(i, j) !== '#' || !k.standSpots(i, j).length) continue; const d = Math.abs(i - w.i) + Math.abs(j - w.j); if (d < bd) { bd = d; best = { i, j }; } }
    st.assembly = best;
  }
  const A = st.assembly, aSlot = k.slot(A.i, A.j), plate = aSlot.plate || (ch.hold && ch.hold.plate) || null;
  const H = ch.hold, order = k.orders[0], need = order ? RECIPES[order.recipe].items.filter((it) => !(plate || []).some((x) => key(x) === it)) : [];
  // go to a station tile and act on it
  const goAct = (tiles, act = 'interact') => {
    const spots = tiles.flatMap((t) => k.standSpots(t.i, t.j).map((p) => ({ ...p, ti: t.i, tj: t.j })));
    const here = spots.find((p) => Math.abs(ch.x - p.i) < 0.18 && Math.abs(ch.z - p.j) < 0.18);
    if (here) { ch.fx = here.fx; ch.fz = here.fz; if (act === 'work') out.work = true; else if (!st.cool) { out.interact = true; st.cool = 0.12; } return; }
    const path = k.route(spots); if (!path) return;
    const next = path.length > 1 ? path[1] : path[0], dx = next.i - ch.x, dz = next.j - ch.z, d = Math.hypot(dx, dz) || 1;
    out.move = { x: dx / d, z: dz / d };
  };
  st.cool = Math.max(0, (st.cool || 0) - (st.dt || 1 / 60));
  const stoves = k.find('S'), boards = k.find('C'), slotOf = (t) => k.slot(t.i, t.j);
  const burnt = stoves.find((t) => slotOf(t).item && slotOf(t).item.state === 'burnt');
  // holding something: take it where it belongs
  if (H && !H.plate) {
    if (H.state === 'burnt') return goAct(k.find('X')), out;
    const ready = H.state !== 'raw' || H.kind === 'bun';
    if (ready && need.includes(key(H))) { if (aSlot.plate) return goAct([A]), out; }
    if (H.kind === 'meat' && H.state === 'raw') { const free = stoves.filter((t) => !slotOf(t).item); if (free.length) return goAct(free), out; }
    if (CHOPPABLE.has(H.kind) && H.state === 'raw') { const free = boards.filter((t) => !slotOf(t).item); if (free.length) return goAct(free), out; }
    return goAct(k.find('X')), out;                   // nothing to do with it
  }
  if (H && H.plate) {
    const wrong = H.plate.some((x) => !order || !RECIPES[order.recipe].items.includes(key(x)));
    if (wrong) return goAct(k.find('X')), out;
    if (order && need.length === 0 && H.plate.length) return goAct(k.find('W')), out;
    if (!aSlot.plate && !aSlot.item) return goAct([A]), out;
    return goAct(k.find('X')), out;
  }
  // hands empty
  if (burnt) return goAct([burnt]), out;
  if (!aSlot.plate) return goAct(k.find('P')), out;
  if (!order) return out;
  if (need.length === 0) return goAct([A]), out;                                 // pick the dish up to serve it
  // a wrong item on the plate (order changed under us): bin the plate's contents
  if (plate.some((x) => !RECIPES[order.recipe].items.includes(key(x)))) return goAct([A]), out;
  // start the meat early so it cooks while we chop
  if (need.includes('meat:cooked')) {
    const cooking = stoves.find((t) => slotOf(t).item && slotOf(t).item.kind === 'meat' && slotOf(t).item.state !== 'burnt');
    if (cooking && slotOf(cooking).item.state === 'cooked') return goAct([cooking]), out;
    if (!cooking) return goAct(k.find('M')), out;
  }
  for (const it of need) {
    const [kind, state] = it.split(':');
    if (kind === 'meat') continue;
    if (kind === 'bun') return goAct(k.find('B')), out;
    const done = boards.find((t) => slotOf(t).item && key(slotOf(t).item) === it);
    if (done) return goAct([done]), out;
    const chopping = boards.find((t) => slotOf(t).item && slotOf(t).item.kind === kind && slotOf(t).item.state === 'raw');
    if (chopping) return goAct([chopping], 'work'), out;
    return goAct(k.find(Object.keys(CROP).find((c) => CROP[c] === kind))), out;
  }
  return out;                                                                     // waiting on the meat
}
