// Small helpers shared by the runtime modules. No dependencies.
export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const damp = (a, b, k, dt) => lerp(a, b, 1 - Math.exp(-k * dt));          // frame-rate independent smoothing
export const wrapAngle = (a) => { while (a > Math.PI) a -= Math.PI * 2; while (a < -Math.PI) a += Math.PI * 2; return a; };
export const dampAngle = (a, b, k, dt) => a + wrapAngle(b - a) * (1 - Math.exp(-k * dt));
export const rand = (a = 0, b = 1) => a + Math.random() * (b - a);
export const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];

// mulberry32: a seedable generator, so levels and wave plans can be reproduced (and tested).
export function rng(seed = 1) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// localStorage that never throws (private windows, blocked storage, previews).
export const store = {
  get(key, fallback = null) {
    try { const v = localStorage.getItem(key); return v === null ? fallback : JSON.parse(v); } catch { return fallback; }
  },
  set(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch { return false; } },
};

// Accessibility preferences shared by every 3D game. Precedence: ?reduce=1 / ?large=1 in the URL, then the player's stored choice, then the
// browser/OS setting (prefers-reduced-motion). Reduced motion turns off camera shake and UI animation; large text enlarges the HUD and menus.
export const a11y = (() => {
  const KEY = 'prosper.a11y', listeners = new Set();
  const q = () => { try { return new URLSearchParams(location.search); } catch { return new URLSearchParams(); } };
  const os = () => { try { return !!(matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches); } catch { return false; } };
  const state = { reducedMotion: false, largeText: false };
  const apply = () => {
    const saved = store.get(KEY, {}) || {}, p = q();
    state.reducedMotion = p.get('reduce') === '1' ? true : p.get('reduce') === '0' ? false : (typeof saved.reducedMotion === 'boolean' ? saved.reducedMotion : os());
    state.largeText = p.get('large') === '1' ? true : p.get('large') === '0' ? false : !!saved.largeText;
    try { if (typeof document !== 'undefined') { document.documentElement.classList.toggle('pr-reduce-motion', state.reducedMotion); document.documentElement.classList.toggle('pr-large-text', state.largeText); } } catch { /* no DOM */ }
    for (const fn of listeners) fn(state);
  };
  apply();
  return Object.assign(state, {
    /** set('reducedMotion', true): remembered across sessions (the URL parameter still wins for that page). */
    set(key, value) { store.set(KEY, { ...(store.get(KEY, {}) || {}), [key]: !!value }); apply(); },
    refresh: apply, on(fn) { listeners.add(fn); return () => listeners.delete(fn); },
  });
})();

export function el(tag, props = {}, children = []) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === 'class') n.className = v;
    else if (k === 'text') n.textContent = v;
    else if (k.startsWith('on') && typeof v === 'function') n.addEventListener(k.slice(2).toLowerCase(), v);
    else if (v !== undefined && v !== null) n.setAttribute(k, v);
  }
  for (const c of [].concat(children)) if (c) n.append(c);
  return n;
}
