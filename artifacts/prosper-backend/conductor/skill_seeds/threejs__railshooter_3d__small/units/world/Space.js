// Deep space for the rail shooter logic (rail/Rail.js), drawn in the ship's frame: a nebula sky and starfield, speed
// streaks that stretch with boost, a ringed planet and its moon drifting by, the player's fighter (fuselage, glass
// canopy, swept wings with wingtip cannons, twin engines that flare) banking and rolling, enemy craft built per kind
// (fighters, drone mines, bombers, rock turrets, asteroids, shield rings, pickups, the mothership and its turrets),
// glowing lasers and enemy shots, homing missiles with trails, explosions with debris, flash and shock ring, lock-on
// brackets and the two-square targeting reticle.
import * as THREE from 'three';
import { R } from '../rail/Rail.js';

let sd = 91; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.5, metalness: 0.4, ...o });
const glow = (color, opacity = 1) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false });
function tex(w, h, draw) { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d'), w, h); const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; return t; }
const dot = tex(64, 64, (x, w) => { const g = x.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.3, 'rgba(255,255,255,0.6)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, w, w); });

function rockGeo(r, seed) { const g = new THREE.IcosahedronGeometry(r, 1), p = g.attributes.position, v = new THREE.Vector3(); let s = seed; const rr = () => ((s = (s * 16807) % 2147483647) / 2147483647); const m = new Map(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const k = v.toArray().map((n) => n.toFixed(3)).join(); if (!m.has(k)) m.set(k, 0.7 + rr() * 0.5); v.multiplyScalar(m.get(k)); p.setXYZ(i, v.x, v.y, v.z); } g.computeVertexNormals(); return g; }

export function buildShip(color = '#3a8ae8', trim = '#f0f0f0') {
  const g = new THREE.Group(), body = std(trim, { metalness: 0.6, roughness: 0.3 }), paint = std(color, { metalness: 0.5, roughness: 0.35 }), dark = std(0x22262e, { metalness: 0.7 });
  const fus = new THREE.Mesh(new THREE.ConeGeometry(0.42, 3.2, 8), body); fus.rotation.x = -Math.PI / 2; fus.scale.set(1, 1, 0.55); g.add(fus);
  const canopy = new THREE.Mesh(new THREE.SphereGeometry(0.32, 16, 10, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshPhysicalMaterial({ color: 0x66ccff, metalness: 0.2, roughness: 0.05, transmission: 0.3, transparent: true, opacity: 0.8, emissive: 0x1a4a6a, emissiveIntensity: 0.6 })); canopy.scale.set(0.8, 0.7, 1.8); canopy.position.set(0, 0.14, -0.2); g.add(canopy);
  const ws = new THREE.Shape(); ws.moveTo(0, 0.6); ws.lineTo(2.1, -0.5); ws.lineTo(2.1, -0.85); ws.lineTo(0, -0.7); ws.closePath();
  const wg = new THREE.ExtrudeGeometry(ws, { depth: 0.08, bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.03, bevelSegments: 1 }); wg.rotateX(Math.PI / 2);
  for (const s of [-1, 1]) {
    const w = new THREE.Mesh(wg, paint); w.scale.x = s; w.position.set(0, -0.02, 0.35); w.rotation.z = s * -0.06; g.add(w);
    const gun = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.06, 1.2, 8), dark); gun.rotation.x = Math.PI / 2; gun.position.set(s * 2.0, -0.04, 0.1); g.add(gun);
    const fin = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.5, 0.7), paint); fin.position.set(s * 0.55, 0.28, 0.95); fin.rotation.z = s * -0.35; g.add(fin);
    const eng = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.24, 0.9, 12), dark); eng.rotation.x = Math.PI / 2; eng.position.set(s * 0.42, -0.05, 1.1); g.add(eng);
  }
  const flames = [-1, 1].map((s) => { const f = new THREE.Mesh(new THREE.ConeGeometry(0.17, 1.2, 10, 1, true), glow(0x66ccff, 0.85)); f.rotation.x = Math.PI / 2; f.position.set(s * 0.42, -0.05, 2.1); g.add(f); const core = new THREE.Sprite(new THREE.SpriteMaterial({ map: dot, color: 0xaaddff, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false })); core.scale.setScalar(0.9); core.position.set(s * 0.42, -0.05, 1.6); g.add(core); return f; });
  g.userData.flames = flames;
  g.traverse((m) => { if (m.isMesh) m.castShadow = false; });
  return g;
}

