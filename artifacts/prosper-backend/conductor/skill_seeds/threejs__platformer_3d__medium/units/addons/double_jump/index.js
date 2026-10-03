// Double jump: an extra jump in mid-air (airJumps of them, each `strength` of the normal jump), refilled on landing.
import * as THREE from 'three';

/** The rule, without the DOM: may this hero jump in mid-air now? Mutates hero.vel.y and the counter when it does. */
export class AirJumps {
  constructor(count = 1, strength = 0.9) { this.max = count; this.left = count; this.strength = strength; this.used = 0; }
  land() { this.left = this.max; }
  tryJump(hero, jumpSpeed) {
    if (hero.dead || hero.complete || hero.onGround || hero.coyote > 0 || this.left <= 0) return false;
    this.left--; this.used++; hero.vel.y = jumpSpeed * this.strength; return true;
  }
}

export const addon = {
  id: 'double_jump',
  needs: ['scene', 'hero', 'jumpSpeed', 'isPlaying', 'play'],
  install(host, opts) {
    const hero = host.cap('hero'), speed = host.cap('jumpSpeed'), scene = host.cap('scene'), air = new AirJumps(Math.max(1, opts.airJumps || 1), opts.strength || 0.9), rings = [];
    let wasGround = true;
    const ring = () => {
      const m = new THREE.Mesh(new THREE.RingGeometry(0.25, 0.4, 20), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.8, side: THREE.DoubleSide, depthWrite: false }));
      m.rotation.x = -Math.PI / 2; m.position.set(hero.pos.x, hero.pos.y + 0.05, hero.pos.z); scene.add(m); rings.push({ m, t: 0 });
    };
    const onKey = (e) => {
      if ((e.code !== 'Space' && e.code !== 'Pad0') || e.repeat || !host.cap('isPlaying')()) return;
      if (air.tryJump(hero, speed)) { ring(); hero.events.push(['jump']); }
    };
    const win = typeof window !== 'undefined' ? window : globalThis;
    if (win.addEventListener) win.addEventListener('keydown', onKey);
    host.on('start', () => air.land()); host.on('levelstart', () => air.land());
    return {
      update(dt) {
        if (hero.onGround) air.land();
        wasGround = hero.onGround;
        for (const r of rings) { r.t += dt; const k = r.t / 0.4; r.m.scale.setScalar(1 + k * 3); r.m.material.opacity = Math.max(0, 0.8 * (1 - k)); }
        for (let i = rings.length - 1; i >= 0; i--) if (rings[i].t >= 0.4) { scene.remove(rings[i].m); rings.splice(i, 1); }
      },
      destroy() { if (win.removeEventListener) win.removeEventListener('keydown', onKey); for (const r of rings) scene.remove(r.m); },
      report: () => ({ airJumpsLeft: air.left, used: air.used, grounded: wasGround }),
      jump: () => { if (air.tryJump(hero, speed)) { ring(); return true; } return false; },
      selfTest: async () => {
        const a = new AirJumps(1, 0.9), h = { vel: { y: 0 }, onGround: false, coyote: 0 };
        const first = a.tryJump(h, 10), v1 = h.vel.y, second = a.tryJump(h, 10); a.land(); const third = a.tryJump(h, 10);
        const g = a.tryJump({ vel: { y: 0 }, onGround: true, coyote: 0 }, 10), c = a.tryJump({ vel: { y: 0 }, onGround: false, coyote: 0.05 }, 10);
        return { ok: first && v1 === 9 && !second && third && !g && !c, detail: `first ${first}, second ${second}, after landing ${third}` };
      },
    };
  },
};
