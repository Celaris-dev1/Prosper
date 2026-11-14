import { castInto } from '../runtime/Cast.js';
import * as THREE from 'three';
import { glowSprite } from '../fx_system/Effects.js';

const shell = new THREE.MeshStandardMaterial({ color: 0x232838, metalness: 0.85, roughness: 0.32, flatShading: true, envMapIntensity: 1.3 });
const shellGeo = new THREE.IcosahedronGeometry(0.85, 0);
const coreGeo = new THREE.SphereGeometry(0.42, 16, 12);
const ringGeo = new THREE.TorusGeometry(1.15, 0.05, 8, 40);
const spikeGeo = new THREE.ConeGeometry(0.12, 0.55, 8);

function buildDrone(hot) {
  const group = new THREE.Group(); group.name = 'drone'; group.userData.body = true;
  const coreMat = new THREE.MeshStandardMaterial({ color: 0xff3a1c, emissive: 0xff3a1c, emissiveIntensity: 2.2, roughness: 0.3 });
  const accentMat = new THREE.MeshBasicMaterial({ color: hot ? 0xffb02e : 0xff2e9a });
  const body = new THREE.Mesh(shellGeo, shell); body.castShadow = true; group.add(body);
  const core = new THREE.Mesh(coreGeo, coreMat); group.add(core);
  const ring1 = new THREE.Mesh(ringGeo, accentMat), ring2 = new THREE.Mesh(ringGeo, accentMat);
  ring2.rotation.x = Math.PI / 2; group.add(ring1, ring2);
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * Math.PI * 2, sp = new THREE.Mesh(spikeGeo, shell);
    sp.position.set(Math.cos(a) * 0.95, 0, Math.sin(a) * 0.95); sp.rotation.z = -Math.cos(a) * Math.PI / 2; sp.rotation.x = Math.sin(a) * Math.PI / 2; group.add(sp);
  }
  const halo = glowSprite(0xff3a1c, 3.4); group.add(halo);
  const blob = new THREE.Mesh(new THREE.CircleGeometry(1.2, 20), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.4 }));
  blob.rotation.x = -Math.PI / 2; group.add(blob);
  return { group, body, core, coreMat, ring1, ring2, halo, blob };
}

// Hovering gyroscope drones that home in on the player. Wave n spawns n + 2 of them on the arena edge.
export class EnemyAI {
  constructor(scene, world, fx) { this.scene = scene; this.world = world; this.fx = fx; this.list = []; this.wave = 0; this.t = 0; this.speedMul = 1; this.hpAdd = 0; this.events = []; }

  clear() { for (const e of this.list) this.scene.remove(e.group); this.list.length = 0; this.wave = 0; }

  spawnWave() {
    this.wave++;
    const n = this.wave + 2;
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2 + Math.random() * 0.4;
      const d = castInto('drone', buildDrone(this.wave >= 3 && i % 2 === 0));
      d.group.position.set(Math.cos(a) * 26, 1.7, Math.sin(a) * 26);
      this.scene.add(d.group);
      this.fx.ring(d.group.position, 0xff2e9a, 3.2);        // spawn warning
      Object.assign(d, { hp: 2 + Math.floor(this.wave / 3) + this.hpAdd, speed: (3.2 + this.wave * 0.25 + Math.random() * 0.8) * this.speedMul, flash: 0 });
      this.list.push(d);
    }
  }

  update(dt, player) {
    this.t += dt;
    for (const e of this.list) {
      const g = e.group, p = g.position;
      const dx = player.position.x - p.x, dz = player.position.z - p.z, d = Math.hypot(dx, dz) || 1;
      p.x += (dx / d) * e.speed * dt; p.z += (dz / d) * e.speed * dt;
      this.world.resolve(p, 0.8); p.y = 1.7 + Math.sin(this.t * 2.4 + p.x) * 0.3;
      g.rotation.y = Math.atan2(dx, dz);
      e.body.rotation.x += dt * 0.7; e.ring1.rotation.y += dt * 2.6; e.ring2.rotation.z += dt * 2.1;
      e.blob.position.y = -p.y + 0.03; e.blob.scale.setScalar(Math.max(0.5, 1.15 - (p.y - 1.4) * 0.3));
      e.flash -= dt; e.coreMat.emissiveIntensity = e.flash > 0 ? 6 : 2.2 + Math.sin(this.t * 6 + p.x) * 0.5;
      e.halo.scale.setScalar(3.4 + Math.sin(this.t * 5 + p.z) * 0.4);
      if (d < 1.9 && player.position.y < 2.2) player.hurt(12);
    }
  }

  // returns the number of drones destroyed this call
  hit(bolts, scene) {
    let killed = 0;
    for (let bi = bolts.length - 1; bi >= 0; bi--) {
      const b = bolts[bi];
      for (let ei = this.list.length - 1; ei >= 0; ei--) {
        const e = this.list[ei];
        if (b.mesh.position.distanceTo(e.group.position) < 1.35) {
          this.fx.burst(b.mesh.position, 0xffd27a, 10, 5);
          scene.remove(b.mesh); bolts.splice(bi, 1); e.hp--; e.flash = 0.1;
          if (e.hp <= 0) {
            this.fx.burst(e.group.position, 0xff5a3c, 60, 10); this.fx.flash(e.group.position, 0xffa060, 6); this.fx.shake(0.35);
            scene.remove(e.group); this.list.splice(ei, 1); killed++; this.events.push(['kill', e.group.position.clone()]);
          }
          break;
        }
      }
    }
    return killed;
  }
}
