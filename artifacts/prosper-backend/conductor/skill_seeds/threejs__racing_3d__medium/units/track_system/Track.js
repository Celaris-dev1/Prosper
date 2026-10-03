// A closed race track: a Catmull-Rom spline through control points, a road ribbon with lane markings and kerbs,
// terrain, scenery, and the queries racing logic needs (nearest point, lateral offset, ahead-of-me, checkpoints).
import * as THREE from 'three';
import { rng } from '../runtime/index.js';
import { TrackPath } from './TrackPath.js';
export { TRACKS } from './TrackPath.js';

export class Track extends TrackPath {
  constructor(scene, assets, { name = 'oval', width = 14, theme = {}, seed = 7 } = {}) {
    super({ name, width });
    this.scene = scene; this.assets = assets; this.theme = theme; this.rand = rng(seed);
    this.group = new THREE.Group(); this.group.name = 'track'; scene.add(this.group);
    this._buildGround(); this._buildRoad(); this._buildKerbs(); this._buildScenery();
    for (const pad of this.boostPads) pad.mesh = this._pad(pad.i);
  }

  // ── geometry ────────────────────────────────────────────────────────────
  _roadTexture() {
    const c = document.createElement('canvas'); c.width = 256; c.height = 256;
    const g = c.getContext('2d');
    g.fillStyle = '#2b2d33'; g.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 2200; i++) { g.fillStyle = `rgba(${150 + Math.random() * 60 | 0},${150 + Math.random() * 60 | 0},${150 + Math.random() * 60 | 0},${Math.random() * 0.09})`; g.fillRect(Math.random() * 256, Math.random() * 256, 1 + Math.random() * 2, 1 + Math.random() * 2); }
    g.fillStyle = '#f1f1f1'; g.fillRect(8, 0, 6, 256); g.fillRect(242, 0, 6, 256);          // edge lines
    g.fillStyle = '#f5d142'; for (let y = 0; y < 256; y += 64) g.fillRect(125, y, 6, 32);       // dashed centre
    const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
    return t;
  }

  _ribbon(offsetA, offsetB, y, uvScale, material, name) {
    const N = this.N, pos = new Float32Array((N + 1) * 2 * 3), uv = new Float32Array((N + 1) * 2 * 2), idx = [];
    for (let i = 0; i <= N; i++) {
      const k = i % N, p = this.pts[k], n = this.nrm[k];
      pos.set([p.x + n.x * offsetA, y, p.z + n.z * offsetA, p.x + n.x * offsetB, y, p.z + n.z * offsetB], i * 6);
      uv.set([0, i * this.step / uvScale, 1, i * this.step / uvScale], i * 4);
      if (i < N) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geo.setIndex(idx); geo.computeVertexNormals();
    const m = new THREE.Mesh(geo, material); m.name = name; m.receiveShadow = true; this.group.add(m);
    return m;
  }

  _buildRoad() {
    const tex = this._roadTexture();
    this._ribbon(-this.half, this.half, 0.04, 16, new THREE.MeshStandardMaterial({ map: tex, roughness: 0.92 }), 'road');
    // start/finish line
    const c = document.createElement('canvas'); c.width = 64; c.height = 16; const g = c.getContext('2d');
    for (let x = 0; x < 8; x++) for (let y = 0; y < 2; y++) { g.fillStyle = (x + y) % 2 ? '#fff' : '#111'; g.fillRect(x * 8, y * 8, 8, 8); }
    const ft = new THREE.CanvasTexture(c); ft.magFilter = THREE.NearestFilter; ft.colorSpace = THREE.SRGBColorSpace;
    const line = new THREE.Mesh(new THREE.PlaneGeometry(this.width, 2.4), new THREE.MeshBasicMaterial({ map: ft }));
    this._flat(line, 0); line.position.y = 0.07;
    this.group.add(line);
  }

  _buildKerbs() {
    const mk = (side) => {
      const N = this.N, pos = [], col = [], idx = [], w = 1.1, o = this.half;
      for (let i = 0; i <= N; i++) {
        const k = i % N, p = this.pts[k], n = this.nrm[k], s = side;
        const a = [p.x + n.x * s * o, 0.06, p.z + n.z * s * o], b = [p.x + n.x * s * (o + w), 0.06, p.z + n.z * s * (o + w)];
        pos.push(...a, ...b);
        const red = Math.floor(i / 2) % 2 === 0, c = red ? [0.85, 0.12, 0.12] : [0.95, 0.95, 0.95];
        col.push(...c, ...c);
        if (i < N) { const q = i * 2; idx.push(q, q + 1, q + 2, q + 1, q + 3, q + 2); }
      }
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
      geo.setIndex(idx); geo.computeVertexNormals();
      return new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.8, side: THREE.DoubleSide }));
    };
    this.group.add(mk(1), mk(-1));
  }

  _buildGround() {
    const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
    g.fillStyle = this.theme.ground || '#3f6b3a'; g.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 4000; i++) { const v = Math.random() * 40 - 20; g.fillStyle = `rgba(${(60 + v) | 0},${(110 + v) | 0},${(50 + v) | 0},0.35)`; g.fillRect(Math.random() * 256, Math.random() * 256, 2, 2); }
    const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(60, 60); t.colorSpace = THREE.SRGBColorSpace;
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(900, 900), new THREE.MeshStandardMaterial({ map: t, roughness: 1 }));
    ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; ground.name = 'ground'; this.group.add(ground);
  }

  _buildScenery() {
    const A = this.assets, r = this.rand, put = (name, x, z, ry, h) => { const m = A.model(name, { height: h }); m.position.set(x, 0, z); m.rotation.y = ry; this.group.add(m); return m; };
    // light posts and flags along the outside edge, grandstands near the start, trees scattered away from the road
    for (let i = 0; i < this.N; i += 14) {
      const p = this.pts[i], n = this.nrm[i], side = i % 28 === 0 ? 1 : -1, d = this.half + 5;
      put(i % 28 === 0 ? 'lightPostLarge' : 'flagRed', p.x + n.x * side * d, p.z + n.z * side * d, Math.atan2(n.x, n.z) * side + (side > 0 ? Math.PI : 0), i % 28 === 0 ? 8 : 6);
    }
    const s = this.pts[2], sn = this.nrm[2], ang = Math.atan2(sn.x, sn.z);
    put('grandStandCovered', s.x - sn.x * (this.half + 12), s.z - sn.z * (this.half + 12), ang, 9);
    put('grandStandCovered', s.x + this.tan[2].x * 22 - sn.x * (this.half + 12), s.z + this.tan[2].z * 22 - sn.z * (this.half + 12), ang, 9);
    // the start gantry spans the road: its long axis is laid across the lanes
    const gantry = A.model('overheadLights', { length: this.width + 6 });
    gantry.position.set(this.pts[0].x, 0, this.pts[0].z); gantry.rotation.y = Math.atan2(-this.tan[0].x, -this.tan[0].z); this.group.add(gantry);
    for (let i = 0; i < 90; i++) {
      const a = r() * Math.PI * 2, d = 40 + r() * 330, x = Math.cos(a) * d, z = Math.sin(a) * d;
      if (this.nearest(x, z).dist < this.half + 14) continue;
      const tree = new THREE.Group(), h = 4 + r() * 5;
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.4, h * 0.45, 6), new THREE.MeshStandardMaterial({ color: 0x5a4030, roughness: 1 })); trunk.position.y = h * 0.22;
      const crown = new THREE.Mesh(new THREE.ConeGeometry(h * 0.38, h * 0.85, 7), new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(0.3 + r() * 0.05, 0.5, 0.25 + r() * 0.12), roughness: 0.9 })); crown.position.y = h * 0.7;
      trunk.castShadow = crown.castShadow = true; tree.add(trunk, crown); tree.position.set(x, 0, z); this.group.add(tree);
    }
    // distant hills ring
    for (let i = 0; i < 18; i++) {
      const a = (i / 18) * Math.PI * 2, h = 30 + r() * 40;
      const hill = new THREE.Mesh(new THREE.ConeGeometry(70 + r() * 40, h, 6), new THREE.MeshStandardMaterial({ color: new THREE.Color(this.theme.hill || '#2c3f55'), roughness: 1, fog: true }));
      hill.position.set(Math.cos(a) * 420, h / 2 - 2, Math.sin(a) * 420); this.group.add(hill);
    }
  }

  _pad(i) {
    const p = this.pts[i], t = this.tan[i];
    const m = new THREE.Mesh(new THREE.PlaneGeometry(5, 7), new THREE.MeshBasicMaterial({ color: 0x35e0ff, transparent: true, opacity: 0.85, side: THREE.DoubleSide }));
    this._flat(m, i); m.position.y = 0.09; m.userData.pad = true;
    // chevrons
    const g = new THREE.Group(); g.add(m); this.group.add(g);
    return m;
  }

  // lay a plane flat on the road at spline index i, its x axis across the road (the plane's width spans the lanes)
  _flat(mesh, i) {
    const p = this.pts[i], t = this.tan[i];
    mesh.rotation.order = 'YXZ'; mesh.rotation.set(-Math.PI / 2, Math.atan2(-t.x, -t.z), 0);
    mesh.position.set(p.x, mesh.position.y, p.z);
  }

}
