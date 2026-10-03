import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { glowSprite } from '../fx_system/Effects.js';

export const ARENA = 30; // half-size of the square arena

const CYAN = 0x27e6ff, MAGENTA = 0xff2e9a, AMBER = 0xffb02e;

// Sky, reflective floor, walls, towers, pillars, colored lights and drifting dust.
export class ArenaWorld {
  constructor(scene, renderer) {
    this.scene = scene;
    this.colliders = []; // {x, z, r}: round obstacles (pillars); walls are handled by clamping to ARENA
    this.animated = [];
    this.t = 0;

    // soft studio reflections so the metal reads as metal
    const pmrem = new THREE.PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environmentIntensity = 0.35;
    scene.fog = new THREE.FogExp2(0x140a2a, 0.014);

    this._sky(); this._lights(); this._floor(); this._walls(); this._pillars(); this._towers(); this._dust();
  }

  _sky() {
    const sky = new THREE.Mesh(new THREE.SphereGeometry(200, 32, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false, fog: false,
      uniforms: { top: { value: new THREE.Color(0x03030d) }, mid: { value: new THREE.Color(0x2a0f4f) }, low: { value: new THREE.Color(0x0d6b86) } },
      vertexShader: 'varying vec3 p; void main(){ p = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
      fragmentShader: 'varying vec3 p; uniform vec3 top, mid, low; void main(){ float h = clamp(p.y, -0.1, 1.0);'
        + ' vec3 c = mix(low, mid, smoothstep(-0.05, 0.28, h)); c = mix(c, top, smoothstep(0.25, 0.95, h)); gl_FragColor = vec4(c, 1.); }',
    }));
    this.scene.add(sky);

