// The lake for the angler logic (fishing/Fishing.js): a basin terrain mesh with a sandy margin, grass and rocky hills,
// rippling water with sun glints and depth tint, instanced pines and boulders, reeds and lily pads in the shallows, a
// plank dock, and a time-of-day sky (dawn, noon, dusk) driven by the logic's clock. The tackle is drawn here too: a
// tapered rod that bends with line tension, a sagging line to a red-and-white bobber that dips on nibbles and goes under
// on the bite, ripple rings and splashes, procedural fish (one painted mesh per species) and a cast aim marker.
import * as THREE from 'three';
import { SPECIES } from '../fishing/Fishing.js';

let sd = 11; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
export const LAKE = { cx: 0, cz: -34, rx: 48, rz: 58, deck: 1.05, dockEnd: -1.2 };

/** Ground height: a lake basin with a wavy shoreline rising into hills; the dock sits at the south shore. */
export function ground(x, z) {
  const dx = (x - LAKE.cx) / LAKE.rx, dz = (z - LAKE.cz) / LAKE.rz, a = Math.atan2(dz, dx);
  const r = Math.hypot(dx, dz) / (1 + 0.12 * Math.sin(a * 3 + 1.3) + 0.07 * Math.sin(a * 7 + 0.4));
  if (r < 1) return -0.4 - 5.5 * Math.pow(1 - r, 0.7);
  const t = r - 1, hills = 3 * Math.sin(x * 0.045 + 1) * Math.cos(z * 0.05) + 2 * Math.sin(x * 0.11 + z * 0.07);
  return -0.4 + Math.min(1, t * 6) * 1.2 + Math.max(0, t - 0.1) * 28 * (0.8 + 0.25 * Math.sin(a * 2.7)) + Math.max(0, t - 0.25) * hills;
}

const SKY = [ // hour → sky top, horizon, sun colour, sun strength, fog colour
  [5, 0x1d2350, 0xf0906a, 0xff9a62, 0.9, 0x8a6a78], [7, 0x4a78c8, 0xf6c8a0, 0xffd2a0, 2.0, 0xc8b8b0], [10, 0x3f86e0, 0xcfe6ff, 0xfff2d6, 2.7, 0xc8dcf0],
  [16, 0x3f86e0, 0xd8e8ff, 0xfff0d0, 2.6, 0xc8dcf0], [19, 0x3a4a9a, 0xffa868, 0xffa060, 1.8, 0xb88a80], [21, 0x10142e, 0x6a3a5a, 0xc87050, 0.5, 0x3a2a3a],
];
function skyAt(h) {
  let i = 0; while (i < SKY.length - 2 && h > SKY[i + 1][0]) i++;
  const a = SKY[i], b = SKY[i + 1], t = Math.max(0, Math.min(1, (h - a[0]) / (b[0] - a[0])));
  const c = (k) => new THREE.Color(a[k]).lerp(new THREE.Color(b[k]), t);
  return { top: c(1), horizon: c(2), sun: c(3), power: a[4] + (b[4] - a[4]) * t, fog: c(5) };
}

