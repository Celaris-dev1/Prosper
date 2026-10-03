import * as THREE from 'three';

// Shared glow texture: a soft white dot used for halos, flashes and particles.
let _glow;
export function glowTexture() {
  if (_glow) return _glow;
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const x = c.getContext('2d'); const g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,.55)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = g; x.fillRect(0, 0, 64, 64);
  _glow = new THREE.CanvasTexture(c); _glow.colorSpace = THREE.SRGBColorSpace;
  return _glow;
}

export function glowSprite(color, size) {
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture(), color, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
  s.material.opacity = 0.75; s.scale.setScalar(size); return s;
}

// Particle bursts, shockwave rings, muzzle flashes and camera shake. Everything here is cosmetic.
export class Effects {
  constructor(scene) { this.scene = scene; this.items = []; this.shakeAmt = 0; }

  burst(pos, color = 0xff5a3c, count = 46, speed = 9) {
    const n = count, p = new Float32Array(n * 3), v = [];
    for (let i = 0; i < n; i++) {
      p[i * 3] = pos.x; p[i * 3 + 1] = pos.y; p[i * 3 + 2] = pos.z;
      const d = new THREE.Vector3(Math.random() - 0.5, Math.random() * 0.9 - 0.15, Math.random() - 0.5).normalize().multiplyScalar(speed * (0.35 + Math.random()));
      v.push(d);
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3));
    const m = new THREE.PointsMaterial({ map: glowTexture(), color, size: 0.9, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, sizeAttenuation: true });
    const pts = new THREE.Points(g, m); pts.frustumCulled = false; this.scene.add(pts);
    this.items.push({ life: 0.8, max: 0.8, kind: 'burst', obj: pts, v });
    this.ring(pos, color, 5.5);
  }

  ring(pos, color, radius = 4) {
    const m = new THREE.Mesh(new THREE.RingGeometry(0.6, 0.85, 40),
      new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false }));
    m.position.copy(pos); m.rotation.x = -Math.PI / 2; m.position.y = Math.max(0.08, pos.y * 0.2); this.scene.add(m);
    this.items.push({ life: 0.45, max: 0.45, kind: 'ring', obj: m, radius });
  }

  flash(pos, color = 0xfff0a0, size = 2.2) {
    const s = glowSprite(color, size); s.position.copy(pos); this.scene.add(s);
    this.items.push({ life: 0.09, max: 0.09, kind: 'flash', obj: s, size });
  }

  shake(amount) { this.shakeAmt = Math.min(1.2, this.shakeAmt + amount); }

  update(dt) {
    this.shakeAmt = Math.max(0, this.shakeAmt - dt * 2.6);
    for (let i = this.items.length - 1; i >= 0; i--) {
      const it = this.items[i]; it.life -= dt; const t = 1 - Math.max(0, it.life) / it.max;
      if (it.kind === 'burst') {
        const a = it.obj.geometry.attributes.position;
        for (let k = 0; k < it.v.length; k++) {
          it.v[k].y -= 14 * dt; a.setXYZ(k, a.getX(k) + it.v[k].x * dt, Math.max(0.05, a.getY(k) + it.v[k].y * dt), a.getZ(k) + it.v[k].z * dt);
        }
        a.needsUpdate = true; it.obj.material.opacity = 1 - t; it.obj.material.size = 0.9 * (1 - t * 0.6);
      } else if (it.kind === 'ring') {
        it.obj.scale.setScalar(1 + t * it.radius); it.obj.material.opacity = 0.9 * (1 - t);
      } else if (it.kind === 'flash') {
        it.obj.scale.setScalar(it.size * (1 + t)); it.obj.material.opacity = 1 - t;
      }
      if (it.life <= 0) {
        this.scene.remove(it.obj);
        if (it.obj.geometry) it.obj.geometry.dispose();
        if (it.obj.material) it.obj.material.dispose();
        this.items.splice(i, 1);
      }
    }
  }
}
