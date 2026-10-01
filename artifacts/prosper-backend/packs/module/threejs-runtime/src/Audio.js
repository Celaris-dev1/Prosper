// Web Audio: buses (master / sfx / music), persistent volume + mute, unlock-on-gesture, a sound pool with pitch
// variation, loaded sample files, and procedural fallbacks so every game has sound even with no files.
import { store, clamp, rand } from './util.js';

// name -> synth recipe. f: [start Hz, end Hz], d: seconds, type: oscillator, v: volume, n: noise mix (0..1)
const SYNTH = {
  click:     { f: [900, 700], d: 0.05, type: 'square', v: 0.25 },
  confirm:   { f: [520, 880], d: 0.14, type: 'triangle', v: 0.35 },
  deny:      { f: [220, 140], d: 0.18, type: 'sawtooth', v: 0.3 },
  laser:     { f: [1400, 220], d: 0.16, type: 'sawtooth', v: 0.28 },
  shoot:     { f: [320, 90], d: 0.09, type: 'square', v: 0.3, n: 0.4 },
  hit:       { f: [180, 70], d: 0.1, type: 'square', v: 0.4, n: 0.5 },
  hurt:      { f: [260, 90], d: 0.22, type: 'sawtooth', v: 0.45, n: 0.3 },
  explosion: { f: [140, 28], d: 0.55, type: 'sawtooth', v: 0.6, n: 0.8 },
  pickup:    { f: [660, 1320], d: 0.12, type: 'triangle', v: 0.35 },
  coin:      { f: [988, 1319], d: 0.16, type: 'square', v: 0.28 },
  powerup:   { f: [330, 1320], d: 0.4, type: 'triangle', v: 0.4 },
  jump:      { f: [280, 620], d: 0.14, type: 'square', v: 0.28 },
  land:      { f: [110, 60], d: 0.09, type: 'triangle', v: 0.35, n: 0.3 },
  step:      { f: [90, 60], d: 0.05, type: 'triangle', v: 0.12, n: 0.5 },
  boost:     { f: [200, 900], d: 0.35, type: 'sawtooth', v: 0.3, n: 0.3 },
  swing:     { f: [700, 180], d: 0.14, type: 'sawtooth', v: 0.22, n: 0.7 },
  win:       { seq: [523, 659, 784, 1046], d: 0.14, type: 'triangle', v: 0.4 },
  lose:      { seq: [392, 330, 262, 196], d: 0.2, type: 'sawtooth', v: 0.35 },
};

export class Audio {
  constructor() {
    this.ctx = null;
    this.buffers = new Map();
    this.settings = { master: 0.8, sfx: 1, music: 0.5, muted: false, ...(store.get('prosper.audio', {}) || {}) };
    this._music = null;
    this._ready = [];
    this.unlocked = false;           // browsers only allow audio after a user gesture: until then everything is a quiet no-op
    const unlock = () => { this.unlocked = true; this._ensure(); removeEventListener('pointerdown', unlock); removeEventListener('keydown', unlock); removeEventListener('touchstart', unlock); };
    addEventListener('pointerdown', unlock); addEventListener('keydown', unlock); addEventListener('touchstart', unlock, { passive: true });
  }

  _ensure() {
    if (!this.unlocked) return null;
    if (this.ctx) { if (this.ctx.state === 'suspended') this.ctx.resume().catch(() => {}); return this.ctx; }
    const C = window.AudioContext || window.webkitAudioContext;
    if (!C) return null;
    try {
      this.ctx = new C();
      this.master = this.ctx.createGain(); this.sfxBus = this.ctx.createGain(); this.musicBus = this.ctx.createGain();
      this.sfxBus.connect(this.master); this.musicBus.connect(this.master); this.master.connect(this.ctx.destination);
      this._apply();
      this._noise = this._makeNoise();
      for (const fn of this._ready.splice(0)) fn();
    } catch { this.ctx = null; }
    return this.ctx;
  }

  _makeNoise() {
    const b = this.ctx.createBuffer(1, this.ctx.sampleRate * 0.6, this.ctx.sampleRate);
    const d = b.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    return b;
  }

  _apply() {
    if (!this.ctx) return;
    const s = this.settings;
    this.master.gain.value = s.muted ? 0 : clamp(s.master, 0, 1);
    this.sfxBus.gain.value = clamp(s.sfx, 0, 1);
    this.musicBus.gain.value = clamp(s.music, 0, 1);
    store.set('prosper.audio', s);
  }

  set(key, value) { this.settings[key] = value; this._apply(); }
  toggleMute() { this.set('muted', !this.settings.muted); return this.settings.muted; }

  // Load a sample file (ogg/mp3/wav). Failure is not an error: play() falls back to the procedural recipe.
  async register(name, url) {
    try {
      const res = await fetch(url);
      if (!res.ok) throw new Error(res.status);
      const data = await res.arrayBuffer();
      const run = async () => { this.buffers.set(name, await this.ctx.decodeAudioData(data.slice(0))); };
      if (this.ctx) await run(); else this._ready.push(() => run());   // decoded as soon as the browser lets audio start
    } catch { /* procedural fallback */ }
  }

