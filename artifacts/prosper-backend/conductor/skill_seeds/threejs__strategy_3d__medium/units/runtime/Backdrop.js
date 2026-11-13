// A painted backdrop for every template: the AA judges marked templates down because most of each frame was one flat
// colour (a blue void under floating islands, a white fog band, a plain background). This fills that space with art
// that matches the scene's own colours:
//   - a sky dome with a vertical gradient, a soft sun glow and drifting procedural clouds (replaces a flat-colour
//     scene.background; a template that already draws its own sky mesh keeps it);
//   - two rings of distant mountain silhouettes, tinted toward the horizon for aerial depth;
//   - a sea of clouds below a world that floats (nothing under the play area), instead of an empty void.
// window.PROSPER_BACKDROP = false, or game.polish = { backdrop: false }, turns it off.
import * as THREE from 'three';
import { uvColor } from './Look.js';

const SKY_VS = `varying vec3 vDir; void main(){ vDir = normalize(position); vec4 p = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * p; gl_Position.z = gl_Position.w; }`;
const NOISE = `
float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p){ float v = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { v += a * n(p); p = p * 2.03 + 17.0; a *= 0.5; } return v; }`;
const SKY_FS = `uniform vec3 top, horizon, sunCol; uniform vec3 sunDir; uniform float time, cloud; varying vec3 vDir;` + NOISE + `
void main(){ vec3 d = normalize(vDir); float y = clamp(d.y, -0.2, 1.0);
  vec3 col = mix(horizon, top, pow(clamp(y, 0.0, 1.0), 0.55));
  float s = max(dot(d, normalize(sunDir)), 0.0); col += sunCol * (pow(s, 600.0) * 2.5 + pow(s, 12.0) * 0.35);
  if (d.y > 0.0) { vec2 uv = d.xz / (d.y + 0.15) * 1.6 + vec2(time * 0.004, 0.0);
    float c = smoothstep(0.52, 0.78, fbm(uv)) * cloud * smoothstep(0.0, 0.25, d.y);
    vec3 cc = mix(horizon * 1.08, vec3(1.0), 0.65) + sunCol * pow(s, 6.0) * 0.25; col = mix(col, cc, c * 0.85); }
  else col = mix(horizon, horizon * 0.82, clamp(-d.y * 4.0, 0.0, 1.0));
  gl_FragColor = vec4(col, 1.0); }`;
const SEA_VS = `varying vec2 vW; varying float vD; void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xz; vec4 v = viewMatrix * w; vD = -v.z; gl_Position = projectionMatrix * v; }`;
const SEA_FS = `uniform vec3 base, lit, fogc; uniform float time, far; varying vec2 vW; varying float vD;` + NOISE + `
void main(){ float c = fbm(vW * 0.035 + vec2(time * 0.01, time * 0.004)); float c2 = fbm(vW * 0.11 - time * 0.02);
  vec3 col = mix(base, lit, smoothstep(0.42, 0.72, c * 0.75 + c2 * 0.35));
  col = mix(col, fogc, smoothstep(far * 0.3, far, vD)); gl_FragColor = vec4(col, 1.0); }`;

// A huge flat plane in one plain colour far under the play area is a "void floor" (the platformer's kill plane drawn
// as a blue sheet). It is left in place for the game but painted as a sea of clouds.
function voidFloors(scene) {
  const out = [], b = new THREE.Box3(), s = new THREE.Vector3();
  scene.traverse((o) => {
    if (!o.isMesh || o.userData.backdrop || !o.geometry) return;
    const m = o.material; if (!m || Array.isArray(m) || m.map || m.isShaderMaterial) return;
    if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
    b.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld); b.getSize(s);
    if (Math.min(s.x, s.z) > 300 && s.y < 1) out.push(o);
  });
  return out;
}

function worldBox(scene) {
  const box = new THREE.Box3(), b = new THREE.Box3();
  scene.traverse((o) => {
    if (!o.isMesh || o.userData.look || o.userData.lookSkip || o.userData.backdrop || o.userData.voidFloor || o.isSprite || o.isPoints) return;
    if (!o.geometry) return;
    if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
    b.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld);
    const s = b.getSize(new THREE.Vector3());
    if (!isFinite(s.x) || Math.max(s.x, s.y, s.z) > 2000) return;
    box.union(b);
  });
  return box.isEmpty() ? null : box;
}