function canvasTex(w, h, draw) { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d'), w, h); const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; }

/** A fish: lathe body flattened sideways, painted back-to-belly with the species' markings, plus tail and fins. */
export function buildFish(s) {
  const g = new THREE.Group(), L = 1;
  const prof = []; for (let i = 0; i <= 16; i++) { const u = i / 16; prof.push(new THREE.Vector2(Math.max(0.004, Math.sin(Math.PI * Math.pow(u, 0.8)) * 0.17 * (s.id === 'pike' ? 0.7 : s.id === 'bluegill' ? 1.5 : 1)), (u - 0.5) * L)); }
  const tex = canvasTex(256, 128, (x, w, h) => {
    const gr = x.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#1d2a1a'); gr.addColorStop(0.25, s.color); gr.addColorStop(0.62, s.color); gr.addColorStop(0.8, s.belly); gr.addColorStop(1, s.belly);
    x.fillStyle = gr; x.fillRect(0, 0, w, h);
    if (s.band) { x.fillStyle = s.band; x.globalAlpha = 0.7; x.fillRect(0, h * 0.42, w, h * 0.13); x.globalAlpha = 1; }
    if (s.stripes) { x.fillStyle = 'rgba(30,40,20,0.55)'; for (let k = 0; k < 7; k++) x.fillRect(w * (0.15 + k * 0.1), 0, w * 0.035, h * 0.5); }
    if (s.spots || s.band) { x.fillStyle = s.spots ? 'rgba(240,240,200,0.75)' : 'rgba(20,20,20,0.6)'; for (let k = 0; k < 60; k++) { x.beginPath(); x.arc(rnd() * w, rnd() * h * 0.6, s.spots ? 3 + rnd() * 3 : 1.5, 0, 7); x.fill(); } }
    if (s.id === 'koi') { x.fillStyle = '#fff6e8'; for (let k = 0; k < 5; k++) { x.beginPath(); x.ellipse(rnd() * w, rnd() * h * 0.6, 14 + rnd() * 18, 10 + rnd() * 10, rnd(), 0, 7); x.fill(); } }
  });
  tex.wrapS = THREE.RepeatWrapping;
  const mat = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.35, metalness: 0.25 });
  const body = new THREE.Mesh(new THREE.LatheGeometry(prof, 18), mat); body.rotation.x = Math.PI / 2; body.rotation.y = Math.PI / 2; body.scale.set(1, 1, 0.55); g.add(body);
  const finM = new THREE.MeshStandardMaterial({ color: new THREE.Color(s.color).multiplyScalar(0.75), roughness: 0.6, side: THREE.DoubleSide, transparent: true, opacity: 0.9 });
  const tail = new THREE.Shape(); tail.moveTo(0, 0); tail.lineTo(-0.22, 0.16); tail.quadraticCurveTo(-0.16, 0, -0.22, -0.16); tail.lineTo(0, 0);
  const tm = new THREE.Mesh(new THREE.ShapeGeometry(tail), finM); tm.position.x = -0.5; g.add(tm);
  const dor = new THREE.Shape(); dor.moveTo(-0.2, 0); dor.quadraticCurveTo(0, 0.16, 0.18, 0); dor.lineTo(-0.2, 0);
  const dm = new THREE.Mesh(new THREE.ShapeGeometry(dor), finM); dm.position.set(-0.02, 0.13 * (s.id === 'bluegill' ? 1.4 : 1), 0); g.add(dm);
  const eye = new THREE.Mesh(new THREE.SphereGeometry(0.025, 8, 6), new THREE.MeshStandardMaterial({ color: 0x111111, roughness: 0.2 }));
  for (const zz of [-1, 1]) { const e = eye.clone(); e.position.set(0.38, 0.03, zz * 0.06); g.add(e); }
  if (s.id === 'catfish') { const wm = new THREE.MeshStandardMaterial({ color: 0x3a3a3a }); for (const zz of [-1, 1]) { const w = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.003, 0.22), wm); w.rotation.z = 1.1; w.rotation.x = zz * 0.6; w.position.set(0.5, -0.02, zz * 0.05); g.add(w); } }
  g.traverse((o) => { if (o.isMesh) o.castShadow = true; });
  return g;
}

