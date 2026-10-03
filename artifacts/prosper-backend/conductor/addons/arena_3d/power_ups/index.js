// Power-ups: drones drop pickups; rapid fire and triple shot are timed player modifiers, shield blocks one hit, repair heals.
import * as THREE from 'three';

export const KINDS = {
  rapid: { color: 0xffd166, text: 'RAPID FIRE', secs: 8 }, triple: { color: 0xff8fa3, text: 'TRIPLE SHOT', secs: 8 },
  shield: { color: 0x6be3ff, text: 'SHIELD', secs: 12 }, heal: { color: 0x7ee081, text: 'REPAIR', secs: 0 },
};
const mulberry = (a) => () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

/** Does a kill in this wave drop something, and what? (null = nothing). Later waves drop a little more often. */
export function rollDrop(rnd, wave, chance = 0.22) {
  if (rnd() > chance + Math.min(0.1, wave * 0.01)) return null;
  const r = rnd(); return r < 0.3 ? 'rapid' : r < 0.55 ? 'triple' : r < 0.8 ? 'shield' : 'heal';
}
/** Give the effect to the player. Timed kinds go through the modifier API; returns how many seconds it lasts (0 = instant). */
export function applyPower(player, kind, maxHealth) {
  if (kind === 'rapid') player.setMod('power_rapid', { cooldown: 0.5 });
  else if (kind === 'triple') player.setMod('power_triple', { shots: 2 });
  else if (kind === 'shield') player.shieldLeft = KINDS.shield.secs;
  else if (kind === 'heal') player.health = Math.min(maxHealth, player.health + 35);
  return KINDS[kind].secs;
}

export const addon = {
  id: 'power_ups',
  needs: ['scene', 'player', 'wave', 'maxHealth', 'isPlaying', 'toast', 'play'],
  install(host, opts) {
    const scene = host.cap('scene'), player = host.cap('player'), maxHealth = host.cap('maxHealth'), chance = opts.chance ?? 0.22;
    let rnd = mulberry(opts.seed ?? 3); const items = [], timers = {}; let dropped = 0, collected = 0;
    const geo = new THREE.OctahedronGeometry(0.55);
    const make = (kind, pos) => {
      const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: KINDS[kind].color, emissive: KINDS[kind].color, emissiveIntensity: 1.4, roughness: 0.3 }));
      m.position.set(pos.x, 1.0, pos.z); scene.add(m); return m;
    };
    host.on('start', () => { rnd = mulberry(opts.seed ?? 3); for (const i of items) scene.remove(i.mesh); items.length = 0; for (const k of Object.keys(timers)) delete timers[k]; player.clearMod('power_rapid'); player.clearMod('power_triple'); dropped = collected = 0; });
    host.on('kill', (pos) => {
      const kind = rollDrop(rnd, host.cap('wave')(), chance);
      if (kind && items.length < 3) { items.push({ kind, mesh: make(kind, pos), life: 12 }); dropped++; }
    });
    return {
      update(dt) {
        for (let i = items.length - 1; i >= 0; i--) {
          const it = items[i]; it.life -= dt; it.mesh.rotation.y += dt * 2.2; it.mesh.position.y = 1.0 + Math.sin(performance.now() / 300 + i) * 0.15; it.mesh.visible = it.life > 3 || Math.floor(it.life * 6) % 2 === 0;
          const near = (it.mesh.position.x - player.position.x) ** 2 + (it.mesh.position.z - player.position.z) ** 2 < 2.6;
          if (near && host.cap('isPlaying')()) {
            const secs = applyPower(player, it.kind, maxHealth); collected++; if (secs) timers[it.kind] = secs;
            host.cap('toast')(KINDS[it.kind].text); host.cap('play')('confirm', { volume: 0.6 });
            scene.remove(it.mesh); items.splice(i, 1);
          } else if (it.life <= 0) { scene.remove(it.mesh); items.splice(i, 1); }
        }
        for (const k of Object.keys(timers)) { timers[k] -= dt; if (timers[k] <= 0) { delete timers[k]; if (k === 'rapid') player.clearMod('power_rapid'); if (k === 'triple') player.clearMod('power_triple'); } }
      },
      destroy() { for (const i of items) scene.remove(i.mesh); },
      report: () => ({ onFloor: items.length, active: Object.keys(timers), dropped, collected }),
      selfTest: async () => {
        const r = mulberry(1), seen = new Set(); let none = 0; for (let i = 0; i < 400; i++) { const k = rollDrop(r, 5); if (k) seen.add(k); else none++; }
        const mods = new Map(), p = { shieldLeft: 0, health: 40, setMod: (n, m) => mods.set(n, m), clearMod: (n) => mods.delete(n) };
        applyPower(p, 'rapid', 100); applyPower(p, 'triple', 100); applyPower(p, 'shield', 100); applyPower(p, 'heal', 100); const healed = p.health; applyPower({ ...p, health: 90, setMod() {} }, 'heal', 100);
        return { ok: seen.size === 4 && none > 200 && none < 360 && mods.size === 2 && p.shieldLeft === 12 && healed === 75, detail: `kinds ${[...seen].join(',')}, no-drop ${none}/400` };
      },
    };
  },
};
