// DOM UI kit: start menu, HUD slots, pause + settings, game-over/win, toasts. Real DOM (screen readers, the play
// gate and tests can read it), themed through CSS variables from the config, responsive down to phones.
import { el, store, a11y } from './util.js';

const CSS = `
:root{--accent:#35e0ff;--accent2:#ff2e9a;--bg:#02030a;--ink:#e8f1ff;--panel:rgba(8,12,34,.78);--font:'Segoe UI',system-ui,-apple-system,sans-serif}
.pr-ui{position:fixed;inset:0;pointer-events:none;font-family:var(--font);color:var(--ink);z-index:10;user-select:none}
.pr-ui *{box-sizing:border-box}
.pr-ui .vignette{position:absolute;inset:0;background:radial-gradient(ellipse at center,transparent 58%,rgba(0,0,0,.5) 100%)}
.pr-hud{position:absolute;inset:0;padding:max(14px,env(safe-area-inset-top)) max(16px,env(safe-area-inset-right)) 14px max(16px,env(safe-area-inset-left))}
.pr-hud .row{display:flex;justify-content:space-between;gap:12px;align-items:flex-start}
.pr-chip{display:inline-flex;align-items:center;gap:8px;padding:7px 13px;border-radius:10px;background:var(--panel);border:1px solid color-mix(in srgb,var(--accent) 45%,transparent);font-weight:700;letter-spacing:.06em;text-shadow:0 0 10px color-mix(in srgb,var(--accent) 60%,transparent);backdrop-filter:blur(6px);white-space:nowrap}
.pr-chip small{opacity:.65;font-weight:600;letter-spacing:.14em;font-size:max(.7em,11px)}
.pr-bar{width:min(240px,38vw);height:12px;border-radius:7px;overflow:hidden;background:rgba(0,0,0,.45);border:1px solid color-mix(in srgb,var(--accent) 55%,transparent)}
.pr-bar i{display:block;height:100%;width:100%;background:linear-gradient(90deg,var(--accent2),var(--accent));transition:width .12s}
.pr-hud .bottom{position:absolute;left:0;right:0;bottom:16px;display:flex;justify-content:center;gap:10px}
.pr-panel{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;text-align:center;padding:24px;pointer-events:auto;background:radial-gradient(ellipse at center,color-mix(in srgb,var(--bg) 55%,transparent),color-mix(in srgb,var(--bg) 92%,transparent))}
.pr-panel.hidden,.pr-hud.hidden,.pr-toast:empty{display:none}
.pr-title{font-size:clamp(30px,8vw,76px);margin:0;letter-spacing:.28em;font-weight:800;color:var(--accent);text-shadow:0 0 28px color-mix(in srgb,var(--accent) 75%,transparent);animation:pr-glow 3.2s ease-in-out infinite}
@keyframes pr-glow{50%{text-shadow:0 0 44px var(--accent),0 0 6px var(--accent)}}
.pr-sub{margin:2px 0 12px;opacity:.85;letter-spacing:.12em;max-width:56ch}
.pr-help{margin:10px 0 4px;display:grid;grid-template-columns:auto auto;gap:4px 18px;font-size:.92em;opacity:.9;text-align:left}
.pr-help b{color:var(--accent);font-weight:700;letter-spacing:.06em}
.pr-btn{margin-top:12px;min-width:200px;padding:13px 30px;font:700 17px var(--font);letter-spacing:.22em;color:var(--bg);background:var(--accent);border:0;border-radius:8px;cursor:pointer;box-shadow:0 0 24px color-mix(in srgb,var(--accent) 70%,transparent);transition:transform .08s,filter .15s}
.pr-btn:hover,.pr-btn:focus-visible{filter:brightness(1.15);transform:translateY(-1px);outline:2px solid #fff;outline-offset:2px}
.pr-btn.alt{background:var(--accent2);box-shadow:0 0 24px color-mix(in srgb,var(--accent2) 70%,transparent)}
.pr-btn.ghost{background:transparent;color:var(--ink);border:1px solid color-mix(in srgb,var(--ink) 40%,transparent);box-shadow:none}
.pr-best{opacity:.7;letter-spacing:.14em;margin-top:6px;font-size:.9em}
.pr-reduce-motion .pr-title{animation:none}.pr-reduce-motion .pr-ui *,.pr-reduce-motion .pr-toast{transition:none!important;animation:none!important}
.pr-large-text .pr-hud,.pr-large-text .pr-panel{zoom:1.25}
.pr-settings{display:grid;grid-template-columns:auto 160px;gap:8px 14px;align-items:center;margin:10px 0}
.pr-settings input[type=range]{accent-color:var(--accent)}
.pr-toast{position:absolute;left:50%;top:18%;transform:translateX(-50%);padding:10px 20px;border-radius:12px;background:var(--panel);border:1px solid var(--accent);font-weight:700;letter-spacing:.1em;opacity:0;transition:opacity .25s}
.pr-toast.show{opacity:1}
.pr-center{position:absolute;left:50%;top:38%;transform:translate(-50%,-50%);font-size:clamp(28px,7vw,72px);font-weight:800;letter-spacing:.2em;text-shadow:0 0 30px var(--accent);opacity:0;transition:opacity .3s,transform .3s;text-align:center}
.pr-center.show{opacity:1;transform:translate(-50%,-50%) scale(1.05)}
.pr-loading{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;background:var(--bg);pointer-events:auto}
.pr-loading .bar{width:min(320px,70vw);height:6px;background:#ffffff22;border-radius:3px;overflow:hidden}.pr-loading .bar i{display:block;height:100%;width:0;background:var(--accent);transition:width .15s}
@media (max-width:640px){.pr-help{display:none}.pr-chip{padding:5px 9px;font-size:.85em;white-space:normal;flex-wrap:wrap}.pr-btn{min-width:160px}
.pr-hud{padding:max(8px,env(safe-area-inset-top)) max(8px,env(safe-area-inset-right)) 8px max(8px,env(safe-area-inset-left))}
.pr-hud .row{flex-wrap:wrap;gap:6px}.pr-hud .row>*{display:flex;flex-wrap:wrap;gap:6px;min-width:0;max-width:100%}
.pr-hud .bottom{flex-wrap:wrap;left:8px;right:8px;bottom:8px;gap:6px}.pr-hud .bottom .pr-chip{justify-content:center}}
@media (max-height:460px){.pr-panel{justify-content:flex-start;overflow-y:auto;padding:12px}.pr-title{font-size:clamp(24px,9vh,48px);letter-spacing:.16em}.pr-sub{margin:0 0 6px}.pr-btn{margin-top:6px;padding:9px 24px}.pr-hud .bottom{bottom:6px}}
@media (prefers-reduced-motion:reduce){.pr-title{animation:none}}
`;

