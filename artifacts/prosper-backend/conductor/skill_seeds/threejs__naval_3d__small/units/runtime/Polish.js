// Picture polish every template gets for free, run by Game each frame (best tier only where it costs GPU time).
//
// Why: the AA judge (scripts/aa/aa_eval.py) marked every template down for the same three things: objects that cast no
// shadow (the sun's shadow box sat at the world origin while the player drove away from it), flat PBR materials with
// nothing to reflect, and no contact darkening where things meet the ground. This module fixes those without the
// template doing anything:
//   - the sun and its shadow box follow the point the camera looks at, so the player and what is near it always cast
//     crisp shadows;
//   - every opaque mesh casts and receives shadows (sky, particles, sprites, glass and very large ground planes excepted
//     from casting);
//   - the scene gets an environment map (a soft studio PMREM) so metal and plastic read as materials;
//   - ambient occlusion (GTAO) at the best quality tier, and a grade pass (contrast, saturation, vignette).
// window.PROSPER_POLISH = false turns it all off; a template sets game.polish = { ao: false } etc. to drop one part.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { backdropTick } from './Backdrop.js';
import { detailTick } from './Detail.js';
import { styleTick } from './Style.js';

const GRADE = {
  uniforms: { tDiffuse: { value: null }, contrast: { value: 1.14 }, saturation: { value: 1.28 }, vignette: { value: 0.28 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float contrast, saturation, vignette; varying vec2 vUv;
    void main(){ vec4 c = texture2D(tDiffuse, vUv); vec3 col = c.rgb;
      float l = dot(col, vec3(0.2126, 0.7152, 0.0722)); col = mix(vec3(l), col, saturation);
      col = (col - 0.5) * contrast + 0.5;
      vec2 d = vUv - 0.5; col *= 1.0 - vignette * smoothstep(0.25, 0.85, dot(d, d) * 2.2);
      gl_FragColor = vec4(clamp(col, 0.0, 1.0), c.a); }`,
};

const _ray = new THREE.Vector3(), _focus = new THREE.Vector3(), _dir = new THREE.Vector3();

function opts(game) { return Object.assign({ shadows: true, follow: true, env: true, ao: true, grade: true, box: 28 }, game.polish || {}); }

// Where the player is looking: the camera's forward ray against the ground plane y = 0, clamped to a sane distance.
function focusPoint(camera) {
  camera.getWorldDirection(_ray);
  const p = camera.position;
  let t = _ray.y < -0.05 ? -p.y / _ray.y : 18;
  t = Math.max(4, Math.min(t, 40));
  return _focus.copy(p).addScaledVector(_ray, t);
}

function shadowFlags(scene) {
  const big = new THREE.Box3(), size = new THREE.Vector3();
  scene.traverse((o) => {
    if (!o.isMesh || o.userData.polished || o.userData.look || o.userData.lookSkip) return;
    o.userData.polished = true;
    const m = Array.isArray(o.material) ? o.material[0] : o.material;
    if (!m || o.isPoints || o.isSprite || o.isLine) return;
    o.receiveShadow = true;
    if (m.transparent && m.opacity < 0.9) return;
    if (m.isMeshBasicMaterial && m.blending === THREE.AdditiveBlending) return;
    if (o.geometry) {
      if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
      big.copy(o.geometry.boundingBox).getSize(size).multiply(o.getWorldScale(new THREE.Vector3()));
      if (Math.max(size.x, size.z) > 120 && size.y < Math.max(size.x, size.z) * 0.05) return;   // ground: receives only
    }
    o.castShadow = true;
  });
}

function addPasses(game) {
  const c = game.composer, o = opts(game);
  if (!c || game._polishPasses) return;
  game._polishPasses = {};
  try {
    if (o.ao) {
      const ao = new GTAOPass(game.scene, game.camera, 512, 288);
      ao.output = GTAOPass.OUTPUT.Default;
      try { ao.updateGtaoMaterial({ radius: 0.6, distanceExponent: 1.4, thickness: 1.2, scale: 1.1, samples: 12 }); } catch (e) { /* older pass */ }
      try { ao.blendIntensity = 0.85; } catch (e) { /* older pass */ }
      c.insertPass(ao, 1);
      game._polishPasses.ao = ao;
    }
  } catch (e) { console.warn('[polish] ao:', e && e.message); }
  try {
    if (o.grade) {
      const g = new ShaderPass(GRADE);
      c.insertPass(g, Math.max(1, c.passes.length - 1));   // before the output pass
      game._polishPasses.grade = g;
    }
  } catch (e) { console.warn('[polish] grade:', e && e.message); }
}

// window.PROSPER_LOOK_OVERRIDE (set before load) replaces the lighting the template chose, every frame, so lighting
// variants can be judged on one build without rebuilding it (scripts/aa/aa_capture.cjs, env AA_LOOK):
//   { sun: [hex, intensity, [x, y, z]], hemi: [skyHex, groundHex, intensity], fog: [hex, density], background: hex,
//     exposure: n, grade: { saturation, contrast, vignette } }
function override(game) {
  const L = typeof window !== 'undefined' && window.PROSPER_LOOK_OVERRIDE;
  if (!L) return;
  const scene = game.scene;
  if (L.sun && game.sun) { game.sun.color.set(L.sun[0]); game.sun.intensity = L.sun[1]; if (L.sun[2]) game.sun.userData.polishDir = new THREE.Vector3(...L.sun[2]).normalize(); }
  if (L.hemi) scene.traverse((o) => { if (o.isHemisphereLight) { o.color.set(L.hemi[0]); o.groundColor.set(L.hemi[1]); o.intensity = L.hemi[2]; } });
  if (L.fog && scene.fog) { scene.fog.color.set(L.fog[0]); if (scene.fog.isFogExp2) scene.fog.density = L.fog[1]; }
  if (L.background !== undefined && scene.background && scene.background.isColor) scene.background.set(L.background);
  if (L.exposure && game.renderer) game.renderer.toneMappingExposure = L.exposure;
  const g = game._polishPasses && game._polishPasses.grade;
  if (L.grade && g) for (const k of Object.keys(L.grade)) if (g.uniforms[k]) g.uniforms[k].value = L.grade[k];
}

export function polishTick(game, frame) {
  if (typeof window !== 'undefined' && window.PROSPER_POLISH === false) return;
  const o = opts(game), scene = game.scene, cam = game.camera;
  if (!scene || !cam) return;
  if (o.env && !game._polishEnv && game.renderer) {
    try {
      const pm = new THREE.PMREMGenerator(game.renderer);
      const env = pm.fromScene(new RoomEnvironment(), 0.04).texture;
      if (!scene.environment) { scene.environment = env; if ('environmentIntensity' in scene) scene.environmentIntensity = 0.22; }
      game._polishEnv = env;
    } catch (e) { game._polishEnv = true; }
  }
  // Dehaze: templates fog the world toward a pale horizon, which reads as washed out next to shipped games (the AA
  // judges' most common note after models). Fog keeps its colour but thins once per scene, and very light fog colours
  // are pulled toward the sky's saturation.
  if (o.dehaze !== false && scene.fog && scene.fog.userData?.dehazed !== scene.fog) {
    scene.fog.userData = scene.fog.userData || {};
    if (scene.fog.isFogExp2) scene.fog.density *= 0.55; else if (scene.fog.isFog) { scene.fog.near *= 1.6; scene.fog.far *= 1.6; }
    scene.fog.userData.dehazed = scene.fog;
  }
  if (o.shadows && (frame % 30 === 1 || (frame < 60 && frame % 4 === 0))) { try { shadowFlags(scene); } catch (e) { /* keep going */ } }
  const sun = game.sun;
  if (o.follow && sun && sun.isDirectionalLight) {
    if (!sun.userData.polishDir) { sun.userData.polishDir = sun.position.clone().normalize(); sun.userData.polishDist = Math.max(30, sun.position.length()); }
    if (!sun.target.parent) scene.add(sun.target);
    const f = focusPoint(cam), box = o.box;
    // snap to shadow-map texels so the shadows do not shimmer as the focus moves
    const step = (box * 2) / (sun.shadow.mapSize.x || 1024);
    f.set(Math.round(f.x / step) * step, Math.round(f.y / step) * step, Math.round(f.z / step) * step);
    sun.target.position.copy(f);
    sun.position.copy(f).addScaledVector(_dir.copy(sun.userData.polishDir), sun.userData.polishDist);
    const s = sun.shadow.camera;
    if (s.right !== box) { s.left = -box; s.right = box; s.top = box; s.bottom = -box; s.near = 0.5; s.far = sun.userData.polishDist * 2.5; s.updateProjectionMatrix(); }
    if (sun.shadow.mapSize.x < 2048 && !/Mobi|Android|iPhone|iPad/i.test(navigator.userAgent || '')) { sun.shadow.mapSize.set(2048, 2048); sun.shadow.map?.dispose(); sun.shadow.map = null; }
  }
  if (frame === 2) addPasses(game);
  try { override(game); } catch (e) { /* a bad override never breaks the game */ }
  // Key-to-fill contrast for daylight scenes: templates light with a strong hemisphere fill, which reads as flat. Each
  // light is adjusted once (sun x1.3, hemisphere/ambient x0.6). A/B on the AA bar (same build, 2 runs each): lighting
  // 5.5 -> 6.0 as an override with its own sun colour and angle, but as plain multipliers baked in it measured worse
  // (aa01 6.0/5.5, aa10 5.0/5.0), so it is opt-in: game.polish = { contrast: true }.
  if (o.contrast === true && frame % 30 === 11 && !(typeof window !== 'undefined' && window.PROSPER_LOOK_OVERRIDE)) {
    const bg = scene.background && scene.background.isColor ? scene.background : (scene.fog && scene.fog.color);
    const light = !bg || bg.getHSL({}).l > 0.25;
    if (light) scene.traverse((l) => {
      if (!l.isLight || l.userData.keyFill) return;
      l.userData.keyFill = true;
      if (l.isDirectionalLight && l.castShadow) l.intensity *= 1.3;
      else if (l.isHemisphereLight || l.isAmbientLight) l.intensity *= 0.6;
    });
  }
  try { styleTick(game, frame); } catch (e) { /* no rim */ }
  try { detailTick(game, frame); } catch (e) { if (!game._dtWarned) { game._dtWarned = true; console.warn('[detail]', e && e.message); } }
  try { backdropTick(game, frame); } catch (e) { if (!game._bdWarned) { game._bdWarned = true; console.warn('[backdrop]', e && e.message); } }
  const best = (game.quality || 0) === 0;
  if (game._polishPasses) {
    if (game._polishPasses.ao) game._polishPasses.ao.enabled = best;
  }
}
