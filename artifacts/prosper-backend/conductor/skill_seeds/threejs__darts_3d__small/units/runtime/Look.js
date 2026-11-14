// Named visual looks: the model picks a name, the runtime owns lighting, sky, fog, exposure and bloom.
// Most "ugly 3D" is flat default lighting and a plain background colour, not missing models.
//
//   game.applyLook('dusk');            // sky gradient + fog + sun + hemisphere light + exposure + bloom
//   game.applyLook('neon', { fog: 0 }); // per-call overrides
//
// Safe to call once at startup (before or after the scene is filled). Calling again swaps the look.
import * as THREE from 'three';

export const LOOKS = {
  day:      { top: 0x4f8fe0, horizon: 0xcfe6ff, fog: [0xcfe6ff, 0.006], sun: [0xfff2d6, 2.6, [-0.5, 1, 0.4]], sky: 0xbfd8ff, ground: 0x4a5a3a, hemi: 0.9,  exposure: 1.05, bloom: 0.25 },
  dusk:     { top: 0x2a2f6b, horizon: 0xff9a62, fog: [0x8a5a6a, 0.012], sun: [0xffa56b, 2.0, [-1, 0.35, 0.3]], sky: 0x8a6a9a, ground: 0x2a2630, hemi: 0.7,  exposure: 1.1,  bloom: 0.4 },
  night:    { top: 0x03050f, horizon: 0x16203f, fog: [0x0b1226, 0.016], sun: [0x8fa8ff, 0.9, [0.4, 1, -0.5]], sky: 0x3a4a8a, ground: 0x10131f, hemi: 0.8,  exposure: 1.25, bloom: 0.55 },
  neon:     { top: 0x14052e, horizon: 0xff2bd6, fog: [0x1a0a3a, 0.014], sun: [0x66e0ff, 1.4, [0.6, 1, 0.2]],  sky: 0x7a4aff, ground: 0x0a0618, hemi: 0.9,  exposure: 1.2,  bloom: 0.7 },
  overcast: { top: 0x8a95a3, horizon: 0xcfd6dd, fog: [0xaeb7c0, 0.01],  sun: [0xe8edf2, 1.5, [-0.3, 1, 0.5]], sky: 0xc6ced6, ground: 0x4d5560, hemi: 1.1,  exposure: 1.0,  bloom: 0.15 },
  desert:   { top: 0x3f86d6, horizon: 0xf6d9a0, fog: [0xe9cf9c, 0.008], sun: [0xfff0c8, 3.0, [-0.6, 0.9, 0.3]], sky: 0xf0dcae, ground: 0x9a7a4a, hemi: 0.8,  exposure: 1.0,  bloom: 0.2 },
  snow:     { top: 0x6fa0d8, horizon: 0xf2f7ff, fog: [0xe6eef8, 0.012], sun: [0xffffff, 2.2, [-0.4, 1, 0.5]],  sky: 0xdce8ff, ground: 0xb8c4d6, hemi: 1.0,  exposure: 1.05, bloom: 0.2 },
  noir:     { top: 0x08080a, horizon: 0x55555c, fog: [0x2a2a30, 0.02],   sun: [0xffffff, 2.8, [-0.6, 0.8, 0.3]],  sky: 0x888890, ground: 0x18181c, hemi: 0.6,  exposure: 1.1,  bloom: 0.3 },
  pastel:   { top: 0xf2b6d6, horizon: 0xfff0f6, fog: [0xffe3ef, 0.008],  sun: [0xfff6ee, 2.0, [-0.4, 1, 0.5]],  sky: 0xffe0f0, ground: 0xb8d8c8, hemi: 1.1,  exposure: 1.05, bloom: 0.3 },
  space:    { top: 0x000104, horizon: 0x0a1030, fog: null,               sun: [0xffffff, 2.4, [0.7, 0.5, 0.4]],  sky: 0x2a3a7a, ground: 0x05070f, hemi: 0.5,  exposure: 1.1,  bloom: 0.6 },
};
export const LOOK_NAMES = Object.keys(LOOKS);

