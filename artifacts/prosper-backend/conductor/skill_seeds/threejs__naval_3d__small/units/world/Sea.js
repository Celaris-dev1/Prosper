// The sea and everything on it: a wave-shaded water plane (the same wave sum the ships ride, so hulls bob in step with
// the swell), islands with sand, palms, rocks and fort towers, the kit ships, cannonballs, splashes, smoke and loot.
// It only draws a Battle (sea/Sim.js); it never changes it.
import * as THREE from 'three';
import { SEA } from '../sea/Sim.js';

// three swells; waveHeight() is the CPU twin of the shader so ships sit on the water they are drawn on
const W = [[0.08, 0.0, 0.9, 0.42], [0.0, 0.11, -1.1, 0.3], [0.16, 0.16, 1.7, 0.14]];
export function waveHeight(x, z, t, k = 1) {
  let h = 0; for (const [a, b, s, amp] of W) h += Math.sin(a * x + b * z + s * t + a * 7.0) * amp * k; return h;
}

const SHIP_MODEL = { player: { sloop: 'ship-pirate-small', brig: 'ship-pirate-medium', frigate: 'ship-pirate-large' }, enemy: { sloop: 'ship-small', brig: 'ship-medium', frigate: 'ship-large', ghost: 'ship-ghost' } };

