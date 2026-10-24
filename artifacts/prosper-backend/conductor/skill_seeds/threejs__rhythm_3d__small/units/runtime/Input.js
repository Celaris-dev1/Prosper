// One input surface for keyboard, mouse, gamepad and touch.
//   input.axis('move')   -> { x, y }  (-1..1; y is forward = +1)
//   input.axis('look')   -> { x, y }  accumulated pointer/stick delta since last read (radians-ish, scaled by sensitivity)
//   input.down('fire')   -> held       input.pressed('jump') -> true once per press (edge)
// Actions and their keys are data (`input.bindings`), so a template can rebind without touching code.
import { clamp } from './util.js';

export const DEFAULT_BINDINGS = {
  fire: ['Mouse0', 'KeyF', 'Pad7', 'Pad0'],
  jump: ['Space', 'Pad0'],
  alt: ['Mouse2', 'KeyE', 'Pad2'],
  boost: ['ShiftLeft', 'ShiftRight', 'Pad1'],
  brake: ['KeyS', 'ArrowDown', 'Pad6'],
  interact: ['KeyE', 'KeyF', 'Pad2'],
  pause: ['Escape', 'KeyP', 'Pad9'],
  confirm: ['Enter', 'Space', 'Pad0'],
  mute: ['KeyM'],
};
const MOVE = { x: [['KeyD', 'ArrowRight'], ['KeyA', 'ArrowLeft']], y: [['KeyW', 'ArrowUp'], ['KeyS', 'ArrowDown']] };

const TOUCH_DEFAULT = [{ label: 'FIRE', action: 'fire' }, { label: 'JUMP', action: 'jump' }, { label: 'ALT', action: 'alt' }];

