// The synthwave band that plays a song from rhythm/Rhythm.js in Web Audio, scheduled a little ahead on the audio
// clock: a punchy sine kick, a noisy snare with a slap of delay, ticking hats, a filtered saw bass, a detuned lead with
// a dotted-eighth echo, and a soft pad on each chord. The audio clock is the game's clock, so notes and music agree;
// with no audio (before the first click, or headless) the song still runs on a plain clock.
const hz = (m) => 440 * Math.pow(2, (m - 69) / 12);

export class Band {
  constructor(audio) { this.audio = audio; this.song = null; this.playing = false; this.t0 = 0; this.manual = 0; this.next = 0; this.vol = 1; this.onStep = null; }
  _graph(ctx) {
    if (this.g && this.g.ctx === ctx) return this.g;
    const out = ctx.createDynamicsCompressor(); out.threshold.value = -14; out.ratio.value = 4; const master = ctx.createGain(); master.gain.value = 0.55; out.connect(master); master.connect(this.audio.musicBus || this.audio.sfxBus || ctx.destination);
    const dl = ctx.createDelay(1), fb = ctx.createGain(), wet = ctx.createGain(); fb.gain.value = 0.38; wet.gain.value = 0.3; dl.connect(fb); fb.connect(dl); dl.connect(wet); wet.connect(out);
    const nb = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate), d = nb.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    this.g = { ctx, out, master, dl, noise: nb }; return this.g;
  }
  /** Start the song now (or with no audio, on the manual clock). */
  start(song, { volume = 1, leadIn = 0.15 } = {}) {
    this.song = song; this.playing = true; this.next = 0; this.manual = 0; this.vol = volume; this.leadIn = leadIn;
    const ctx = this.audio._ensure && this.audio._ensure();
    this.ctx = ctx || null;
    if (this.ctx) { const g = this._graph(this.ctx); g.dl.delayTime.value = song.spb * 3; g.master.gain.value = 0.55 * volume; this.t0 = this.ctx.currentTime + leadIn; }
  }
  stop() { this.playing = false; if (this.g) { const g = this.g.master.gain; g.setTargetAtTime(0, this.g.ctx.currentTime, 0.05); } }
  /** Song time in seconds (negative during the lead-in). */
  time() { return this.ctx ? this.ctx.currentTime - this.t0 : this.manual - (this.leadIn ?? 0.15); }
  /** Call every frame: advances the manual clock and schedules the next slice of the song. */
  update(dt) {
    if (!this.playing || !this.song) return; this.manual += dt;
    const now = this.time(), ahead = this.ctx ? 0.2 : 0, steps = this.song.steps;
    while (this.next < steps.length && steps[this.next].t < now + ahead) { const s = steps[this.next++]; if (this.ctx) this._play(s, this.t0 + s.t); if (this.onStep) this.onStep(s); }
    if (this.next >= steps.length && now > this.song.length + 0.5) this.playing = false;
  }
  _play(s, at) {
    const { ctx, out, dl, noise } = this.g, spb = this.song.spb, at0 = Math.max(at, ctx.currentTime);
    const env = (node, peak, a, d, t = at0) => { const g = ctx.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(0.0001, t + a + d); node.connect(g); return g; };
    if (s.kick) { const o = ctx.createOscillator(); o.frequency.setValueAtTime(150, at0); o.frequency.exponentialRampToValueAtTime(42, at0 + 0.16); env(o, 0.9, 0.004, 0.32).connect(out); o.start(at0); o.stop(at0 + 0.4); }
    if (s.snare) { const n = ctx.createBufferSource(); n.buffer = noise; const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 1900; f.Q.value = 0.7; n.connect(f); const g = env(f, 0.5, 0.002, 0.18); g.connect(out); g.connect(dl); n.start(at0); n.stop(at0 + 0.25); const o = ctx.createOscillator(); o.type = 'triangle'; o.frequency.setValueAtTime(200, at0); o.frequency.exponentialRampToValueAtTime(120, at0 + 0.08); env(o, 0.3, 0.002, 0.08).connect(out); o.start(at0); o.stop(at0 + 0.12); }
    if (s.hat) { const n = ctx.createBufferSource(); n.buffer = noise; const f = ctx.createBiquadFilter(); f.type = 'highpass'; f.frequency.value = 7500; n.connect(f); env(f, 0.16, 0.001, 0.05).connect(out); n.start(at0, Math.random() * 0.5); n.stop(at0 + 0.08); }
    if (s.bass !== null) { const o = ctx.createOscillator(); o.type = 'sawtooth'; o.frequency.value = hz(s.bass); const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.Q.value = 6; f.frequency.setValueAtTime(1400, at0); f.frequency.exponentialRampToValueAtTime(220, at0 + spb * 1.6); o.connect(f); env(f, 0.32, 0.005, spb * 1.7).connect(out); o.start(at0); o.stop(at0 + spb * 2); }
    if (s.lead !== null) {
      const len = s.leadLen * spb, f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 3200; f.Q.value = 2; const g = ctx.createGain();
      g.gain.setValueAtTime(0.0001, at0); g.gain.exponentialRampToValueAtTime(0.17, at0 + 0.012); g.gain.setValueAtTime(0.15, at0 + Math.max(0.02, len - 0.05)); g.gain.exponentialRampToValueAtTime(0.0001, at0 + len + 0.12);
      for (const [type, det] of [['sawtooth', -7], ['sawtooth', 7], ['square', 0]]) { const o = ctx.createOscillator(); o.type = type; o.frequency.value = hz(s.lead + (type === 'square' ? -12 : 0)); o.detune.value = det; o.connect(f); o.start(at0); o.stop(at0 + len + 0.15); }
      f.connect(g); g.connect(out); g.connect(dl);
    }
    if (s.step === 0 && s.bar % 2 === 0 && s.sec !== 'intro') { const root = this.song.def.root + 12 + s.chord, dur = spb * 32; for (const iv of [0, 3, 7, 12]) { const o = ctx.createOscillator(); o.type = 'triangle'; o.frequency.value = hz(root + iv); const g = ctx.createGain(); g.gain.setValueAtTime(0.0001, at0); g.gain.exponentialRampToValueAtTime(0.035, at0 + 0.6); g.gain.exponentialRampToValueAtTime(0.0001, at0 + dur); o.connect(g); g.connect(out); o.start(at0); o.stop(at0 + dur + 0.1); } }
  }
}