function skyDome(top, horizon) {
  const geo = new THREE.SphereGeometry(500, 24, 16);
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { top: { value: new THREE.Color(top) }, horizon: { value: new THREE.Color(horizon) } },
    vertexShader: 'varying float h; void main(){ h = normalize(position).y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: 'uniform vec3 top; uniform vec3 horizon; varying float h; void main(){ gl_FragColor = vec4(mix(horizon, top, pow(clamp(h,0.0,1.0), 0.6)), 1.0); }',
  });
  const m = new THREE.Mesh(geo, mat); m.name = 'sky_dome'; m.renderOrder = -1; m.frustumCulled = false;
  return m;
}

// A themed world also needs themed ground: grass-green surfaces (the templates' default terrain and foliage) move to the
// theme's ground colour, big surfaces fully, small ones (leaves, bushes) part way so they read as dusted. Covers plain
// material colours and vertex-coloured terrain. window.__prosperTheme reports what was changed.
const THEME_GROUND = { snow: 0xd3dde9, desert: 0xd8b77a, night: 0x2a3348, space: 0x3a3f52, neon: 0x1b1238, noir: 0x2a2a2e, pastel: 0xbfe3c9 };
const isGreen = (r, g, b) => g > r * 1.15 && g > b * 1.15;
const _texGreen = new WeakMap();
function greenTexture(tex) {
  // average a 16x16 copy of the texture's image; canvas reads fail for tainted images, which then count as not green
  if (_texGreen.has(tex)) return _texGreen.get(tex);
  let green = false;
  try {
    const img = tex.image;
    if (img && (img.width || img.videoWidth)) {
      const cv = document.createElement('canvas'); cv.width = cv.height = 16;
      const cx = cv.getContext('2d'); cx.drawImage(img, 0, 0, 16, 16);
      const d = cx.getImageData(0, 0, 16, 16).data; let r = 0, g = 0, b = 0;
      for (let i = 0; i < d.length; i += 4) { r += d[i]; g += d[i + 1]; b += d[i + 2]; }
      green = isGreen(r, g, b);
    }
  } catch { green = false; }
  _texGreen.set(tex, green);
  return green;
}
// The colour a textured mesh actually shows: its texture sampled at the mesh's own UVs (palette atlases such as
// Kenney's colormap put every colour in one image, so the whole-image average says nothing about one tile).
const _texPix = new WeakMap();
function texPixels(tex) {
  if (_texPix.has(tex)) return _texPix.get(tex);
  let px = null;
  try {
    const img = tex.image;
    if (img && (img.width || img.videoWidth)) {
      const w = Math.min(64, img.width || 64), h = Math.min(64, img.height || 64);
      const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
      const cx = cv.getContext('2d'); cx.drawImage(img, 0, 0, w, h);
      px = { w, h, d: cx.getImageData(0, 0, w, h).data, flipY: tex.flipY };
    }
  } catch { px = null; }
  _texPix.set(tex, px);
  return px;
}
export function uvColor(mesh, tex) {
  const uv = mesh.geometry && mesh.geometry.attributes && mesh.geometry.attributes.uv, px = texPixels(tex);
  if (!uv || !px) return null;
  let r = 0, g = 0, b = 0, k = 0;
  const step = Math.max(1, Math.floor(uv.count / 300));
  for (let i = 0; i < uv.count; i += step, k++) {
    let u = uv.getX(i) % 1, v = uv.getY(i) % 1; if (u < 0) u += 1; if (v < 0) v += 1;
    const x = Math.min(px.w - 1, Math.floor(u * px.w)), y = Math.min(px.h - 1, Math.floor((px.flipY ? 1 - v : v) * px.h));
    const o = (y * px.w + x) * 4; r += px.d[o]; g += px.d[o + 1]; b += px.d[o + 2];
  }
  return k ? new THREE.Color(r / k / 255, g / k / 255, b / k / 255) : null;
}