    const stars = new Float32Array(1500);
    for (let i = 0; i < stars.length; i += 3) {
      const a = Math.random() * Math.PI * 2, e = Math.random() * 1.1 + 0.12, r = 190;
      stars[i] = Math.cos(a) * Math.cos(e) * r; stars[i + 1] = Math.sin(e) * r; stars[i + 2] = Math.sin(a) * Math.cos(e) * r;
    }
    const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(stars, 3));
    this.scene.add(new THREE.Points(sg, new THREE.PointsMaterial({ color: 0xcfe0ff, size: 1.1, fog: false, sizeAttenuation: false })));

    // a big ringed planet hanging over the arena
    const pc = document.createElement('canvas'); pc.width = 256; pc.height = 128;
    const px = pc.getContext('2d'); const g = px.createLinearGradient(0, 0, 0, 128);
    g.addColorStop(0, '#ff7ab8'); g.addColorStop(0.35, '#b23cff'); g.addColorStop(0.7, '#3f2cff'); g.addColorStop(1, '#1b1070');
    px.fillStyle = g; px.fillRect(0, 0, 256, 128);
    px.globalAlpha = 0.18; for (let i = 0; i < 9; i++) { px.fillStyle = i % 2 ? '#fff' : '#000'; px.fillRect(0, i * 14 + 4, 256, 5); }
    const planet = new THREE.Mesh(new THREE.SphereGeometry(26, 40, 28), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(pc), fog: false }));
    planet.position.set(-70, 62, -120); this.scene.add(planet);
    const ring = new THREE.Mesh(new THREE.RingGeometry(36, 52, 64), new THREE.MeshBasicMaterial({ color: 0xff9ad8, side: THREE.DoubleSide, transparent: true, opacity: 0.45, fog: false }));
    ring.position.copy(planet.position); ring.rotation.x = Math.PI / 2.4; ring.rotation.y = 0.3; this.scene.add(ring);
    const moon = new THREE.Mesh(new THREE.SphereGeometry(7, 24, 18), new THREE.MeshBasicMaterial({ color: 0x9ef3ff, fog: false }));
    moon.position.set(95, 48, -80); this.scene.add(moon);
    moon.add(glowSprite(0x27e6ff, 34));
  }

  _lights() {
    const s = this.scene;
    s.add(new THREE.HemisphereLight(0x7f9bff, 0x24103f, 0.55));
    const sun = new THREE.DirectionalLight(0xffd9ff, 1.5);
    sun.position.set(-20, 32, 14); sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.04;
    Object.assign(sun.shadow.camera, { left: -38, right: 38, top: 38, bottom: -38, near: 1, far: 90 });
    s.add(sun);
    const rim = new THREE.DirectionalLight(0x27e6ff, 0.9); rim.position.set(24, 12, -18); s.add(rim);
  }

  _floor() {
    const c = document.createElement('canvas'); c.width = c.height = 512;
    const x = c.getContext('2d');
    const glow = document.createElement('canvas'); glow.width = glow.height = 512;
    const gx = glow.getContext('2d');
    x.fillStyle = '#0a0d1c'; x.fillRect(0, 0, 512, 512); gx.fillStyle = '#000'; gx.fillRect(0, 0, 512, 512);
    for (let i = 0; i <= 512; i += 64) {          // major lines
      gx.fillStyle = '#27e6ff';
      gx.fillRect(i - 2, 0, 4, 512); gx.fillRect(0, i - 2, 512, 4);
    }
    gx.fillStyle = '#0d5a6a'; for (let i = 32; i < 512; i += 64) { gx.fillRect(i - 1, 0, 2, 512); gx.fillRect(0, i - 1, 512, 2); }
    x.globalAlpha = 0.12; for (let i = 0; i < 400; i++) { x.fillStyle = Math.random() < 0.5 ? '#fff' : '#3a4a8a'; x.fillRect(Math.random() * 512, Math.random() * 512, 2, 2); }
    const map = new THREE.CanvasTexture(c), em = new THREE.CanvasTexture(glow);
    for (const t of [map, em]) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(ARENA / 8, ARENA / 8); t.anisotropy = 8; t.colorSpace = THREE.SRGBColorSpace; }
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(ARENA * 2, ARENA * 2),
      new THREE.MeshStandardMaterial({ map, emissiveMap: em, emissive: 0xffffff, emissiveIntensity: 0.4, metalness: 0.85, roughness: 0.32, envMapIntensity: 1.0 }));
    floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; this.scene.add(floor);
    // centre glyph
    for (const [r0, r1, col] of [[7, 7.25, MAGENTA], [11, 11.15, CYAN]]) {
      const ringMesh = new THREE.Mesh(new THREE.RingGeometry(r0, r1, 72), new THREE.MeshBasicMaterial({ color: col, side: THREE.DoubleSide }));
      ringMesh.rotation.x = -Math.PI / 2; ringMesh.position.y = 0.02; this.scene.add(ringMesh);
    }
  }

  _walls() {
    const panel = new THREE.MeshStandardMaterial({ color: 0x141a36, metalness: 0.85, roughness: 0.35, envMapIntensity: 1.1 });
    const strip = (col) => new THREE.MeshBasicMaterial({ color: col });
    // [centre x, centre z, size x, size z]; the two side walls run along z
    for (const [x, z, w, d] of [[0, -ARENA, ARENA * 2 + 2, 1.4], [0, ARENA, ARENA * 2 + 2, 1.4], [-ARENA, 0, 1.4, ARENA * 2], [ARENA, 0, 1.4, ARENA * 2]]) {
      const wall = new THREE.Mesh(new THREE.BoxGeometry(w, 4.2, d), panel);
      wall.position.set(x, 2.1, z); wall.castShadow = wall.receiveShadow = true; this.scene.add(wall);
      for (const [y, col, th] of [[4.25, CYAN, 0.14], [0.3, MAGENTA, 0.09], [2.3, 0x1aa7bd, 0.04]]) {
        const s = new THREE.Mesh(new THREE.BoxGeometry(w + 0.06, th, d + 0.06), strip(col));
        s.position.set(x, y, z); this.scene.add(s);
      }
      // light pylons on the inner face of the wall
      const alongX = w > d, len = alongX ? w : d;
      for (let i = 0; i < 6; i++) {
        const t = (i + 0.5) / 6 - 0.5, col = i % 2 ? AMBER : CYAN;
        const p = new THREE.Mesh(new THREE.BoxGeometry(0.4, 4.6, 0.4), strip(col));
        p.position.set(alongX ? x + t * (len - 8) : x + (x < 0 ? 1.05 : -1.05), 2.3, alongX ? z + (z < 0 ? 1.05 : -1.05) : z + t * (len - 8));
        this.scene.add(p);
        const h = glowSprite(col, 3.4); h.material.opacity = 0.55; h.position.copy(p.position); h.position.y = 3.2; this.scene.add(h);
      }
    }
  }

  _pillars() {
    const body = new THREE.MeshStandardMaterial({ color: 0x27305c, metalness: 0.8, roughness: 0.38, envMapIntensity: 1.1 });
    const cols = [MAGENTA, CYAN, AMBER];
    [[-12, -10], [12, -10], [-12, 10], [12, 10], [0, 0], [0, -20], [0, 20], [-22, 0], [22, 0]].forEach(([x, z], i) => {
      const col = cols[i % 3];
      const p = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.9, 5.4, 16), body);
      p.position.set(x, 2.7, z); p.castShadow = p.receiveShadow = true; this.scene.add(p);
      for (const y of [1.3, 3.0, 4.7]) {
        const r = new THREE.Mesh(new THREE.TorusGeometry(1.62 - (y - 1.3) * 0.05, 0.075, 8, 32), new THREE.MeshBasicMaterial({ color: col }));
        r.rotation.x = Math.PI / 2; r.position.set(x, y, z); this.scene.add(r);
      }
      const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.7, 0.9, 0.35, 16), new THREE.MeshBasicMaterial({ color: col }));
      cap.position.set(x, 5.55, z); this.scene.add(cap);
      const h = glowSprite(col, 7); h.position.set(x, 5.9, z); this.scene.add(h);
      this.animated.push({ obj: h, base: 7, phase: i });
      this.colliders.push({ x, z, r: 2.0 });
    });
  }

  _towers() {
    const body = new THREE.MeshStandardMaterial({ color: 0x1b2246, metalness: 0.9, roughness: 0.3, envMapIntensity: 1.2 });
    [[-ARENA, -ARENA, MAGENTA], [ARENA, -ARENA, CYAN], [-ARENA, ARENA, CYAN], [ARENA, ARENA, MAGENTA]].forEach(([x, z, col]) => {
      const t = new THREE.Mesh(new THREE.BoxGeometry(3.2, 11, 3.2), body); t.position.set(x, 5.5, z); t.castShadow = true; this.scene.add(t);
      const beacon = new THREE.Mesh(new THREE.OctahedronGeometry(0.9, 0), new THREE.MeshBasicMaterial({ color: col }));
      beacon.position.set(x, 12.2, z); this.scene.add(beacon);
      const light = new THREE.PointLight(col, 90, 34, 1.6); light.position.set(x * 0.85, 9, z * 0.85); this.scene.add(light);
      const h = glowSprite(col, 10); h.position.copy(beacon.position); this.scene.add(h);
      this.animated.push({ obj: beacon, spin: true, phase: 0 });
    });
  }

  _dust() {
    const n = 260, p = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { p[i * 3] = (Math.random() - 0.5) * ARENA * 2; p[i * 3 + 1] = Math.random() * 12 + 0.4; p[i * 3 + 2] = (Math.random() - 0.5) * ARENA * 2; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3));
    this.dust = new THREE.Points(g, new THREE.PointsMaterial({ color: 0x9fd8ff, size: 0.12, transparent: true, opacity: 0.55, depthWrite: false }));
    this.scene.add(this.dust);
  }

  update(dt) {
    this.t += dt;
    for (const a of this.animated) {
      if (a.spin) a.obj.rotation.y += dt * 1.6;
      else a.obj.scale.setScalar(a.base * (1 + 0.12 * Math.sin(this.t * 2.2 + a.phase)));
    }
    this.dust.rotation.y += dt * 0.01;
  }

  // push a circle out of pillars and back inside the walls
  resolve(pos, radius) {
    const lim = ARENA - 1.4 - radius;
    pos.x = Math.max(-lim, Math.min(lim, pos.x)); pos.z = Math.max(-lim, Math.min(lim, pos.z));
    for (const c of this.colliders) {
      const dx = pos.x - c.x, dz = pos.z - c.z, d = Math.hypot(dx, dz), min = c.r + radius;
      if (d < min && d > 1e-4) { pos.x = c.x + (dx / d) * min; pos.z = c.z + (dz / d) * min; }
    }
  }
}
