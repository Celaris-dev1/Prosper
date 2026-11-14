import { castInto } from '../runtime/Cast.js';
import * as THREE from 'three';
import { glowSprite, glowTexture } from '../fx_system/Effects.js';

const SPEED = 9, JUMP = 8.5, GRAVITY = 24, FIRE_COOLDOWN = 0.2, BOLT_SPEED = 42;

const steel = new THREE.MeshStandardMaterial({ color: 0x9aa7bd, metalness: 0.7, roughness: 0.34, envMapIntensity: 0.8 });
const dark = new THREE.MeshStandardMaterial({ color: 0x141a2a, metalness: 0.7, roughness: 0.45 });
const accent = new THREE.MeshStandardMaterial({ color: 0x27e6ff, emissive: 0x27e6ff, emissiveIntensity: 0.9, roughness: 0.3 });
const visorMat = new THREE.MeshStandardMaterial({ color: 0x06121c, emissive: 0x27e6ff, emissiveIntensity: 0.8, metalness: 1, roughness: 0.08 });

function part(geo, mat, x, y, z) { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = true; return m; }

// Hover-mech: steel torso, visor head, shoulder pods, a gun arm, a glowing core and thrusters.
export function buildMech() {
  const rig = new THREE.Group();
  rig.add(part(new THREE.CapsuleGeometry(0.42, 0.55, 6, 14), steel, 0, 1.15, 0));            // torso
  rig.add(part(new THREE.BoxGeometry(0.62, 0.3, 0.42), dark, 0, 0.72, 0));                   // hips
  const chest = part(new THREE.BoxGeometry(0.5, 0.26, 0.12), accent, 0, 1.3, 0.38); rig.add(chest);   // chest light
  const head = part(new THREE.SphereGeometry(0.3, 20, 16), steel, 0, 1.78, 0); rig.add(head);
  rig.add(part(new THREE.BoxGeometry(0.42, 0.14, 0.2), visorMat, 0, 1.8, 0.23));               // visor
  for (const s of [-1, 1]) {
    rig.add(part(new THREE.SphereGeometry(0.22, 14, 12), steel, s * 0.62, 1.42, 0));           // shoulder pods
    rig.add(part(new THREE.TorusGeometry(0.23, 0.022, 8, 24), accent, s * 0.62, 1.42, 0));
    const leg = new THREE.Group(); leg.position.set(s * 0.22, 0.6, 0);
    leg.add(part(new THREE.CylinderGeometry(0.11, 0.09, 0.55, 10), dark, 0, -0.25, 0));
    leg.add(part(new THREE.BoxGeometry(0.2, 0.1, 0.34), steel, 0, -0.55, 0.06));
    leg.userData.side = s; rig.add(leg); (rig.userData.legs ||= []).push(leg);
  }
  const arm = new THREE.Group(); arm.position.set(0.66, 1.25, 0.1);
  arm.add(part(new THREE.BoxGeometry(0.16, 0.16, 0.5), dark, 0, 0, 0.25));                     // forearm
  arm.add(part(new THREE.BoxGeometry(0.18, 0.2, 0.75), steel, 0, 0, 0.45));                    // gun body
  const barrel = part(new THREE.CylinderGeometry(0.05, 0.05, 0.35, 8), accent, 0, 0, 0.98); barrel.rotation.x = Math.PI / 2; arm.add(barrel);   // barrel glow
  rig.add(arm); rig.userData.arm = arm;
  const pack = part(new THREE.BoxGeometry(0.5, 0.6, 0.26), dark, 0, 1.2, -0.42); rig.add(pack);
  for (const s of [-1, 1]) {
    const nozzle = part(new THREE.ConeGeometry(0.11, 0.3, 10), accent, s * 0.14, 0.82, -0.46); nozzle.rotation.x = Math.PI; rig.add(nozzle);
    const flame = glowSprite(0x27e6ff, 0.7); flame.position.set(s * 0.14, 0.58, -0.46); rig.add(flame); (rig.userData.flames ||= []).push(flame);
  }
  return rig;
}

