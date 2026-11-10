// Pipeline-owned: written into every three.js build the LLM path makes (prosper/look-boost.js). Templates get their
// look from runtime/Look.js; a model-written game usually ships flat default lighting over a plain background colour.
// The import map points 'three' at prosper/three-look.js, whose WebGLRenderer calls boost(renderer) after
// construction (three defines render() per instance, so a prototype patch would miss it). boost wraps render so
// that, on the first frame of each scene, the scene gets what the templates have: a gradient sky dome, fog sized
// to the world, a shadow-casting sun, a hemisphere fill, filmic tone mapping, shadows, grain on flat untextured
// ground, and trees, rocks and hills past the world's edge. It only adds what is missing and never throws.
//
// The look comes from prosper/look.json ({"look": "dusk"}), ?look=, or window.PROSPER_THEME. Opt out with
// window.__prosperLook = false or scene.userData.look = true (a scene that already called applyLook is left alone).
import * as THREE from 'three-real';

const LOOKS = {
  day:      { top: 0x4f8fe0, horizon: 0xcfe6ff, fog: 0xcfe6ff, sun: [0xfff2d6, 2.6, [-0.5, 1, 0.4]], sky: 0xbfd8ff, ground: 0x4a5a3a, hemi: 0.9,  exposure: 1.05 },
  dusk:     { top: 0x2a2f6b, horizon: 0xff9a62, fog: 0x8a5a6a, sun: [0xffa56b, 2.0, [-1, 0.35, 0.3]], sky: 0x8a6a9a, ground: 0x2a2630, hemi: 0.7,  exposure: 1.1 },
  night:    { top: 0x03050f, horizon: 0x16203f, fog: 0x0b1226, sun: [0x8fa8ff, 0.9, [0.4, 1, -0.5]], sky: 0x3a4a8a, ground: 0x10131f, hemi: 0.8,  exposure: 1.25 },
  neon:     { top: 0x14052e, horizon: 0xff2bd6, fog: 0x1a0a3a, sun: [0x66e0ff, 1.4, [0.6, 1, 0.2]],  sky: 0x7a4aff, ground: 0x0a0618, hemi: 0.9,  exposure: 1.2 },
  overcast: { top: 0x8a95a3, horizon: 0xcfd6dd, fog: 0xaeb7c0, sun: [0xe8edf2, 1.5, [-0.3, 1, 0.5]], sky: 0xc6ced6, ground: 0x4d5560, hemi: 1.1,  exposure: 1.0 },
  desert:   { top: 0x3f86d6, horizon: 0xf6d9a0, fog: 0xe9cf9c, sun: [0xfff0c8, 3.0, [-0.6, 0.9, 0.3]], sky: 0xf0dcae, ground: 0x9a7a4a, hemi: 0.8,  exposure: 1.0 },
  snow:     { top: 0x6fa0d8, horizon: 0xf2f7ff, fog: 0xe6eef8, sun: [0xffffff, 2.2, [-0.4, 1, 0.5]],  sky: 0xdce8ff, ground: 0xb8c4d6, hemi: 1.0,  exposure: 1.05 },
  noir:     { top: 0x08080a, horizon: 0x55555c, fog: 0x2a2a30, sun: [0xffffff, 2.8, [-0.6, 0.8, 0.3]],  sky: 0x888890, ground: 0x18181c, hemi: 0.6,  exposure: 1.1 },
  pastel:   { top: 0xf2b6d6, horizon: 0xfff0f6, fog: 0xffe3ef, sun: [0xfff6ee, 2.0, [-0.4, 1, 0.5]],  sky: 0xffe0f0, ground: 0xb8d8c8, hemi: 1.1,  exposure: 1.05 },
  space:    { top: 0x000104, horizon: 0x0a1030, fog: null,     sun: [0xffffff, 2.4, [0.7, 0.5, 0.4]],  sky: 0x2a3a7a, ground: 0x05070f, hemi: 0.5,  exposure: 1.1 },
};

function lookName() {
  try {
    let n = new URLSearchParams(location.search).get('look') || window.PROSPER_THEME;
    if (!n) {
      const x = new XMLHttpRequest();
      x.open('GET', 'prosper/look.json', false); x.send();
      if (x.status === 200) n = JSON.parse(x.responseText).look;
    }
    return LOOKS[n] ? n : 'day';
  } catch { return 'day'; }
}