export class Ui {
  constructor({ title = 'GAME', subtitle = '', help = [], theme = {}, bestKey = 'game', onStart, onResume, audio, extraMenu = [] } = {}) {
    const style = el('style', { text: CSS }); document.head.append(style);
    for (const [k, v] of Object.entries(theme)) document.documentElement.style.setProperty('--' + k, v);
    this.audio = audio; this.bestKey = 'prosper.best.' + bestKey; this.best = store.get(this.bestKey, 0) || 0;
    this.onStart = onStart; this.onResume = onResume;
    this.root = el('div', { class: 'pr-ui', role: 'application', 'aria-label': title });
    this.vignette = el('div', { class: 'vignette' });
    this.hud = el('div', { class: 'pr-hud hidden' });
    this.slots = { tl: el('div'), tc: el('div'), tr: el('div'), bottom: el('div', { class: 'bottom' }) };
    this.hud.append(el('div', { class: 'row' }, [this.slots.tl, this.slots.tc, this.slots.tr]), this.slots.bottom);
    this.toastEl = el('div', { class: 'pr-toast', role: 'status', 'aria-live': 'polite' });
    this.centerEl = el('div', { class: 'pr-center', 'aria-live': 'assertive' });

    this.menu = this._panel([
      el('h1', { class: 'pr-title', text: title }), el('p', { class: 'pr-sub', text: subtitle }),
      el('div', { class: 'pr-help' }, help.flatMap(([k, v]) => [el('b', { text: k }), el('span', { text: v })])),
      this.btn('PLAY', () => this._start(), 'play'), ...extraMenu,
      el('p', { class: 'pr-best', id: 'pr-best', text: this.best ? `BEST ${this.best}` : '' }),
      el('p', { class: 'pr-sub', id: 'pr-status', text: 'press Enter or click PLAY' }),
    ]);
    this.pause = this._panel([el('h1', { class: 'pr-title', text: 'PAUSED' }), this._settings(),
      this.btn('RESUME', () => this.onResume && this.onResume(), 'resume'), this.btn('RESTART', () => this._start(), 'restart', 'ghost')], true);
    this.over = this._panel([el('h1', { class: 'pr-title', id: 'pr-over-title', text: 'GAME OVER' }), el('p', { class: 'pr-sub', id: 'pr-over-line' }),
      el('p', { class: 'pr-best', id: 'pr-over-best' }), this.btn('PLAY AGAIN', () => this._start(), 'again'), el('p', { class: 'pr-sub', text: 'press Enter' })], true);
    this.loading = el('div', { class: 'pr-loading' }, [el('div', { class: 'pr-title', text: title, style: 'font-size:32px' }), el('div', { class: 'bar' }, [el('i')]), el('div', { class: 'pr-sub', id: 'pr-load-text', text: 'loading' })]);
    this.root.append(this.vignette, this.hud, this.toastEl, this.centerEl, this.menu, this.pause, this.over, this.loading);
    document.body.append(this.root);
    this._timers = {};
  }

