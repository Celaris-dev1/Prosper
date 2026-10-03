// Supply drops: a crate at every dawn, a beam to find it, a growing payout, gone at dusk if left.
import * as THREE from 'three';

const mix = (a, b) => { let h = (a * 374761393 + b * 668265263) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

/** Where and what the drop of day `day` (0-based) is: a point on a ring around the camp and a payout that grows with the day. */
export function dropFor(day, camp, seed = 5, minR = 10, maxR = 18) {
  const a = mix(seed, day * 2 + 1) * Math.PI * 2, r = minR + mix(seed, day * 2 + 2) * (maxR - minR);
  return { x: camp.x + Math.cos(a) * r, z: camp.z + Math.sin(a) * r, wood: 6 + 2 * day, stone: 3 + day };
}

export const addon = {
  id: 'supply_drops',
  needs: ['scene', 'me', 'camp', 'isPlaying', 'toast', 'play'],
  install(host, opts) {
    const scene = host.cap('scene'), me = host.cap('me'), camp = host.cap('camp'), seed = opts.seed ?? 5, minR = opts.minRadius || 10, maxR = opts.maxRadius || 18;
    let crate = null, day = 0, claimed = 0, expired = 0;
    const make = (d) => {
      const g = new THREE.Group(), box = new THREE.Mesh(new THREE.BoxGeometry(1.2, 1.2, 1.2), new THREE.MeshStandardMaterial({ color: 0xc9a14a })), beam = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.15, 30, 8, 1, true), new THREE.MeshBasicMaterial({ color: 0xfff3a0, transparent: true, opacity: 0.35, depthWrite: false }));
      box.position.y = 0.6; beam.position.y = 15; g.add(box, beam); g.position.set(d.x, 0, d.z); g.userData.box = box; scene.add(g); return g;
    };
    const remove = () => { if (crate) { scene.remove(crate.obj); crate = null; } };
    host.on('start', () => { remove(); day = 0; claimed = 0; expired = 0; });
    host.on('dawn', (n) => { remove(); day = n + 1; const d = dropFor(day, camp, seed, minR, maxR); crate = { ...d, obj: make(d) }; host.cap('toast')('SUPPLY DROP: follow the light'); host.cap('play')('powerup', { volume: 0.4 }); });
    host.on('dusk', () => { if (crate) { expired++; remove(); } });
    return {
      update(dt) {
        if (!crate) return; crate.obj.userData.box.rotation.y += dt;
        if (!host.cap('isPlaying')() || me.dead) return;
        if ((crate.x - me.pos.x) ** 2 + (crate.z - me.pos.z) ** 2 < 3.2) { me.wood += crate.wood; me.stone += crate.stone; claimed++; host.cap('toast')(`SUPPLIES: +${crate.wood} wood, +${crate.stone} stone`); host.cap('play')('pickup', { volume: 0.7 }); remove(); }
      },
      destroy() { remove(); },
      report: () => ({ crate: crate ? { x: +crate.x.toFixed(1), z: +crate.z.toFixed(1), wood: crate.wood } : null, claimed, expired, day }),
      selfTest: async () => {
        const camp0 = { x: 0, z: 0 }, a = dropFor(1, camp0), b = dropFor(1, camp0), c = dropFor(2, camp0), far = Math.hypot(a.x, a.z);
        return { ok: a.x === b.x && a.z === b.z && (a.x !== c.x) && far >= 10 - 1e-9 && far <= 18 + 1e-9 && c.wood > a.wood && c.stone > a.stone, detail: `ring ${far.toFixed(1)}, wood ${a.wood}->${c.wood}` };
      },
    };
  },
};
