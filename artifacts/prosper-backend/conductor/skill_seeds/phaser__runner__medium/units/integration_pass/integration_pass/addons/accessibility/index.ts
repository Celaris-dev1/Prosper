import type { AddonModule, AddonHost, AddonInstance } from '../host';

type Prefs = { reducedMotion: boolean; highContrast: boolean; muted: boolean };
const KEY = 'prosper.a11y';
const read = (): Prefs => {
  let saved: Partial<Prefs> = {}; try { saved = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch { /* ignore */ }
  const sys = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  return { reducedMotion: saved.reducedMotion ?? sys, highContrast: !!saved.highContrast, muted: !!saved.muted };
};

export const addon: AddonModule = {
  id: 'accessibility',
  needs: ['scene'],
  install(host: AddonHost): AddonInstance {
    const scene = host.scene, cam = scene.cameras.main;
    const orig = { shake: cam.shake, flash: cam.flash };
    const prefs = read();
    (window as any).__prosperA11y = prefs;
    const canvas = scene.game.canvas;

    const apply = () => {
      cam.shake = prefs.reducedMotion ? (() => cam) as any : orig.shake;
      cam.flash = prefs.reducedMotion ? (() => cam) as any : orig.flash;
      canvas.style.filter = prefs.highContrast ? 'contrast(1.3) saturate(1.15)' : '';
      scene.sound.mute = prefs.muted;
      try { localStorage.setItem(KEY, JSON.stringify(prefs)); } catch { /* ignore */ }
    };

    const wrap = document.createElement('div');
    wrap.setAttribute('data-addon', 'accessibility');
    wrap.style.cssText = 'position:fixed;right:8px;bottom:8px;z-index:20;font:12px monospace;color:#fff;text-align:right';
    const menu = document.createElement('div');
    menu.style.cssText = 'display:none;background:rgba(0,0,0,.8);padding:8px 10px;border-radius:8px;margin-bottom:6px;text-align:left';
    const btn = document.createElement('button');
    btn.type = 'button'; btn.textContent = 'A11Y'; btn.setAttribute('aria-label', 'Accessibility options');
    btn.style.cssText = 'min-width:48px;min-height:44px;background:rgba(0,0,0,.65);color:#fff;border:1px solid #888;border-radius:8px;font:12px monospace;cursor:pointer';
    btn.onclick = () => { menu.style.display = menu.style.display === 'none' ? 'block' : 'none'; };
    const rows: Array<[keyof Prefs, string]> = [['reducedMotion', 'Reduced motion'], ['highContrast', 'High contrast'], ['muted', 'Mute sound']];
    const boxes: Record<string, HTMLInputElement> = {};
    for (const [k, label] of rows) {
      const l = document.createElement('label'); l.style.cssText = 'display:flex;gap:8px;align-items:center;min-height:36px;cursor:pointer';
      const c = document.createElement('input'); c.type = 'checkbox'; c.checked = prefs[k];
      c.onchange = () => { prefs[k] = c.checked; apply(); };
      boxes[k] = c; l.append(c, label); menu.appendChild(l);
    }
    wrap.append(menu, btn); document.body.appendChild(wrap);
    apply();

    return {
      report: () => ({ ...prefs }),
      async selfTest() {
        const before = { ...prefs };
        prefs.reducedMotion = true; apply(); const shook = cam.shake(10, 0.1) === cam && cam.shake !== orig.shake;
        prefs.highContrast = true; apply(); const hc = canvas.style.filter.includes('contrast');
        Object.assign(prefs, before); apply();
        const restored = !canvas.style.filter.includes('contrast') || before.highContrast;
        const ok = shook && hc && restored;
        return { ok, detail: ok ? 'reduced motion silences shake, high contrast filters the canvas, both revert' : `shake=${shook} contrast=${hc} restored=${restored}` };
      },
      destroy() { cam.shake = orig.shake; cam.flash = orig.flash; canvas.style.filter = ''; wrap.remove(); },
    };
  },
};