// Third-person player: WASD relative to the camera, E jumps, Space/click fires an auto-aimed bolt.
export class PlayerController {
  constructor(scene, world, fx) {
    this.world = world; this.scene = scene; this.fx = fx;
    this.group = new THREE.Group(); this.group.name = 'player'; this.group.userData.body = true;
    this.rig = castInto('mech', buildMech()); this.rig.scale.setScalar(1.35); this.group.add(this.rig);
    const disc = new THREE.Mesh(new THREE.RingGeometry(0.8, 0.95, 40), new THREE.MeshBasicMaterial({ color: 0x27e6ff, side: THREE.DoubleSide, transparent: true, opacity: 0.85 }));
    disc.rotation.x = -Math.PI / 2; disc.position.y = 0.03; this.group.add(disc); this.disc = disc;
    const blob = new THREE.Mesh(new THREE.CircleGeometry(1.0, 24), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.45 }));
    blob.rotation.x = -Math.PI / 2; blob.position.y = 0.02; this.group.add(blob); this.blob = blob;
    this.group.visible = false;   // not in play until reset() (the menu shows an empty arena)
    scene.add(this.group);
    this.vy = 0; this.yaw = 0; this.cool = 0; this.bolts = []; this.t = 0; this.walk = 0; this.recoil = 0;
    this.intent = { x: 0, z: 0 };   // world-space move direction this frame: what online play sends to the server
    this.health = 100; this.hurtT = 0;
    this.events = [];             // 'fire' (for sound), read and cleared by the glue
    this.cooldown = FIRE_COOLDOWN; this.shots = 1; this.shieldLeft = 0;   // add-ons raise the fire rate, the barrels and a shield
    this.mods = new Map();        // add-on modifiers by name: { cooldown: multiplier, shots: extra barrels }, so two add-ons never overwrite each other
    this.boltMat = new THREE.MeshBasicMaterial({ color: 0xfff6c8 });
    this.boltGlow = new THREE.SpriteMaterial({ map: glowTexture(), color: 0xffc14a, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true });
    this.boltGeo = new THREE.CapsuleGeometry(0.09, 0.9, 4, 8).rotateX(Math.PI / 2);
  }

  reset() {
    this.group.visible = true; this.group.position.set(0, 0, 8); this.vy = 0; this.health = 100; this.hurtT = 0; this.cool = 0;
    for (const b of this.bolts) this.scene.remove(b.mesh); this.bolts.length = 0; this.mods.clear(); this.shieldLeft = 0;
  }

  get position() { return this.group.position; }
  setMod(name, m) { this.mods.set(name, m); }
  clearMod(name) { this.mods.delete(name); }
  effCooldown() { let c = this.cooldown; for (const m of this.mods.values()) if (m.cooldown) c *= m.cooldown; return Math.max(0.04, c); }
  effShots() { let n = this.shots; for (const m of this.mods.values()) if (m.shots) n += m.shots; return Math.min(5, n); }

  /** inp: { x, z } the move stick/keys (x right, z towards the camera), { jump, fire } held. */
  update(dt, cameraYaw, enemies, inp) {
    this.t += dt;
    let ix = inp.x, iz = inp.z;
    const len = Math.hypot(ix, iz), moving = len > 0;
    if (moving) {
      ix /= len; iz /= len;
      const s = Math.sin(cameraYaw), c = Math.cos(cameraYaw);
      const wx = ix * c + iz * s, wz = -ix * s + iz * c;       // input rotated by camera yaw
      this.group.position.x += wx * SPEED * dt; this.group.position.z += wz * SPEED * dt;
      this.yaw = Math.atan2(wx, wz);
      this.intent.x = wx; this.intent.z = wz;
    } else { this.intent.x = 0; this.intent.z = 0; }
    this.group.rotation.y += (((this.yaw - this.group.rotation.y + Math.PI * 3) % (Math.PI * 2)) - Math.PI) * Math.min(1, dt * 14);
    if (inp.jump && this.group.position.y <= 0.001) this.vy = JUMP;
    this.vy -= GRAVITY * dt; this.group.position.y = Math.max(0, this.group.position.y + this.vy * dt);
    if (this.group.position.y === 0 && this.vy < 0) this.vy = 0;
    this.world.resolve(this.group.position, 0.6);

    // animation: legs swing while moving, body leans into the run and hovers, thrusters flicker, gun recoils
    this.walk += dt * (moving ? 11 : 2);
    const swing = moving ? Math.sin(this.walk) * 0.55 : 0;
    for (const leg of this.rig.userData.legs) leg.rotation.x = swing * leg.userData.side;
    this.rig.rotation.x += ((moving ? 0.16 : 0) - this.rig.rotation.x) * Math.min(1, dt * 10);
    this.rig.position.y = 0.08 + Math.sin(this.t * 3) * 0.04 + Math.abs(Math.sin(this.walk)) * (moving ? 0.06 : 0);
    for (const f of this.rig.userData.flames) f.scale.setScalar(0.75 + Math.random() * 0.4 + (moving ? 0.35 : 0));
    this.recoil = Math.max(0, this.recoil - dt * 6); this.rig.userData.arm.position.z = 0.1 - this.recoil * 0.18;
    const air = this.group.position.y; this.blob.scale.setScalar(Math.max(0.4, 1 - air * 0.12)); this.blob.material.opacity = 0.45 * Math.max(0.2, 1 - air * 0.15);
    this.disc.rotation.z += dt * 2; this.disc.visible = this.hurtT <= 0 || Math.floor(this.t * 20) % 2 === 0;

    this.cool -= dt; this.hurtT -= dt; this.shieldLeft = Math.max(0, this.shieldLeft - dt);
    if (inp.fire && this.cool <= 0) { this.fire(enemies); this.cool = this.effCooldown(); }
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
    const n = Math.max(1, this.effShots() | 0);
    for (let i = 0; i < n; i++) {
      const d2 = i === 0 && n === 1 ? dir : dir.clone().applyAxisAngle(new THREE.Vector3(0, 1, 0), (i - (n - 1) / 2) * 0.22);
      const mesh = new THREE.Group();
      mesh.add(new THREE.Mesh(this.boltGeo, this.boltMat));
      const halo = new THREE.Sprite(this.boltGlow); halo.scale.setScalar(1.7); mesh.add(halo);
      const muzzle = this.group.position.clone().add(new THREE.Vector3(0, 1.3, 0)).addScaledVector(d2, 1.25).addScaledVector(new THREE.Vector3(d2.z, 0, -d2.x), -0.66);
      mesh.position.copy(muzzle); mesh.lookAt(muzzle.clone().add(d2));
      this.scene.add(mesh); this.bolts.push({ mesh, dir: d2, life: 1.3 });
      if (i === 0) this.fx.flash(muzzle, 0xffd27a, 2.4);
    }
    this.events.push('fire');
    this.recoil = 1;
  }

  hurt(n) { if (this.hurtT > 0) return false;
    if (this.shieldLeft > 0) { this.shieldLeft = 0; this.hurtT = 0.6; this.events.push('block'); return false; } this.health = Math.max(0, this.health - n); this.hurtT = 0.6; this.fx.shake(0.55); return true; }
}
