// Extra waves: appends `count` waves to the shared wave table, each built from the last original wave scaled up by `growth` per wave,
// with a boss every third one; at the start of a game the wave system's total is raised to match.
export function build(base, count, growth) {
  const out = [], last = base[base.length - 1];
  for (let i = 1; i <= count; i++) {
    const k = 1 + growth * i;
    const w = last.filter(([kind]) => kind !== 'boss').map(([kind, n, gap]) => [kind, Math.max(1, Math.round(n * k)), +Math.max(0.2, gap / (1 + 0.04 * i)).toFixed(2)]);
    if (i % 3 === 0) w.push(['boss', Math.ceil(i / 3), 3]);
    out.push(w);
  }
  return out;
}

export const addon = {
  id: 'extra_waves',
  needs: ['waves', 'waveData', 'toast'],
  install(host, opts) {
    const data = host.cap('waveData'), count = Math.max(1, Math.min(20, opts.count || 5)), growth = opts.growth ?? 0.22;
    const original = data.length;
    for (const w of build(data, count, growth)) data.push(w);
    let added = 0;
    host.on('start', () => { const w = host.cap('waves'); if (w.total >= original) { w.total = original + count; added = count; host.cap('toast')(`${w.total} WAVES TO SURVIVE`); } else added = 0; });
    return { report: () => ({ added, originalWaves: original, tableLength: data.length }), selfTest: async () => { const t = build([[['scout', 10, 0.5]]], 3, 0.25); return { ok: t.length === 3 && t[2].some(([k]) => k === 'boss') && t[1][0][1] > t[0][0][1], detail: `${t.length} waves, boss on the third` }; } };
  },
};