function retintGreens(scene, ground) {
  const target = new THREE.Color(ground);
  const rep = (window.__prosperTheme = window.__prosperTheme || { passes: 0, retinted: 0 });
  rep.passes++;
  const box = new THREE.Box3(), size = new THREE.Vector3(), c = new THREE.Color(), hsl = {};
  scene.traverse((m) => {
    if (!m.isMesh || !m.material || m.userData.look) return;
    box.setFromObject(m).getSize(size);
    const big = Math.max(size.x, size.z) > 20;
    const ca = m.geometry && m.geometry.attributes && m.geometry.attributes.color;
    if (ca && !m.geometry.userData.__themed) {
      let r = 0, g = 0, b = 0, k = 0;
      for (let i = 0; i < ca.count; i += Math.max(1, Math.floor(ca.count / 400)), k++) { r += ca.getX(i); g += ca.getY(i); b += ca.getZ(i); }
      if (k && isGreen(r, g, b)) {
        for (let i = 0; i < ca.count; i++) {
          c.setRGB(ca.getX(i), ca.getY(i), ca.getZ(i)).getHSL(hsl);
          c.copy(target).offsetHSL(0, 0, (hsl.l - 0.3) * 0.25); ca.setXYZ(i, c.r, c.g, c.b);
        }
        ca.needsUpdate = true; m.geometry.userData.__themed = true; rep.retinted++;
      }
    }
    for (const mat of Array.isArray(m.material) ? m.material : [m.material]) {
      if (big && mat.map && !mat.userData.__themed && greenTexture(mat.map)) {
        // a big grass-textured surface (racing verges): a green texture times any colour stays green, so drop it
        mat.map = null; mat.color.copy(target); mat.needsUpdate = true; mat.userData.__themed = true; rep.retinted++; continue;
      }
      if (mat.map && !mat.userData.__themed && !m.userData.__uvThemed) {
        // a tile cut from a palette atlas: green where it is used means grass, so this mesh gets its own plain material
        m.userData.__uvThemed = true;
        const uc = uvColor(m, mat.map);
        if (uc && isGreen(uc.r, uc.g, uc.b)) {
          const own = mat.clone(); own.map = null; own.color.copy(target).offsetHSL(0, 0, (uc.getHSL(hsl).l - 0.5) * 0.15);
          own.userData.__themed = true; m.material = own; rep.retinted++; continue;
        }
      }
      if (!mat.color || mat.userData.__themed || !isGreen(mat.color.r, mat.color.g, mat.color.b)) continue;
      mat.color.lerp(target, big ? 1 : 0.35); mat.userData.__themed = true; rep.retinted++;   // foliage keeps some green: value contrast
    }
  });
}

// The world theme (written by the template builder from the player's brief into asset_manifest/config.json as
// "theme", or ?theme= / window.PROSPER_THEME) wins over the template's own look, so a snow brief gets a snow world
// from any template. Read once, synchronously: applyLook runs during game setup, before any await.
let _theme;
function pageTheme() {
  if (_theme !== undefined) return _theme;
  _theme = null;
  try {
    let t = new URLSearchParams(location.search).get('theme') || window.PROSPER_THEME;
    if (!t) {
      const x = new XMLHttpRequest();
      x.open('GET', 'asset_manifest/config.json', false); x.send();
      if (x.status === 200) t = JSON.parse(x.responseText).theme;
    }
    if (t && LOOKS[t]) _theme = t;
  } catch { /* no page, no config */ }
  return _theme;
}

export function applyLook(game, name = 'day', over = {}) {
  const theme = pageTheme();
  if (theme) { name = theme; over = {}; }
  const L = { ...(LOOKS[name] || LOOKS.day), ...over };
  const scene = game.scene;
  for (const o of scene.children.filter((c) => c.userData && c.userData.look)) { scene.remove(o); o.geometry?.dispose?.(); o.material?.dispose?.(); }
  scene.background = new THREE.Color(L.horizon);
  const dome = skyDome(L.top, L.horizon); dome.userData.look = true; scene.add(dome);
  game._sky = dome;
  scene.fog = L.fog ? new THREE.FogExp2(L.fog[0], L.fog[1]) : null;
  if (game.sun) { scene.remove(game.sun); game.sun.dispose?.(); game.sun = null; }
  const size = L.size || 40;
  const [color, intensity, dir] = L.sun;
  const sun = game.sun = new THREE.DirectionalLight(color, intensity);
  sun.position.set(...dir).multiplyScalar(size); sun.castShadow = true; sun.userData.look = true;
  const hi = !/Mobi|Android|iPhone|iPad/i.test(navigator.userAgent || '');
  sun.shadow.mapSize.set(hi ? 2048 : 1024, hi ? 2048 : 1024); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03; sun.shadow.radius = 2.5;   // sharper, no acne on slopes
  const s = sun.shadow.camera; s.left = -size; s.right = size; s.top = size; s.bottom = -size; s.near = 1; s.far = size * 4;
  const hemi = new THREE.HemisphereLight(L.sky, L.ground, L.hemi); hemi.userData.look = true;
  // a dim shadowless fill from the opposite side, tinted with the sky colour: shaded faces keep their form instead of going flat
  const fill = new THREE.DirectionalLight(L.sky, Math.max(0.15, intensity * 0.18)); fill.userData.look = true; fill.userData.shadow = false;
  fill.position.set(-dir[0], Math.max(0.3, dir[1] * 0.5), -dir[2]).multiplyScalar(size);
  scene.add(sun, hemi, fill);
  game.renderer.toneMappingExposure = L.exposure;
  game._bloomStrength = L.bloom; if (game.bloom) game.bloom.strength = L.bloom;
  game.look = name;
  return L;
}

