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
    noir:     { sat: -1, sky: [0x08080a, 0x4a4a52], grade: [1.10, 1.10, 1.10, -0.02, -0.02, -0.02] },
    pastel:   { sat: -0.3, sky: [0xffd6e8, 0xd6f0ff], grade: [1.02, 1.02, 1.04, 0.04, 0.04, 0.05] },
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
    noir:   (h, s, l) => [h, s * 0.06, clamp((l - 0.5) * 1.15 + 0.5, 0, 1)],                                  // every colour to near-grey, contrast up
    pastel: (h, s, l) => s < 0.12 || l < 0.15 ? null : [h, s * 0.55, clamp(0.52 + l * 0.42, 0.6, 0.9)],        // soft, light, flat; near-black outlines stay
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

  // Scenery painted into the same background texture, so an empty backdrop reads as a place: a side-view game (it
  // has gravity) gets a sun or moon, clouds or stars and two bands of distant hills; a top-down game gets stars at
  // night and in space, otherwise soft light patches. Colours come from the sky so they never fight the game's art.
  function sideView(game, scene, cam) {
    const ph = (game && game.config && game.config.physics) || {};
    const g = (ph.arcade && ph.arcade.gravity) || (ph.matter && ph.matter.gravity) || {};
    if ((g.y || 0) > 0) return true;
    try {
      const w = scene.physics && scene.physics.world;
      if (w && w.gravity && w.gravity.y > 0) return true;
      if (w && w.bodies && w.bodies.entries.some((b) => b.allowGravity && b.gravity && b.gravity.y > 0)) return true;
      // a ground strip: low, flat objects (one wide strip or a row of tiles) covering half the screen's width
      let cover = 0;
      const low = (o) => {
        const ow = o.displayWidth || o.width || 0, oh = o.displayHeight || o.height || 0;
        const top = (o.y || 0) - oh * (o.originY === undefined ? 0.5 : o.originY);
        if (o.visible !== false && oh > 4 && oh < cam.height * 0.3 && ow < cam.width * 4 && top > cam.height * 0.55) cover += Math.min(ow, cam.width);
      };
      scene.children.list.forEach((o) => { if (o.type === 'Container' && o.list) o.list.forEach(low); else low(o); });
      return cover >= cam.width * 0.5;
    } catch (_) { return false; }
  }
  function lum(c) { return (0.2126 * ((c >> 16) & 255) + 0.7152 * ((c >> 8) & 255) + 0.0722 * (c & 255)) / 255; }
  function mix(a, b, t) {
    const ch = (s) => [(a >> s) & 255, (b >> s) & 255];
    return [16, 8, 0].reduce((o, s) => { const [x, y] = ch(s); return o | (Math.round(x + (y - x) * t) << s); }, 0);
  }
  function scenery(ctx, w, h, sky, side, name) {
    const hex = (c) => '#' + (c & 0xffffff).toString(16).padStart(6, '0');
    const dark = name ? ['night', 'space', 'neon'].includes(name) : lum(sky[0]) < 0.3;
    let seed = 1234567; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    if (dark) {
      for (let i = 0; i < Math.round(w * h / 2600); i++) {
        const x = rnd() * w, y = rnd() * h * (side ? 0.7 : 1), r = rnd() < 0.08 ? 1.6 : 0.5 + rnd() * 0.7;
        ctx.globalAlpha = 0.35 + rnd() * 0.6; ctx.fillStyle = rnd() < 0.15 ? '#cfe0ff' : '#ffffff';
        ctx.beginPath(); ctx.arc(x, y, r, 0, 6.283); ctx.fill();
      }
      ctx.globalAlpha = 1;
      if (name === 'space' || name === 'neon' || !side) {           // a faint nebula wash
        for (let i = 0; i < 3; i++) {
          const x = rnd() * w, y = rnd() * h, r = Math.max(w, h) * (0.25 + rnd() * 0.2);
          const g = ctx.createRadialGradient(x, y, 0, x, y, r), c = name === 'neon' ? '255,60,220' : i % 2 ? '120,90,255' : '60,140,255';
          g.addColorStop(0, `rgba(${c},0.10)`); g.addColorStop(1, `rgba(${c},0)`); ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
        }
      }
    }
    if (!side) {
      if (!dark) {
        for (let i = 0; i < 28; i++) {
          const x = rnd() * w, y = rnd() * h, r = 30 + rnd() * 110, g = ctx.createRadialGradient(x, y, 0, x, y, r);
          g.addColorStop(0, `rgba(255,255,255,${0.04 + rnd() * 0.05})`); g.addColorStop(1, 'rgba(255,255,255,0)');
          ctx.fillStyle = g; ctx.fillRect(x - r, y - r, r * 2, r * 2);
        }
      }
      return;
    }
    // sun or moon
    const sx = w * (0.72 + rnd() * 0.12), sy = h * (0.16 + rnd() * 0.08), sr = Math.min(w, h) * 0.05;
    const glow = ctx.createRadialGradient(sx, sy, 0, sx, sy, sr * 5);
    glow.addColorStop(0, dark ? 'rgba(220,230,255,0.35)' : 'rgba(255,245,210,0.55)'); glow.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = glow; ctx.fillRect(sx - sr * 5, sy - sr * 5, sr * 10, sr * 10);
    ctx.fillStyle = dark ? '#e8eeff' : '#fff6d8'; ctx.beginPath(); ctx.arc(sx, sy, sr, 0, 6.283); ctx.fill();
    // clouds
    if (!dark) {
      for (let i = 0; i < 6; i++) {
        const cx = rnd() * w, cy = h * (0.08 + rnd() * 0.3), s = 18 + rnd() * 26;
        ctx.globalAlpha = 0.55 + rnd() * 0.3; ctx.fillStyle = '#ffffff';
        for (let k = 0; k < 5; k++) { ctx.beginPath(); ctx.ellipse(cx + (k - 2) * s * 0.9, cy + Math.sin(k * 1.7) * s * 0.25, s * (0.9 + rnd() * 0.5), s * 0.6, 0, 0, 6.283); ctx.fill(); }
      }
      ctx.globalAlpha = 1;
    }
    // two bands of hills, the far one closer to the sky colour (aerial perspective)
    const horizon = sky[1], ink = dark ? 0x0a0e1c : mix(horizon, 0x2e4a3a, 0.55);
    [[0.58, 0.55, 0.10], [0.70, 0.2, 0.07]].forEach(([base, fade, amp]) => {
      ctx.fillStyle = hex(mix(ink, horizon, fade));
      ctx.beginPath(); ctx.moveTo(0, h);
      const f1 = 1.5 + rnd() * 2, f2 = 4 + rnd() * 3, p1 = rnd() * 6, p2 = rnd() * 6;
      for (let x = 0; x <= w; x += 8) {
        const y = h * base - h * amp * (Math.sin(x / w * f1 * 3.14 + p1) * 0.7 + Math.sin(x / w * f2 * 3.14 + p2) * 0.3);
        ctx.lineTo(x, y);
      }
      ctx.lineTo(w, h); ctx.closePath(); ctx.fill();
    });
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
        const side = sideView(sys.game, scene, cam);
        const key = 'prosper-look-bg-' + (th ? themeName : base.toString(16)) + (side ? '-side-' : '-top-') + w + 'x' + h;
        if (!scene.textures.exists(key)) {
          const tex = scene.textures.createCanvas(key, w, h), ctx = tex.getContext();
          const hex = (c) => '#' + c.toString(16).padStart(6, '0');
          const lin = ctx.createLinearGradient(0, 0, 0, h);
          if (th) { lin.addColorStop(0, hex(th.sky[0])); lin.addColorStop(1, hex(th.sky[1])); }
          else { lin.addColorStop(0, hex(shade(base, 0.18))); lin.addColorStop(0.55, hex(base)); lin.addColorStop(1, hex(shade(base, -0.4))); }
          ctx.fillStyle = lin; ctx.fillRect(0, 0, w, h);
          try { scenery(ctx, w, h, th ? th.sky : [shade(base, 0.18), shade(base, -0.4)], side, th ? themeName : null); } catch (e) { warn('scenery', e); }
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
        const th = theme();
        const cm = cam.postFX.addColorMatrix(); cm.saturate(th && th.sat !== undefined ? th.sat : 0.12); cm.contrast(0.06, true);   // noir = grayscale
        if (th) {
          const g = th.grade;   // per-channel gain + offset, multiplied onto the lift above
          cm.multiply([g[0], 0, 0, 0, g[3] * 255, 0, g[1], 0, 0, g[4] * 255, 0, 0, g[2], 0, g[5] * 255, 0, 0, 0, 1, 0], true);
        }
      } catch (e) { warn('color', e); }
    }
    try { if (!sys.__prosperFaded) { sys.__prosperFaded = true; cam.fadeIn(260, 0, 0, 0); } } catch (e) { warn('fade', e); }
  }

  // ---- juice: glow, shadow, collect bursts, hit shake. Off with window.PROSPER_FX = false or ?fx=0 (the look layer above stays). WebGL only. ----
  const FX_ON = () => window.PROSPER_FX !== false && !/[?&]fx=0\b/.test(location.search || '');
  const PICK_RE = /coin|gem|crystal|star|pickup|collect|orb|gold|fruit|diamond|treasure|key/i;
  const HERO_RE = /player|hero|ship|astronaut|character|knight|runner|frog|rocket|plane/i;
  const FOE_RE = /enemy|monster|slime|bat|ghost|zombie|alien|spike|bomb|boss/i;
  const FX_CAP = 36;
  function keyOf(o) { try { return (o.texture && o.texture.key) || o.name || ''; } catch (_) { return ''; } }
  function isPickup(o) { try { return (o.getData && o.getData('collectible')) || PICK_RE.test(keyOf(o)); } catch (_) { return false; } }
  function sparkTexture(scene) {
    if (scene.textures.exists('prosper-spark')) return;
    const g = scene.make.graphics({ x: 0, y: 0, add: false });
    g.fillStyle(0xffffff, 1); g.fillCircle(6, 6, 5); g.fillStyle(0xffffff, 0.35); g.fillCircle(6, 6, 6);
    g.generateTexture('prosper-spark', 12, 12); g.destroy();
  }
  let bursts = 0;
  function burst(o) {
    try {
      const sc = o.scene; if (!sc || !sc.sys || !sc.sys.isActive() || bursts >= 8 || !sc.add || !sc.add.particles) return;
      sparkTexture(sc); bursts++;
      const tint = [0xffe08a, 0xffffff, 0xffb347];
      const em = sc.add.particles(o.x, o.y, 'prosper-spark', { speed: { min: 50, max: 170 }, lifespan: { min: 260, max: 460 }, scale: { start: 0.7, end: 0 }, alpha: { start: 1, end: 0 }, tint, blendMode: 'ADD', emitting: false });
      em.setDepth(1e6); em.explode(9);
      sc.time.delayedCall(600, () => { bursts = Math.max(0, bursts - 1); try { em.destroy(); } catch (_) { /* gone */ } });
    } catch (e) { warn('burst', e); }
  }
  function fx(scene) {
    const sys = scene.sys, cam = sys.cameras && sys.cameras.main;
    if (!cam || !sys.game.renderer || sys.game.renderer.type !== 2) return;
    sys.__fxCount = sys.__fxCount || 0;
    const list = scene.children.list || [];
    for (let i = 0; i < list.length && sys.__fxCount < FX_CAP; i++) {
      const o = list[i];
      if (!o || o.__pfx || !o.visible || !o.preFX || (o.type !== 'Sprite' && o.type !== 'Image')) continue;
      const w = o.displayWidth || o.width || 0;
      if (w < 6 || w > cam.width * 0.35 || !o.texture || o.texture.key === 'prosper-look-bg' || /^prosper-/.test(keyOf(o))) continue;
      const k = keyOf(o);
      try {
        if (isPickup(o)) { o.__pfx = 1; o.__pfxPick = true; o.preFX.addGlow(0xffe08a, 2.2, 0, false, 0.12, 10); sys.__fxCount++; }
        else if (HERO_RE.test(k) || FOE_RE.test(k)) { o.__pfx = 1; o.preFX.addShadow(-1, 1.5, 0.08, 1, 0x000000, 6, 0.9); sys.__fxCount++; }
      } catch (e) { o.__pfx = 1; warn('fx', e); }
    }
    // hit shake: a HUD text such as "LIVES 3/5" or "HP: 80" that goes down means the player got hurt
    (scene.children.list || []).forEach((t) => {
      if (t.type !== 'Text' || !t.visible || t.__pfxHud === 0) return;
      const m = /(lives|hp|health)\D{0,6}(\d+)/i.exec(String(t.text || ''));
      if (!m) { if (t.__pfxHud === undefined) t.__pfxHud = 0; return; }
      const v = parseInt(m[2], 10);
      if (typeof t.__pfxHud === 'number' && t.__pfxHud > 0 && v < t.__pfxHud) { try { cam.shake(150, 0.006); cam.flash(90, 255, 60, 60, true); } catch (_) { /* camera gone */ } }
      t.__pfxHud = v || 1e-6;
    });
  }
  function patchBursts(P) {
    const wrap = (proto, name) => {
      const orig = proto && proto[name]; if (typeof orig !== 'function' || orig.__pfxWrapped) return;
      proto[name] = function () { try { if (this.__pfxPick && !this.__pfxGone && FX_ON()) { this.__pfxGone = true; burst(this); } } catch (_) { /* never break the game */ } return orig.apply(this, arguments); };
      proto[name].__pfxWrapped = true;
    };
    wrap(P.Physics && P.Physics.Arcade && P.Physics.Arcade.Sprite && P.Physics.Arcade.Sprite.prototype, 'disableBody');
    wrap(P.GameObjects && P.GameObjects.GameObject && P.GameObjects.GameObject.prototype, 'destroy');
  }

  function patch(P) {
    if (!P || !P.Game || P.Game.prototype.__prosperLook) return;
    if (window.PROSPER_LOOK !== false) { try { patchPalette(P); } catch (e) { warn('palette', e); } try { patchBursts(P); } catch (e) { warn('bursts', e); } }
    const boot = P.Game.prototype.boot;
    P.Game.prototype.__prosperLook = true;
    P.Game.prototype.boot = function () {
      const out = boot.apply(this, arguments);
      if (window.PROSPER_LOOK === false) return out;
      let n = 0;
      this.events.on('poststep', () => {
        if ((n++ % 10) !== 0) return;
        try { this.scene.getScenes(true).forEach(dress); } catch (e) { warn('scan', e); }
        if (FX_ON()) { try { this.scene.getScenes(true).forEach(fx); } catch (e) { warn('fx scan', e); } }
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
