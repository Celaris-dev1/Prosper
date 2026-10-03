// Floor modifiers: one rule per floor (after the first), announced when you arrive.

export const MODIFIERS = {
  haste: { title: 'HASTE', text: 'enemies move 25% faster' },
  brittle: { title: 'BRITTLE', text: 'enemies have 30% less health' },
  vampiric: { title: 'VAMPIRIC', text: 'kills heal you' },
  bounty: { title: 'BOUNTY', text: 'kills pay extra coins and score' },
};
const IDS = Object.keys(MODIFIERS);
const mix = (a, b) => { let h = (a * 374761393 + b * 668265263) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

/** The rule of floor `i` for a seed: none on the first floor, otherwise one of the four, never the same twice in a row. */
export function modifierFor(i, seed = 11) {
  if (i <= 0) return null;
  const pick = (k) => IDS[Math.floor(mix(seed, k) * IDS.length)];
  const now = pick(i), before = i > 1 ? modifierFor(i - 1, seed) : null;
  return now === before ? IDS[(IDS.indexOf(now) + 1) % IDS.length] : now;
}
/** Apply the start-of-floor part of a modifier to the enemies once each. */
export function applyToEnemies(mod, enemies) {
  let n = 0;
  for (const e of enemies) {
    if (e._modded) continue; e._modded = mod;
    if (mod === 'haste') { e.speed *= 1.25; n++; } else if (mod === 'brittle') { e.hp *= 0.7; e.maxHp *= 0.7; n++; }
  }
  return n;
}

export const addon = {
  id: 'floor_modifiers',
  needs: ['hero', 'enemies', 'floorIndex', 'addScore', 'toast', 'play'],
  install(host, opts) {
    const seed = opts.seed ?? 11; let current = null, applied = 0, kills = 0;
    const enter = (i) => {
      current = modifierFor(i, seed); applied = current ? applyToEnemies(current, host.cap('enemies')()) : 0;
      if (current) { host.cap('toast')(`${MODIFIERS[current].title}: ${MODIFIERS[current].text}`); host.cap('play')('powerup', { volume: 0.4 }); }
    };
    host.on('start', () => { current = null; applied = 0; kills = 0; });
    host.on('floor', enter);
    host.on('kill', (e) => {
      kills++; const hero = host.cap('hero');
      if (current === 'vampiric') hero.heal(e && e.boss ? 25 : 8);
      else if (current === 'bounty') { hero.coins += e && e.boss ? 60 : 10; host.cap('addScore')(e && e.boss ? 300 : 50); }
    });
    return {
      report: () => ({ modifier: current, enemiesAffected: applied, kills }),
      selfTest: async () => {
        const seq = [0, 1, 2, 3, 4, 5, 6, 7].map((i) => modifierFor(i, 11)), again = [0, 1, 2, 3, 4, 5, 6, 7].map((i) => modifierFor(i, 11));
        const noRepeat = seq.every((m, i) => i < 2 || m !== seq[i - 1]), valid = seq.slice(1).every((m) => IDS.includes(m));
        const es = [{ speed: 4, hp: 40, maxHp: 40 }, { speed: 2, hp: 10, maxHp: 10, _modded: 'haste' }];
        applyToEnemies('haste', es); const b = [{ speed: 4, hp: 100, maxHp: 100 }]; applyToEnemies('brittle', b); applyToEnemies('brittle', b);
        return { ok: seq[0] === null && noRepeat && valid && JSON.stringify(seq) === JSON.stringify(again) && es[0].speed === 5 && es[1].speed === 2 && Math.abs(b[0].hp - 70) < 1e-9, detail: seq.join(',') };
      },
    };
  },
};
