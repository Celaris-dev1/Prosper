// Airstrike: press B (while playing) to hit every enemy for `damage`; `cooldown` seconds before it can be used again.
import * as THREE from 'three';

/** Hurt every living enemy; returns how many were hit and how many died. */
export function strike(enemies, damage) {
  let hit = 0, killed = 0;
  for (const e of enemies) { if (e.dead) continue; hit++; if (e.hurt(damage)) killed++; }
  return { hit, killed };
}

export const addon = {
  id: 'airstrike',
  needs: ['scene', 'waves', 'isPlaying', 'shake', 'toast', 'play'],
  install(host, opts) {
    const cooldown = Math.max(5, opts.cooldown || 40), damage = opts.damage || 240, scene = host.cap('scene');
    let left = 0, uses = 0, kills = 0; const rings = [];
    const fire = () => {
      if (!host.cap('isPlaying')()) return false;
      if (left > 0) { host.cap('toast')(`AIRSTRIKE IN ${Math.ceil(left)}s`); host.cap('play')('deny', { volume: 0.5 }); return false; }
      const enemies = host.cap('waves').enemies;
      if (!enemies.length) { host.cap('toast')('NO TARGETS'); return false; }
      for (const e of enemies) if (!e.dead) { const r = new THREE.Mesh(new THREE.RingGeometry(0.4, 0.6, 24), new THREE.MeshBasicMaterial({ color: 0xff8a3c, transparent: true, opacity: 0.9, side: THREE.DoubleSide, depthWrite: false })); r.rotation.x = -Math.PI / 2; r.position.set(e.pos.x, 0.6, e.pos.z); scene.add(r); rings.push({ r, t: 0 }); }
      const res = strike(enemies, damage); uses++; kills += res.killed; left = cooldown;
      host.cap('shake')(0.6); host.cap('play')('boom', { volume: 0.7 }); host.cap('toast')(`AIRSTRIKE: ${res.hit} HIT, ${res.killed} DESTROYED`);
      return true;
    };
    const onKey = (e) => { if (e.code === 'KeyB' && !e.repeat) fire(); };
    const win = typeof window !== 'undefined' ? window : globalThis;   // a plain host (tests, server-side) may have no window
    if (win.addEventListener) win.addEventListener('keydown', onKey);
    host.on('start', () => { left = 0; uses = 0; kills = 0; });
    let ready = true;
    return {
      update(dt) {
        const was = left; left = Math.max(0, left - dt);
        if (was > 0 && left === 0) { host.cap('toast')('AIRSTRIKE READY [B]'); host.cap('play')('confirm', { volume: 0.5 }); }
        for (const x of rings) { x.t += dt; const k = x.t / 0.5; x.r.scale.setScalar(1 + k * 5); x.r.material.opacity = Math.max(0, 0.9 * (1 - k)); }
        for (let i = rings.length - 1; i >= 0; i--) if (rings[i].t >= 0.5) { scene.remove(rings[i].r); rings.splice(i, 1); }
        ready = left === 0;
      },
      destroy() { if (win.removeEventListener) win.removeEventListener('keydown', onKey); },
      report: () => ({ ready, cooldownLeft: +left.toFixed(1), uses, kills }),
      fire,
      selfTest: async () => { const es = [{ dead: false, hurt(d) { this.dead = d >= 100; return this.dead; } }, { dead: false, hurt() { return false; } }, { dead: true, hurt() { throw new Error('dead enemies are skipped'); } }]; const r = strike(es, 120); return { ok: r.hit === 2 && r.killed === 1, detail: `hit ${r.hit}, killed ${r.killed}` }; },
    };
  },
};
