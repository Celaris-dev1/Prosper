// Pipeline-owned look layer for Phaser builds (classic script; units never edit it). Gives every scene a finished look
// without touching game code: a vertical gradient with a soft vignette behind a flat background colour, a light colour and
// contrast lift, and a short fade-in. WebGL only (the canvas renderer has no post FX). window.PROSPER_LOOK = false opts out.
(function () {
  if (typeof window === 'undefined') return;
  const warn = (w, e) => { try { console.warn('[prosper-look2d] ' + w + ':', (e && e.message) || e); } catch (_) {} };

  function shade(c, k) {          // c: 0xRRGGBB, k: -1..1 (towards black / white)
    const ch = [(c >> 16) & 255, (c >> 8) & 255, c & 255].map((v) => Math.round(k >= 0 ? v + (255 - v) * k : v * (1 + k)));
    return (ch[0] << 16) | (ch[1] << 8) | ch[2];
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
        // one canvas texture: vertical gradient from the game's own colour, plus a soft radial vignette, drawn BEHIND
        // everything so it never dims sprites or HUD text
        const w = Math.max(2, Math.round(cam.width)), h = Math.max(2, Math.round(cam.height));
        const key = 'prosper-look-bg-' + base.toString(16) + '-' + w + 'x' + h;
        if (!scene.textures.exists(key)) {
          const tex = scene.textures.createCanvas(key, w, h), ctx = tex.getContext();
          const hex = (c) => '#' + c.toString(16).padStart(6, '0');
          const lin = ctx.createLinearGradient(0, 0, 0, h);
          lin.addColorStop(0, hex(shade(base, 0.18))); lin.addColorStop(0.55, hex(base)); lin.addColorStop(1, hex(shade(base, -0.4)));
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
      try { const cm = cam.postFX.addColorMatrix(); cm.saturate(0.12); cm.contrast(0.06, true); } catch (e) { warn('color', e); }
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
