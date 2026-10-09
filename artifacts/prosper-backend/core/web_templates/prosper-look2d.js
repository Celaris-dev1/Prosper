// Pipeline-owned look layer for Phaser builds (classic script; units never edit it). Gives every scene a finished look
// without touching game code: a vertical gradient with a soft vignette behind a flat background colour, a light colour and
// contrast lift, a short fade-in, and the brief's world theme (sky and colour grade). WebGL only (the canvas renderer has no post FX). window.PROSPER_LOOK = false opts out.
(function () {
  if (typeof window === 'undefined') return;
  const warn = (w, e) => { try { console.warn('[prosper-look2d] ' + w + ':', (e && e.message) || e); } catch (_) {} };

  function shade(c, k) {          // c: 0xRRGGBB, k: -1..1 (towards black / white)
    const ch = [(c >> 16) & 255, (c >> 8) & 255, c & 255].map((v) => Math.round(k >= 0 ? v + (255 - v) * k : v * (1 + k)));
    return (ch[0] << 16) | (ch[1] << 8) | ch[2];
  }

  // World theme from the player's brief (asset_manifest/config.json "theme", set by the template builder; or ?theme=).
  // sky: [top, bottom] behind a flat background; grade: per-channel gain and offset for the whole camera.
  const THEMES = {
    day:      { sky: [0x7ec8ff, 0xd8f0ff], grade: [1.00, 1.00, 1.00, 0, 0, 0] },
    dusk:     { sky: [0x3b3a78, 0xff9f6b], grade: [1.08, 0.94, 0.90, 0.03, 0.00, 0.02] },
    night:    { sky: [0x050816, 0x1c2a52], grade: [0.70, 0.78, 1.00, 0.00, 0.01, 0.05] },
    neon:     { sky: [0x14052e, 0x5a1a8a], grade: [1.05, 0.88, 1.12, 0.03, 0.00, 0.05] },
    overcast: { sky: [0x8a95a3, 0xcfd6dd], grade: [0.92, 0.95, 0.98, 0.04, 0.04, 0.05] },
    desert:   { sky: [0x4f9be0, 0xf6d9a0], grade: [1.10, 1.00, 0.82, 0.04, 0.02, 0.00] },
    snow:     { sky: [0x9cc4ee, 0xf2f7ff], grade: [0.95, 1.00, 1.08, 0.10, 0.11, 0.13] },
    space:    { sky: [0x000104, 0x0e1638], grade: [0.85, 0.88, 1.05, 0.00, 0.00, 0.03] },
  };
  let themeName;
  function theme() {
    if (themeName !== undefined) return THEMES[themeName] || null;
    themeName = null;
    try {
      let t = new URLSearchParams(location.search).get('theme') || window.PROSPER_THEME;
      if (!t) {
        const x = new XMLHttpRequest(); x.open('GET', 'asset_manifest/config.json', false); x.send();
        if (x.status === 200) t = JSON.parse(x.responseText).theme;
      }
      if (t && THEMES[t]) themeName = t;
    } catch (_) { /* no config */ }
    window.__prosperTheme2d = themeName;
    return THEMES[themeName] || null;
  }

  // Palette remap for drawn colours (Graphics fills/lines/gradients, rectangles, camera backgrounds): most templates
  // generate their art with hard-coded greens and blues, which a colour grade alone cannot turn into snow or sand.
  // Greens (grass, leaves) and blues (sky, hills, water) move to the theme; reds, browns, golds and UI colours stay.
  function hsl(c) {
    const r = ((c >> 16) & 255) / 255, g = ((c >> 8) & 255) / 255, b = (c & 255) / 255;
    const mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, d = mx - mn;
    if (!d) return [0, 0, l];
    const s = l > 0.5 ? d / (2 - mx - mn) : d / (mx + mn);
    const h = mx === r ? ((g - b) / d + (g < b ? 6 : 0)) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
    return [h * 60, s, l];
  }
  function rgb(h, s, l) {
    const f = (n) => { const k = (n + h / 30) % 12, a = s * Math.min(l, 1 - l); return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))); };
    return (f(0) << 16) | (f(8) << 8) | f(4);
  }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const REMAP = {
    snow:   (h, s, l, k) => k === 'e' ? [210, 0.12, 0.62 + l * 0.6] : k === 'g' ? [205, 0.18, clamp(0.78 + l * 0.2, 0.78, 0.96)] : k === 'b' ? [h, s * 0.45, clamp(l + 0.22, 0.4, 0.9)] : null,
    desert: (h, s, l, k) => k === 'e' ? [30, 0.45, 0.36 + l * 0.5] : k === 'g' ? [38, 0.5, clamp(0.5 + l * 0.3, 0.5, 0.78)] : k === 'b' && l < 0.5 ? [22, 0.42, clamp(l + 0.12, 0.3, 0.6)] : null,
    dusk:   (h, s, l, k) => k === 'e' ? null : k === 'g' ? [h + 10, s * 0.7, l * 0.75] : k === 'b' ? [268, s, l * 0.85] : null,
    night:  (h, s, l, k) => k === 'e' ? null : k === 'g' ? [170, s * 0.5, l * 0.45] : k === 'b' ? [228, s * 0.8, l * 0.45] : [h, s * 0.8, l * 0.7],
    neon:   (h, s, l, k) => k === 'e' ? null : k === 'g' ? [300, 0.75, clamp(l, 0.35, 0.6)] : k === 'b' ? [272, 0.7, l * 0.7] : null,
    space:  (h, s, l, k) => k === 'e' ? [250, 0.15, l * 0.8] : k === 'g' ? [255, 0.22, clamp(l * 0.7, 0.2, 0.45)] : k === 'b' ? [262, 0.55, l * 0.55] : null,
    overcast: (h, s, l, k) => k === 'e' ? null : k ? [h, s * 0.6, l] : null,
  };
  const _remapCache = new Map();
  function remap(c) {
    if (typeof c !== 'number' || !themeName || !REMAP[themeName] || window.__prosperKeepColours) return c;   // characters set the flag while they draw
    if (_remapCache.has(c)) return _remapCache.get(c);
    const [h, s, l] = hsl(c & 0xffffff);
    const kind = s < 0.12 ? null : (h >= 70 && h < 170) ? 'g' : (h >= 170 && h < 260) ? 'b' : (h < 45 && l < 0.33) ? 'e' : null;
    const out = REMAP[themeName](h, s, l, kind);
    const v = out ? rgb((out[0] + 360) % 360, clamp(out[1], 0, 1), clamp(out[2], 0, 1)) : c;
    _remapCache.set(c, v);
    return v;
  }
  function patchPalette(P) {
    if (!theme()) return;
    const G = P.GameObjects && P.GameObjects.Graphics && P.GameObjects.Graphics.prototype;
    if (G) {
      const fs = G.fillStyle, ls = G.lineStyle, fg = G.fillGradientStyle;
      G.fillStyle = function (c, a) { return fs.call(this, remap(c), a); };
      G.lineStyle = function (w, c, a) { return ls.call(this, w, remap(c), a); };
      if (fg) G.fillGradientStyle = function (a, b, c, d, ...r) { return fg.call(this, remap(a), remap(b), remap(c), remap(d), ...r); };
    }
    const F = P.GameObjects && P.GameObjects.GameObjectFactory && P.GameObjects.GameObjectFactory.prototype;
    if (F && F.rectangle) { const rc = F.rectangle; F.rectangle = function (x, y, w, h, c, a) { return rc.call(this, x, y, w, h, remap(c), a); }; }
    const C = P.Cameras && P.Cameras.Scene2D && P.Cameras.Scene2D.Camera && P.Cameras.Scene2D.Camera.prototype;
    if (C && C.setBackgroundColor) { const sb = C.setBackgroundColor; C.setBackgroundColor = function (c) { return sb.call(this, typeof c === 'number' ? remap(c) : c); }; }
  }

  function coversScreen(scene, cam) {
    // a scene that already paints its own full-screen background keeps it
    let hit = false;
    scene.children.list.forEach((o) => {
      if (hit || !o.visible || o.alpha < 0.9) return;
      const t = o.type;
      if ((t === 'Image' || t === 'TileSprite' || t === 'Sprite' || t === 'Rectangle' || t === 'Graphics' || t === 'TilemapLayer')
        && (o.displayWidth || o.width || 0) >= cam.width * 0.9 && (o.displayHeight || o.height || 0) >= cam.height * 0.9) hit = true;
    });
    return hit;
  }

  function dress(scene) {
    const sys = scene.sys;
    if (!sys || sys.__prosperLook || !sys.cameras || !sys.cameras.main) return;
    sys.__prosperLook = true;
    const cam = sys.cameras.main;
    const webgl = sys.game.renderer && sys.game.renderer.type === 2;   // Phaser.WEBGL
    try {
      // the flat colour is the camera's, or (more often) the game config's clear colour
      const cb = cam.backgroundColor, gb = sys.game.config && sys.game.config.backgroundColor;
      const bg = cb && cb.alpha > 0 ? cb : (gb && gb.alpha > 0 ? gb : null);
      if (bg && !coversScreen(scene, cam)) {
        const base = bg.color & 0xffffff;
        const th = theme();
        // one canvas texture: vertical gradient from the game's own colour, plus a soft radial vignette, drawn BEHIND
        // everything so it never dims sprites or HUD text
        const w = Math.max(2, Math.round(cam.width)), h = Math.max(2, Math.round(cam.height));
        const key = 'prosper-look-bg-' + (th ? themeName : base.toString(16)) + '-' + w + 'x' + h;
        if (!scene.textures.exists(key)) {
          const tex = scene.textures.createCanvas(key, w, h), ctx = tex.getContext();
          const hex = (c) => '#' + c.toString(16).padStart(6, '0');
          const lin = ctx.createLinearGradient(0, 0, 0, h);
          if (th) { lin.addColorStop(0, hex(th.sky[0])); lin.addColorStop(1, hex(th.sky[1])); }
          else { lin.addColorStop(0, hex(shade(base, 0.18))); lin.addColorStop(0.55, hex(base)); lin.addColorStop(1, hex(shade(base, -0.4))); }
          ctx.fillStyle = lin; ctx.fillRect(0, 0, w, h);
          const rad = ctx.createRadialGradient(w / 2, h * 0.45, Math.min(w, h) * 0.25, w / 2, h / 2, Math.hypot(w, h) * 0.6);
          rad.addColorStop(0, 'rgba(0,0,0,0)'); rad.addColorStop(1, 'rgba(0,0,0,0.45)');
          ctx.fillStyle = rad; ctx.fillRect(0, 0, w, h);
          tex.refresh();
        }
        const im = scene.add.image(0, 0, key).setOrigin(0, 0).setScrollFactor(0).setDepth(-1e9);
        im.name = 'prosper-look-bg';
      }
    } catch (e) { warn('gradient', e); }
    if (webgl && cam.postFX) {
      try {
        const cm = cam.postFX.addColorMatrix(); cm.saturate(0.12); cm.contrast(0.06, true);
        const th = theme();
        if (th) {
          const g = th.grade;   // per-channel gain + offset, multiplied onto the lift above
          cm.multiply([g[0], 0, 0, 0, g[3] * 255, 0, g[1], 0, 0, g[4] * 255, 0, 0, g[2], 0, g[5] * 255, 0, 0, 0, 1, 0], true);
        }
      } catch (e) { warn('color', e); }
    }
    try { if (!sys.__prosperFaded) { sys.__prosperFaded = true; cam.fadeIn(260, 0, 0, 0); } } catch (e) { warn('fade', e); }
  }

  function patch(P) {
    if (!P || !P.Game || P.Game.prototype.__prosperLook) return;
    if (window.PROSPER_LOOK !== false) { try { patchPalette(P); } catch (e) { warn('palette', e); } }
    const boot = P.Game.prototype.boot;
    P.Game.prototype.__prosperLook = true;
    P.Game.prototype.boot = function () {
      const out = boot.apply(this, arguments);
      if (window.PROSPER_LOOK === false) return out;
      let n = 0;
      this.events.on('poststep', () => {
        if ((n++ % 10) !== 0) return;
        try { this.scene.getScenes(true).forEach(dress); } catch (e) { warn('scan', e); }
      });
      return out;
    };
  }

  if (window.Phaser) patch(window.Phaser);
  else {
    // phaser.js may load after this script: patch the moment the UMD build assigns the global
    let P;
    try {
      Object.defineProperty(window, 'Phaser', { configurable: true, enumerable: true,
        get() { return P; }, set(v) { P = v; try { patch(v); } catch (e) { warn('patch', e); } } });
    } catch (e) { warn('trap', e); }
  }
})();
