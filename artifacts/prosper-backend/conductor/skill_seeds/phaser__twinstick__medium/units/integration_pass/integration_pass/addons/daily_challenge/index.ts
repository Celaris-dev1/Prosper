import type { AddonModule, AddonHost, AddonInstance } from '../host';

/** YYYY-MM-DD in UTC and a 31-bit hash of it (the seed). */
export function dailySeed(now: Date = new Date()): { date: string; seed: number } {
  const date = now.toISOString().slice(0, 10);
  let h = 2166136261;
  for (let i = 0; i < date.length; i++) { h ^= date.charCodeAt(i); h = Math.imul(h, 16777619); }
  return { date, seed: (h >>> 0) & 0x7fffffff };
}

// set at load (not at install) so a game can read it before it builds its course
if (typeof window !== 'undefined') (window as any).__prosperDaily = dailySeed();

export const addon: AddonModule = {
  id: 'daily_challenge',
  needs: ['scene', 'getScore', 'title'],
  install(host: AddonHost, opts: Record<string, any>): AddonInstance {
    const day = dailySeed(), bannerMs = Number(opts.bannerMs) || 3000;
    const key = 'prosper.daily.' + String(host.cap('title')).toLowerCase().replace(/\W+/g, '_') + '.' + day.date;
    const best = () => { try { return +(localStorage.getItem(key) || 0); } catch { return 0; } };
    const banner = document.createElement('div');
    banner.setAttribute('data-addon', 'daily_challenge');
    banner.style.cssText = 'position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:20;pointer-events:none;font:13px monospace;color:#fff;background:rgba(20,40,90,.85);padding:6px 14px;border-radius:16px;display:none';
    document.body.appendChild(banner);
    let hide = 0, lastBest = best();
    const onStart = () => {
      banner.textContent = `DAILY CHALLENGE ${day.date}` + (best() ? `  best today: ${best()}` : ''); banner.style.display = 'block';
      clearTimeout(hide); hide = window.setTimeout(() => { banner.style.display = 'none'; }, bannerMs);
    };
    const end = (score: number) => {
      const s = Math.round(score ?? host.cap<() => number>('getScore')());
      if (s > best()) { try { localStorage.setItem(key, String(s)); } catch { /* ignore */ } }
      lastBest = best();
    };
    host.on('start', onStart); host.on('won', end); host.on('lost', end);

    return {
      report: () => ({ date: day.date, seed: day.seed, bestToday: lastBest }),
      async selfTest() {
        const a = dailySeed(new Date('2026-01-01T03:00:00Z')), b = dailySeed(new Date('2026-01-01T23:00:00Z')), c = dailySeed(new Date('2026-01-02T03:00:00Z'));
        const ok = a.seed === b.seed && a.seed !== c.seed && a.date === '2026-01-01' && (window as any).__prosperDaily.seed === day.seed;
        return { ok, detail: ok ? 'same seed within a day, new seed the next day' : JSON.stringify({ a, b, c }) };
      },
      destroy() { host.off('start', onStart); host.off('won', end); host.off('lost', end); clearTimeout(hide); banner.remove(); },
    };
  },
};
