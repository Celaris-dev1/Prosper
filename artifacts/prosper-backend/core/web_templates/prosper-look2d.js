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