// Called by Game every frame. Most templates draw their own sky and fog (often a day/night cycle) instead of calling
// applyLook, so the theme is applied on top of whatever they set: the sky and fog are pulled most of the way to the
// theme's colours (a template's own day/night still shows through), and every second the green surfaces are retinted
// (objects spawned later included).
const _sky = new THREE.Color(), _fog = new THREE.Color();
let _lastTint = -1e9;
const _darker = new WeakMap();
function darker(m, k) {
  if (!m || !m.color || (m.emissive && m.emissive.getHex() !== 0 && m.emissiveIntensity > 0)) return m;   // glowing things stay bright
  if (!_darker.has(m)) { const d = m.clone(); d.color.multiplyScalar(Math.max(0.35, Math.sqrt(k))); _darker.set(m, d); }
  return _darker.get(m);
}
export function themeTick(game, frame) {
  const theme = pageTheme();
  if (!theme) return;
  const L = LOOKS[theme], scene = game.scene;
  _sky.set(L.horizon); _fog.set(L.fog ? L.fog[0] : L.horizon);
  if (scene.background && scene.background.isColor) scene.background.lerp(_sky, 0.65);
  if (scene.fog && scene.fog.color) scene.fog.color.lerp(_fog, 0.65);
  const now = performance.now();
  if (THEME_GROUND[theme] && now - _lastTint > 1000) { _lastTint = now; retintGreens(scene, THEME_GROUND[theme]); }
  // Dark themes: the template's own daylight (hemisphere, ambient, sun) would light a "torch-lit dungeon" like a
  // showroom. Each such light is dimmed once; point and spot lights (torches, lamps, muzzle flashes) keep full strength
  // so they carry the scene. A template that sets its light every frame simply overrides this.
  const DIM = { night: 0.22, noir: 0.4, neon: 0.35, space: 0.6, dusk: 0.75 }[theme];
  if (DIM) {
    scene.traverse((o) => {
      if (!o.isLight || o.userData.look || o.userData.__dimmed || o.isPointLight || o.isSpotLight) return;
      o.userData.__dimmed = true; o.intensity *= DIM;
    });
    // ...and pale stone or tiles under many torches still read as a lit showroom: large surfaces (floor and wall pieces,
    // at least a tile wide) get a darker albedo once, so light falls off into shadow between the torches
    if (now - (game._dimT || 0) > 1000) {
      game._dimT = now;
      const bx = new THREE.Box3(), sz = new THREE.Vector3();
      scene.traverse((o) => {
        if (!o.isMesh || o.userData.look || o.userData.backdrop || o.userData.__albedo) return;
        o.userData.__albedo = true;
        bx.setFromObject(o).getSize(sz);
        for (let q = o; q; q = q.parent) if (q.userData.cast || q.userData.body || q.userData.castModel) return;   // characters stay readable
        if (Math.max(sz.x, sz.z) < 0.9) return;   // tiles are 1 unit, characters about 0.6
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        o.material = Array.isArray(o.material) ? mats.map((m) => darker(m, DIM)) : darker(o.material, DIM);
      });
    }
    if ('environmentIntensity' in scene && !scene.userData.__envDimmed && scene.environment) { scene.userData.__envDimmed = true; scene.environmentIntensity *= DIM; }
  }
}
