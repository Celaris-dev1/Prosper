import type { AddonModule, AddonHost, AddonInstance } from '../host';

const store = (k: string): any[] => { try { return JSON.parse(localStorage.getItem(k) || '[]'); } catch { return []; } };
const save = (k: string, v: unknown) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* storage may be blocked */ } };

export const addon: AddonModule = {
  id: 'leaderboard',
  needs: ['scene', 'getScore', 'title'],
  install(host: AddonHost, opts: Record<string, any>): AddonInstance {
    const keep = Number(opts.keep) || 10, show = Number(opts.show) || 5;
    const key = 'prosper.lb.' + String(host.cap('title')).toLowerCase().replace(/\W+/g, '_');
    const panel = document.createElement('div');
    panel.setAttribute('data-addon', 'leaderboard');
    panel.style.cssText = 'position:fixed;left:8px;top:8px;z-index:20;pointer-events:none;font:12px/1.4 monospace;color:#fff;background:rgba(0,0,0,.6);padding:6px 10px;border-radius:6px;display:none';
    document.body.appendChild(panel);
    let runs = 0, rank = 0;

    const record = (k: string, score: number): number => {
      const list = store(k); const entry = { score: Math.round(score), at: Date.now() };
      list.push(entry); list.sort((a, b) => b.score - a.score || a.at - b.at);
      const cut = list.slice(0, keep); save(k, cut);
      return cut.indexOf(entry) + 1;                       // 0 when it did not make the table
    };
    const render = () => {
      const list = store(key).slice(0, show);
      panel.innerHTML = '<b>TOP SCORES</b><br>' + (list.map((e, i) => `${i + 1}. ${e.score}${i + 1 === rank ? ' &lt; you' : ''}`).join('<br>') || 'none yet');
      panel.style.display = 'block';
    };
    const end = (score: number) => { runs++; rank = record(key, score ?? host.cap<() => number>('getScore')()); render(); };
    const onStart = () => { panel.style.display = 'none'; rank = 0; };
    host.on('start', onStart); host.on('won', end); host.on('lost', end);

    return {
      report: () => ({ runs, rank, best: (store(key)[0] || {}).score ?? 0, entries: store(key).length }),
      async selfTest() {
        const k = key + '.selftest'; try { localStorage.removeItem(k); } catch { /* ignore */ }
        record(k, 10); record(k, 30); const r = record(k, 20); const list = store(k);
        try { localStorage.removeItem(k); } catch { /* ignore */ }
        const ok = r === 2 && list.map((e) => e.score).join() === '30,20,10';
        return { ok, detail: ok ? 'ranked 30,20,10; 20 placed 2nd' : 'wrong order ' + JSON.stringify(list) };
      },
      destroy() { host.off('start', onStart); host.off('won', end); host.off('lost', end); panel.remove(); },
    };
  },
};