const report = (window.__prosperLookBoost = { look: null, scenes: 0, added: [] });
const done = new WeakSet();

function worldBox(scene) {
  const box = new THREE.Box3(), part = new THREE.Box3();
  scene.traverse((o) => {
    if (!o.isMesh || !o.geometry || o.userData.look) return;
    try { part.setFromObject(o); if (!part.isEmpty() && part.max.x - part.min.x < 5000) box.union(part); } catch { /* skinned/odd geometry */ }
  });
  if (box.isEmpty()) box.set(new THREE.Vector3(-40, 0, -40), new THREE.Vector3(40, 0, 40));
  return box;
}
const radiusOf = (box) => { const s = box.getSize(new THREE.Vector3()); return Math.min(400, Math.max(15, Math.max(s.x, s.z) / 2)); };

// A flat untextured ground reads as a placeholder. A soft procedural grain (multiplied with the model's own colour)
// gives it the surface detail the templates' textured terrain has.
let _grain;
function grain() {
  if (_grain) return _grain;
  const cv = document.createElement('canvas'); cv.width = cv.height = 256;
  const cx = cv.getContext('2d'); cx.fillStyle = '#fff'; cx.fillRect(0, 0, 256, 256);
  let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < 260; i++) {
    const x = rnd() * 256, y = rnd() * 256, rr = 6 + rnd() * 26, v = 200 + Math.floor(rnd() * 40);
    const g = cx.createRadialGradient(x, y, 0, x, y, rr);
    g.addColorStop(0, `rgba(${v},${v},${v},0.35)`); g.addColorStop(1, `rgba(${v},${v},${v},0)`);
    cx.fillStyle = g; for (const dx of [-256, 0, 256]) for (const dy of [-256, 0, 256]) { cx.save(); cx.translate(dx, dy); cx.fillRect(x - rr, y - rr, rr * 2, rr * 2); cx.restore(); }
  }
  const img = cx.getImageData(0, 0, 256, 256), d = img.data;
  for (let i = 0; i < d.length; i += 4) { const n = (rnd() - 0.5) * 22; d[i] += n; d[i + 1] += n; d[i + 2] += n; }
  cx.putImageData(img, 0, 0);
  _grain = new THREE.CanvasTexture(cv); _grain.wrapS = _grain.wrapT = THREE.RepeatWrapping;
  if (THREE.SRGBColorSpace) _grain.colorSpace = THREE.SRGBColorSpace;
  return _grain;
}
function groundDetail(scene) {
  const b = new THREE.Box3(), s = new THREE.Vector3();
  scene.traverse((o) => {
    if (!o.isMesh || o.userData.look || o.userData.body) return;
    const m = o.material;
    if (!m || Array.isArray(m) || m.map || !(m.isMeshStandardMaterial || m.isMeshLambertMaterial || m.isMeshPhongMaterial)) return;
    b.setFromObject(o).getSize(s);
    if (Math.max(s.x, s.z) < 12 || s.y > Math.max(s.x, s.z) * 0.08) return;     // big and flat only
    const t = grain().clone(); t.needsUpdate = true; t.repeat.set(Math.max(1, s.x / 10), Math.max(1, s.z / 10));
    m.map = t; m.needsUpdate = true; report.added.includes('ground') || report.added.push('ground');
  });
}

