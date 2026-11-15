// Pipeline-owned "look kit": a visual baseline applied to every three.js build without the unit calling anything.
// three-probe.js calls installLook(renderer) right after installProbe(renderer), so this sits OUTSIDE the probe:
// the probe still measures only the game's own perspective pass. Everything here is best effort: any failure
// falls back to the renderer's original render, and window.PROSPER_LOOK = false turns the whole kit off.
// No network: all textures are generated on a canvas, the environment comes from the vendored RoomEnvironment.
import * as THREE from 'three-real';
import { autoDress } from './prosper-assets.js';
import { RoomEnvironment } from './three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from './three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from './three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from './three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from './three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from './three/addons/postprocessing/OutputPass.js';

const HIGH_MIN_WIDTH = 960;     // canvas px wide; below this (the 480x270 play gate) there is no post and no shadows
const LOW_FPS = 10;             // sustained fps under this drops a high tier to low
const HORIZON = 0xe9c9a0, ZENITH = 0x1d4677, GROUND_TINT = 0x3b2f24;
const VIGNETTE = {
  uniforms: { tDiffuse: { value: null }, darkness: { value: 0.3 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: 'uniform sampler2D tDiffuse; uniform float darkness; varying vec2 vUv;' +
    'void main(){ vec4 t = texture2D(tDiffuse, vUv); vec2 d = (vUv - 0.5) * 2.0;' +
    'float vig = smoothstep(1.25, 0.4, length(d)); gl_FragColor = vec4(t.rgb * mix(1.0 - darkness, 1.0, vig), t.a); }',
};
const SKY = {
  uniforms: { top: { value: new THREE.Color(ZENITH) }, bottom: { value: new THREE.Color(HORIZON) } },
  vertexShader: 'varying vec3 vDir; void main(){ vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: 'uniform vec3 top; uniform vec3 bottom; varying vec3 vDir;' +
    'void main(){ float h = clamp(vDir.y, -0.2, 1.0); vec3 c = h < 0.0 ? bottom * (1.0 + h * 2.0) : mix(bottom, top, pow(h, 0.55));' +
    'gl_FragColor = linearToOutputTexel(vec4(c, 1.0)); }',
};

const warned = new Set();
function warn(tag, e) { if (!warned.has(tag)) { warned.add(tag); try { console.warn('[look-kit] ' + tag + ':', e && e.message || e); } catch (_) {} } }
const off = () => typeof window !== 'undefined' && window.PROSPER_LOOK === false;

function grainTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const g = c.getContext('2d'); const img = g.createImageData(256, 256);
  for (let i = 0; i < img.data.length; i += 4) {
    const v = 214 + Math.random() * 36 + ((i / 4) % 256 < 128 ? 4 : -4);   // soft speckle, not a flat colour
    img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return t;
}

function isFlatGround(mesh) {
  try {
    const geo = mesh.geometry; if (!geo) return false;
    if (!geo.boundingBox) geo.computeBoundingBox();
    const s = new THREE.Vector3(); geo.boundingBox.getSize(s);
    const dims = [s.x, s.y, s.z].sort((a, b) => a - b);
    return dims[0] < 0.5 && dims[1] > 40;   // thin in one axis, large in the other two
  } catch (_) { return false; }
}

export function installLook(renderer) {
  try {
    if (off()) return;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.0;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  } catch (e) { warn('defaults', e); }

  const prev = renderer.render;             // the probe's wrapper (or the base render)
  const state = {
    busy: false, prepared: new WeakSet(), pairs: [], processed: new WeakSet(), sky: null, skyScene: null,
    pmrem: null, grain: null, composer: null, rp: null, bloom: null, vig: null, tier: null, frames: 0,
    tStart: 0, dead: false, lastW: 0, lastH: 0, scanTick: 0,
  };
  const passthrough = (scene, camera) => prev(scene, camera);

  // window.PROSPER_LOOK_TIER = 'high' (set before the page loads) keeps shadows and post on whatever the frame rate: a
  // judge of the picture renders in software at a few fps and would otherwise only ever see the stripped low tier.
  const forced = () => typeof window !== 'undefined' && window.PROSPER_LOOK_TIER === 'high';
  const tierFor = (r) => (forced() || (r.domElement ? r.domElement.width : 0) >= HIGH_MIN_WIDTH ? 'high' : 'low');

  function prepareScene(r, scene, camera) {
    if (!state.pmrem) state.pmrem = new THREE.PMREMGenerator(r);
    if (!scene.environment) {
      scene.environment = state.pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    }
    if (!scene.fog && (!scene.background || scene.background.isColor)) {
      const far = (camera && camera.far) || 1000;
      const sky = new THREE.Mesh(new THREE.SphereGeometry(Math.min(far * 0.9, 1500), 24, 16),
        new THREE.ShaderMaterial({ uniforms: THREE.UniformsUtils.clone(SKY.uniforms), vertexShader: SKY.vertexShader,
          fragmentShader: SKY.fragmentShader, side: THREE.BackSide, depthWrite: false, fog: false }));
      sky.name = 'look-sky'; sky.renderOrder = -1000; sky.frustumCulled = false; sky.userData.lookSkip = true;
      scene.add(sky); state.sky = sky;
      scene.fog = new THREE.FogExp2(HORIZON, 1.2 / far);
    }
    let lights = 0, key = null;
    scene.traverse((o) => {
      if (o.isLight) lights++;
      if (o.isDirectionalLight && (!key || o.intensity > key.intensity)) key = o;
    });
    if (lights < 2) scene.add(new THREE.HemisphereLight(0xcfe3ff, GROUND_TINT, 0.6));
    if (key && state.tier === 'high') {
      key.castShadow = true;
      const sc = key.shadow.camera;
      const box = new THREE.Box3().setFromObject(scene);
      const size = box.isEmpty() ? 80 : box.getSize(new THREE.Vector3()).length();
      const half = Math.min(120, Math.max(15, size * 0.5));
      sc.left = -half; sc.right = half; sc.top = half; sc.bottom = -half; sc.near = 1;
      sc.far = Math.max(200, key.position.length() * 2 + half); sc.updateProjectionMatrix();
      key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0004; key.shadow.normalBias = 0.02;
      key.shadow.radius = 3;
    }
    state.prepared.add(scene);
  }

  function upgradeMaterials(r, scene) {
    const cache = new Map();
    const envOn = !!scene.environment;
    scene.traverse((mesh) => {
      if (!mesh.isMesh || mesh.userData.lookSkip || state.processed.has(mesh)) return;
      state.processed.add(mesh);
      if (state.tier === 'high') { mesh.castShadow = true; mesh.receiveShadow = true; }
      const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      const out = mats.map((m) => {
        if (!m || m.userData.lookSkip) return m;
        if (cache.has(m)) return cache.get(m);
        let n = m;
        if (m.isMeshStandardMaterial || m.isMeshPhysicalMaterial) {
          if (!m.map && m.roughness === 1 && m.metalness === 0) { m.roughness = 0.75; m.metalness = 0.05; }
          if (envOn && m.envMapIntensity === 1) m.envMapIntensity = 0.6;
        } else if (m.isMeshBasicMaterial || m.isMeshLambertMaterial || m.isMeshPhongMaterial) {
          n = new THREE.MeshStandardMaterial({
            color: m.color, map: m.map || null, opacity: m.opacity, transparent: m.transparent, side: m.side,
            alphaTest: m.alphaTest, depthWrite: m.depthWrite, vertexColors: !!m.vertexColors, flatShading: !!m.flatShading,
            fog: m.fog, roughness: 0.75, metalness: 0.05, envMapIntensity: envOn ? 0.6 : 1,
            emissive: m.isMeshBasicMaterial ? m.color.clone() : (m.emissive ? m.emissive.clone() : new THREE.Color(0)),
            emissiveIntensity: m.isMeshBasicMaterial ? 0.35 : (m.emissiveIntensity || 0),
            emissiveMap: m.emissiveMap || null,
          });
          n.name = m.name; n.userData.lookFrom = m;
          state.pairs.push([m, n]);
        }
        if (n !== m && !m.map && isFlatGround(mesh)) {
          if (!state.grain) state.grain = grainTexture();
          state.grain.repeat.set(4, 4);
          n.map = state.grain; n.needsUpdate = true;
        }
        cache.set(m, n);
        return n;
      });
      mesh.material = Array.isArray(mesh.material) ? out : out[0];
    });
  }

  function syncPairs() {
    // a unit may keep a reference to the material it created and recolour it later (flash, damage): mirror it onto the upgraded copy
    for (let i = 0; i < state.pairs.length; i++) {
      const [m, n] = state.pairs[i];
      if (m.color.getHex() !== n.color.getHex()) n.color.copy(m.color);
      if (m.opacity !== n.opacity) { n.opacity = m.opacity; }
      if (m.transparent !== n.transparent) { n.transparent = m.transparent; n.needsUpdate = true; }
    }
  }

  function ensureComposer(r, scene, camera) {
    const w = r.domElement.width, h = r.domElement.height;
    if (!state.composer) {
      const c = new EffectComposer(r);
      state.rp = new RenderPass(scene, camera);
      state.bloom = new UnrealBloomPass(new THREE.Vector2(w, h), 0.18, 0.4, 0.88);
      state.vig = new ShaderPass(VIGNETTE);
      c.addPass(state.rp); c.addPass(state.bloom); c.addPass(state.vig); c.addPass(new OutputPass());
      state.composer = c; state.lastW = w; state.lastH = h;
    }
    if (w !== state.lastW || h !== state.lastH) {
      const css = new THREE.Vector2(); r.getSize(css);
      state.composer.setPixelRatio(r.getPixelRatio()); state.composer.setSize(css.x, css.y);
      state.lastW = w; state.lastH = h;
    }
    state.rp.scene = scene; state.rp.camera = camera;
  }

  function dropToLow(r) {
    state.dead = true; state.tier = 'low';
    try { r.shadowMap.enabled = false; } catch (_) {}
  }

  renderer.render = (scene, camera) => {
    if (state.busy || off() || !scene || !camera || !camera.isPerspectiveCamera || renderer.getRenderTarget()) {
      return passthrough(scene, camera);
    }
    let post = false;
    state.busy = true;
    try {
      if (!state.tier) { state.tier = tierFor(renderer); if (state.tier === 'low') renderer.shadowMap.enabled = false; }
      if (!state.prepared.has(scene)) { try { prepareScene(renderer, scene, camera); } catch (e) { warn('prepare', e); state.prepared.add(scene); } }
      if (state.sky && state.sky.parent === scene) state.sky.position.copy(camera.position);
      if (state.scanTick++ % 30 === 0) {
        try { upgradeMaterials(renderer, scene); } catch (e) { warn('materials', e); }
        // primitive-built bodies (a player car of boxes) get the build's downloaded model
        if (window.PROSPER_DRESS !== false) { try { autoDress(scene); } catch (e) { warn('dress', e); } }
      }
      syncPairs();
      const now = performance.now();
      if (!state.tStart) state.tStart = now;
      state.frames++;
      if (state.frames === 60) state.t60 = now;
      if (state.frames === 150 && state.t60 && state.tier === 'high') {
        const fps = 90000 / Math.max(1, now - state.t60);
        if (fps < LOW_FPS && !forced()) dropToLow(renderer);
      }
      post = state.tier === 'high' && !state.dead;
      if (post) {
        ensureComposer(renderer, scene, camera);
        state.composer.render();
        return;
      }
    } catch (e) {
      warn('frame', e);
      state.dead = true; state.tier = 'low';
      state.composer = null;
    } finally {
      state.busy = false;
    }
    return passthrough(scene, camera);
  };
}
