// Trade ships: a merchant ship sails from the open sea to the nearest shore hex, pays out, and leaves again.
export const payout = (markets, opts) => (opts.base || 20) + (opts.perMarket || 12) * markets;

export const addon = {
  id: 'trade_ships',
  needs: ['scene', 'city', 'assets', 'toWorld', 'toast', 'play'],
  install(host, opts) {
    const city = host.cap('city'), scene = host.cap('scene'), every = Math.max(4, opts.every || 10), toWorld = host.cap('toWorld');
    let ship = null, t = 0, state = 'idle', docked = 0, paid = 0, from = null, to = null, next = every;
    const shore = () => { // the land hex nearest the island edge on the +x side, or the closest land hex to any water
      let best = null; for (const c of city.cells.values()) { if (c.t === 'water') continue; const hasSea = [[1, 0], [1, -1], [0, -1], [-1, 0], [-1, 1], [0, 1]].some(([a, b]) => { const n = city.cell(c.q + a, c.r + b); return !n || n.t === 'water'; }); if (hasSea && (!best || c.q > best.q)) best = c; }
      return best;
    };
    const send = () => {
      const s = shore(); if (!s) return; const p = toWorld(s.q, s.r);
      if (ship) scene.remove(ship); ship = host.cap('assets').model('unit-ship', { scale: 3 }); ship.name = 'merchant'; ship.userData.body = true;
      to = { x: p.x + 2.2, z: p.z }; from = { x: p.x + 24, z: p.z + 6 }; ship.position.set(from.x, 0.1, from.z); ship.rotation.y = Math.PI; scene.add(ship); t = 0; state = 'in';
    };
    host.on('start', () => { next = every; docked = 0; paid = 0; state = 'idle'; if (ship) { scene.remove(ship); ship = null; } });
    host.on('day', (day) => { if (day >= next && state === 'idle') { send(); next = day + every; } });
    return {
      update(dt) {
        if (!ship) return; t += dt;
        if (state === 'in') { const k = Math.min(1, t / 6); ship.position.set(from.x + (to.x - from.x) * k, 0.1 + Math.sin(t * 3) * 0.04, from.z + (to.z - from.z) * k); if (k >= 1) { state = 'dock'; t = 0; const n = payout(city.owned('market'), opts); city.res.coins += n; paid += n; docked++; host.cap('toast')(`MERCHANT SHIP PAYS ${n} COINS`); host.cap('play')('coin', { volume: 0.8 }); } }
        else if (state === 'dock') { if (t > 2.5) { state = 'out'; t = 0; ship.rotation.y = 0; } }
        else if (state === 'out') { const k = Math.min(1, t / 6); ship.position.set(to.x + (from.x - to.x) * k, 0.1, to.z + (from.z - to.z) * k); if (k >= 1) { scene.remove(ship); ship = null; state = 'idle'; } }
      },
      report: () => ({ docked, paid, state }),
      selfTest: async () => { const a = payout(0, opts), b = payout(3, opts); return { ok: b > a && a > 0, detail: `0 markets pay ${a}, 3 markets pay ${b}` }; },
    };
  },
};