export class Input {
  constructor(target = window, { lookSensitivity = 0.0025, touch = 'auto' } = {}) {
    this.keys = new Set(); this.buttons = new Set(); this._edge = new Set(); this._look = { x: 0, y: 0 };
    this.bindings = JSON.parse(JSON.stringify(DEFAULT_BINDINGS));
    this.lookSensitivity = lookSensitivity;
    this.pointerLock = false;
    this.touch = { stick: { x: 0, y: 0, id: null, ox: 0, oy: 0 }, look: { id: null, x: 0, y: 0 }, held: new Set(), on: false };
    const prevent = (e) => ['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code) && e.preventDefault();
    addEventListener('keydown', (e) => { if (!e.repeat) this._edge.add(e.code); this.keys.add(e.code); prevent(e); });
    addEventListener('keyup', (e) => this.keys.delete(e.code));
    addEventListener('blur', () => { this.keys.clear(); this.buttons.clear(); });
    addEventListener('mousedown', (e) => { this._edge.add('Mouse' + e.button); this.buttons.add('Mouse' + e.button); });
    addEventListener('mouseup', (e) => this.buttons.delete('Mouse' + e.button));
    addEventListener('contextmenu', (e) => e.preventDefault());
    addEventListener('mousemove', (e) => {
      if (this.pointerLock ? document.pointerLockElement : (e.buttons & 2)) { this._look.x += e.movementX * this.lookSensitivity; this._look.y += e.movementY * this.lookSensitivity; }
    });
    this._padEdge = new Set(); this._padPrev = new Set();
    if (touch === true || (touch === 'auto' && matchMedia && matchMedia('(pointer: coarse)').matches)) this._initTouch();
  }

  requestPointerLock(canvas) { this.pointerLock = true; canvas.addEventListener('click', () => canvas.requestPointerLock && canvas.requestPointerLock()); }

  _pad() { const p = navigator.getGamepads ? [...navigator.getGamepads()].find(Boolean) : null; return p || null; }

  poll() {   // call once per frame, before game logic
    const p = this._pad(), now = new Set();
    if (p) p.buttons.forEach((b, i) => { if (b.pressed) now.add('Pad' + i); });
    for (const b of now) if (!this._padPrev.has(b)) this._edge.add(b);
    this._padPrev = now; this._padNow = now; this._padRef = p;
  }

  endFrame() { this._edge.clear(); this._look.x = this._look.y = 0; }

  _any(codes, set) { return codes.some((c) => set.has(c)); }
  down(action) {
    const c = this.bindings[action] || [];
    return this._any(c, this.keys) || this._any(c, this.buttons) || (this._padNow && this._any(c, this._padNow)) || this.touch.held.has(action);
  }
  pressed(action) { const c = this.bindings[action] || []; return this._any(c, this._edge) || this._touchEdge?.delete(action) === true; }

  axis(name) {
    if (name === 'move') {
      let x = 0, y = 0;
      const k = (pair) => (this._any(pair[0], this.keys) ? 1 : 0) - (this._any(pair[1], this.keys) ? 1 : 0);
      x = k(MOVE.x); y = k(MOVE.y);
      const p = this._padRef;
      if (p && p.axes.length >= 2) { const ax = Math.abs(p.axes[0]) > 0.15 ? p.axes[0] : 0, ay = Math.abs(p.axes[1]) > 0.15 ? -p.axes[1] : 0; x += ax; y += ay; }
      x += this.touch.stick.x; y += this.touch.stick.y;
      const m = Math.hypot(x, y);
      return m > 1 ? { x: x / m, y: y / m } : { x, y };
    }
    if (name === 'look') {
      const l = { x: this._look.x, y: this._look.y };
      const p = this._padRef;
      if (p && p.axes.length >= 4) { if (Math.abs(p.axes[2]) > 0.15) l.x += p.axes[2] * 0.04; if (Math.abs(p.axes[3]) > 0.15) l.y += p.axes[3] * 0.04; }
      l.x += this.touch.look.dx || 0; l.y += this.touch.look.dy || 0; this.touch.look.dx = this.touch.look.dy = 0;
      return l;
    }
    return { x: 0, y: 0 };
  }

  // Virtual stick (left half of the screen) + action buttons (right) + look-drag (right half).
  _applyLift() {
    const l = this._touchLift; if (!this._touchRoot) return;
    const px = l ? (innerHeight > innerWidth ? l.portrait : l.landscape) || 0 : 0;
    this._touchRoot.style.transform = px ? `translateY(-${px}px)` : '';
  }
  /** The on-screen action buttons of a touch device, as [{ label, action }] (up to four). A template names the buttons its game really has:
   *  the default FIRE / JUMP / ALT means nothing in a racer. Before touch is on (a desktop) the list is kept for later. */
  setTouchButtons(list, { stick = true, lift = null } = {}) {
    if (!this._touchMk) { this._pendingTouch = list; this._pendingStick = stick; this._pendingLift = lift; return; }
    this._touchLift = lift;                                  // { portrait, landscape } pixels: keep the pad clear of a template's own bottom bar
    this._applyLift();
    this._touchStick.style.display = stick ? '' : 'none';
    for (const b of this._touchBtns) b.remove();
    const spots = [[24, 40], [100, 100], [24, 116], [100, 24]];
    this._touchBtns = list.slice(0, 4).map((b, i) => this._touchMk(b.label, b.action, spots[i][0], spots[i][1]));
    this._touchRoot.append(...this._touchBtns);
  }
  _initTouch() {
    this.touch.on = true; this._touchEdge = new Set();
    const root = document.createElement('div');
    root.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:20;touch-action:none';
    const stick = document.createElement('div');
    stick.style.cssText = 'position:absolute;left:24px;bottom:28px;width:130px;height:130px;border-radius:50%;background:rgba(255,255,255,.08);border:2px solid rgba(255,255,255,.25);pointer-events:auto';
    const nub = document.createElement('div');
    nub.style.cssText = 'position:absolute;left:45px;top:45px;width:40px;height:40px;border-radius:50%;background:rgba(255,255,255,.35)';
    stick.append(nub);
    const mk = (label, action, right, bottom) => {
      const b = document.createElement('div'); b.textContent = label;
      b.style.cssText = `position:absolute;right:${right}px;bottom:${bottom}px;width:64px;height:64px;border-radius:50%;background:rgba(255,255,255,.12);border:2px solid rgba(255,255,255,.3);color:#fff;font:700 13px system-ui;display:flex;align-items:center;justify-content:center;pointer-events:auto;user-select:none`;
      b.addEventListener('touchstart', (e) => { e.preventDefault(); this.touch.held.add(action); this._touchEdge.add(action); }, { passive: false });
      const up = () => this.touch.held.delete(action);
      b.addEventListener('touchend', up); b.addEventListener('touchcancel', up);
      return b;
    };
    root.append(stick); this._touchRoot = root; this._touchStick = stick; this._touchMk = mk; this._touchBtns = [];
    this.setTouchButtons(this._pendingTouch || TOUCH_DEFAULT, { stick: this._pendingStick !== false, lift: this._pendingLift || null });
    addEventListener('resize', () => this._applyLift());
    document.body.append(root);
    const st = this.touch.stick;
    stick.addEventListener('touchstart', (e) => { e.preventDefault(); const t = e.changedTouches[0]; st.id = t.identifier; const r = stick.getBoundingClientRect(); st.ox = r.left + r.width / 2; st.oy = r.top + r.height / 2; }, { passive: false });
    addEventListener('touchmove', (e) => {
      for (const t of e.changedTouches) {
        if (t.identifier === st.id) { const dx = clamp((t.clientX - st.ox) / 55, -1, 1), dy = clamp((t.clientY - st.oy) / 55, -1, 1); st.x = dx; st.y = -dy; nub.style.transform = `translate(${dx * 40}px,${dy * 40}px)`; }
        else if (t.identifier === this.touch.look.id) { this.touch.look.dx = (this.touch.look.dx || 0) + (t.clientX - this.touch.look.x) * 0.006; this.touch.look.dy = (this.touch.look.dy || 0) + (t.clientY - this.touch.look.y) * 0.006; this.touch.look.x = t.clientX; this.touch.look.y = t.clientY; }
      }
    }, { passive: true });
    const end = (e) => { for (const t of e.changedTouches) { if (t.identifier === st.id) { st.id = null; st.x = st.y = 0; nub.style.transform = ''; } if (t.identifier === this.touch.look.id) this.touch.look.id = null; } };
    addEventListener('touchend', end); addEventListener('touchcancel', end);
    addEventListener('touchstart', (e) => { for (const t of e.changedTouches) if (t.clientX > innerWidth * 0.5 && t.target === document.body || t.target.tagName === 'CANVAS') { this.touch.look.id = t.identifier; this.touch.look.x = t.clientX; this.touch.look.y = t.clientY; } }, { passive: true });
  }
}
