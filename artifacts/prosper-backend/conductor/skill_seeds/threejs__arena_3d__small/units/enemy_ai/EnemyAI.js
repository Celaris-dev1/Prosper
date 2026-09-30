import * as THREE from 'three';

const geo = new THREE.OctahedronGeometry(0.9, 0);
const eyeGeo = new THREE.SphereGeometry(0.22, 10, 10);

// Hovering drones that home in on the player. Wave n spawns n + 2 of them on the arena edge.
export class EnemyAI {
  constructor(scene, world) { this.scene = scene; this.world = world; this.list = []; this.wave = 0; this.t = 0; }

  clear() { for (const e of this.list) this.scene.remove(e.group); this.list.length = 0; this.wave = 0; }

  spawnWave() {
    this.wave++;
    const n = this.wave + 2;
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2 + Math.random() * 0.4;
      const mat = new THREE.MeshStandardMaterial({ color: 0xff3a5c, emissive: 0x7a0a25, emissiveIntensity: 0.9, roughness: 0.35, metalness: 0.5, flatShading: true });
      const group = new THREE.Group(); group.name = 'drone'; group.userData.body = true;
      const core = new THREE.Mesh(geo, mat); core.castShadow = true;
      const eye = new THREE.Mesh(eyeGeo, new THREE.MeshBasicMaterial({ color: 0xffe14a })); eye.position.z = 0.75;
      group.add(core, eye);
      group.position.set(Math.cos(a) * 26, 1.6, Math.sin(a) * 26);
      this.scene.add(group);
      this.list.push({ group, core, hp: 2 + Math.floor(this.wave / 3), speed: 3.2 + this.wave * 0.25 + Math.random() * 0.8, flash: 0 });
    }
  }

  update(dt, player) {
    this.t += dt;
    for (const e of this.list) {
      const g = e.group, p = g.position;
      const dx = player.position.x - p.x, dz = player.position.z - p.z, d = Math.hypot(dx, dz) || 1;
      p.x += (dx / d) * e.speed * dt; p.z += (dz / d) * e.speed * dt;
      p.y = 1.6 + Math.sin(this.t * 2.4 + p.x) * 0.3;
      this.world.resolve(p, 0.8); p.y = 1.6 + Math.sin(this.t * 2.4 + p.x) * 0.3;
      g.rotation.y = Math.atan2(dx, dz); e.core.rotation.x += dt * 2; e.core.rotation.z += dt * 1.3;
      if (e.flash > 0) { e.flash -= dt; e.core.material.emissiveIntensity = 3; } else e.core.material.emissiveIntensity = 0.9;
      if (d < 1.7 && player.position.y < 2.2) player.hurt(12);
    }
  }

  // returns the number of drones destroyed this call
  hit(bolts, scene) {
    let killed = 0;
    for (let bi = bolts.length - 1; bi >= 0; bi--) {
      const b = bolts[bi];
      for (let ei = this.list.length - 1; ei >= 0; ei--) {
        const e = this.list[ei];
        if (b.mesh.position.distanceTo(e.group.position) < 1.25) {
          scene.remove(b.mesh); bolts.splice(bi, 1); e.hp--; e.flash = 0.1;
          if (e.hp <= 0) { scene.remove(e.group); this.list.splice(ei, 1); killed++; }
          break;
        }
      }
    }
    return killed;
  }
}
