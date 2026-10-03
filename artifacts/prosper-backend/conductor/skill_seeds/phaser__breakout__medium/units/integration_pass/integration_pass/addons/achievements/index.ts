import type { AddonModule, AddonHost, AddonInstance } from '../host';

const load = (k: string): string[] => { try { return JSON.parse(localStorage.getItem(k) || '[]'); } catch { return []; } };
const save = (k: string, v: unknown) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* storage may be blocked */ } };

export const addon: AddonModule = {
  id: 'achievements',
  needs: ['scene', 'getScore', 'title'],
  install(host: AddonHost, opts: Record<string, any>): AddonInstance {
    const marks: number[] = Array.isArray(opts.milestones) && opts.milestones.length ? opts.milestones : [500, 2000, 5000];
    const base = 'prosper.ach.' + String(host.cap('title')).toLowerCase().replace(/\W+/g, '_');
    const names: Record<string, string> = { first_run: 'First run', win: 'Winner', five_runs: 'Persistent: five runs' };
    marks.forEach((m) => { names['score_' + m] = `Score ${m}`; });
    const getScore = host.cap<() => number>('getScore');
    const toast = document.createElement('div');
    toast.setAttribute('data-addon', 'achievements');
    toast.style.cssText = 'position:fixed;left:50%;bottom:14px;transform:translateX(-50%);z-index:20;pointer-events:none;font:13px monospace;color:#111;background:#ffd166;padding:6px 14px;border-radius:16px;display:none';
    document.body.appendChild(toast);
    let key = base, hide = 0;
    const got = () => load(key);
    const grant = (id: string) => {
      const list = got(); if (list.includes(id) || !names[id]) return false;
      list.push(id); save(key, list);
      toast.textContent = 'ACHIEVEMENT: ' + names[id]; toast.style.display = 'block';
      clearTimeout(hide); hide = window.setTimeout(() => { toast.style.display = 'none'; }, 2500);
      return true;
    };
    const runsKey = base + '.runs';
    const bump = () => { let n = 0; try { n = (+localStorage.getItem(runsKey)! || 0) + 1; localStorage.setItem(runsKey, String(n)); } catch { /* ignore */ } return n; };
    const onStart = () => { grant('first_run'); if (bump() >= 5) grant('five_runs'); };
    const onWon = () => { grant('win'); };
    host.on('start', onStart); host.on('won', onWon);
    let acc = 0;

    return {
      update(_t: number, delta: number) {
        acc += delta; if (acc < 250) return; acc = 0;
        const s = getScore(); for (const m of marks) if (s >= m) grant('score_' + m);
      },
      report: () => ({ unlocked: got(), total: Object.keys(names).length }),
      async selfTest() {
        key = base + '.selftest'; try { localStorage.removeItem(key); } catch { /* ignore */ }
        const a = grant('first_run'), b = grant('first_run'), c = grant('nope');
        const ok = a && !b && !c && got().length === 1;
        try { localStorage.removeItem(key); } catch { /* ignore */ }
        key = base; toast.style.display = 'none';
        return { ok, detail: ok ? 'unlocked once, ignored repeat and unknown id' : `first=${a} repeat=${b} unknown=${c}` };
      },
      destroy() { host.off('start', onStart); host.off('won', onWon); clearTimeout(hide); toast.remove(); },
    };
  },
};