// Scenery outside the play area: a band of trees or rocks just past the world's edge and low-poly hills on the
// horizon, so the world no longer ends at the edge of a plane. Nothing is placed inside the world's bounds.
const SCENERY = {
  day: ['tree', 0x3f7a3a, 0x6f7f5a], dusk: ['tree', 0x3a4a3a, 0x4a3a50], night: ['tree', 0x1d2a2a, 0x1a2030],
  neon: ['crystal', 0xff2bd6, 0x2a1450], overcast: ['tree', 0x45604a, 0x5a6470], desert: ['rock', 0xb07a48, 0xc89a68],
  snow: ['pine', 0x2f5a4a, 0xdfe8f2], space: ['rock', 0x5a5f70, 0x2a2f40],
  noir: ['tree', 0x2a2a2e, 0x3a3a40], pastel: ['tree', 0x9fd8b8, 0xf0c8dc],
};
function scenery(scene, box, L, name) {
  const [kind, near, far] = SCENERY[name] || SCENERY.day;
  const c = box.getCenter(new THREE.Vector3()), r = radiusOf(box), y = box.min.y;
  let seed = 11; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const group = new THREE.Group(); group.name = 'prosper_scenery'; group.userData.look = true;
  const flat = (col) => new THREE.MeshStandardMaterial({ color: col, flatShading: true, roughness: 0.9 });
  const parts = kind === 'rock' ? [[new THREE.DodecahedronGeometry(1, 0), near, 0.5]]
    : kind === 'crystal' ? [[new THREE.OctahedronGeometry(1, 0), near, 1]]
    : [[new THREE.CylinderGeometry(0.12, 0.18, 1, 5), 0x5a3f2a, 0.5], [new THREE.ConeGeometry(0.7, kind === 'pine' ? 2.2 : 1.6, 6), near, kind === 'pine' ? 1.6 : 1.3]];
  const n = Math.min(260, Math.round(r * 3));
  const halfX0 = (box.max.x - box.min.x) / 2, halfZ0 = (box.max.z - box.min.z) / 2;
  const PM = globalThis.ProsperModels, own = PM && PM.scenery && name !== 'space' ? PM.scenery() : [];
  if (own.length) {
    // the build's own scenery models (conductor/model_shop): the first one named is the main mass (a tree), the rest are sprinkled in
    const lists = own.map(() => []);
    for (let i = 0; i < n; i++) {
      const a = rnd() * Math.PI * 2, k = 1.08 + rnd() * 0.55, which = rnd() < 0.62 || own.length === 1 ? 0 : 1 + Math.floor(rnd() * (own.length - 1));
      lists[which].push({ x: c.x + Math.cos(a) * (halfX0 + 2) * k, y, z: c.z + Math.sin(a) * (halfZ0 + 2) * k, ry: rnd() * 6.28, s: 0.75 + rnd() * 0.6 });
    }
    own.forEach((nm, j) => { if (!lists[j].length) return; try { const g = PM.scatter(nm, lists[j], { __pipeline: true }); g.traverse((o) => { o.userData.look = true; }); group.add(g); } catch (e) { /* keep going */ } });
    report.added.push('own-scenery');
  }
  const ms = own.length ? [] : parts.map(([g, col]) => {
    const mat = flat(col); if (kind === 'crystal') { mat.emissive = new THREE.Color(col); mat.emissiveIntensity = 0.6; }
    const im = new THREE.InstancedMesh(g, mat, n); im.castShadow = true; im.receiveShadow = true; im.userData.look = true; group.add(im); return im;
  });
  const dm = new THREE.Object3D();
  const halfX = (box.max.x - box.min.x) / 2, halfZ = (box.max.z - box.min.z) / 2;
  for (let i = 0; i < (own.length ? 0 : n); i++) {
    const a = rnd() * Math.PI * 2, k = 1.08 + rnd() * 0.5;
    const x = c.x + Math.cos(a) * (halfX + 2) * k, z = c.z + Math.sin(a) * (halfZ + 2) * k;
    const sc = (0.6 + rnd() * 0.9) * Math.max(1.5, r / 12);
    parts.forEach(([, , h], j) => {
      dm.position.set(x, y + (j === 0 && parts.length > 1 ? h * sc * 0.5 : j ? sc * (0.5 + h * 0.5) : sc * 0.3), z);
      dm.rotation.set(kind === 'rock' ? rnd() : 0, rnd() * 6.28, 0);
      dm.scale.set(sc, j === 0 && parts.length > 1 ? sc * h : sc, sc); dm.updateMatrix(); ms[j].setMatrixAt(i, dm.matrix);
    });
  }
  // horizon hills: a ring of big flat-shaded cones in the far colour, fading into the fog
  // the far colour pulled most of the way to the horizon colour: distant hills read as haze, not as a dark saw-tooth against a bright sky
  const hazy = new THREE.Color(far).lerp(new THREE.Color(L.horizon !== undefined ? L.horizon : far), 0.6);
  const hills = 22, hg = new THREE.ConeGeometry(1, 1, 5), hm = flat(hazy);
  const hi = new THREE.InstancedMesh(hg, hm, hills); hi.userData.look = true;
  for (let i = 0; i < hills; i++) {
    const a = (i / hills) * Math.PI * 2 + rnd() * 0.2, d = r * (2.4 + rnd() * 0.8), h = r * (0.25 + rnd() * 0.35);
    dm.position.set(c.x + Math.cos(a) * d, y + h / 2 - 0.5, c.z + Math.sin(a) * d); dm.rotation.set(0, rnd() * 6.28, 0);
    dm.scale.set(r * (0.5 + rnd() * 0.4), h, r * (0.5 + rnd() * 0.4)); dm.updateMatrix(); hi.setMatrixAt(i, dm.matrix);
  }
  if (name !== 'space') group.add(hi);
  // an apron under everything so the scenery never floats over the sky
  const ap = new THREE.Mesh(new THREE.CircleGeometry(r * 3.4, 40), flat(L.ground));
  ap.rotation.x = -Math.PI / 2; ap.position.set(c.x, y - 0.05, c.z); ap.receiveShadow = true; ap.userData.look = true;
  if (name !== 'space') group.add(ap);
  if (name === 'space') {
    const pg = new THREE.BufferGeometry(), pts = [];
    for (let i = 0; i < 1500; i++) { const u = rnd() * 2 - 1, t = rnd() * 6.28, rr = r * 6; pts.push(Math.sqrt(1 - u * u) * Math.cos(t) * rr, u * rr, Math.sqrt(1 - u * u) * Math.sin(t) * rr); }
    pg.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
    const st = new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xffffff, size: 1.5, sizeAttenuation: false, fog: false }));
    st.userData.look = true; st.frustumCulled = false; group.add(st);
  }
  scene.add(group); report.added.push('scenery');
}