  _start() { if (this.onStart) this.onStart(); }
  btn(text, fn, id, cls = '') { return el('button', { class: 'pr-btn ' + cls, id: 'pr-' + id, type: 'button', onClick: () => { this.audio && this.audio.play('click'); fn(); }, text }); }
  _panel(children, hidden = false) { return el('div', { class: 'pr-panel' + (hidden ? ' hidden' : '') }, children); }

  _settings() {
    const a = this.audio, s = a ? a.settings : { master: 0.8, music: 0.5, sfx: 1 };
    const row = (label, key) => [el('label', { text: label }), el('input', { type: 'range', min: 0, max: 1, step: 0.05, value: s[key], 'aria-label': label, onInput: (e) => a && a.set(key, Number(e.target.value)) })];
    const toggle = (label, key) => [el('label', { text: label }), el('input', { type: 'checkbox', checked: !!a11y[key], 'aria-label': label, onChange: (e) => a11y.set(key, e.target.checked) })];
    return el('div', { class: 'pr-settings' }, [...row('Master', 'master'), ...row('Music', 'music'), ...row('Effects', 'sfx'), ...toggle('Reduce motion', 'reducedMotion'), ...toggle('Large text', 'largeText')]);
  }

  setLoading(f, text) { this.loading.querySelector('i').style.width = Math.round(f * 100) + '%'; if (text) this.loading.querySelector('#pr-load-text').textContent = text; }
  hideLoading() { this.loading.remove(); }
  setStatus(t) { const s = this.menu.querySelector('#pr-status'); if (s) s.textContent = t; }

  showMenu() { this._only(this.menu); this.hud.classList.add('hidden'); this.refreshBest(); }
  showPlaying() { this._only(null); this.hud.classList.remove('hidden'); }
  showPause() { this._only(this.pause); }
  showOver({ won = false, line = '', score = null, title } = {}) {
    if (score !== null && score > this.best) { this.best = score; store.set(this.bestKey, score); }
    this.over.querySelector('#pr-over-title').textContent = title || (won ? 'VICTORY' : 'GAME OVER');
    this.over.querySelector('#pr-over-line').textContent = line;
    this.over.querySelector('#pr-over-best').textContent = this.best ? `BEST ${this.best}` : '';
    this._only(this.over); this.hud.classList.add('hidden');
  }
  refreshBest() { const b = this.menu.querySelector('#pr-best'); if (b) b.textContent = this.best ? `BEST ${this.best}` : ''; }
  _only(panel) { for (const p of [this.menu, this.pause, this.over]) p.classList.toggle('hidden', p !== panel); if (panel) { const b = panel.querySelector('button'); b && b.focus({ preventScroll: true }); } }

  // HUD building blocks. Each returns { set(value) } so game code just pushes numbers.
  chip(slot, label, initial = '') {
    const v = el('span', { text: String(initial) }), c = el('span', { class: 'pr-chip' }, [el('small', { text: label }), v]);
    this.slots[slot].append(c);
    return { el: c, set: (x) => { const t = String(x); if (v.textContent !== t) v.textContent = t; } };
  }
  bar(slot, label) {
    const i = el('i'), b = el('span', { class: 'pr-chip' }, [el('small', { text: label }), el('span', { class: 'pr-bar' }, [i])]);
    this.slots[slot].append(b);
    return { el: b, set: (f) => { i.style.width = Math.max(0, Math.min(100, f * 100)) + '%'; } };
  }
  toast(text, ms = 1600) {
    this.toastEl.textContent = text; this.toastEl.classList.add('show'); clearTimeout(this._timers.t);
    this._timers.t = setTimeout(() => this.toastEl.classList.remove('show'), ms);
  }
  banner(text, ms = 1400) {
    this.centerEl.textContent = text; this.centerEl.classList.add('show'); clearTimeout(this._timers.b);
    this._timers.b = setTimeout(() => this.centerEl.classList.remove('show'), ms);
  }
}