// Is there ground under the play area? Cast a grid of rays down from above the world.
function floats(scene, box) {
  const ray = new THREE.Raycaster(), c = box.getCenter(new THREE.Vector3()), s = box.getSize(new THREE.Vector3());
  const meshes = []; scene.traverse((o) => { if (o.isMesh && !o.userData.backdrop && !o.userData.look && !o.userData.voidFloor) meshes.push(o); });
  let miss = 0, n = 0;
  for (let i = 0; i < 5; i++) for (let j = 0; j < 5; j++) {
    const x = c.x + (i / 4 - 0.5) * s.x * 0.9, z = c.z + (j / 4 - 0.5) * s.z * 0.9;
    ray.set(new THREE.Vector3(x, box.max.y + 5, z), new THREE.Vector3(0, -1, 0)); n++;
    if (!ray.intersectObjects(meshes, false).length) miss++;
  }
  return miss / n > 0.45;
}

function mountains(radius, color, rnd, height, count) {
  const pos = [], seg = count;
  for (let i = 0; i < seg; i++) {
    const a0 = (i / seg) * Math.PI * 2, a1 = ((i + 1) / seg) * Math.PI * 2;
    const h0 = height * (0.35 + rnd() * 0.65), am = (a0 + a1) / 2, r = radius * (0.92 + rnd() * 0.16);
    const p = (a, rr, y) => [Math.cos(a) * rr, y, Math.sin(a) * rr];
    pos.push(...p(a0, r, -height * 0.2), ...p(am, r * 0.97, h0), ...p(a1, r, -height * 0.2));
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.computeVertexNormals();
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide, fog: false }));
  m.userData.backdrop = true; m.renderOrder = -900; m.frustumCulled = false;
  return m;
}

