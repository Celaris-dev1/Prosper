import * as THREE from 'three';

export const ARENA = 30; // half-size of the square arena

// Floor, walls, cover pillars, lights, fog and a starry dome. Returns colliders for the game to use.
export class ArenaWorld {
  constructor(scene) {
    this.scene = scene;
    this.colliders = []; // {x, z, r}: round obstacles (pillars); walls are handled by clamping to ARENA
    scene.background = new THREE.Color(0x05060f);
    scene.fog = new THREE.Fog(0x05060f, 28, 85);

    scene.add(new THREE.HemisphereLight(0x6f8cff, 0x140a24, 0.85));
    const sun = new THREE.DirectionalLight(0xbfd4ff, 1.6);
    sun.position.set(18, 34, 12);
    sun.castShadow = true;
    sun.shadow.mapSize.set(1024, 1024);
    Object.assign(sun.shadow.camera, { left: -38, right: 38, top: 38, bottom: -38, near: 1, far: 90 });
    scene.add(sun);

    const floorTex = this._gridTexture();
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(ARENA * 2, ARENA * 2),
      new THREE.MeshStandardMaterial({ map: floorTex, roughness: 0.55, metalness: 0.35, color: 0x9fb4ff }));
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    scene.add(floor);

    const wallMat = new THREE.MeshStandardMaterial({ color: 0x1a2350, emissive: 0x0b1f66, emissiveIntensity: 0.8, roughness: 0.4, metalness: 0.6 });
    const trim = new THREE.MeshBasicMaterial({ color: 0x35e0ff });
    for (const [x, z, w, d] of [[0, -ARENA, ARENA * 2 + 2, 1], [0, ARENA, ARENA * 2 + 2, 1], [-ARENA, 0, 1, ARENA * 2], [ARENA, 0, 1, ARENA * 2]]) {
      const wall = new THREE.Mesh(new THREE.BoxGeometry(w, 3, d), wallMat);
      wall.position.set(x, 1.5, z); wall.castShadow = wall.receiveShadow = true; scene.add(wall);
      const strip = new THREE.Mesh(new THREE.BoxGeometry(w + 0.02, 0.12, d + 0.02), trim);
      strip.position.set(x, 3.05, z); scene.add(strip);
    }

    const pillarMat = new THREE.MeshStandardMaterial({ color: 0x2a3a78, emissive: 0x152a88, emissiveIntensity: 0.6, roughness: 0.35, metalness: 0.7 });
    const ring = new THREE.MeshBasicMaterial({ color: 0xff3fa4 });
    for (const [x, z] of [[-12, -10], [12, -10], [-12, 10], [12, 10], [0, 0], [0, -20], [0, 20], [-22, 0], [22, 0]]) {
      const p = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 1.9, 5, 20), pillarMat);
      p.position.set(x, 2.5, z); p.castShadow = p.receiveShadow = true; scene.add(p);
      const glow = new THREE.Mesh(new THREE.TorusGeometry(1.75, 0.07, 8, 32), ring);
      glow.rotation.x = Math.PI / 2; glow.position.set(x, 4.6, z); scene.add(glow);
      this.colliders.push({ x, z, r: 2.0 });
    }

    const stars = new Float32Array(900);
    for (let i = 0; i < stars.length; i += 3) {
      const a = Math.random() * Math.PI * 2, e = Math.random() * 1.2 + 0.1, rr = 120;
      stars[i] = Math.cos(a) * Math.cos(e) * rr; stars[i + 1] = Math.sin(e) * rr; stars[i + 2] = Math.sin(a) * Math.cos(e) * rr;
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(stars, 3));
    scene.add(new THREE.Points(g, new THREE.PointsMaterial({ color: 0xffffff, size: 0.9, fog: false })));
  }

  _gridTexture() {
    const c = document.createElement('canvas'); c.width = c.height = 256;
    const x = c.getContext('2d');
    x.fillStyle = '#0c1233'; x.fillRect(0, 0, 256, 256);
    x.strokeStyle = '#2b4dff'; x.lineWidth = 3; x.strokeRect(0, 0, 256, 256);
    x.strokeStyle = '#16267a'; x.lineWidth = 1;
    for (let i = 64; i < 256; i += 64) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, 256); x.moveTo(0, i); x.lineTo(256, i); x.stroke(); }
    const t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(ARENA / 4, ARENA / 4); t.anisotropy = 4;
    return t;
  }

  // push a circle out of pillars and back inside the walls
  resolve(pos, radius) {
    const lim = ARENA - 1.2 - radius;
    pos.x = Math.max(-lim, Math.min(lim, pos.x)); pos.z = Math.max(-lim, Math.min(lim, pos.z));
    for (const c of this.colliders) {
      const dx = pos.x - c.x, dz = pos.z - c.z, d = Math.hypot(dx, dz), min = c.r + radius;
      if (d < min && d > 1e-4) { pos.x = c.x + (dx / d) * min; pos.z = c.z + (dz / d) * min; }
    }
  }
}
