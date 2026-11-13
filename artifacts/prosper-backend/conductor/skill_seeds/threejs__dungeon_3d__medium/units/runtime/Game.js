// The game shell: renderer + post-processing + quality tiers, a fixed-step loop, a state machine
// (loading -> menu -> playing <-> paused -> over), input, audio, UI and the play-gate probe, wired once.
//
//   const game = new Game({ title, subtitle, help, theme, bestKey });
//   game.onStart = () => { ...reset world... };     game.onUpdate = (dt) => {...};     game.onRender = (alpha) => {...};
//   await game.boot({ models: {...} });             // loads assets, shows the menu
//   game.win('line', score) / game.lose('line', score)
//
// Pipeline-owned things the template must not remove: installProbe (the 3D play gate reads window.__prosper)
// and window.__prosperState (published every frame from game.state()).
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { installProbe } from '../prosper/prosper-probe.js';
import { Assets } from './Assets.js';
import { Audio } from './Audio.js';
import { Input } from './Input.js';
import { Ui } from './Ui.js';
import { a11y } from './util.js';
import { applyLook, themeTick } from './Look.js';
import { polishTick } from './Polish.js';

const QUALITY = [   // index 0 is best; the loop steps down when the frame rate stays low
  { name: 'high', pixelRatio: 2, bloom: true, shadows: true },
  { name: 'medium', pixelRatio: 1.25, bloom: true, shadows: true },
  { name: 'low', pixelRatio: 1, bloom: false, shadows: false },
];

export class Game {
  constructor({ title = 'GAME', subtitle = '', help = [], theme = {}, bestKey = 'game', bloom = 0.42, background = 0x02030a, fog = null, assetBase = '', fixedStep = 1 / 60, extraMenu = [] } = {}) {
    this.title = title; this.fixedStep = fixedStep; this.mode = 'loading'; this.t = 0; this.score = 0;
    this.hooks = { update: [], render: [], start: [], over: [], state: [] };   // extension points for add-ons: functions run after the template's own handler (state: functions returning extra published state)
    this.onStart = () => {}; this.onUpdate = () => {}; this.onRender = () => {}; this.onOver = () => {};
    this.quality = 0; this._lowFrames = 0; this._acc = 0; this._pausedByBlur = false;

    const renderer = this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    document.body.style.cssText = 'margin:0;overflow:hidden;background:#000;touch-action:none';
    document.body.appendChild(renderer.domElement);
    this.scene = new THREE.Scene(); this.scene.name = 'game'; this.scene.background = new THREE.Color(background);
    globalThis.__prosperGame = this;   // for tools (scripts/aa) and debugging
    if (fog) this.scene.fog = new THREE.FogExp2(fog.color, fog.density);
    this.camera = new THREE.PerspectiveCamera(55, 1, 0.1, 600);
    this.clock = new THREE.Clock();

    this.composer = new EffectComposer(renderer);
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(512, 288), bloom, 0.38, 0.72);
    this.composer.addPass(this.bloom); this.composer.addPass(new OutputPass());
    this._bloomStrength = bloom;