function skyDome(top, horizon, radius) {
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { top: { value: new THREE.Color(top) }, horizon: { value: new THREE.Color(horizon) } },
    vertexShader: 'varying float h; void main(){ h = normalize(position).y; vec4 p = projectionMatrix * modelViewMatrix * vec4(position,1.0); gl_Position = p.xyww; }',
    fragmentShader: 'uniform vec3 top; uniform vec3 horizon; varying float h; void main(){ gl_FragColor = vec4(mix(horizon, top, pow(clamp(h,0.0,1.0), 0.6)), 1.0); }',
  });
  const m = new THREE.Mesh(new THREE.SphereGeometry(radius, 24, 16), mat);
  m.name = 'prosper_sky'; m.renderOrder = -1; m.frustumCulled = false; m.userData.look = true;
  return m;
}

// Small things on the ground inside the play area: tufts, pebbles and flowers on grass, pebbles on sand, mounds on snow.
// "Nothing inside the world's bounds" kept scenery out of the way of the game, and left the middle of every world a bare
// plane. These are a few centimetres high, cast no ray hits and have no body, so they change the picture and nothing else.
// Only natural ground gets them (by its colour): an arena floor, a road or a deck stays clean. A spot is used only when
// the first thing under it is that ground, so nothing grows through a path, a building or a platform laid on top.
function groundKind(mesh) {
  const m = mesh.material, c = new THREE.Color();
  const col = mesh.geometry && mesh.geometry.attributes && mesh.geometry.attributes.color;
  if (m.vertexColors && col) { let r = 0, g = 0, b = 0; const n = col.count, st = Math.max(1, Math.floor(n / 200)); let k = 0; for (let i = 0; i < n; i += st) { r += col.getX(i); g += col.getY(i); b += col.getZ(i); k++; } c.setRGB(r / k, g / k, b / k); }
  else if (m.color) c.copy(m.color); else return null;
  const h = {}; c.getHSL(h); const deg = h.h * 360;
  if (h.l > 0.82 && h.s < 0.25) return ['snow', c];
  if (deg >= 65 && deg <= 180 && h.s > 0.12 && h.l > 0.08 && h.l < 0.75) return ['grass', c];
  if (deg >= 18 && deg <= 58 && h.s > 0.15 && h.l > 0.4) return ['sand', c];
  return null;
}
function clutter(scene, name) {
  if (window.__prosperClutter === false || name === 'space' || name === 'neon') return;
  const grounds = [], b = new THREE.Box3(), s = new THREE.Vector3();
  scene.traverse((o) => {
    if (!o.isMesh || o.userData.look || o.userData.body || o.isInstancedMesh) return;
    const m = o.material; if (!m || Array.isArray(m) || m.transparent) return;
    b.setFromObject(o).getSize(s);
    if (Math.max(s.x, s.z) < 16 || s.y > Math.max(s.x, s.z) * 0.08) return;
    const k = groundKind(o); if (k) grounds.push([o, b.clone(), k]);
  });
  if (!grounds.length) return;
  grounds.sort((a, c2) => (c2[1].max.x - c2[1].min.x) * (c2[1].max.z - c2[1].min.z) - (a[1].max.x - a[1].min.x) * (a[1].max.z - a[1].min.z));
  const [ground, gb, [kind, base]] = grounds[0];
  let seed = 4721; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const w = gb.max.x - gb.min.x, d = gb.max.z - gb.min.z, area = w * d;
  const want = Math.min(900, Math.max(120, Math.round(area / 9)));
  const ray = new THREE.Raycaster(), down = new THREE.Vector3(0, -1, 0), from = new THREE.Vector3(), spots = [];
  for (let i = 0, tries = 0; spots.length < want && tries < want * 3; tries++) {
    from.set(gb.min.x + rnd() * w, gb.max.y + 60, gb.min.z + rnd() * d); ray.set(from, down);
    const hit = ray.intersectObjects(scene.children, true).find((h) => h.object.visible && !h.object.userData.look && !h.object.isPoints && !h.object.isLine && !h.object.isSprite);
    if (hit && hit.object === ground) spots.push([hit.point.x, hit.point.y, hit.point.z]);
  }
  if (spots.length < 20) return;
  const group = new THREE.Group(); group.name = 'prosper_clutter'; group.userData.look = true;
  const shade = (dh, ds, dl) => new THREE.MeshStandardMaterial({ color: base.clone().offsetHSL(dh, ds, dl), flatShading: true, roughness: 1 });
  const kinds = kind === 'grass' ? [
    [new THREE.ConeGeometry(0.09, 0.42, 4), shade(0.01, 0.08, 0.06), 0.5, [0.7, 1.6]], [new THREE.ConeGeometry(0.07, 0.3, 4), shade(-0.02, 0.04, -0.07), 0.2, [0.7, 1.5]],
    [new THREE.DodecahedronGeometry(0.16, 0), new THREE.MeshStandardMaterial({ color: 0x8b8f96, flatShading: true, roughness: 1 }), 0.12, [0.5, 1.8]],
    [new THREE.SphereGeometry(0.07, 5, 4), new THREE.MeshStandardMaterial({ color: 0xfff4d6, flatShading: true, roughness: 0.9 }), 0.1, [0.8, 1.3]],
    [new THREE.SphereGeometry(0.07, 5, 4), new THREE.MeshStandardMaterial({ color: 0xffc94d, flatShading: true, roughness: 0.9 }), 0.08, [0.8, 1.3]],
  ] : kind === 'sand' ? [
    [new THREE.DodecahedronGeometry(0.16, 0), shade(0, -0.1, -0.2), 0.55, [0.4, 2.0]], [new THREE.ConeGeometry(0.08, 0.3, 4), new THREE.MeshStandardMaterial({ color: 0x9a8a4a, flatShading: true, roughness: 1 }), 0.45, [0.7, 1.5]],
  ] : [
    [new THREE.SphereGeometry(0.35, 6, 4), shade(0, 0, -0.04), 0.6, [0.5, 1.8]], [new THREE.DodecahedronGeometry(0.14, 0), new THREE.MeshStandardMaterial({ color: 0x7c8794, flatShading: true, roughness: 1 }), 0.4, [0.5, 1.6]],
  ];
  const dm = new THREE.Object3D(); let at = 0;
  kinds.forEach(([geo, mat, share, [s0, s1]], j) => {
    const n = j === kinds.length - 1 ? spots.length - at : Math.min(spots.length - at, Math.round(spots.length * share));
    if (n <= 0) return;
    const im = new THREE.InstancedMesh(geo, mat, n); im.userData.look = true; im.receiveShadow = true; im.raycast = () => {};
    const tall = geo.type === 'ConeGeometry', flat = geo.type === 'SphereGeometry' && kind === 'snow';
    for (let i = 0; i < n; i++) {
      const [x, y, z] = spots[at + i], sc = s0 + rnd() * (s1 - s0);
      dm.position.set(x, y + (tall ? geo.parameters.height * sc * 0.5 : flat ? 0 : geo.type === 'SphereGeometry' ? 0.22 : 0.04), z);
      dm.rotation.set(tall ? (rnd() - 0.5) * 0.3 : rnd() * 3, rnd() * 6.28, tall ? (rnd() - 0.5) * 0.3 : 0);
      dm.scale.set(sc, flat ? sc * 0.35 : sc, sc); dm.updateMatrix(); im.setMatrixAt(i, dm.matrix);
    }
    at += n; group.add(im);
  });
  scene.add(group); report.added.push('clutter:' + kind + ':' + spots.length);
}