export class Space {
  constructor(game, { hull = '#3a8ae8', nebula1 = '#5a1a8a', nebula2 = '#0a6a8a', planet = '#c8784a', laser = '#4aff8a', enemy = '#e8342a' } = {}) {
    this.game = game; const sc = game.scene; this.root = new THREE.Group(); sc.add(this.root); this.t = 0; this.meshes = new Map(); this.colors = { laser, enemy };
    // nebula sky
    const n1 = new THREE.Color(nebula1), n2 = new THREE.Color(nebula2);
    const skyM = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { c1: { value: n1 }, c2: { value: n2 } },
      vertexShader: 'varying vec3 vp; void main(){ vp = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `varying vec3 vp; uniform vec3 c1; uniform vec3 c2;
        float h(vec3 p){ return fract(sin(dot(p, vec3(12.9898,78.233,37.719))) * 43758.5453); }
        float n(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z); }
        float fbm(vec3 p){ float v = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { v += a * n(p); p *= 2.03; a *= 0.5; } return v; }
        void main(){ vec3 p = vp * 3.0; float a = fbm(p), b = fbm(p * 1.7 + 4.0); vec3 col = vec3(0.01, 0.01, 0.03);
          col += c1 * pow(a, 3.0) * 1.6; col += c2 * pow(b, 4.0) * 1.8; col += vec3(1.0, 0.8, 0.9) * pow(fbm(p * 4.0), 8.0) * 2.0;
          gl_FragColor = vec4(col, 1.0); }` });
    this.sky = new THREE.Mesh(new THREE.SphereGeometry(900, 32, 16), skyM); sc.add(this.sky);
    // far stars
    const sp = []; for (let i = 0; i < 2500; i++) { const v = new THREE.Vector3(rnd() - 0.5, rnd() - 0.5, rnd() - 0.5).normalize().multiplyScalar(800); sp.push(v.x, v.y, v.z); }
    const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.Float32BufferAttribute(sp, 3)); sc.add(new THREE.Points(sg, new THREE.PointsMaterial({ size: 2.2, map: dot, transparent: true, depthWrite: false, sizeAttenuation: false, color: 0xffffff, blending: THREE.AdditiveBlending })));
    // speed streaks near the ship
    this.streakN = 260; const st = new Float32Array(this.streakN * 6); this.streaks = []; for (let i = 0; i < this.streakN; i++) this.streaks.push([(rnd() - 0.5) * 70, (rnd() - 0.5) * 40, -rnd() * 220]);
    const stg = new THREE.BufferGeometry(); stg.setAttribute('position', new THREE.BufferAttribute(st, 3)); this.streakL = new THREE.LineSegments(stg, new THREE.LineBasicMaterial({ color: 0x9adfff, transparent: true, opacity: 0.45, blending: THREE.AdditiveBlending, depthWrite: false })); this.streakL.frustumCulled = false; sc.add(this.streakL);
    // a ringed planet and a moon
    const pt = tex(1024, 512, (x, w, h) => { const base = new THREE.Color(planet); for (let y = 0; y < h; y++) { const c = base.clone().offsetHSL(Math.sin(y * 0.05) * 0.02, 0, Math.sin(y * 0.031) * 0.08 + Math.sin(y * 0.13) * 0.04 + (rnd() - 0.5) * 0.02); x.fillStyle = `#${c.getHexString()}`; x.fillRect(0, y, w, 1); } for (let i = 0; i < 30; i++) { x.fillStyle = 'rgba(255,240,220,0.08)'; x.beginPath(); x.ellipse(rnd() * w, rnd() * h, 30 + rnd() * 80, 6 + rnd() * 10, 0, 0, 7); x.fill(); } });
    this.planet = new THREE.Group(); this.planet.position.set(-420, -170, -980); sc.add(this.planet);
    const pm = new THREE.Mesh(new THREE.SphereGeometry(150, 48, 32), new THREE.MeshStandardMaterial({ map: pt, roughness: 1, metalness: 0 })); pm.rotation.z = 0.35; this.planet.add(pm); this.planetMesh = pm;
    const rt = tex(512, 16, (x, w) => { for (let i = 0; i < w; i++) { const a = (Math.sin(i * 0.15) * 0.5 + 0.5) * (Math.sin(i * 0.031) * 0.3 + 0.7) * (i < 40 || i > w - 20 ? 0 : 1); x.fillStyle = `rgba(230,200,170,${a * 0.75})`; x.fillRect(i, 0, 1, 16); } });
    const rg = new THREE.RingGeometry(190, 300, 96, 1), uv = rg.attributes.uv, ps = rg.attributes.position; for (let i = 0; i < ps.count; i++) { const r = Math.hypot(ps.getX(i), ps.getY(i)); uv.setXY(i, (r - 190) / 110, 0.5); }
    const ring = new THREE.Mesh(rg, new THREE.MeshBasicMaterial({ map: rt, transparent: true, side: THREE.DoubleSide, depthWrite: false })); ring.rotation.set(Math.PI / 2 - 0.25, 0.3, 0); this.planet.add(ring);
    const moon = new THREE.Mesh(new THREE.SphereGeometry(26, 24, 16), std(0x9a9aa8, { roughness: 1, metalness: 0 })); moon.position.set(330, 150, 120); this.planet.add(moon);
    const sunL = new THREE.DirectionalLight(0xfff0dd, 2.2); sunL.position.set(200, 160, 120); sc.add(sunL); sc.add(new THREE.AmbientLight(0x30304a, 0.9)); const rim = new THREE.DirectionalLight(0x6a8aff, 0.8); rim.position.set(-100, -40, 200); sc.add(rim);
    // the ship
    this.ship = buildShip(hull); this.ship.userData.body = true; sc.add(this.ship);
    this.shieldBubble = new THREE.Mesh(new THREE.SphereGeometry(2.4, 24, 16), glow(0x66ccff, 0)); this.shieldBubble.scale.set(1, 0.5, 1); this.ship.add(this.shieldBubble);
    // reticle: two squares ahead of the nose
    const sq = (s) => { const g2 = new THREE.EdgesGeometry(new THREE.PlaneGeometry(s, s)); const l = new THREE.LineSegments(g2, new THREE.LineBasicMaterial({ color: 0x7aff9a, transparent: true, opacity: 0.85, depthTest: false })); l.renderOrder = 20; sc.add(l); return l; };
    this.ret = [sq(1.2), sq(1.8)];
    // pools: lasers, enemy shots, missiles
    const lg = new THREE.CylinderGeometry(0.07, 0.07, 2.6, 6); lg.rotateX(Math.PI / 2);
    this.lasers = new THREE.InstancedMesh(lg, glow(laser), 80); this.lasers.frustumCulled = false; sc.add(this.lasers);
    this.bullets = new THREE.InstancedMesh(new THREE.SphereGeometry(0.28, 10, 8), glow(0xff7a3a), 200); this.bullets.frustumCulled = false; sc.add(this.bullets);
    this.bulletCores = new THREE.InstancedMesh(new THREE.SphereGeometry(0.14, 8, 6), new THREE.MeshBasicMaterial({ color: 0xffffd0, toneMapped: false }), 200); this.bulletCores.frustumCulled = false; sc.add(this.bulletCores);
    const mg = new THREE.ConeGeometry(0.12, 0.7, 6); mg.rotateX(-Math.PI / 2); this.missileM = new THREE.InstancedMesh(mg, std(0xe0e0e0, { emissive: 0xff6a2a, emissiveIntensity: 0.6 }), 16); this.missileM.frustumCulled = false; sc.add(this.missileM);
    // particles for explosions, engine sparks and missile trails
    this.pN = 1500; this.pPos = new Float32Array(this.pN * 3); this.pCol = new Float32Array(this.pN * 3); this.pSize = new Float32Array(this.pN); this.parts = []; this.pi = 0;
    for (let i = 0; i < this.pN; i++) this.parts.push({ life: 0, x: 0, y: -999, z: 0, vx: 0, vy: 0, vz: 0, c: new THREE.Color(), s: 1, max: 1 });
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(this.pPos, 3)); pg.setAttribute('color', new THREE.BufferAttribute(this.pCol, 3)); pg.setAttribute('size', new THREE.BufferAttribute(this.pSize, 1));
    const pmat = new THREE.ShaderMaterial({ uniforms: { map: { value: dot } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true,
      vertexShader: 'attribute float size; varying vec3 vc; void main(){ vc = color; vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_PointSize = size * 300.0 / -mv.z; gl_Position = projectionMatrix * mv; }',
      fragmentShader: 'uniform sampler2D map; varying vec3 vc; void main(){ vec4 t = texture2D(map, gl_PointCoord); gl_FragColor = vec4(vc * t.a, t.a); }' });
    this.points = new THREE.Points(pg, pmat); this.points.frustumCulled = false; sc.add(this.points);
    this.flashes = []; this.rings = [];
    this.lockMarks = []; for (let i = 0; i < 4; i++) { const m = new THREE.Mesh(new THREE.RingGeometry(1.5, 1.7, 4, 1), new THREE.MeshBasicMaterial({ color: 0xff3a3a, transparent: true, opacity: 0.9, depthTest: false, side: THREE.DoubleSide, toneMapped: false })); m.renderOrder = 21; m.visible = false; sc.add(m); this.lockMarks.push(m); }
    this.flashL = new THREE.PointLight(0xffaa66, 0, 60, 1.5); sc.add(this.flashL);
    this._m = new THREE.Matrix4(); this._q = new THREE.Quaternion(); this._v = new THREE.Vector3(); this._s = new THREE.Vector3(1, 1, 1); this._e = new THREE.Euler();
  }
  _enemyMesh(e) {
    const g = new THREE.Group(), red = this.colors.enemy, hull = std(0x3a3e48, { metalness: 0.7, roughness: 0.4 }), paint = std(red, { metalness: 0.4, roughness: 0.4, emissive: red, emissiveIntensity: 0.15 });
    if (e.kind === 'fighter') {
      const b = new THREE.Mesh(new THREE.OctahedronGeometry(0.7, 0), hull); b.scale.set(0.8, 0.5, 1.6); g.add(b);
      for (const s of [-1, 1]) { const w = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.06, 0.8), paint); w.position.set(s * 0.9, 0, 0.2); w.rotation.y = s * 0.4; w.rotation.z = s * 0.25; g.add(w); }
      const eye = new THREE.Mesh(new THREE.SphereGeometry(0.18, 10, 8), glow(0xff3a3a)); eye.position.set(0, 0.15, 0.9); g.add(eye);
      const fl = new THREE.Sprite(new THREE.SpriteMaterial({ map: dot, color: 0xff6a3a, blending: THREE.AdditiveBlending, depthWrite: false })); fl.scale.setScalar(1.1); fl.position.z = -1.2; g.add(fl);
    } else if (e.kind === 'drone') {
      const core = new THREE.Mesh(new THREE.IcosahedronGeometry(0.45, 0), std(0x22262e, { metalness: 0.8, roughness: 0.3 })); g.add(core);
      for (let i = 0; i < 8; i++) { const sp = new THREE.Mesh(new THREE.ConeGeometry(0.09, 0.6, 5), hull); const d = new THREE.Vector3(rnd() - 0.5, rnd() - 0.5, rnd() - 0.5).normalize(); sp.position.copy(d.clone().multiplyScalar(0.5)); sp.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d); g.add(sp); }
      const lit = new THREE.Mesh(new THREE.SphereGeometry(0.22, 10, 8), glow(0xffaa2a)); g.add(lit); g.userData.pulse = lit;
    } else if (e.kind === 'bomber') {
      const b = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.9, 2.4), hull); g.add(b); const top = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 0.9, 0.6, 8), paint); top.position.y = 0.6; g.add(top);
      for (const s of [-1, 1]) { const pod = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, 2.6, 10), paint); pod.rotation.x = Math.PI / 2; pod.position.set(s * 1.9, -0.2, 0); g.add(pod); const fl = new THREE.Sprite(new THREE.SpriteMaterial({ map: dot, color: 0xff6a3a, blending: THREE.AdditiveBlending, depthWrite: false })); fl.scale.setScalar(1.5); fl.position.set(s * 1.9, -0.2, -1.5); g.add(fl); }
      const eye = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.2, 0.1), glow(0xff3a3a)); eye.position.set(0, 0.1, 1.22); g.add(eye);
    } else if (e.kind === 'turret') {
      const rock = new THREE.Mesh(rockGeo(1.6, e.id * 31 + 7), std(0x5a5048, { roughness: 0.95, metalness: 0.05, flatShading: true })); rock.position.y = -1.4; g.add(rock);
      const dome = new THREE.Mesh(new THREE.SphereGeometry(0.7, 14, 10, 0, Math.PI * 2, 0, Math.PI / 2), hull); g.add(dome); const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 1.3, 8), paint); barrel.rotation.x = Math.PI / 2; barrel.position.set(0, 0.3, 0.6); g.add(barrel); g.userData.barrel = barrel;
      const eye = new THREE.Mesh(new THREE.SphereGeometry(0.15, 8, 6), glow(0xff3a3a)); eye.position.set(0, 0.45, 0.45); g.add(eye);
    } else if (e.kind === 'rock') {
      const m = new THREE.Mesh(rockGeo(e.r, e.id * 17 + 3), std(new THREE.Color(0x6a5a4e).offsetHSL(0, 0, (rnd() - 0.5) * 0.1), { roughness: 0.95, metalness: 0.05, flatShading: true })); g.add(m);
    } else if (e.kind === 'ring') {
      const t = new THREE.Mesh(new THREE.TorusGeometry(e.r, 0.12, 8, 40), glow(0x3affd0, 0.9)); g.add(t); const t2 = new THREE.Mesh(new THREE.TorusGeometry(e.r, 0.3, 8, 40), glow(0x3affd0, 0.25)); g.add(t2);
    } else if (e.kind === 'pickup') {
      const c = e.power === 'twin' ? 0x4aff8a : e.power === 'shield' ? 0x4ac8ff : 0xffaa3a; const m = new THREE.Mesh(new THREE.OctahedronGeometry(0.6, 0), new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: 1.2, metalness: 0.3, roughness: 0.3 })); g.add(m); const h = new THREE.Mesh(new THREE.SphereGeometry(1.0, 16, 10), glow(c, 0.18)); g.add(h);
    } else if (e.kind === 'bossCore') {
      const hullB = new THREE.Mesh(new THREE.CylinderGeometry(5, 8, 3, 8), hull); hullB.rotation.x = Math.PI / 2; hullB.scale.set(1.4, 1, 0.6); g.add(hullB);
      const deck = new THREE.Mesh(new THREE.BoxGeometry(16, 0.8, 5), std(0x2a2e38, { metalness: 0.8 })); deck.position.set(0, -1.2, 0); g.add(deck);
      for (let i = 0; i < 6; i++) { const l = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.2, 0.1), glow(0xff5a3a)); l.position.set(-6 + i * 2.4, -1.2, 2.55); g.add(l); }
      const core = new THREE.Mesh(new THREE.IcosahedronGeometry(1.5, 1), new THREE.MeshStandardMaterial({ color: 0xff3a6a, emissive: 0xff2a5a, emissiveIntensity: 1.5 })); core.position.z = 2.2; g.add(core); g.userData.core = core;
      const sh = new THREE.Mesh(new THREE.SphereGeometry(2.6, 24, 16), glow(0x5ab0ff, 0.35)); sh.position.z = 2.2; g.add(sh); g.userData.shield = sh;
    } else if (e.kind === 'bossTurret') {
      const pod = new THREE.Mesh(new THREE.SphereGeometry(1.1, 14, 10), hull); g.add(pod); for (const s of [-1, 1]) { const b = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 1.8, 8), paint); b.rotation.x = Math.PI / 2; b.position.set(s * 0.35, 0, 1.0); g.add(b); }
      const eye = new THREE.Mesh(new THREE.SphereGeometry(0.3, 10, 8), glow(0xff3a3a)); eye.position.set(0, 0.5, 0.8); g.add(eye);
    }
    return g;
  }
  burst(x, y, z, n, color, speed = 12, size = 1, life = 0.8) {
    const c = new THREE.Color(color);
    for (let i = 0; i < n; i++) { const p = this.parts[this.pi = (this.pi + 1) % this.pN]; const d = new THREE.Vector3(rnd() - 0.5, rnd() - 0.5, rnd() - 0.5).normalize().multiplyScalar(speed * (0.3 + rnd() * 0.7)); p.x = x; p.y = y; p.z = z; p.vx = d.x; p.vy = d.y; p.vz = d.z; p.life = p.max = life * (0.5 + rnd() * 0.7); p.c.copy(c).offsetHSL((rnd() - 0.5) * 0.05, 0, (rnd() - 0.5) * 0.2); p.s = size * (0.6 + rnd() * 0.8); }
  }
  explode(x, y, z, r = 1) {
    this.burst(x, y, z, Math.round(40 + r * 30), 0xffaa44, 10 + r * 6, 1.4 * r, 0.9); this.burst(x, y, z, Math.round(20 + r * 10), 0xffffff, 6, 0.9 * r, 0.4); this.burst(x, y, z, 15, 0x887766, 8 + r * 4, 0.5, 1.4);
    const f = new THREE.Sprite(new THREE.SpriteMaterial({ map: dot, color: 0xffd0a0, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false })); f.position.set(x, y, z); f.scale.setScalar(r * 6); this.game.scene.add(f); this.flashes.push({ m: f, t: 0, r });
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.8, 1, 32), glow(0xffc080, 0.8)); ring.position.set(x, y, z); ring.lookAt(this.game.camera.position); this.game.scene.add(ring); this.rings.push({ m: ring, t: 0, r });
    this.flashL.position.set(x, y, z); this.flashL.intensity = 40 * r;
  }
  update(dt, run, look) {
    this.t += dt; const p = run.p, sc = this.game.scene;
    // ship: bank with sideways speed, pitch with vertical, barrel roll spin, engines flare with boost, shield flash on hit
    const s = this.ship; s.position.set(p.x, p.y, 0); const roll = p.roll > 0 ? p.rollDir * (1 - p.roll / 0.55) * Math.PI * 2 : 0;
    s.rotation.set(p.vy * 0.03, -p.vx * 0.02, -p.vx * 0.05 - roll, 'YXZ');
    const fl = 0.8 + (p.speed / run.cruise - 1) * 1.5 + Math.sin(this.t * 40) * 0.08; for (const f of s.userData.flames) f.scale.set(1, Math.max(0.4, fl), 1);
    this.shieldBubble.material.opacity = p.hitT > 0 ? p.hitT * 1.4 : p.roll > 0 ? 0.15 : 0; s.visible = !(run.over && !run.won);
    // reticle squares ahead of the nose, following the ship's aim
    this.ret[0].position.set(p.x + p.vx * 0.05, p.y + p.vy * 0.05, -16); this.ret[1].position.set(p.x + p.vx * 0.1, p.y + p.vy * 0.1, -32);
    for (const r of this.ret) { r.lookAt(this.game.camera.position); r.visible = !run.over; r.material.color.set(p.locking ? 0xff5a5a : 0x7aff9a); }
    // streaks stretch with speed
    const pos = this.streakL.geometry.attributes.position, len = p.speed * 0.06;
    for (let i = 0; i < this.streakN; i++) { const q = this.streaks[i]; q[2] += p.speed * dt * 1.4; if (q[2] > 10) { q[0] = (rnd() - 0.5) * 70; q[1] = (rnd() - 0.5) * 40; q[2] = -220; } if (Math.abs(q[0]) < 3 && Math.abs(q[1]) < 3) q[0] += 6; pos.setXYZ(i * 2, q[0], q[1], q[2]); pos.setXYZ(i * 2 + 1, q[0], q[1], q[2] - len); }
    pos.needsUpdate = true; this.streakL.material.opacity = 0.2 + Math.min(0.6, (p.speed - run.cruise * 0.5) / run.cruise * 0.4);
    // planet drifts with distance flown
    this.planet.position.z = -980 + Math.min(300, run.d * 0.05); this.planetMesh.rotation.y += dt * 0.01; this.sky.rotation.y = run.d * 0.00002;
    // entities
    const seen = new Set();
    for (const e of run.ents) {
      let m = this.meshes.get(e.id); if (!m) { m = this._enemyMesh(e); sc.add(m); this.meshes.set(e.id, m); m.userData.flash = 0; }
      seen.add(e.id); m.position.set(e.x, e.y, e.z);
      if (e.kind === 'rock') { m.rotation.x += e.spin[0] * dt * 1.5; m.rotation.y += e.spin[1] * dt * 1.5; }
      else if (e.kind === 'ring' || e.kind === 'pickup') { m.rotation.z += dt * (e.kind === 'ring' ? 0.6 : 2); m.rotation.y += e.kind === 'pickup' ? dt * 2 : 0; }
      else if (e.kind === 'drone') { m.rotation.x += dt * 2; m.rotation.y += dt * 3; if (m.userData.pulse) m.userData.pulse.material.opacity = 0.5 + 0.5 * Math.sin(this.t * 10 + e.id); }
      else if (e.kind === 'fighter' || e.kind === 'bomber') { const dx = p.x - e.x, dz = -e.z; m.rotation.set(0, Math.atan2(dx, dz) * 0.5, Math.sin(e.t * 2 + e.id) * 0.3); }
      else if (e.kind === 'turret' && m.userData.barrel) m.lookAt(p.x, p.y, 0);
      else if (e.kind === 'bossCore') { m.userData.shield.visible = !!e.shielded; m.userData.shield.material.opacity = 0.25 + 0.1 * Math.sin(this.t * 6); m.userData.core.rotation.y += dt * 2; m.userData.core.material.emissiveIntensity = e.shielded ? 0.6 : 1.5 + Math.sin(this.t * 12) * 0.8; }
      m.userData.flash = Math.max(0, m.userData.flash - dt * 6); m.traverse((o) => { if (o.isMesh && o.material.emissive && o.material.userData.base === undefined) o.material.userData.base = o.material.emissiveIntensity; if (o.isMesh && o.material.emissive) o.material.emissiveIntensity = o.material.userData.base + m.userData.flash * 3; });
    }
    for (const [id, m] of this.meshes) if (!seen.has(id)) { sc.remove(m); this.meshes.delete(id); }
    // lasers, shots, missiles
    const M = this._m, q = this._q, v = this._v, S = this._s;
    run.shots.forEach((sh, i) => { if (i >= 80) return; v.set(sh.x, sh.y, sh.z); M.compose(v, q.identity(), S); this.lasers.setMatrixAt(i, M); }); this.lasers.count = Math.min(80, run.shots.length); this.lasers.instanceMatrix.needsUpdate = true;
    run.bullets.forEach((b, i) => { if (i >= 200) return; const k = 1 + 0.25 * Math.sin(this.t * 30 + i); v.set(b.x, b.y, b.z); S.set(k, k, k); M.compose(v, q.identity(), S); this.bullets.setMatrixAt(i, M); this.bulletCores.setMatrixAt(i, M); }); S.set(1, 1, 1);
    this.bullets.count = this.bulletCores.count = Math.min(200, run.bullets.length); this.bullets.instanceMatrix.needsUpdate = true; this.bulletCores.instanceMatrix.needsUpdate = true;
    run.missiles.forEach((mm, i) => { if (i >= 16) return; v.set(mm.x, mm.y, mm.z); const d = new THREE.Vector3(mm.vx, mm.vy, mm.vz).normalize(); q.setFromUnitVectors(new THREE.Vector3(0, 0, -1), d); M.compose(v, q, S); this.missileM.setMatrixAt(i, M); if (rnd() < 0.8) this.burst(mm.x, mm.y, mm.z, 1, 0xffaa66, 1, 0.6, 0.5); }); this.missileM.count = Math.min(16, run.missiles.length); this.missileM.instanceMatrix.needsUpdate = true;
    // engine sparks streaming behind
    if (s.visible && rnd() < 0.7) for (const sx of [-0.42, 0.42]) { const pp = this.parts[this.pi = (this.pi + 1) % this.pN]; pp.x = p.x + sx; pp.y = p.y - 0.05; pp.z = 2.2; pp.vx = (rnd() - 0.5); pp.vy = (rnd() - 0.5); pp.vz = 14 + p.speed * 0.3; pp.life = pp.max = 0.25; pp.c.set(0x66ccff); pp.s = 0.5; }
    // particles
    for (let i = 0; i < this.pN; i++) { const pp = this.parts[i]; if (pp.life > 0) { pp.life -= dt; pp.x += pp.vx * dt; pp.y += pp.vy * dt; pp.z += pp.vz * dt + (pp.c.r > 0.5 && pp.max > 0.6 ? p.speed * dt * 0.3 : 0); pp.vx *= 0.97; pp.vy *= 0.97; pp.vz *= 0.97; } const a = Math.max(0, pp.life / pp.max); this.pPos[i * 3] = pp.x; this.pPos[i * 3 + 1] = pp.life > 0 ? pp.y : -999; this.pPos[i * 3 + 2] = pp.z; this.pCol[i * 3] = pp.c.r * a; this.pCol[i * 3 + 1] = pp.c.g * a; this.pCol[i * 3 + 2] = pp.c.b * a; this.pSize[i] = pp.s * (0.5 + a); }
    const pg = this.points.geometry; pg.attributes.position.needsUpdate = true; pg.attributes.color.needsUpdate = true; pg.attributes.size.needsUpdate = true;
    for (const f of this.flashes) { f.t += dt; f.m.material.opacity = Math.max(0, 1 - f.t * 4); f.m.scale.setScalar(f.r * 6 * (1 + f.t * 3)); }
    for (const f of this.flashes.filter((f) => f.t > 0.3)) sc.remove(f.m); this.flashes = this.flashes.filter((f) => f.t <= 0.3);
    for (const r of this.rings) { r.t += dt; r.m.scale.setScalar(1 + r.t * 14 * r.r); r.m.material.opacity = Math.max(0, 0.8 - r.t * 2); r.m.position.z += p.speed * dt * 0.5; }
    for (const r of this.rings.filter((r) => r.t > 0.4)) sc.remove(r.m); this.rings = this.rings.filter((r) => r.t <= 0.4);
    this.flashL.intensity *= Math.pow(0.02, dt);
    // lock-on brackets
    this.lockMarks.forEach((mk, i) => { const e = p.lock[i]; mk.visible = !!(e && e.alive); if (mk.visible) { mk.position.set(e.x, e.y, e.z); mk.lookAt(this.game.camera.position); mk.rotateZ(Math.PI / 4 + this.t * 3); const k = e.r * 0.9 + 0.3 * Math.sin(this.t * 12); mk.scale.setScalar(k); } });
    void look;
  }
  hitFlash(id) { const m = this.meshes.get(id); if (m) m.userData.flash = 1; }
}
