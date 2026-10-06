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

export function applyLook(game, name = 'day', over = {}) {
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
  sun.shadow.mapSize.set(1024, 1024); sun.shadow.bias = -0.0005;
  const s = sun.shadow.camera; s.left = -size; s.right = size; s.top = size; s.bottom = -size; s.near = 1; s.far = size * 4;
  const hemi = new THREE.HemisphereLight(L.sky, L.ground, L.hemi); hemi.userData.look = true;
  scene.add(sun, hemi);
  game.renderer.toneMappingExposure = L.exposure;
  game._bloomStrength = L.bloom; if (game.bloom) game.bloom.strength = L.bloom;
  game.look = name;
  return L;
}