export class Lake {
  constructor(game, { water = '#2a6f7a', dock = '#8a6440', bobber = '#e8342a' } = {}) {
    this.game = game; this.root = new THREE.Group(); game.scene.add(this.root); this.t = 0;
    // terrain
    const SIZE = 420, SEG = 170, geo = new THREE.PlaneGeometry(SIZE, SIZE, SEG, SEG); geo.rotateX(-Math.PI / 2); geo.translate(0, 0, -40);
    const pos = geo.attributes.position, col = new Float32Array(pos.count * 3), c = new THREE.Color();
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), z = pos.getZ(i), h = ground(x, z), sl = Math.hypot(ground(x + 2, z) - h, ground(x, z + 2) - h) / 2; pos.setY(i, h);
      if (h < -1.2) c.set(0x4a5a3a).lerp(new THREE.Color(0x2a3a30), Math.min(1, (-1.2 - h) / 4));
      else if (h < 0.5) c.set(0xc8b48a).lerp(new THREE.Color(0x8a7a5a), rnd() * 0.3);
      else if (sl > 0.9 || h > 30) c.set(0x7a766e).lerp(new THREE.Color(0x5a5650), rnd());
      else c.set(0x5a9a3a).lerp(new THREE.Color(0x2f6a2a), Math.min(1, h / 18 + rnd() * 0.25));
      col.set([c.r, c.g, c.b], i * 3);
    }
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.computeVertexNormals();
    const land = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, flatShading: true })); land.receiveShadow = true; land.name = 'terrain'; this.root.add(land);
    // water: rippled normals, sun glints and a fresnel lift toward the horizon
    this.wUni = { uTime: { value: 0 }, uSky: { value: new THREE.Color(0xcfe6ff) } };
    const wmat = new THREE.MeshStandardMaterial({ color: water, roughness: 0.08, metalness: 0.25, transparent: true, opacity: 0.86 });
    wmat.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, this.wUni);
      sh.vertexShader = 'varying vec3 vW;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvW = (modelMatrix * vec4(position, 1.0)).xyz;');
      sh.fragmentShader = 'uniform float uTime; uniform vec3 uSky; varying vec3 vW;\n' + sh.fragmentShader
        .replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>
          vec2 q = vW.xz;
          float w1 = sin(q.x * 0.9 + uTime * 1.3) * cos(q.y * 0.7 - uTime * 0.9), w2 = sin(q.x * 2.3 - q.y * 1.7 + uTime * 2.1), w3 = sin(q.y * 3.1 + q.x * 0.6 - uTime * 2.6);
          vec3 wn = normalize(vec3((w1 * 0.06 + w2 * 0.035 + w3 * 0.02), 1.0, (w2 * 0.04 - w1 * 0.05 + w3 * 0.025)));
          normal = normalize((viewMatrix * vec4(wn, 0.0)).xyz);`)
        .replace('#include <color_fragment>', `#include <color_fragment>
          float fres = pow(1.0 - clamp(abs(normalize(cameraPosition - vW).y), 0.0, 1.0), 3.0);
          diffuseColor.rgb = mix(diffuseColor.rgb, uSky, fres * 0.5);
          vec2 gq = vW.xz * 6.0 + vec2(uTime * 0.6, uTime * 0.25), cell = floor(gq);
          float hsh = fract(sin(dot(cell, vec2(12.9898, 78.233))) * 43758.5453);
          float sp = step(0.985, hsh) * smoothstep(0.3, 0.0, length(fract(gq) - 0.5)) * (0.5 + 0.5 * sin(uTime * 6.0 + hsh * 60.0)) * (1.0 - smoothstep(4.0, 40.0, length(vW - cameraPosition)));
          diffuseColor.rgb += vec3(sp * 0.9);`);
    };
    const wat = new THREE.Mesh(new THREE.PlaneGeometry(SIZE, SIZE, 1, 1), wmat); wat.rotation.x = -Math.PI / 2; wat.position.set(0, 0, -40); wat.receiveShadow = true; wat.name = 'water'; this.root.add(wat);
    // pines and boulders on the slopes
    const trunk = new THREE.CylinderGeometry(0.18, 0.28, 2, 6); trunk.translate(0, 1, 0);
    const cone = new THREE.ConeGeometry(1.5, 3.4, 7); const cone2 = new THREE.ConeGeometry(1.15, 2.6, 7), cone3 = new THREE.ConeGeometry(0.75, 1.9, 7);
    cone.translate(0, 3, 0); cone2.translate(0, 4.6, 0); cone3.translate(0, 6, 0);
    const crown = mergeGeos([cone, cone2, cone3]), pts = [];
    for (let k = 0; k < 20000 && pts.length < 900; k++) {
      const x = (rnd() - 0.5) * SIZE, z = -40 + (rnd() - 0.5) * SIZE, h = ground(x, z);
      if (h > 0.9 && h < 34 && Math.hypot(x, z - 3) > 9 && Math.hypot(ground(x + 2, z) - h, ground(x, z + 2) - h) / 2 < 0.8) pts.push([x, h, z, 0.8 + rnd() * 1.1]);
    }
    const tI = new THREE.InstancedMesh(trunk, new THREE.MeshStandardMaterial({ color: 0x5a3e26, roughness: 1 }), pts.length), cI = new THREE.InstancedMesh(crown, new THREE.MeshStandardMaterial({ color: 0x2a5a32, roughness: 0.9, flatShading: true }), pts.length);
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), sv = new THREE.Vector3(), cc = new THREE.Color(), up = new THREE.Vector3(0, 1, 0);
    pts.forEach(([x, h, z, s], i) => { m.compose(new THREE.Vector3(x, h - 0.2, z), q.setFromAxisAngle(up, rnd() * 6), sv.set(s, s * (0.9 + rnd() * 0.4), s)); tI.setMatrixAt(i, m); cI.setMatrixAt(i, m); cI.setColorAt(i, cc.setHSL(0.3 + rnd() * 0.07, 0.45, 0.17 + rnd() * 0.1)); });
    tI.castShadow = cI.castShadow = true; this.root.add(tI, cI);
    const rocks = [], rg = new THREE.DodecahedronGeometry(1, 0);
    for (let k = 0; k < 4000 && rocks.length < 90; k++) { const x = (rnd() - 0.5) * 200, z = -40 + (rnd() - 0.5) * 220, h = ground(x, z); if (h > 0.1 && h < 6 && Math.hypot(x, z - 3) > 12) rocks.push([x, h, z, 0.3 + rnd() * 1.2]); }
    const rI = new THREE.InstancedMesh(rg, new THREE.MeshStandardMaterial({ color: 0x6e6a64, roughness: 0.9, flatShading: true }), rocks.length);
    rocks.forEach(([x, h, z, s], i) => { m.compose(new THREE.Vector3(x, h, z), q.setFromEuler(new THREE.Euler(rnd() * 3, rnd() * 3, rnd() * 3)), sv.set(s * 1.3, s * 0.7, s)); rI.setMatrixAt(i, m); });
    rI.castShadow = rI.receiveShadow = true; this.root.add(rI);
    // reeds and lily pads along the margin
    const reedG = new THREE.CylinderGeometry(0.015, 0.03, 1.4, 4); reedG.translate(0, 0.7, 0); const reeds = [];
    for (let k = 0; k < 30000 && reeds.length < 1400; k++) { const x = (rnd() - 0.5) * 140, z = -40 + (rnd() - 0.5) * 160, h = ground(x, z); if (h > -1.1 && h < 0.1 && Math.abs(x) > 2.5) reeds.push([x, h, z]); }
    const reI = new THREE.InstancedMesh(reedG, new THREE.MeshStandardMaterial({ color: 0x7a8a3a, roughness: 0.9 }), reeds.length);
    reeds.forEach(([x, h, z], i) => { m.compose(new THREE.Vector3(x, h, z), q.setFromEuler(new THREE.Euler((rnd() - 0.5) * 0.4, 0, (rnd() - 0.5) * 0.4)), sv.set(1, 0.6 + rnd() * 0.9, 1)); reI.setMatrixAt(i, m); reI.setColorAt(i, cc.setHSL(0.16 + rnd() * 0.06, 0.45, 0.3 + rnd() * 0.15)); });
    this.root.add(reI);
    const padG = new THREE.CircleGeometry(0.45, 14, 0.3, Math.PI * 2 - 0.5); padG.rotateX(-Math.PI / 2); const pads = [];
    for (let k = 0; k < 9000 && pads.length < 160; k++) { const x = (rnd() - 0.5) * 120, z = -40 + (rnd() - 0.5) * 140, h = ground(x, z); if (h < -1.2 && h > -2.6 && Math.abs(x) > 4) pads.push([x, z]); }
    const pI = new THREE.InstancedMesh(padG, new THREE.MeshStandardMaterial({ color: 0x3a7a32, roughness: 0.7, side: THREE.DoubleSide }), pads.length);
    pads.forEach(([x, z], i) => { m.compose(new THREE.Vector3(x, 0.02, z), q.setFromAxisAngle(up, rnd() * 6), sv.setScalar(0.6 + rnd() * 0.9)); pI.setMatrixAt(i, m); });
    this.root.add(pI);
    // dock: planks on posts running from the shore out over the water
    const wood = new THREE.MeshStandardMaterial({ map: canvasTex(256, 256, (x, w, h) => { x.fillStyle = dock; x.fillRect(0, 0, w, h); for (let k = 0; k < 8; k++) { x.fillStyle = `rgba(0,0,0,${0.1 + rnd() * 0.15})`; x.fillRect(0, k * 32, w, 2); for (let j = 0; j < 30; j++) { x.fillStyle = `rgba(${rnd() < 0.5 ? '255,230,200' : '40,20,10'},0.08)`; x.fillRect(rnd() * w, k * 32 + rnd() * 30, 30 + rnd() * 80, 1.5); } } }), roughness: 0.85 });
    const dk = new THREE.Group(); this.root.add(dk);
    for (let z = LAKE.dockEnd; z < 14; z += 0.42) { const p = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.08, 0.38), wood); p.position.set(0, LAKE.deck - 0.04, z + 0.21); p.rotation.y = (rnd() - 0.5) * 0.02; p.castShadow = p.receiveShadow = true; dk.add(p); }
    const postM = new THREE.MeshStandardMaterial({ color: 0x4a3420, roughness: 0.9 });
    for (let z = LAKE.dockEnd + 0.2; z < 14; z += 2.4) for (const x of [-1.1, 1.1]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.13, 3.2, 8), postM); p.position.set(x, LAKE.deck - 1.3, z); p.castShadow = true; dk.add(p); }
    const tackle = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.28, 0.3), new THREE.MeshStandardMaterial({ color: 0x2a6a4a, roughness: 0.5 })); tackle.position.set(-0.75, LAKE.deck + 0.14, 1.1); tackle.castShadow = true; dk.add(tackle);
    const bucket = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.18, 0.4, 14, 1, true), new THREE.MeshStandardMaterial({ color: 0x9aa4ac, metalness: 0.6, roughness: 0.4, side: THREE.DoubleSide })); bucket.position.set(0.8, LAKE.deck + 0.2, 1.4); bucket.castShadow = true; dk.add(bucket);
    // tackle: rod, line, bobber, aim marker
    this.rodBase = new THREE.Vector3(0.28, LAKE.deck + 1.0, -0.15); this.rod = new THREE.Group(); this.rod.position.copy(this.rodBase); this.root.add(this.rod);
    this.rodSegs = []; const SEGN = 8, rodM = new THREE.MeshStandardMaterial({ color: 0x1e2a3a, roughness: 0.35, metalness: 0.4 });
    let parent = this.rod;
    for (let i = 0; i < SEGN; i++) { const r0 = 0.03 * (1 - i / SEGN) + 0.006, r1 = 0.03 * (1 - (i + 1) / SEGN) + 0.006, seg = new THREE.Group(), mesh = new THREE.Mesh(new THREE.CylinderGeometry(r1, r0, 0.36, 6), i === 0 ? new THREE.MeshStandardMaterial({ color: 0x5a3a22, roughness: 0.8 }) : rodM); mesh.position.y = 0.18; seg.add(mesh); seg.position.y = i ? 0.36 : 0; parent.add(seg); this.rodSegs.push(seg); parent = seg; }
    this.reel = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.05, 14), new THREE.MeshStandardMaterial({ color: 0xc0c4c8, metalness: 0.8, roughness: 0.3 })); this.reel.rotation.z = Math.PI / 2; this.reel.position.set(0.05, 0.25, 0); this.rod.add(this.reel);
    this.tip = new THREE.Object3D(); this.tip.position.y = 0.36; parent.add(this.tip);
    this.LN = 28; this.lineGeo = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(this.LN * 3), 3));
    this.line = new THREE.Line(this.lineGeo, new THREE.LineBasicMaterial({ color: 0xf0f0e8, transparent: true, opacity: 0.85 })); this.line.frustumCulled = false; this.root.add(this.line);
    this.bob = new THREE.Group(); const bt = new THREE.Mesh(new THREE.SphereGeometry(0.09, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshStandardMaterial({ color: bobber, roughness: 0.4, emissive: bobber, emissiveIntensity: 0.25 }));
    const bb = new THREE.Mesh(new THREE.SphereGeometry(0.09, 14, 8, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0xf6f4ee, roughness: 0.4 }));
    const stick = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.16), new THREE.MeshStandardMaterial({ color: bobber })); stick.position.y = 0.12; this.bob.add(bt, bb, stick); this.bob.scale.setScalar(1.6); this.root.add(this.bob);
    this.marker = new THREE.Mesh(new THREE.RingGeometry(0.55, 0.75, 32), new THREE.MeshBasicMaterial({ color: 0xffe080, transparent: true, opacity: 0.7, depthWrite: false })); this.marker.rotation.x = -Math.PI / 2; this.marker.position.y = 0.05; this.root.add(this.marker);
    // ripples and splash drops
    this.ripples = []; const rG = new THREE.RingGeometry(0.9, 1, 40); rG.rotateX(-Math.PI / 2);
    for (let i = 0; i < 14; i++) { const r = new THREE.Mesh(rG, new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthWrite: false })); r.position.y = 0.03; r.visible = false; this.root.add(r); this.ripples.push({ m: r, t: 9, max: 1 }); }
    this.drops = new THREE.InstancedMesh(new THREE.SphereGeometry(0.05, 6, 4), new THREE.MeshBasicMaterial({ color: 0xe8f6ff, transparent: true, opacity: 0.85 }), 80); this.drops.frustumCulled = false; this.root.add(this.drops); this.dropP = [];
    // fish models
    this.fishModels = {}; for (const s of SPECIES) { const f = buildFish(s); f.visible = false; this.root.add(f); this.fishModels[s.id] = f; }
    this.fishShadow = new THREE.Mesh(new THREE.CircleGeometry(0.5, 16), new THREE.MeshBasicMaterial({ color: 0x0a1a20, transparent: true, opacity: 0.35, depthWrite: false })); this.fishShadow.rotation.x = -Math.PI / 2; this.fishShadow.scale.set(1.6, 0.6, 1); this.fishShadow.visible = false; this.root.add(this.fishShadow);
    // birds circling over the far shore
    this.birds = []; const bm = new THREE.MeshBasicMaterial({ color: 0x1a1a22, side: THREE.DoubleSide }), wg = new THREE.PlaneGeometry(0.6, 0.18); wg.translate(0.3, 0, 0);
    for (let i = 0; i < 5; i++) { const b = new THREE.Group(); const l = new THREE.Mesh(wg, bm), r = new THREE.Mesh(wg, bm); r.scale.x = -1; b.add(l, r); b.userData = { l, r, a: rnd() * 6, rad: 18 + rnd() * 20, y: 18 + rnd() * 10, sp: 0.15 + rnd() * 0.1 }; this.root.add(b); this.birds.push(b); }
    this._v = new THREE.Vector3(); this._tip = new THREE.Vector3();
  }
  /** The point on the water a cast of this distance and aim lands on. */
  spot(dist, aim, out = new THREE.Vector3()) { return out.set(Math.sin(aim) * dist, 0, LAKE.dockEnd - Math.cos(aim) * dist); }
  ripple(x, z, size = 1.5) { const r = this.ripples.find((p) => p.t >= 1) || this.ripples[0]; r.t = 0; r.max = size; r.m.position.set(x, 0.03, z); r.m.visible = true; }
  splash(x, z, n = 14, power = 1) { for (let i = 0; i < n; i++) { const a = rnd() * 6.283, s = (0.6 + rnd()) * power; this.dropP.push({ x, y: 0.05, z, vx: Math.cos(a) * s * 0.8, vy: 1.5 + rnd() * 2.5 * power, vz: Math.sin(a) * s * 0.8 }); } if (this.dropP.length > 80) this.dropP.splice(0, this.dropP.length - 80); }
  /** Sky, fog, sun and water tint for an hour of the day (5..21). */
  setHour(h) {
    const g = this.game, k = skyAt(h), sky = g._sky;
    if (sky) { sky.material.uniforms.top.value.copy(k.top); sky.material.uniforms.horizon.value.copy(k.horizon); }
    if (g.scene.background?.isColor) g.scene.background.copy(k.horizon); if (g.scene.fog) g.scene.fog.color.copy(k.fog);
    this.wUni.uSky.value.copy(k.horizon).lerp(k.top, 0.3);
    if (g.sun) { const a = (h - 5) / 16 * Math.PI; g.sun.color.copy(k.sun); g.sun.intensity = k.power; g.sun.position.set(Math.cos(a) * 30, 6 + Math.sin(a) * 34, -22); g.sun.target.position.set(0, 0, -10); g.sun.target.updateMatrixWorld(); }
  }
  /** Rod bend and tackle for this frame. bobber: {x,z,dip} or null; fish {x,z,depth,model,thrash} or null. */
  update(dt, { tension = 0, pull = 0, cast = null, bobber = null, aim = 0, marker = null, fight = null, held = null }) {
    this.t += dt; this.wUni.uTime.value = this.t;
    // rod: pitched up and out over the water, turned toward the aim, bending with tension along its length
    this.rod.rotation.set(0, 0, 0); this.rod.rotation.order = 'YXZ'; this.rod.rotation.y = -aim; this.rod.rotation.x = -(cast ?? 0.85);
    for (let i = 1; i < this.rodSegs.length; i++) this.rodSegs[i].rotation.x = -tension * 0.09 * (i / this.rodSegs.length) * 1.8 - pull * 0.03;
    this.reel.rotation.x += dt * (fight && fight.reeling ? 18 : 0);
    this.rod.updateMatrixWorld(true); this.tip.getWorldPosition(this._tip);
    // line: tip to bobber (or to the fish while fighting), sagging less as tension rises
    const P = this.lineGeo.attributes.position, tip = this._tip, end = this._v;
    if (fight) end.set(fight.x, -0.15, fight.z); else if (bobber) end.set(bobber.x, 0.02 - bobber.dip * 0.2, bobber.z); else end.copy(tip).add(new THREE.Vector3(0, -0.6, 0));
    const sag = bobber || fight ? Math.max(0.05, 1.4 * (1 - Math.min(1, tension * 1.3))) : 0.05;
    for (let i = 0; i < this.LN; i++) { const u = i / (this.LN - 1); P.setXYZ(i, tip.x + (end.x - tip.x) * u, tip.y + (end.y - tip.y) * u - Math.sin(Math.PI * u) * sag * Math.hypot(end.x - tip.x, end.z - tip.z) * 0.06, tip.z + (end.z - tip.z) * u); }
    P.needsUpdate = true; this.line.visible = !held;
    this.line.material.color.setRGB(1, 1 - Math.max(0, tension - 0.6) * 2, 1 - Math.max(0, tension - 0.6) * 2);
    this.bob.visible = !!bobber && !fight; if (bobber) { this.bob.position.set(bobber.x, 0.03 + Math.sin(this.t * 2.2) * 0.02 - bobber.dip * 0.22, bobber.z); this.bob.rotation.z = Math.sin(this.t * 1.7) * 0.08 + bobber.dip * 0.4; }
    this.marker.visible = !!marker; if (marker) { this.marker.position.set(marker.x, 0.05, marker.z); this.marker.scale.setScalar(1 + Math.sin(this.t * 5) * 0.08); }
    // fish: under the surface while fighting (a shadow and thrashing splashes), held up by the angler when landed
    for (const id in this.fishModels) this.fishModels[id].visible = false;
    this.fishShadow.visible = false;
    if (fight) {
      const fm = this.fishModels[fight.id]; fm.visible = fight.jump > 0; fm.scale.setScalar(fight.size);
      const hdg = Math.atan2(-(fight.vx || 0.001), -(fight.vz || 0.001));
      fm.position.set(fight.x, -0.1 + Math.sin(Math.PI * Math.min(1, fight.jump)) * 0.9 * fight.size, fight.z); fm.rotation.set(0, hdg + Math.PI / 2, Math.sin(this.t * 14) * 0.3);
      this.fishShadow.visible = true; this.fishShadow.position.set(fight.x, 0.025, fight.z); this.fishShadow.scale.set(1.4 * fight.size, 0.55 * fight.size, 1); this.fishShadow.rotation.z = hdg;
    }
    if (held) { const fm = this.fishModels[held.id]; fm.visible = true; fm.scale.setScalar(held.size); fm.position.copy(held.pos); fm.rotation.set(0, Math.PI / 2 + 0.3, Math.sin(this.t * 9) * 0.25 + Math.PI / 2 * 0.15); }
    // ripples and drops
    for (const r of this.ripples) { if (r.t >= 1) { r.m.visible = false; continue; } r.t += dt / 1.6; r.m.scale.setScalar(0.2 + r.t * r.max); r.m.material.opacity = 0.55 * (1 - r.t); }
    const mm = new THREE.Matrix4(); let n = 0;
    for (const p of this.dropP) { p.vy -= 9.8 * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; if (p.y > 0) this.drops.setMatrixAt(n++, mm.makeTranslation(p.x, p.y, p.z)); }
    this.dropP = this.dropP.filter((p) => p.y > 0); this.drops.count = n; this.drops.instanceMatrix.needsUpdate = true;
    for (const b of this.birds) { const u = b.userData; u.a += dt * u.sp; b.position.set(Math.cos(u.a) * u.rad, u.y + Math.sin(u.a * 3) * 1.2, -60 + Math.sin(u.a) * u.rad); b.rotation.y = -u.a; const f = Math.sin(this.t * 6 + u.rad) * 0.6; u.l.rotation.x = f; u.r.rotation.x = f; }
  }
}

function mergeGeos(list) {
  const pos = [], nor = [], idx = []; let off = 0;
  for (const g of list) { const ng = g.index ? g : g; const p = ng.attributes.position, nn = ng.attributes.normal; for (let i = 0; i < p.count; i++) { pos.push(p.getX(i), p.getY(i), p.getZ(i)); nor.push(nn.getX(i), nn.getY(i), nn.getZ(i)); } const ix = ng.index ? ng.index.array : [...Array(p.count).keys()]; for (const i of ix) idx.push(i + off); off += p.count; }
  const out = new THREE.BufferGeometry(); out.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); out.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); out.setIndex(idx); return out;
}
