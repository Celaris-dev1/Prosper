// node render.cjs <dir>: render every <dir>/models/<name>.js factory alone and write <dir>/shots/<name>.png + <dir>/render.json.
// A factory is `export default function make(THREE, opts) { ... return object3D; }`. The picture shows two views (three-quarter
// and side) on a neutral stage, which is what the vision check looks at. Nothing here trusts the factory: an error, a
// non-object, NaN bounds or an empty model is recorded and the model is left out of the build.
const fs = require('fs'), path = require('path'), http = require('http');
let chromium, exe = {};
try { ({ chromium } = require('playwright')); } catch (e) { ({ chromium } = require(path.join(process.env.NODE_PATH || '', 'playwright'))); }
try { exe = require(path.join(__dirname, '..', '..', 'scripts', '_chromium.cjs')).exe(); } catch (e) { /* default browser */ }
const dir = path.resolve(process.argv[2]);
const THREE_DIR = path.join(__dirname, '..', '..', 'core', 'web_templates', 'three');
const names = fs.readdirSync(path.join(dir, 'models')).filter((f) => f.endsWith('.js')).map((f) => f.slice(0, -3));
const PAGE = `<!doctype html><html><head><meta charset="utf-8"><script type="importmap">{"imports":{"three":"/three/three.module.min.js"}}</script></head>
<body style="margin:0;background:#000"><canvas id="c" width="1024" height="512"></canvas><script type="module">
import * as THREE from 'three';
const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('c'), antialias: true, preserveDrawingBuffer: true });
renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.setScissorTest(true);
window.shoot = async (name) => {
  const out = { name, ok: false };
  try {
    const mod = await import('/models/' + name + '.js?t=' + Date.now());
    const obj = mod.default(THREE, {});
    if (!obj || !obj.isObject3D) throw new Error('make() did not return a THREE.Object3D');
    const scene = new THREE.Scene(); scene.background = new THREE.Color(0xb9c4cf);
    scene.add(new THREE.HemisphereLight(0xffffff, 0x6b7280, 1.0));
    const sun = new THREE.DirectionalLight(0xfff1dc, 2.4); sun.position.set(3, 6, 4); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); scene.add(sun);
    obj.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(obj), size = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
    let meshes = 0, tris = 0; const colours = new Set(), geos = new Set();
    obj.traverse((o) => { if (o.isMesh) { meshes++; o.castShadow = true; o.receiveShadow = true; geos.add(o.geometry.type);
      const g = o.geometry; tris += (g.index ? g.index.count : (g.attributes.position ? g.attributes.position.count : 0)) / 3;
      const m = Array.isArray(o.material) ? o.material[0] : o.material; if (m && m.color) colours.add(m.color.getHexString()); } });
    const dims = [size.x, size.y, size.z];
    if (!meshes || dims.some((v) => !isFinite(v)) || size.y <= 0) throw new Error('empty model or NaN bounds');
    Object.assign(out, { meshes, tris: Math.round(tris), colours: colours.size, geometries: [...geos], size: dims.map((v) => +v.toFixed(3)),
      feet: +box.min.y.toFixed(3), centre: [+c.x.toFixed(3), +c.z.toFixed(3)], parts: Object.keys(obj.userData.parts || {}) });
    const r = Math.max(size.x, size.y, size.z) * 0.5 || 1;
    const floor = new THREE.Mesh(new THREE.CircleGeometry(r * 4, 48), new THREE.MeshStandardMaterial({ color: 0x9aa5b1, roughness: 1 }));
    floor.rotation.x = -Math.PI / 2; floor.position.set(c.x, box.min.y - 0.001, c.z); floor.receiveShadow = true; scene.add(floor); scene.add(obj);
    const s = sun.shadow.camera; s.left = -r * 3; s.right = r * 3; s.top = r * 3; s.bottom = -r * 3; s.far = r * 20; s.updateProjectionMatrix();
    sun.position.set(c.x + r * 2, box.max.y + r * 4, c.z + r * 3); sun.target.position.copy(c); scene.add(sun.target);
    const cam = new THREE.PerspectiveCamera(32, 1, r * 0.05, r * 60);
    const views = [[0.75, 0.42, 1.0], [1.0, 0.18, 0.02]];          // three-quarter front, then side
    views.forEach(([x, y, z], i) => {
      const d = new THREE.Vector3(x, y, z).normalize().multiplyScalar(r * 4.6);
      cam.position.copy(c).add(d); cam.lookAt(c);
      renderer.setViewport(i * 512, 0, 512, 512); renderer.setScissor(i * 512, 0, 512, 512); renderer.render(scene, cam);
    });
    out.ok = true;
  } catch (e) { out.error = String(e && e.message || e).slice(0, 300); }
  return out;
};
window.ready = true;
</script></body></html>`;
const MIME = { '.js': 'text/javascript', '.html': 'text/html' };
const srv = http.createServer((q, s) => {
  const u = decodeURIComponent(q.url.split('?')[0]);
  if (u === '/' || u === '/index.html') { s.writeHead(200, { 'content-type': 'text/html' }); return s.end(PAGE); }
  const f = u.startsWith('/three/') ? path.join(THREE_DIR, u.slice(7)) : path.join(dir, u);
  if (!f.startsWith(THREE_DIR) && !f.startsWith(dir)) { s.writeHead(403); return s.end(); }
  fs.readFile(f, (e, d) => { if (e) { s.writeHead(404); s.end(); } else { s.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); s.end(d); } });
});
(async () => {
  await new Promise((r) => srv.listen(0, '127.0.0.1', r));
  const browser = await chromium.launch({ ...exe, headless: true, args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const results = [];
  try {
    const page = await browser.newPage({ viewport: { width: 1024, height: 512 }, deviceScaleFactor: 1 });
    await page.goto(`http://127.0.0.1:${srv.address().port}/`, { waitUntil: 'load', timeout: 30000 });
    await page.waitForFunction('window.ready === true', null, { timeout: 30000 });
    fs.mkdirSync(path.join(dir, 'shots'), { recursive: true });
    for (const n of names) {
      let r;
      try { r = await Promise.race([page.evaluate((x) => window.shoot(x), n), new Promise((res) => setTimeout(() => res({ name: n, ok: false, error: 'timed out' }), 20000))]); }
      catch (e) { r = { name: n, ok: false, error: String(e.message).slice(0, 300) }; }
      if (r.ok) await page.locator('#c').screenshot({ path: path.join(dir, 'shots', n + '.png') });
      results.push(r);
    }
  } finally { await browser.close(); srv.close(); }
  fs.writeFileSync(path.join(dir, 'render.json'), JSON.stringify(results, null, 1));
  console.log(JSON.stringify(results.map((r) => [r.name, r.ok, r.error || r.meshes])));
})().catch((e) => { console.error(String(e)); process.exit(1); });
