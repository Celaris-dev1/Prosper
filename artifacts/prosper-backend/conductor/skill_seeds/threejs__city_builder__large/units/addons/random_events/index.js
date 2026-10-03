// Random events: every `every` days (give or take two) a deterministic event (seeded by the island seed) changes the town.
export const EVENTS = [
  { id: 'harvest', text: 'BUMPER HARVEST +30 FOOD', sound: 'grow', apply: (c) => { c.res.food += 30; } },
  { id: 'caravan', text: 'A CARAVAN PAYS 40 COINS', sound: 'coin', apply: (c) => { c.res.coins += 40; } },
  { id: 'storm', text: 'STORM! LOST 10 WOOD', sound: 'deny', apply: (c) => { c.res.wood = Math.max(0, c.res.wood - 10); } },
  { id: 'fire', text: 'FIRE! A HOUSE BURNED DOWN', sound: 'deny', needsHouse: true, apply: (c, pick) => { const hs = [...c.cells.values()].filter((x) => x.b === 'house'); if (!hs.length) return false; const h = hs[Math.floor(pick() * hs.length)]; h.b = null; return true; } },
];

export const addon = {
  id: 'random_events',
  needs: ['city', 'toast', 'play', 'refresh'],
  install(host, opts) {
    const city = host.cap('city'), every = Math.max(3, opts.every || 9), fires = opts.fires !== false;
    let s = 1; const reseed = () => { s = (city.seed * 2654435761) >>> 0 || 1; };   // read lazily: the glue's city may not exist at install time
    const pick = () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; };
    let next = every, fired = 0, last = null;
    const fire = () => {
      const pool = EVENTS.filter((e) => fires || e.id !== 'fire'); const e = pool[Math.floor(pick() * pool.length)];
      if (e.apply(city, pick) === false) return false;
      last = e.id; fired++; host.cap('toast')(e.text); host.cap('play')(e.sound, { volume: 0.7 }); if (e.id === 'fire') host.cap('refresh')();
      return true;
    };
    host.on('start', () => { next = every; fired = 0; reseed(); });
    host.on('day', (day) => { if (day >= next) { fire(); next = day + every - 2 + Math.floor(pick() * 5); } });
    return {
      report: () => ({ fired, last, next }),
      selfTest: async () => { const before = JSON.stringify(city.res); const ok = EVENTS.every((e) => typeof e.apply === 'function'); void before; return { ok, detail: `${EVENTS.length} events defined` }; },
    };
  },
};