function dress(renderer, scene, camera) {
  const name = report.look || (report.look = lookName());
  const L = LOOKS[name];
  const box = worldBox(scene), r = radiusOf(box);
  if (renderer.toneMapping === THREE.NoToneMapping) {
    renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = L.exposure; report.added.push('tonemap');
  }
  if (!renderer.shadowMap.enabled) { renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; report.added.push('shadows'); }

  let hasSky = false, sun = null, hemi = false, ambients = [];
  scene.traverse((o) => {
    if (o.name === 'sky_dome' || o.name === 'prosper_sky' || (o.isMesh && o.material && o.material.side === THREE.BackSide && o.geometry && o.geometry.type.startsWith('Sphere'))) hasSky = true;
    if (o.isDirectionalLight && !sun) sun = o;
    if (o.isHemisphereLight) hemi = true;
    if (o.isAmbientLight) ambients.push(o);
  });
  const bg = scene.background;
  if (!hasSky && (!bg || bg.isColor)) {
    const far = camera && camera.far ? camera.far * 0.9 : 500;
    scene.add(skyDome(L.top, L.horizon, Math.min(500, far)));
    scene.background = new THREE.Color(L.horizon);
    report.added.push('sky');
  }
  if (!scene.fog && L.fog !== null) { scene.fog = new THREE.FogExp2(L.fog, 0.9 / (r * 3)); report.added.push('fog'); }
  if (!sun) {
    const [c, i, d] = L.sun;
    sun = new THREE.DirectionalLight(c, i); sun.position.set(...d).normalize().multiplyScalar(r * 1.5);
    sun.userData.look = true; scene.add(sun); scene.add(sun.target); report.added.push('sun');
  }
  if (!sun.castShadow) {
    sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); sun.shadow.bias = -0.0005;
    const s = sun.shadow.camera; s.left = -r; s.right = r; s.top = r; s.bottom = -r; s.near = 0.5; s.far = r * 5; s.updateProjectionMatrix();
  }
  if (!hemi) {
    const h = new THREE.HemisphereLight(L.sky, L.ground, L.hemi * (ambients.length ? 0.6 : 1)); h.userData.look = true; scene.add(h);
    for (const a of ambients) a.intensity *= 0.6;
    report.added.push('hemi');
  }
  groundDetail(scene);
  if (!scene.getObjectByName('prosper_scenery') && window.__prosperScenery !== false) scenery(scene, box, L, name);
  if (!scene.getObjectByName('prosper_clutter')) { try { clutter(scene, name); } catch (e) { /* the picture, never the game */ } }
}

function shadowPass(scene) {
  scene.traverse((o) => {
    if (!o.isMesh || o.userData.__lookShadow || o.name === 'prosper_sky') return;
    o.userData.__lookShadow = true;
    const m = o.material;
    if (m && (m.isMeshBasicMaterial || m.transparent)) return;
    o.castShadow = true; o.receiveShadow = true;
  });
}

export function boost(renderer) {
  if (window.__prosperLook === false || !renderer || renderer.__lookBoost) return;
  renderer.__lookBoost = true;
  const base = renderer.render.bind(renderer);
  let frame = 0;
  renderer.render = (scene, camera) => {
    try {
      if (scene && scene.isScene && camera && camera.isPerspectiveCamera && window.__prosperLook !== false && !scene.userData.look) {
        if (!done.has(scene) && scene.children.length > 2) {
          done.add(scene); report.scenes++; dress(renderer, scene, camera);
        }
        if (done.has(scene) && frame++ % 60 === 0) shadowPass(scene);
      }
    } catch (e) { report.error = String(e && e.message || e); }
    return base(scene, camera);
  };
}
