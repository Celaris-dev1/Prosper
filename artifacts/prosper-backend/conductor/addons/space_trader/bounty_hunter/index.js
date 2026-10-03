// Bounty hunter: a named, tougher pirate captain that appears when the player is out in open space.

export const NAMES = ['CAPTAIN VANTA', 'RED KESTREL', 'THE BUTCHER OF HELIX', 'MADAM GRAVITY', 'ONE-EYED SOL'];
/** Is it a good moment for a captain to appear? Far from every station, undocked, none already out. */
export function canSpawn({ docked, nearest, alive }) { return !docked && nearest > 150 && !alive; }

export const addon = {
  id: 'bounty_hunter',
  needs: ['ship', 'pirateSystem', 'stations', 'isDocked', 'isPlaying', 'toast', 'play'],
  install(host, opts) {
    let t = 0, next = opts.firstAt ?? 240, spawned = 0, downed = 0, alive = null;
    host.on('start', () => { t = 0; next = opts.firstAt ?? 240; spawned = downed = 0; alive = null; });
    host.on('bounty', (c) => { if (alive && c >= (opts.bounty || 400)) { downed++; alive = null; } });
    return {
      update(dt) {
        if (!host.cap('isPlaying')()) return;
        const ps = host.cap('pirateSystem'); if (alive && !ps.list.includes(alive)) alive = null;      // it left, or was shot (the bounty event counts the kill)
        t += dt; if (t < next) return;
        const ship = host.cap('ship'); let nearest = 1e9; for (const s of host.cap('stations')) nearest = Math.min(nearest, Math.hypot(s.pos.x - ship.pos.x, s.pos.z - ship.pos.z));
        if (!canSpawn({ docked: host.cap('isDocked')(), nearest, alive: !!alive })) { next = t + 20; return; }     // not now: try again soon
        const name = NAMES[spawned % NAMES.length]; ps.spawn(ship, 1, { hp: opts.hp || 14, scale: 1.8, bounty: opts.bounty || 400, name }); alive = ps.list[ps.list.length - 1]; spawned++; next = t + (opts.every || 300);
        host.cap('toast')(`${name} HAS COME FOR YOU: ${opts.bounty || 400} BOUNTY`, 3500); host.cap('play')('hurt', { volume: 0.7 });
      },
      report: () => ({ spawned, downed, hunting: !!alive }),
      selfTest: async () => ({ ok: canSpawn({ docked: false, nearest: 300, alive: false }) && !canSpawn({ docked: true, nearest: 300, alive: false }) && !canSpawn({ docked: false, nearest: 40, alive: false }) && !canSpawn({ docked: false, nearest: 300, alive: true }) && NAMES.length >= 5, detail: 'spawn rule' }),
    };
  },
};
