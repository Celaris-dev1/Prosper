// A space-opera loop in Web Audio for the rail shooter: a driving sixteenth-note bass on a minor progression,
// kick, snare and hats, a soaring pad, and a heroic lead arpeggio that comes in as the intensity rises (the boss).
// Scheduled ahead on the audio clock; silent until the audio context exists.
const hz = (m) => 440 * Math.pow(2, (m - 69) / 12);
const PROG = [[50, 53, 57], [46, 50, 53], [53, 57, 60], [48, 52, 55]];   // Dm Bb F C

export class Theme {
  constructor(audio, { bpm = 132 } = {}) { this.audio = audio; this.bpm = bpm; this.on = false; this.step = 0; this.next = 0; this.intensity = 0.5; this.vol = 0.5; }
  start() {
    const ctx = this.audio._ensure && this.audio._ensure(); if (!ctx || this.on) return; this.ctx = ctx; this.on = true;
    const out = ctx.createDynamicsCompressor(); out.threshold.value = -16; out.ratio.value = 4; this.master = ctx.createGain(); this.master.gain.value = this.vol; out.connect(this.master); this.master.connect(this.audio.musicBus || ctx.destination); this.out = out;
    const nb = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate), d = nb.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; this.noise = nb;
    this.next = ctx.currentTime + 0.1; this.step = 0; this.timer = setInterval(() => this._pump(), 40);
  }
  stop() { this.on = false; clearInterval(this.timer); if (this.master) this.master.gain.setTargetAtTime(0, this.ctx.currentTime, 0.2); }
  _pump() { const spb = 60 / this.bpm / 4; while (this.next < this.ctx.currentTime + 0.15) { this._play(this.step, this.next, spb); this.next += spb; this.step++; } }
  _env(node, peak, a, d, t) { const g = this.ctx.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(0.0001, t + a + d); node.connect(g); g.connect(this.out); return g; }
  _play(s, t, spb) {
    const ctx = this.ctx, i = s % 16, bar = Math.floor(s / 16), ch = PROG[bar % 4], hot = this.intensity;
    if (i % 4 === 0 || (hot > 0.8 && i === 14)) { const o = ctx.createOscillator(); o.frequency.setValueAtTime(140, t); o.frequency.exponentialRampToValueAtTime(40, t + 0.12); this._env(o, 0.8, 0.003, 0.25, t); o.start(t); o.stop(t + 0.3); }
    if (i === 4 || i === 12) { const n = ctx.createBufferSource(); n.buffer = this.noise; const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 1800; n.connect(f); this._env(f, 0.35, 0.002, 0.15, t); n.start(t); n.stop(t + 0.2); }
    if (i % 2 === 1 && hot > 0.3) { const n = ctx.createBufferSource(); n.buffer = this.noise; const f = ctx.createBiquadFilter(); f.type = 'highpass'; f.frequency.value = 8000; n.connect(f); this._env(f, 0.1, 0.001, 0.04, t); n.start(t, Math.random() * 0.5); n.stop(t + 0.06); }
    { const o = ctx.createOscillator(); o.type = 'sawtooth'; o.frequency.value = hz(ch[0] - 24 + (i % 2 ? 12 : 0)); const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 500 + hot * 900; f.Q.value = 5; o.connect(f); this._env(f, 0.18, 0.004, spb * 0.9, t); o.start(t); o.stop(t + spb); }
    if (i === 0) for (const m of ch) { const o = ctx.createOscillator(); o.type = 'triangle'; o.frequency.value = hz(m); const g = this._env(o, 0.05, 0.4, spb * 15, t); void g; o.start(t); o.stop(t + spb * 16); }
    if (hot > 0.6 && bar % 2 === 1) { const arp = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[1] + 12]; if (i % 2 === 0) { const o = ctx.createOscillator(); o.type = 'square'; o.frequency.value = hz(arp[(i / 2) % 4] + (i >= 8 ? 12 : 0)); const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 2600; o.connect(f); this._env(f, 0.06, 0.005, spb * 1.6, t); o.start(t); o.stop(t + spb * 2); } }
  }
}