  // play('laser', { volume, pitch, pan, rate }) -> stops the voice with the returned function
  play(name, { volume = 1, pitch = 1, pan = 0, vary = 0.06 } = {}) {
    const ctx = this._ensure();
    if (!ctx || this.settings.muted) return () => {};
    const p = pitch * (1 + rand(-vary, vary));
    const buf = this.buffers.get(name);
    const out = ctx.createGain(); out.gain.value = volume;
    let node = out;
    if (ctx.createStereoPanner && pan) { const sp = ctx.createStereoPanner(); sp.pan.value = clamp(pan, -1, 1); out.connect(sp); node = sp; }
    node.connect(this.sfxBus);
    if (buf) {
      const src = ctx.createBufferSource(); src.buffer = buf; src.playbackRate.value = p;
      src.connect(out); src.start();
      return () => { try { src.stop(); } catch { /* ended */ } };
    }
    const r = SYNTH[name] || SYNTH.click;
    return this._synth(r, p, out);
  }

  _synth(r, pitch, out) {
    const ctx = this.ctx, t0 = ctx.currentTime;
    const stops = [];
    const tone = (f0, f1, start, dur, type, vol) => {
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.type = type; o.frequency.setValueAtTime(f0 * pitch, start);
      o.frequency.exponentialRampToValueAtTime(Math.max(20, f1 * pitch), start + dur);
      g.gain.setValueAtTime(0.0001, start); g.gain.exponentialRampToValueAtTime(vol, start + 0.008);
      g.gain.exponentialRampToValueAtTime(0.0001, start + dur);
      o.connect(g); g.connect(out); o.start(start); o.stop(start + dur + 0.02);
      stops.push(() => { try { o.stop(); } catch { /* ended */ } });
    };
    if (r.seq) r.seq.forEach((f, i) => tone(f, f * 1.01, t0 + i * r.d, r.d * 1.4, r.type, r.v));
    else tone(r.f[0], r.f[1], t0, r.d, r.type, r.v);
    if (r.n) {
      const s = ctx.createBufferSource(), g = ctx.createGain(), lp = ctx.createBiquadFilter();
      s.buffer = this._noise; lp.type = 'lowpass'; lp.frequency.value = 1800;
      g.gain.setValueAtTime(r.v * r.n, t0); g.gain.exponentialRampToValueAtTime(0.0001, t0 + r.d);
      s.connect(lp); lp.connect(g); g.connect(out); s.start(t0); s.stop(t0 + r.d + 0.02);
    }
    return () => stops.forEach((f) => f());
  }

  // Continuous voice (engine, wind, thruster): returns { set(freq, volume), stop() }.
  loop(name, { base = 80, type = 'sawtooth', volume = 0.15 } = {}) {
    const ctx = this._ensure();
    if (!ctx) return { set() {}, stop() {} };
    const o = ctx.createOscillator(), g = ctx.createGain(), lp = ctx.createBiquadFilter();
    o.type = type; o.frequency.value = base; lp.type = 'lowpass'; lp.frequency.value = 600; g.gain.value = 0;
    o.connect(lp); lp.connect(g); g.connect(this.sfxBus); o.start();
    return {
      set: (freq, vol = volume) => { o.frequency.setTargetAtTime(freq, ctx.currentTime, 0.05); g.gain.setTargetAtTime(vol, ctx.currentTime, 0.08); lp.frequency.setTargetAtTime(400 + freq * 4, ctx.currentTime, 0.05); },
      stop: () => { g.gain.setTargetAtTime(0, ctx.currentTime, 0.05); setTimeout(() => { try { o.stop(); } catch { /* ended */ } }, 300); },
    };
  }

  // Generative music: a slow arpeggio over a minor chord loop. mood: 'calm' | 'action' | 'menu'. Cheap and always licensed.
  music(mood = 'calm') {
    this.stopMusic();
    const ctx = this._ensure();
    if (!ctx) { this._wantMusic = mood; this._ready.push(() => this._wantMusic && this.music(this._wantMusic)); return; }
    const root = { calm: 196, action: 147, menu: 174.6 }[mood] || 196;
    const prog = [[0, 3, 7], [-2, 2, 5], [-4, 0, 3], [-2, 2, 7]];
    const tempo = { calm: 0.42, action: 0.2, menu: 0.5 }[mood] || 0.4;
    let step = 0, alive = true;
    const hz = (semi) => root * Math.pow(2, semi / 12);
    const tick = () => {
      if (!alive) return;
      const chord = prog[Math.floor(step / 8) % prog.length];
      const note = chord[step % 3] + (step % 8 > 4 ? 12 : 0);
      const t = ctx.currentTime + 0.02;
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.type = mood === 'action' ? 'sawtooth' : 'triangle'; o.frequency.value = hz(note);
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(mood === 'action' ? 0.11 : 0.09, t + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + tempo * 1.6);
      o.connect(g); g.connect(this.musicBus); o.start(t); o.stop(t + tempo * 1.7);
      if (step % 8 === 0) {
        const b = ctx.createOscillator(), bg = ctx.createGain();
        b.type = 'sine'; b.frequency.value = hz(chord[0] - 12);
        bg.gain.setValueAtTime(0.0001, t); bg.gain.exponentialRampToValueAtTime(0.16, t + 0.05); bg.gain.exponentialRampToValueAtTime(0.0001, t + tempo * 7.5);
        b.connect(bg); bg.connect(this.musicBus); b.start(t); b.stop(t + tempo * 8);
      }
      step++;
    };
    const id = setInterval(tick, tempo * 1000);
    this._music = { stop: () => { alive = false; clearInterval(id); } };
  }

  stopMusic() { this._wantMusic = null; if (this._music) { this._music.stop(); this._music = null; } }
}

export const SOUND_NAMES = Object.keys(SYNTH);
