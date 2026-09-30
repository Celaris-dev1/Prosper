import * as THREE from 'three';

const SPEED = 9, JUMP = 8.5, GRAVITY = 24, FIRE_COOLDOWN = 0.22, BOLT_SPEED = 38;

// Third-person player: WASD relative to the camera, Space/click fires an auto-aimed bolt.
export class PlayerController {
  constructor(scene, world) {
    this.world = world; this.scene = scene;
    this.group = new THREE.Group(); this.group.name = 'player'; this.group.userData.body = true;
    const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.55, 0.9, 6, 16),
      new THREE.MeshStandardMaterial({ color: 0x35e0ff, emissive: 0x0a6a88, emissiveIntensity: 0.7, roughness: 0.3, metalness: 0.5 }));
    body.position.y = 1.0; body.castShadow = true;
    const visor = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.22, 0.3), new THREE.MeshBasicMaterial({ color: 0xffffff }));
    visor.position.set(0, 1.45, 0.45);
    const halo = new THREE.Mesh(new THREE.TorusGeometry(0.75, 0.04, 8, 32), new THREE.MeshBasicMaterial({ color: 0x35e0ff }));
    halo.rotation.x = Math.PI / 2; halo.position.y = 0.05;
    this.group.add(body, visor, halo);
    this.group.visible = false;   // not in play until reset() (the menu shows an empty arena)
    scene.add(this.group);
    this.vy = 0; this.yaw = 0; this.cool = 0; this.bolts = [];
    this.health = 100; this.hurtT = 0;
    this.keys = new Set(); this.wantFire = false;
    const down = (e) => { this.keys.add(e.code); if (e.code === 'Space') e.preventDefault(); };
    addEventListener('keydown', down); addEventListener('keyup', (e) => this.keys.delete(e.code));
    addEventListener('blur', () => this.keys.clear());
    addEventListener('mousedown', () => { this.wantFire = true; }); addEventListener('mouseup', () => { this.wantFire = false; });
    this.boltGeo = new THREE.SphereGeometry(0.22, 10, 10);
    this.boltMat = new THREE.MeshBasicMaterial({ color: 0xfff27a });
  }

  reset() {
    this.group.visible = true; this.group.position.set(0, 0, 8); this.vy = 0; this.health = 100; this.hurtT = 0; this.cool = 0;
    for (const b of this.bolts) this.scene.remove(b.mesh); this.bolts.length = 0;
  }

  get position() { return this.group.position; }

  update(dt, cameraYaw, enemies) {
    const k = this.keys;
    let ix = (k.has('KeyD') || k.has('ArrowRight') ? 1 : 0) - (k.has('KeyA') || k.has('ArrowLeft') ? 1 : 0);
    let iz = (k.has('KeyS') || k.has('ArrowDown') ? 1 : 0) - (k.has('KeyW') || k.has('ArrowUp') ? 1 : 0);
    const len = Math.hypot(ix, iz);
    if (len > 0) {
      ix /= len; iz /= len;
      const s = Math.sin(cameraYaw), c = Math.cos(cameraYaw);
      const wx = ix * c + iz * s, wz = -ix * s + iz * c;       // input rotated by camera yaw
      this.group.position.x += wx * SPEED * dt; this.group.position.z += wz * SPEED * dt;
      this.yaw = Math.atan2(wx, wz);
    }
    this.group.rotation.y += (((this.yaw - this.group.rotation.y + Math.PI * 3) % (Math.PI * 2)) - Math.PI) * Math.min(1, dt * 14);
    if (k.has('KeyE') && this.group.position.y <= 0.001) this.vy = JUMP;
    this.vy -= GRAVITY * dt; this.group.position.y = Math.max(0, this.group.position.y + this.vy * dt);
    if (this.group.position.y === 0 && this.vy < 0) this.vy = 0;
    this.world.resolve(this.group.position, 0.6);

    this.cool -= dt; this.hurtT -= dt;
    if ((k.has('Space') || this.wantFire) && this.cool <= 0) { this.fire(enemies); this.cool = FIRE_COOLDOWN; }
    for (let i = this.bolts.length - 1; i >= 0; i--) {
      const b = this.bolts[i]; b.mesh.position.addScaledVector(b.dir, BOLT_SPEED * dt); b.life -= dt;
      const p = b.mesh.position;
      if (b.life <= 0 || Math.abs(p.x) > 31 || Math.abs(p.z) > 31) { this.scene.remove(b.mesh); this.bolts.splice(i, 1); }
    }
  }

  fire(enemies) {
    let best = null, bd = 1e9;
    for (const e of enemies) { const d = e.group.position.distanceTo(this.group.position); if (d < bd) { bd = d; best = e; } }
    const dir = new THREE.Vector3(Math.sin(this.group.rotation.y), 0, Math.cos(this.group.rotation.y));
    if (best && bd < 40) { dir.copy(best.group.position).sub(this.group.position); dir.y = 0; dir.normalize(); this.yaw = Math.atan2(dir.x, dir.z); }
    const mesh = new THREE.Mesh(this.boltGeo, this.boltMat);
    mesh.position.copy(this.group.position).add(new THREE.Vector3(0, 1.2, 0)).addScaledVector(dir, 0.9);
    this.scene.add(mesh); this.bolts.push({ mesh, dir, life: 1.4 });
  }

  hurt(n) { if (this.hurtT > 0) return; this.health = Math.max(0, this.health - n); this.hurtT = 0.6; }
}
