import { castInto } from '../runtime/Cast.js';
import * as THREE from 'three';
import { buildMech } from '../player_controller/PlayerController.js';

function nameTag(text) {
  const c = document.createElement('canvas'); c.width = 256; c.height = 64;
  const x = c.getContext('2d'); x.font = 'bold 34px Segoe UI, sans-serif'; x.textAlign = 'center';
  x.shadowColor = '#ff2e9a'; x.shadowBlur = 12; x.fillStyle = '#fff'; x.fillText(text.slice(0, 14), 128, 44);
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false }));
  s.scale.set(3.2, 0.8, 1); s.position.y = 3.6; return s;
}

// Other players in the room: ghost mechs that glide to the server's position.
export class RemotePlayers {
  constructor(scene) { this.scene = scene; this.ghosts = new Map(); }

  update(dt, remotes, visible) {
    for (const [id, r] of remotes) {
      let g = this.ghosts.get(id);
      if (!g) {
        const group = new THREE.Group(); group.name = 'remote_' + r.name; group.userData.body = true;
        const rig = castInto('mech', buildMech()); rig.scale.setScalar(1.35); group.add(rig);
        const ring = new THREE.Mesh(new THREE.RingGeometry(0.8, 0.95, 40), new THREE.MeshBasicMaterial({ color: 0xff2e9a, side: THREE.DoubleSide }));
        ring.rotation.x = -Math.PI / 2; ring.position.y = 0.03; group.add(ring);
        group.add(nameTag(r.name));
        group.position.set(r.x, 0, r.z); this.scene.add(group);
        g = { group, rig, walk: 0 }; this.ghosts.set(id, g);
      }
      const dx = (r.tx ?? r.x) - g.group.position.x, dz = (r.tz ?? r.z) - g.group.position.z, d = Math.hypot(dx, dz);
      g.group.position.x += dx * Math.min(1, dt * 10); g.group.position.z += dz * Math.min(1, dt * 10);
      if (d > 0.05) g.group.rotation.y += (((Math.atan2(dx, dz) - g.group.rotation.y + Math.PI * 3) % (Math.PI * 2)) - Math.PI) * Math.min(1, dt * 12);
      g.walk += dt * (d > 0.05 ? 11 : 2);
      for (const leg of g.rig.userData.legs) leg.rotation.x = (d > 0.05 ? Math.sin(g.walk) * 0.55 : 0) * leg.userData.side;
      g.rig.position.y = 0.08 + Math.sin(g.walk * 0.3) * 0.04;
      g.group.visible = visible;
    }
    for (const [id, g] of this.ghosts) if (!remotes.has(id)) { this.scene.remove(g.group); this.ghosts.delete(id); }
  }

  clear() { for (const g of this.ghosts.values()) this.scene.remove(g.group); this.ghosts.clear(); }
}