export class SeaView {
  constructor(game, { swell = 1, water = 0x1d6f8f, deep = 0x0b3550, foam = 0xe8fbff } = {}) {
    this.game = game; this.swell = swell; this.t = 0; this.root = new THREE.Group(); this.root.name = 'sea'; game.scene.add(this.root);
    // water: a big displaced plane, standard-lit so the look's sun and fog apply, with a depth tint and crest foam
    const geo = new THREE.PlaneGeometry(SEA.radius * 2 + 260, SEA.radius * 2 + 260, 180, 180); geo.rotateX(-Math.PI / 2);
    const mat = new THREE.MeshStandardMaterial({ color: water, roughness: 0.18, metalness: 0.05, transparent: true, opacity: 0.94 });
    this.uniforms = { uTime: { value: 0 }, uSwell: { value: swell }, uDeep: { value: new THREE.Color(deep) }, uFoam: { value: new THREE.Color(foam) } };
    const wsum = W.map(([a, b, s, amp]) => `h += sin(${a.toFixed(3)} * p.x + ${b.toFixed(3)} * p.z + ${s.toFixed(3)} * uTime + ${(a * 7).toFixed(3)}) * ${amp.toFixed(3)} * uSwell;
      dx += cos(${a.toFixed(3)} * p.x + ${b.toFixed(3)} * p.z + ${s.toFixed(3)} * uTime + ${(a * 7).toFixed(3)}) * ${(amp * a).toFixed(4)} * uSwell;
      dz += cos(${a.toFixed(3)} * p.x + ${b.toFixed(3)} * p.z + ${s.toFixed(3)} * uTime + ${(a * 7).toFixed(3)}) * ${(amp * b).toFixed(4)} * uSwell;`).join('\n');
    mat.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, this.uniforms);
      sh.vertexShader = 'uniform float uTime; uniform float uSwell; varying float vH; varying vec3 vW;\n' + sh.vertexShader
        .replace('#include <beginnormal_vertex>', `vec3 p = (modelMatrix * vec4(position, 1.0)).xyz; float h = 0.0, dx = 0.0, dz = 0.0;\n${wsum}\nvec3 objectNormal = normalize(vec3(-dx, 1.0, -dz));`)
        .replace('#include <begin_vertex>', 'vec3 transformed = vec3(position.x, position.y + h, position.z); vH = h; vW = p;');
      sh.fragmentShader = 'uniform vec3 uDeep; uniform vec3 uFoam; uniform float uTime; varying float vH; varying vec3 vW;\n' + sh.fragmentShader
        .replace('#include <color_fragment>', `#include <color_fragment>
          float crest = smoothstep(0.62, 0.95, vH / max(0.2, ${(W.reduce((s, w) => s + w[3], 0)).toFixed(2)}));
          vec2 cell = floor(vW.xz * 3.0 + vec2(uTime * 0.9, uTime * 0.4));
          float sparkle = step(0.996, fract(sin(dot(cell, vec2(12.9898, 78.233))) * 43758.5453)) * (1.0 - smoothstep(30.0, 120.0, length(vW - cameraPosition)));
          diffuseColor.rgb = mix(uDeep, diffuseColor.rgb, 0.55 + 0.45 * smoothstep(-0.6, 0.6, vH));
          diffuseColor.rgb = mix(diffuseColor.rgb, uFoam, clamp(crest * 0.3 + sparkle * 0.5, 0.0, 0.7));`);
    };
    this.water = new THREE.Mesh(geo, mat); this.water.receiveShadow = true; this.water.name = 'water'; this.root.add(this.water);
    // the sea floor shows through near islands as shallows
    const floor = new THREE.Mesh(new THREE.CircleGeometry(SEA.radius + 130, 64), new THREE.MeshStandardMaterial({ color: deep, roughness: 1 }));
    floor.rotation.x = -Math.PI / 2; floor.position.y = -6; this.root.add(floor);
    // a ring of buoys marks the edge of the battle area
    const buoyMat = new THREE.MeshStandardMaterial({ color: 0xff5a3c, roughness: 0.5, emissive: 0x401008 });
    this.buoys = [];
    for (let i = 0; i < 48; i++) { const a = i / 48 * Math.PI * 2, b = new THREE.Mesh(new THREE.ConeGeometry(0.9, 2.2, 8), buoyMat); b.position.set(Math.cos(a) * (SEA.radius + 6), 0, Math.sin(a) * (SEA.radius + 6)); b.castShadow = true; this.root.add(b); this.buoys.push(b); }
    this.ships = new Map(); this.balls = []; this.fx = []; this.lootMeshes = new Map(); this.islandViews = [];
    this.puffGeo = new THREE.SphereGeometry(1, 8, 6);
    this.smokeMat = new THREE.MeshStandardMaterial({ color: 0xdedad2, roughness: 1, transparent: true, opacity: 0.7, depthWrite: false });
    this.foamMat = new THREE.MeshBasicMaterial({ color: foam, transparent: true, opacity: 0.85, depthWrite: false });
    this.fireMat = new THREE.MeshBasicMaterial({ color: 0xffb040, transparent: true, opacity: 0.95, depthWrite: false });
    this.ballGeo = new THREE.SphereGeometry(0.42, 10, 8); this.ballMat = new THREE.MeshStandardMaterial({ color: 0x1b1b1f, metalness: 0.6, roughness: 0.35 });
  }

  /** Build the islands of a battle (called once per battle). */
  islands(list, seed = 1) {
    for (const v of this.islandViews) this.root.remove(v.g); this.islandViews = [];
    let s = seed * 9301 + 49297; const r = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    const A = this.game.assets, sand = new THREE.MeshStandardMaterial({ color: 0xe7cf98, roughness: 0.95 }), grass = new THREE.MeshStandardMaterial({ color: 0x6aa84f, roughness: 0.9 });
    const shallowMat = new THREE.MeshStandardMaterial({ color: 0x4fc3c8, roughness: 0.4, transparent: true, opacity: 0.55, depthWrite: false });
    for (const i of list) {
      const g = new THREE.Group(); g.position.set(i.x, 0, i.z);
      const beach = new THREE.Mesh(new THREE.CylinderGeometry(i.r * 0.92, i.r * 1.05, 2.4, 28), sand); beach.position.y = -0.4; beach.receiveShadow = true; g.add(beach);
      const hill = new THREE.Mesh(new THREE.SphereGeometry(i.r * 0.7, 20, 10, 0, Math.PI * 2, 0, Math.PI / 2), grass); hill.scale.y = 0.32; hill.position.y = 0.8; hill.receiveShadow = true; hill.castShadow = true; g.add(hill);
      const shallow = new THREE.Mesh(new THREE.RingGeometry(i.r * 1.0, i.r * 1.55, 36), shallowMat); shallow.rotation.x = -Math.PI / 2; shallow.position.y = 0.05; g.add(shallow);
      const foam = new THREE.Mesh(new THREE.RingGeometry(i.r * 1.02, i.r * 1.14, 36), this.foamMat.clone()); foam.rotation.x = -Math.PI / 2; foam.position.y = 0.3; g.add(foam);
      const nPalm = 2 + Math.floor(i.r / 5);
      for (let k = 0; k < nPalm; k++) {
        const a = r() * Math.PI * 2, d = i.r * (0.25 + r() * 0.5), p = A.model(['palm-straight', 'palm-bend', 'palm-detailed-bend'][k % 3], { height: 7 + r() * 4 });
        p.position.set(Math.cos(a) * d, 0.9, Math.sin(a) * d); p.rotation.y = r() * 6.28; g.add(p);
      }
      for (let k = 0; k < 3; k++) { const a = r() * Math.PI * 2, rk = A.model(['rocks-a', 'rocks-b', 'rocks-sand-a', 'rocks-sand-b'][k % 4], { height: 1.6 + r() * 2 }); rk.position.set(Math.cos(a) * i.r * 0.95, -0.2, Math.sin(a) * i.r * 0.95); rk.rotation.y = r() * 6; g.add(rk); }
      let tower = null, flag = null;
      if (i.fort) {
        tower = A.model('tower-complete-large', { height: 12 }); tower.position.y = 0.9; g.add(tower);
        flag = A.model('flag-pirate-high', { height: 5 }); flag.position.set(0, 12.5, 0); g.add(flag);
        const ring = new THREE.Mesh(new THREE.RingGeometry(i.fort.range + i.r - 0.8, i.fort.range + i.r, 72), new THREE.MeshBasicMaterial({ color: 0xff4a3a, transparent: true, opacity: 0.22, depthWrite: false, side: THREE.DoubleSide }));
        ring.rotation.x = -Math.PI / 2; ring.position.y = 0.6; g.add(ring); i._ring = ring;
      } else if (r() < 0.6) { const dock = A.model('structure-platform-dock', { length: 7 }); dock.position.set(i.r * 0.9, 0, 0); dock.rotation.y = Math.PI / 2; g.add(dock); const boat = A.model('boat-row-small', { length: 3.2 }); boat.position.set(i.r * 1.15, 0.1, 3); g.add(boat); }
      this.root.add(g); this.islandViews.push({ g, i, foam, tower, flag });
    }
  }

  _shipMesh(s) {
    const name = (SHIP_MODEL[s.team] || SHIP_MODEL.enemy)[s.cls] || 'ship-medium', g = new THREE.Group();
    const m = this.game.assets.model(name, { length: s.c.halfL * 2.3 }); m.userData.body = true; g.add(m);
    // own materials per ship so a hit can flash this hull alone; the ghost ship glows and is a little see-through
    const ghost = s.cls === 'ghost', mats = [];
    m.traverse((o) => { if (o.isMesh) { o.material = o.material.clone(); o.material.emissive = new THREE.Color(ghost ? 0x2affc0 : 0xff4020); o.material.emissiveIntensity = ghost ? 0.35 : 0; if (ghost) { o.material.transparent = true; o.material.opacity = 0.82; } mats.push(o.material); } });
    if (s.role === 'merchant') { const c = this.game.assets.model('chest', { height: 1.2 }); c.position.set(0, 2.2, -s.c.halfL * 0.5); g.add(c); }
    // a wake: two foam strips that stretch with speed
    const wake = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), this.foamMat.clone()); wake.rotation.x = -Math.PI / 2; wake.position.y = 0.25; wake.material.opacity = 0.0; this.root.add(wake);
    this.root.add(g); return { g, m, wake, mats, base: ghost ? 0.35 : 0, roll: 0, recoil: 0, lastHp: s.hp, flash: 0 };
  }

  puff(x, y, z, { size = 1.4, color = null, life = 1.6, vy = 1.2, spread = 0.6, mat = null, grav = 0 } = {}) {
    const m = new THREE.Mesh(this.puffGeo, mat ? mat.clone() : this.smokeMat.clone()); if (color) m.material.color.set(color);
    m.position.set(x, y, z); m.scale.setScalar(size * 0.4); this.root.add(m);
    this.fx.push({ m, life, t: 0, size, v: new THREE.Vector3((Math.random() - 0.5) * spread, vy, (Math.random() - 0.5) * spread), o0: m.material.opacity, grav });
  }
  splash(x, z, big = false) {
    for (let k = 0; k < (big ? 9 : 5); k++) this.puff(x + (Math.random() - 0.5) * 1.2, 0.4, z + (Math.random() - 0.5) * 1.2, { size: big ? 1.6 : 1, mat: this.foamMat, life: 0.9, vy: 4 + Math.random() * 4, spread: 2.5, grav: 9.8 });
  }
  boom(x, y, z) {
    this.puff(x, y, z, { size: 1.3, mat: this.fireMat, life: 0.35, vy: 0.5, spread: 0.4 });
    for (let k = 0; k < 3; k++) this.puff(x, y + 0.4, z, { size: 2.2, life: 1.8 + Math.random(), vy: 0.8, spread: 1.4 });
  }
  /** The muzzle smoke of a broadside along the hull. */
  broadside(s, side) {
    const [fx, fz] = s.forward(), [sx, sz] = s.side(side), n = s.c.guns;
    for (let g = 0; g < n; g++) { const off = (g / Math.max(1, n - 1) - 0.5) * s.c.halfL * 1.2; this.puff(s.x + fx * off + sx * (s.c.halfW + 0.8), 2, s.z + fz * off + sz * (s.c.halfW + 0.8), { size: 2, life: 2.2, vy: 0.6, spread: 1.2 }); this.puff(s.x + fx * off + sx * (s.c.halfW + 0.5), 2, s.z + fz * off + sz * (s.c.halfW + 0.5), { size: 0.9, mat: this.fireMat, life: 0.18, vy: 0, spread: 0 }); }
    const v = this.ships.get(s); if (v) v.recoil = 0.12 * -side;
  }

  update(dt, battle) {
    this.t += dt; this.uniforms.uTime.value = this.t; this.uniforms.uSwell.value = this.swell;
    const T = this.t, seen = new Set();
    for (const s of battle.ships) {
      let v = this.ships.get(s); if (!v) { v = this._shipMesh(s); this.ships.set(s, v); }
      seen.add(s);
      const h = waveHeight(s.x, s.z, T, this.swell), [fx, fz] = s.forward();
      const pitch = (waveHeight(s.x + fx * 4, s.z + fz * 4, T, this.swell) - waveHeight(s.x - fx * 4, s.z - fz * 4, T, this.swell)) * -0.09;
      v.roll += ((-s.rudder * s.speed * 0.012) + Math.sin(T * 1.3 + s.id) * 0.03 * this.swell - v.roll) * Math.min(1, dt * 2);
      v.recoil *= Math.exp(-dt * 3);
      if (s.hp < v.lastHp) v.flash = 0.25; v.lastHp = s.hp; v.flash = Math.max(0, v.flash - dt);
      const sink = s.sunk ? Math.min(1, s.sinkT / 6) : 0;
      v.g.position.set(s.x, h - 0.2 - sink * 9, s.z); v.g.rotation.set(0, 0, 0); v.g.rotation.y = s.heading;
      v.g.rotateX(pitch + sink * 0.5); v.g.rotateZ(v.roll + v.recoil + sink * 0.35 * (s.id % 2 ? 1 : -1));
      for (const mt of v.mats) mt.emissiveIntensity = v.base + v.flash * 1.1;
      // the wake trails behind the stern, longer and brighter with speed
      const len = 2 + s.speed * 1.4; v.wake.scale.set(s.c.halfW * 2.2, len, 1); v.wake.position.set(s.x - fx * (s.c.halfL + len / 2), 0.35 + h, s.z - fz * (s.c.halfL + len / 2)); v.wake.rotation.z = -s.heading; v.wake.material.opacity = s.sunk ? 0 : Math.min(0.55, s.speed / 25);
      if (s.hp < s.maxHp * 0.35 && !s.sunk && Math.random() < dt * 6) this.puff(s.x + (Math.random() - 0.5) * 2, 5, s.z + (Math.random() - 0.5) * 3, { size: 1.6, color: 0x3a3632, life: 2.4, vy: 2.4 });
      if (s.sunk && s.sinkT < 3 && Math.random() < dt * 10) this.splash(s.x + (Math.random() - 0.5) * 6, s.z + (Math.random() - 0.5) * 6);
    }
    for (const [s, v] of this.ships) if (!seen.has(s)) { this.root.remove(v.g); this.root.remove(v.wake); this.ships.delete(s); }
    // cannonballs: reuse a pool of spheres
    while (this.balls.length < battle.balls.length) { const m = new THREE.Mesh(this.ballGeo, this.ballMat); m.castShadow = true; this.root.add(m); this.balls.push(m); }
    this.balls.forEach((m, k) => { const b = battle.balls[k]; m.visible = !!b; if (b) m.position.set(b.x, b.y, b.z); });
    // loot bobs and spins
    const lseen = new Set();
    for (const l of battle.loot) {
      let m = this.lootMeshes.get(l); if (!m) { m = this.game.assets.model(l.heal ? 'barrel' : 'chest', { height: l.heal ? 1.6 : 1.4, pivot: 'center' }); this.root.add(m); this.lootMeshes.set(l, m); }
      lseen.add(l); m.position.set(l.x, waveHeight(l.x, l.z, T, this.swell) + 0.5, l.z); m.rotation.y += dt * 1.2; m.rotation.z = Math.sin(T * 2 + l.x) * 0.2;
    }
    for (const [l, m] of this.lootMeshes) if (!lseen.has(l)) { this.root.remove(m); this.lootMeshes.delete(l); }
    for (const v of this.islandViews) { v.foam.material.opacity = 0.45 + Math.sin(T * 1.6 + v.i.id) * 0.3; if (v.i.fort && v.i.fort.hp <= 0 && v.tower && v.tower.visible) { v.tower.visible = false; v.flag.visible = false; if (v.i._ring) v.i._ring.visible = false; for (let k = 0; k < 8; k++) this.puff(v.i.x, 4 + k, v.i.z, { size: 3, color: 0x4a4440, life: 3, vy: 2 }); } }
    for (const b of this.buoys) b.position.y = waveHeight(b.position.x, b.position.z, T, this.swell) - 0.2;
    // effects: rise, grow and fade
    for (const f of this.fx) { f.t += dt; const k = f.t / f.life; f.m.position.addScaledVector(f.v, dt); f.v.y -= f.grav * dt; f.m.scale.setScalar(f.size * (0.4 + k * 0.9)); f.m.material.opacity = f.o0 * (1 - k); }
    this.fx = this.fx.filter((f) => { if (f.t < f.life && f.m.position.y > -1) return true; this.root.remove(f.m); f.m.material.dispose(); return false; });
  }
  clear() { for (const v of this.ships.values()) { this.root.remove(v.g); this.root.remove(v.wake); } this.ships.clear(); for (const m of this.lootMeshes.values()) this.root.remove(m); this.lootMeshes.clear(); }
}