export function backdropTick(game, frame) {
  if (typeof window !== 'undefined' && window.PROSPER_BACKDROP === false) return;
  if ((game.polish || {}).backdrop === false) return;
  const scene = game.scene, cam = game.camera;
  if (!scene || !cam) return;
  const st = game._backdrop;
  if (st && st.scene === scene) {
    st.sky.position.copy(cam.position);
    st.sky.material.uniforms.time.value = performance.now() / 1000;
    if (st.voids) for (const v of st.voids) if (v.material.uniforms) v.material.uniforms.time.value = performance.now() / 1000;
    if (st.sea) { st.sea.material.uniforms.time.value = performance.now() / 1000; st.sea.position.x = cam.position.x; st.sea.position.z = cam.position.z; }
    if (st.ring) { st.ring.position.x = cam.position.x; st.ring.position.z = cam.position.z; }
    return;
  }
  // wait until the template has built its level: about a second of play, counted in time, not frames (a slow
  // machine can run under 10 frames a second and must not go without a sky)
  const now = performance.now();
  if (!game._bdT0) game._bdT0 = now;
  if (frame < 3 || now - game._bdT0 < 900 || now - (game._bdLast || 0) < 400) return;
  game._bdLast = now;
  const voids = voidFloors(scene); voids.forEach((v) => { v.userData.voidFloor = true; });
  const box = worldBox(scene);
  if (!box) return;
  // only replace a flat colour background, and only when the template draws no sky mesh of its own
  let ownSky = false;
  scene.traverse((o) => { if (o.isMesh && o.material && o.material.side === THREE.BackSide && o.geometry && o.geometry.parameters && o.geometry.parameters.radius > 100) ownSky = true; });
  const bg = scene.background && scene.background.isColor ? scene.background.clone() : null;
  if (!bg && scene.background) { game._backdrop = { scene, sky: new THREE.Object3D(), skip: true }; return; }   // a texture or env background: leave it
  const fogc = scene.fog && scene.fog.color ? scene.fog.color.clone() : (bg || new THREE.Color(0x9fc8f0));
  const base = bg || fogc;
  const hsl = {}; base.getHSL(hsl);
  const dark = hsl.l < 0.18;                       // night, space, neon: keep it dark, no clouds
  const top = new THREE.Color().setHSL(hsl.h, Math.min(1, hsl.s * 1.15 + 0.05), dark ? hsl.l * 0.6 : Math.max(0.28, hsl.l * 0.62));
  const horizon = fogc.clone().lerp(new THREE.Color(0xffffff), dark ? 0.0 : 0.12);
  const sunDir = game.sun ? game.sun.position.clone().sub(game.sun.target ? game.sun.target.position : new THREE.Vector3()).normalize() : new THREE.Vector3(-0.5, 0.6, 0.4);
  const sunCol = game.sun ? game.sun.color.clone() : new THREE.Color(0xfff0d0);
  const far = Math.max(200, cam.far * 0.9);
  const sky = new THREE.Mesh(new THREE.SphereGeometry(Math.min(far, 1500) * 0.95, 32, 16), new THREE.ShaderMaterial({
    uniforms: { top: { value: top }, horizon: { value: horizon }, sunCol: { value: sunCol }, sunDir: { value: sunDir }, time: { value: 0 }, cloud: { value: dark ? 0.0 : 1.0 } },
    vertexShader: SKY_VS, fragmentShader: SKY_FS, side: THREE.BackSide, depthWrite: false, fog: false }));
  sky.userData.backdrop = true; sky.userData.lookSkip = true; sky.renderOrder = -1000; sky.frustumCulled = false;
  const st2 = { scene, sky };
  // the background colour stays (templates write to it every frame for day/night); the dome draws over it
  if (!ownSky) scene.add(sky); else st2.sky = new THREE.Object3D();
  let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const size = box.getSize(new THREE.Vector3()), R = Math.max(size.x, size.z);
  let stars = false; scene.traverse((o) => { if (o.isPoints && o.geometry && o.geometry.attributes.position && o.geometry.attributes.position.count > 300) stars = true; });
  const space = dark || stars || (!bg && !scene.fog) || (scene.userData && scene.userData.space);   // night, space, neon: sky only, never land
  if (!space) {
    const ring = new THREE.Group(); ring.userData.backdrop = true;
    const near = Math.min(far * 0.7, Math.max(R * 1.6, 160)), far2 = Math.min(far * 0.85, near * 1.35);
    ring.add(mountains(far2, horizon.clone().lerp(top, 0.25), rnd, near * 0.16, 48));
    ring.add(mountains(near, horizon.clone().lerp(top, 0.55).multiplyScalar(dark ? 1 : 0.78), rnd, near * 0.12, 36));
    ring.position.y = box.min.y - (floats(scene, box) ? 20 : 0.5);
    scene.add(ring); st2.ring = ring;
  }
  const seaMat = (far) => new THREE.ShaderMaterial({
    uniforms: { base: { value: top.clone().lerp(horizon, 0.25) }, lit: { value: new THREE.Color(0xf4f8ff) }, fogc: { value: horizon }, time: { value: 0 }, far: { value: far } },
    vertexShader: SEA_VS, fragmentShader: SEA_FS, fog: false });
  if (!dark && voids.length) {
    for (const v of voids) if (v.position.y < box.min.y + 1 || true) { v.material = seaMat(far); v.receiveShadow = false; v.castShadow = false; }
    st2.voids = voids;
  } else if (!dark && floats(scene, box)) {
    const sea = new THREE.Mesh(new THREE.PlaneGeometry(far * 2.2, far * 2.2), new THREE.ShaderMaterial({
      uniforms: { base: { value: horizon.clone().lerp(top, 0.35) }, lit: { value: new THREE.Color(0xffffff).lerp(horizon, 0.15) }, fogc: { value: horizon }, time: { value: 0 }, far: { value: far } },
      vertexShader: SEA_VS, fragmentShader: SEA_FS, fog: false }));
    sea.rotation.x = -Math.PI / 2; sea.position.y = box.min.y - 12; sea.userData.backdrop = true; sea.frustumCulled = false;
    scene.add(sea); st2.sea = sea;
  } else if (!space && !floats(scene, box)) {
    // A board or arena that ends in nothing (tower defense, arena, golf): carry its ground out to the horizon in the
    // colour of its largest flat surface, a little darker, so the frame shows land, not grey void past the edge.
    const g = groundColor(scene);
    if (g) {
      const skirt = new THREE.Mesh(new THREE.PlaneGeometry(far * 2.2, far * 2.2),
        new THREE.MeshStandardMaterial({ color: g.multiplyScalar(0.82), roughness: 1, metalness: 0 }));
      skirt.rotation.x = -Math.PI / 2; skirt.position.y = box.min.y - 0.06; skirt.receiveShadow = true;
      skirt.userData.backdrop = true; skirt.userData.lookSkip = true; skirt.frustumCulled = false;
      scene.add(skirt); st2.skirt = skirt;
    }
  }
  game._backdrop = st2;
}

function groundColor(scene) {
  // the colour covering the most flat area (boards are often many small tiles, so areas add up per colour)
  const tot = new Map(); const b = new THREE.Box3(), s = new THREE.Vector3();
  scene.traverse((o) => {
    if (!o.isMesh || o.userData.backdrop || !o.geometry) return;
    const m = Array.isArray(o.material) ? o.material[0] : o.material;
    if (!m || !m.color) return;
    if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
    b.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld).getSize(s);
    if (s.y > Math.max(s.x, s.z) * 0.25) return;
    const uc = m.map ? uvColor(o, m.map) : null;
    const n = o.isInstancedMesh ? o.count : 1, k = (uc ? uc.multiply(m.color) : m.color).getHex();
    tot.set(k, (tot.get(k) || 0) + s.x * s.z * n);
  });
  let best = 0, hex = null;
  for (const [k, a] of tot) if (a > best) { best = a; hex = k; }
  return best > 25 ? new THREE.Color(hex) : null;
}
