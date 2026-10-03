// Pirates: fast raiders that hunt a loaded freighter. They chase, turn to face, fire lasers, and drop a bounty when shot down.
import * as THREE from 'three';

export class Pirates {
  constructor(game, { hp = 3, damage = 6 } = {}) { this.game = game; this.list = []; this.shots = []; this.hp = hp; this.damage = damage; this.events = []; this.t = 0; }
  clear() { for (const e of this.list) this.game.scene.remove(e.group); for (const s of this.shots) this.game.scene.remove(s.mesh); this.list.length = 0; this.shots.length = 0; }
  /** opts: { hp, scale, bounty, name } for a special pirate (a boss); the defaults are an ordinary raider. */
  spawn(ship, n = 1, opts = {}) {
    for (let i = 0; i < n; i++) {
      const a = ship.heading + (Math.random() - 0.5) * 2.2, d = 130 + Math.random() * 40;
      const group = new THREE.Group(); group.name = 'pirate'; group.userData.body = true;
      const body = this.game.assets.model(['craft_speederA', 'craft_speederB', 'craft_speederC', 'craft_speederD'][Math.floor(Math.random() * 4)], { length: 6 * (opts.scale || 1) }); group.add(body);
      const glow = new THREE.PointLight(0xff3a3a, 6, 18); glow.position.y = 1.5; group.add(glow);
      group.position.set(ship.pos.x + Math.sin(a) * d, 0, ship.pos.z + Math.cos(a) * d); this.game.scene.add(group);
      this.list.push({ group, pos: group.position, heading: a + Math.PI, hp: opts.hp || this.hp, speed: 0, cool: 1.5 + Math.random(), flash: 0, bounty: opts.bounty || 60, name: opts.name || '' });
    }
  }
  update(dt, ship) {
    this.t += dt;
    for (let i = this.list.length - 1; i >= 0; i--) {
      const e = this.list[i], dx = ship.pos.x - e.pos.x, dz = ship.pos.z - e.pos.z, d = Math.hypot(dx, dz) || 1;
      const want = Math.atan2(dx, dz); let dh = want - e.heading; while (dh > Math.PI) dh -= 2 * Math.PI; while (dh < -Math.PI) dh += 2 * Math.PI;
      e.heading += Math.max(-1.7 * dt, Math.min(1.7 * dt, dh));
      const sp = d > 30 ? 44 : 30; e.speed += (sp - e.speed) * Math.min(1, dt * 2);
      e.pos.x += Math.sin(e.heading) * e.speed * dt; e.pos.z += Math.cos(e.heading) * e.speed * dt; e.group.rotation.y = e.heading;
      e.cool -= dt; e.flash = Math.max(0, e.flash - dt);
      if (e.cool <= 0 && d < 55 && Math.abs(dh) < 0.25) {
        e.cool = 1.7 + Math.random() * 0.8;
        const mesh = new THREE.Mesh(new THREE.CapsuleGeometry(0.2, 1.4, 4, 6).rotateX(Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xff5a5a }));
        mesh.position.copy(e.pos); const dir = new THREE.Vector3(Math.sin(e.heading), 0, Math.cos(e.heading)); mesh.lookAt(mesh.position.clone().add(dir)); this.game.scene.add(mesh); this.shots.push({ mesh, dir, life: 1.6 }); this.events.push('laser');
      }
      if (d > 300) { this.game.scene.remove(e.group); this.list.splice(i, 1); }
    }
    for (let i = this.shots.length - 1; i >= 0; i--) {
      const s = this.shots[i]; s.mesh.position.addScaledVector(s.dir, 80 * dt); s.life -= dt;
      if ((s.mesh.position.x - ship.pos.x) ** 2 + (s.mesh.position.z - ship.pos.z) ** 2 < 6) { ship.hurt(this.damage); s.life = 0; }
      if (s.life <= 0) { this.game.scene.remove(s.mesh); this.shots.splice(i, 1); }
    }
    // the player's bolts against the pirates
    for (let bi = ship.bolts.length - 1; bi >= 0; bi--) {
      const b = ship.bolts[bi];
      for (let ei = this.list.length - 1; ei >= 0; ei--) {
        const e = this.list[ei];
        if ((b.mesh.position.x - e.pos.x) ** 2 + (b.mesh.position.z - e.pos.z) ** 2 < 12) {
          this.game.scene.remove(b.mesh); ship.bolts.splice(bi, 1); e.hp--; e.flash = 0.12;
          if (e.hp <= 0) { this.events.push(['down', e.pos.clone(), e.bounty]); this.game.scene.remove(e.group); this.list.splice(ei, 1); }
          else this.events.push('hit');
          break;
        }
      }
    }
  }
}