    this.assets = new Assets(assetBase);
    this.audio = new Audio();
    this.input = new Input(window);
    this.ui = new Ui({ title, subtitle, help, theme, bestKey, audio: this.audio, extraMenu,
      onStart: () => this.start(), onResume: () => this.resume() });
    installProbe(renderer, { sceneName: () => (this.mode === 'playing' ? this.scene.name : this.mode) });
    this._applyQuality();
    addEventListener('resize', () => this._resize()); this._resize();
    document.addEventListener('visibilitychange', () => { if (document.hidden && this.mode === 'playing') this.pause(); });
    addEventListener('keydown', (e) => this._key(e));
  }

  _key(e) {
    if (e.code === 'Enter' || e.code === 'Space') { if (this.mode === 'menu' || this.mode === 'over') { e.preventDefault(); this.start(); } else if (this.mode === 'paused' && e.code === 'Enter') this.resume(); }
    else if (e.code === 'Escape' || e.code === 'KeyP') { if (this.mode === 'playing') this.pause(); else if (this.mode === 'paused') this.resume(); }
    else if (e.code === 'KeyM') this.audio.toggleMute();
  }

  async boot(manifest = {}, { music = 'menu' } = {}) {
    await this.assets.load(manifest, (f) => this.ui.setLoading(f, f < 1 ? 'loading assets' : 'ready'));
    // manifest.sounds = { name: 'audio/file.ogg' }: sample files override the procedural recipe of the same name (a failed file keeps the recipe)
    for (const [n, u] of Object.entries(manifest.sounds || {})) this.audio.register(n, this.assets.url(u));
    if (this.assets.failed.length) console.warn('[game] assets failed:', this.assets.failed.map((f) => f.name).join(', '));
    this.ui.hideLoading();
    this.mode = 'menu'; this.ui.showMenu(); this.audio.music(music);
    this._publish(); this._loop();
    return this;
  }

  /** The capabilities every add-on can use (see conductor/addons/common_3d/CAPS.md). Templates add their own on top with host.provide. */
  addonCaps() {
    return { game: this, scene: this.scene, camera: this.camera, renderer: this.renderer, sun: this.sun, uiRoot: this.ui.root, a11y,
      isPlaying: () => this.mode === 'playing', toast: (t) => this.ui.toast(t), play: (n, o) => this.audio.play(n, o) };
  }

  // ── state machine ────────────────────────────────────────────────────────
  start() { if (this.mode === 'playing') return; this.score = 0; this.t = 0; this._acc = 0; this.mode = 'playing'; this.ui.showPlaying(); this.audio.music('action'); this.onStart(); for (const f of this.hooks.start) f(); this._publish(); }
  pause() { if (this.mode !== 'playing') return; this.mode = 'paused'; this.ui.showPause(); }
  resume() { if (this.mode !== 'paused') return; this.mode = 'playing'; this.ui.showPlaying(); this.clock.getDelta(); }
  win(line = '', score = this.score) { this._end(true, line, score); }
  lose(line = '', score = this.score) { this._end(false, line, score); }
  _end(won, line, score) {
    if (this.mode !== 'playing') return;
    this.mode = 'over'; this.audio.stopMusic(); this.audio.play(won ? 'win' : 'lose');
    this.ui.showOver({ won, line, score }); this.onOver(won); for (const f of this.hooks.over) f(won); this._publish();
  }

  // The state published to the play gate and the multiplayer gate. Templates override `state` to add numbers.
  state() { return { mode: this.mode, score: this.score }; }
  _publish() { window.__prosperState = { quality: QUALITY[this.quality].name, ...this.state(), ...Object.assign({}, ...this.hooks.state.map((f) => f())) }; }

  // ── loop ─────────────────────────────────────────────────────────────────
  _loop() {
    const frame = () => {
      requestAnimationFrame(frame);
      const dt = Math.min(this.clock.getDelta(), 0.05);     // long frames slow the game, never teleport it
      this.input.poll();
      if (this.mode === 'playing') {
        this.t += dt; this._acc += dt;
        let steps = 0;
        while (this._acc >= this.fixedStep && steps++ < 4) { this.onUpdate(this.fixedStep); for (const f of this.hooks.update) f(this.fixedStep); this._acc -= this.fixedStep; }
        if (steps >= 4) this._acc = 0;
        this._publish();
      } else this.onIdle && this.onIdle(dt);          // the menu may animate a camera
      this.onRender(dt);
      try { themeTick(this, this._themeFrame = (this._themeFrame || 0) + 1); } catch (e) { /* a theme never breaks the game */ }
      try { polishTick(this, this._themeFrame); } catch (e) { /* polish never breaks the game */ }
      this._adapt(dt);
      this.composer.render(dt);
      this.input.endFrame();
    };
    this._loopFn = frame; frame();
  }

  // Frame-rate guard: three seconds under ~24 fps steps the quality tier down once (never up, so it cannot flap).
  _adapt(dt) {
    this._fpsAcc = (this._fpsAcc || 0) + dt; this._fpsN = (this._fpsN || 0) + 1;
    if (this._fpsAcc < 3) return;
    const fps = this._fpsN / this._fpsAcc;
    this._fpsAcc = 0; this._fpsN = 0;
    this.fps = Math.round(fps);
    // window.PROSPER_LOOK_TIER = 'high' keeps the best tier: a judge renders in software at a few fps
    if (fps < 24 && this.quality < QUALITY.length - 1 && window.PROSPER_LOOK_TIER !== 'high') { this.quality++; this._applyQuality(); }
  }

  _applyQuality() {
    const q = QUALITY[this.quality];
    this.renderer.shadowMap.enabled = q.shadows;
    this.renderer.setPixelRatio(Math.min(devicePixelRatio || 1, q.pixelRatio));
    this.bloom.enabled = q.bloom && this._bloomStrength > 0;
    this.scene.traverse((o) => { if (o.isLight && o.shadow) o.castShadow = q.shadows && o.userData.shadow !== false; });
    this._resize();
  }

  _resize() {
    const w = innerWidth, h = innerHeight;
    this.renderer.setSize(w, h); this.composer.setSize(w, h);
    this.bloom.resolution.set(Math.max(256, w >> 1), Math.max(144, h >> 1));
    this.camera.aspect = w / h; this.camera.updateProjectionMatrix();
  }

  // Named look (lighting, sky, fog, exposure, bloom): see Look.js for the names.
  applyLook(name = 'day', over = {}) { return applyLook(this, name, over); }

  // Convenience: sun + hemisphere light with shadows sized for an area of `size` units.
  addSun({ color = 0xffffff, intensity = 2.2, sky = 0x88aaff, ground = 0x223344, size = 40, dir = [-0.5, 1, 0.4] } = {}) {
    const sun = this.sun = new THREE.DirectionalLight(color, intensity);
    sun.position.set(...dir).multiplyScalar(size); sun.castShadow = true;
    sun.shadow.mapSize.set(1024, 1024);
    const s = sun.shadow.camera; s.left = -size; s.right = size; s.top = size; s.bottom = -size; s.near = 1; s.far = size * 4;
    this.scene.add(sun, new THREE.HemisphereLight(sky, ground, 0.9));
    return sun;
  }
}
