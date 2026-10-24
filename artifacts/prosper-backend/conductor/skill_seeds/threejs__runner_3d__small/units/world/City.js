// The street the runner never leaves: asphalt with scrolling lane marks, kerbs and pavements, two rows of buildings and
// street lights that recycle as they pass behind the camera, and the obstacles, vehicles and coins of the rows ahead.
// The runner stays at z = 0 and the world moves past: a thing at street distance s is drawn at z = -(s - runner.s).
import * as THREE from 'three';
import { LANE_W, laneX, KIND } from '../track/Track.js';

const ROAD_W = LANE_W * 3 + 1.6, WALK_W = 4, HOUSE_X = ROAD_W / 2 + WALK_W + 4.2, SPAN = 220;

function stripes(color = '#ffffff') {
  const c = document.createElement('canvas'); c.width = 64; c.height = 256; const g = c.getContext('2d');
  g.fillStyle = '#2b2d33'; g.fillRect(0, 0, 64, 256);
  for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(255,255,255,${Math.random() * 0.05})`; g.fillRect(Math.random() * 64, Math.random() * 256, 2, 2); }
  g.fillStyle = color; g.fillRect(28, 0, 8, 120);
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
function hazard() {
  const c = document.createElement('canvas'); c.width = 128; c.height = 16; const g = c.getContext('2d');
  for (let i = -16; i < 128; i += 16) { g.fillStyle = (i / 16) % 2 ? '#111' : '#ffcc22'; g.beginPath(); g.moveTo(i, 16); g.lineTo(i + 8, 0); g.lineTo(i + 16, 0); g.lineTo(i + 8, 16); g.fill(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

export class City {
  constructor(game, { seed = 1, night = false } = {}) {
    this.game = game; this.root = new THREE.Group(); this.root.name = 'city'; game.scene.add(this.root);
    let s = seed * 7919 + 1; this.r = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    // road: two lane-divider textures scrolled together
    this.lineTex = stripes(); this.lineTex.repeat.set(1, SPAN / 12);
    for (const lx of [-LANE_W / 2, LANE_W / 2]) {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(LANE_W, SPAN), new THREE.MeshStandardMaterial({ map: this.lineTex, roughness: 0.92 }));
      m.rotation.x = -Math.PI / 2; m.position.set(lx, 0.01, -SPAN / 2 + 20); m.receiveShadow = true; this.root.add(m);
    }
    const asphalt = new THREE.MeshStandardMaterial({ color: 0x2b2d33, roughness: 0.95 });
    for (const sx of [-1, 1]) {
      const edge = new THREE.Mesh(new THREE.PlaneGeometry(ROAD_W / 2 - LANE_W, SPAN), asphalt); edge.rotation.x = -Math.PI / 2;
      edge.position.set(sx * (LANE_W + (ROAD_W / 2 - LANE_W) / 2), 0.005, -SPAN / 2 + 20); edge.receiveShadow = true; this.root.add(edge);
      const walk = new THREE.Mesh(new THREE.BoxGeometry(WALK_W, 0.3, SPAN), new THREE.MeshStandardMaterial({ color: 0xb9b4aa, roughness: 0.9 }));
      walk.position.set(sx * (ROAD_W / 2 + WALK_W / 2), 0.15, -SPAN / 2 + 20); walk.receiveShadow = true; this.root.add(walk);
      const kerb = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.34, SPAN), new THREE.MeshStandardMaterial({ color: 0xe8e2d4, roughness: 0.8 }));
      kerb.position.set(sx * (ROAD_W / 2 + 0.15), 0.17, -SPAN / 2 + 20); this.root.add(kerb);
    }
    const lot = new THREE.Mesh(new THREE.PlaneGeometry(400, SPAN + 60), new THREE.MeshStandardMaterial({ color: 0x55585e, roughness: 1 }));
    lot.rotation.x = -Math.PI / 2; lot.position.set(0, -0.02, -SPAN / 2 + 20); this.root.add(lot);
    // buildings and lights: each knows its street distance and wraps forward when it falls behind
    this.props = [];
    const names = ['building-a', 'building-b', 'building-c', 'building-d', 'building-e', 'building-f', 'building-g', 'building-h', 'building-skyscraper-a', 'building-skyscraper-b', 'building-skyscraper-c'];
    for (const sx of [-1, 1]) for (let d = -20; d < SPAN; ) {
      const n = names[Math.floor(this.r() * names.length)], o = game.assets.model(n, { scale: 9 + this.r() * 2 });
      const w = game.assets.bounds(o).halfZ * 2 + 0.6; o.rotation.y = sx > 0 ? -Math.PI / 2 : Math.PI / 2;
      this.props.push({ o, s: d + w / 2, x: sx * (HOUSE_X + game.assets.bounds(o).halfX), len: w }); this.root.add(o); d += w;
    }
    for (const sx of [-1, 1]) for (let d = 0; d < SPAN; d += 24) {
      const o = game.assets.model('light-curved', { height: 6.5 }); o.rotation.y = sx > 0 ? Math.PI : 0;
      this.props.push({ o, s: d + (sx > 0 ? 12 : 0), x: sx * (ROAD_W / 2 + 0.9), len: 24 }); this.root.add(o);
      if (night) { const l = new THREE.PointLight(0xffd9a0, 18, 14, 1.6); l.position.set(-sx * 1.6, 6, 0); o.add(l); }
    }
    this.wrap = { len: SPAN + 20 };
    this.items = new Map(); this.coinMeshes = new Map(); this.hazardTex = hazard();
  }

  // obstacle meshes are made on first sight and dropped once behind the camera
  _obstacle(o) {
    const A = this.game.assets, g = new THREE.Group();
    if (o.kind === 'car' || o.kind === 'bus') {
      const pool = o.kind === 'bus' ? ['truck', 'garbage-truck', 'delivery'] : ['sedan', 'taxi', 'van', 'police', 'suv', 'hatchback-sports'];
      const m = A.model(pool[Math.floor(this.r() * pool.length)], { length: KIND[o.kind].half * 2 }); m.userData.body = true;
      m.rotation.y = o.v ? 0 : this.r() < 0.5 ? 0 : Math.PI; g.add(m);
      if (o.v) { const hl = new THREE.PointLight(0xfff2c0, 6, 9); hl.position.set(0, 1, 2.6); g.add(hl); }
    } else if (o.kind === 'low') {
      const m = A.model('construction-barrier', { length: LANE_W * 0.86 }); m.rotation.y = Math.PI / 2; g.add(m);
      const c1 = A.model('construction-cone', { height: 0.8 }); c1.position.x = -LANE_W * 0.42; g.add(c1);
    } else {
      const mat = new THREE.MeshStandardMaterial({ map: this.hazardTex, roughness: 0.6 }), post = new THREE.MeshStandardMaterial({ color: 0x9aa0a8, metalness: 0.6, roughness: 0.4 });
      const bar = new THREE.Mesh(new THREE.BoxGeometry(LANE_W * 0.96, 0.42, 0.3), mat); bar.position.y = KIND.high.band[0] + 0.45; bar.castShadow = true; g.add(bar);
      for (const sx of [-1, 1]) { const p = new THREE.Mesh(new THREE.BoxGeometry(0.16, KIND.high.band[0] + 0.7, 0.16), post); p.position.set(sx * LANE_W * 0.46, (KIND.high.band[0] + 0.7) / 2, 0); g.add(p); }
      const sign = A.model('road-sign-empty-hanging', { height: 1.1 }); sign.position.set(0, KIND.high.band[0] + 0.66, 0.1); sign.rotation.y = Math.PI; g.add(sign);
    }
    g.position.x = laneX(o.lane); this.root.add(g); return g;
  }

  update(dt, runnerS, rows) {
    this.lineTex.offset.y = (runnerS / 12) % 1;
    for (const p of this.props) {
      while (p.s - runnerS < -30) p.s += this.wrap.len;
      p.o.position.set(p.x, 0.3, -(p.s - runnerS));
    }
    const seen = new Set();
    for (const row of rows) {
      for (const o of row.items) {
        const z = -(o.s - runnerS); if (z > 14 || z < -SPAN + 30) continue;
        let m = this.items.get(o); if (!m) { m = this._obstacle(o); this.items.set(o, m); }
        m.position.z = z; seen.add(o);
      }
      for (const c of row.coins) {
        const z = -(c.s - runnerS); if (c.got || z > 10 || z < -SPAN + 30) continue;
        let m = this.coinMeshes.get(c); if (!m) { m = this.game.assets.model('coin-gold', { height: 0.9, pivot: 'center' }); this.coinMeshes.set(c, m); this.root.add(m); }
        m.position.set(laneX(c.lane), c.y + 0.3, z); m.rotation.y += dt * 4; seen.add(c);
      }
    }
    for (const [k, m] of this.items) if (!seen.has(k)) { this.root.remove(m); this.items.delete(k); }
    for (const [k, m] of this.coinMeshes) if (!seen.has(k)) { this.root.remove(m); this.coinMeshes.delete(k); }
  }
  clear() { for (const m of this.items.values()) this.root.remove(m); for (const m of this.coinMeshes.values()) this.root.remove(m); this.items.clear(); this.coinMeshes.clear(); }
}
