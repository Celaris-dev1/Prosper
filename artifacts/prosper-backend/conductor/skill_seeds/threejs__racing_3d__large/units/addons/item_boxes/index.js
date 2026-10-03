// Item boxes: pick one up by driving through it, press E to use it. Boost, oil slick, shield; back markers roll better items. Rivals use theirs too.
import * as THREE from 'three';

const ITEMS = ['boost', 'oil', 'shield'];
const mulberry = (a) => () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

/** Which item a car in `rank` of `total` gets: the further back, the more likely a boost. */
export function rollItem(rnd, rank, total) {
  const back = total > 1 ? (rank - 1) / (total - 1) : 0.5, x = rnd();
  const boost = 0.25 + 0.45 * back, oil = 0.4 - 0.2 * back;
  return x < boost ? 'boost' : x < boost + oil ? 'oil' : 'shield';
}
/** Slick radius test, ignoring a car that is shielded. Returns what happened. */
export function slickHit(car, slick, r = 3) {
  if (slick.owner === car || slick.used.has(car)) return 'none';
  if ((car.pos.x - slick.x) ** 2 + (car.pos.z - slick.z) ** 2 > r * r) return 'none';
  slick.used.add(car);
  if (car.shieldLeft > 0) { car.shieldLeft = 0; return 'blocked'; }
  car.vel.multiplyScalar(0.45); car.slowed = 1.2; return 'slowed';
}
/** Give the car its effect. Returns the slick it dropped (oil) or null. */
export function useItem(car, item, fwd) {
  if (item === 'boost') { car.boostLeft = Math.max(car.boostLeft || 0, 2); return null; }
  if (item === 'shield') { car.shieldLeft = 6; return null; }
  return { x: car.pos.x - fwd.x * 4, z: car.pos.z - fwd.z * 4, owner: car, used: new Set(), life: 20 };
}

export const addon = {
  id: 'item_boxes',
  needs: ['scene', 'track', 'player', 'cars', 'racePhase', 'rank', 'isPlaying', 'toast', 'play'],
  install(host, opts) {
    const scene = host.cap('scene'), track = host.cap('track'), player = host.cap('player'), cars = host.cap('cars');
    const clusters = Math.max(1, opts.clusters || 5), respawn = opts.respawn || 6;
    let rnd = mulberry(7); const boxes = [], slicks = [], held = new Map(), aiWait = new Map(); let taken = 0, oilHits = 0, blocked = 0;
    const geo = new THREE.BoxGeometry(1.5, 1.5, 1.5), mat = new THREE.MeshBasicMaterial({ color: 0xffd23c, transparent: true, opacity: 0.75 });
    const slickGeo = new THREE.CircleGeometry(3, 20), slickMat = new THREE.MeshBasicMaterial({ color: 0x111111, transparent: true, opacity: 0.85 });
    for (let c = 0; c < clusters; c++) {
      const i = Math.floor((track.N * (c + 0.5)) / clusters) % track.N, p = track.pts[i], n = track.nrm[i];
      for (const side of [-0.55, 0, 0.55]) {
        const m = new THREE.Mesh(geo, mat); m.position.set(p.x + n.x * track.half * side, 1.2, p.z + n.z * track.half * side); scene.add(m); boxes.push({ m, wait: 0 });
      }
    }
    const give = (car) => { const it = rollItem(rnd, host.cap('rank')(car), cars.length); held.set(car, it); if (car === player) { host.cap('toast')(`ITEM: ${it.toUpperCase()}  [E]`); host.cap('play')('powerup', { volume: 0.5 }); } };
    const fwdOf = (car) => ({ x: Math.sin(car.heading), z: Math.cos(car.heading) });
    const use = (car) => {
      const it = held.get(car); if (!it) return false; held.delete(car);
      const s = useItem(car, it, fwdOf(car)); if (it === 'boost' && car.onBoost) car.onBoost(true);
      if (s) { const mesh = new THREE.Mesh(slickGeo, slickMat); mesh.rotation.x = -Math.PI / 2; mesh.position.set(s.x, 0.08, s.z); scene.add(mesh); s.mesh = mesh; slicks.push(s); }
      if (car === player) host.cap('play')(it === 'oil' ? 'click' : 'confirm', { volume: 0.5 });
      return true;
    };
    const onKey = (e) => { if (e.code === 'KeyE' && !e.repeat && host.cap('isPlaying')()) use(player); };
    const win = typeof window !== 'undefined' ? window : globalThis;
    if (win.addEventListener) win.addEventListener('keydown', onKey);
    host.on('start', () => { rnd = mulberry(7); held.clear(); aiWait.clear(); for (const s of slicks) scene.remove(s.mesh); slicks.length = 0; taken = oilHits = blocked = 0; for (const b of boxes) { b.wait = 0; b.m.visible = true; } for (const c of cars) { c.shieldLeft = 0; c.slowed = 0; } });
    return {
      update(dt) {
        const racing = host.cap('isPlaying')() && host.cap('racePhase')() === 'racing';
        for (const b of boxes) { b.m.rotation.y += dt * 2; b.m.rotation.x += dt; if (b.wait > 0) { b.wait -= dt; if (b.wait <= 0) b.m.visible = true; } }
        if (!racing) return;
        for (const car of cars) {
          car.shieldLeft = Math.max(0, (car.shieldLeft || 0) - dt); car.slowed = Math.max(0, (car.slowed || 0) - dt);
          if (!held.has(car)) for (const b of boxes) if (b.wait <= 0 && (b.m.position.x - car.pos.x) ** 2 + (b.m.position.z - car.pos.z) ** 2 < 6) { b.wait = respawn; b.m.visible = false; taken++; give(car); aiWait.set(car, 1.5 + rnd() * 3); break; }
          if (car !== player && held.has(car)) { const w = (aiWait.get(car) ?? 2) - dt; aiWait.set(car, w); if (w <= 0) use(car); }
          for (const s of slicks) { const r = slickHit(car, s); if (r === 'slowed') { oilHits++; if (car === player) host.cap('toast')('OIL!'); } else if (r === 'blocked') { blocked++; if (car === player) host.cap('toast')('SHIELD BLOCKED IT'); } }
        }
        for (let i = slicks.length - 1; i >= 0; i--) { slicks[i].life -= dt; if (slicks[i].life <= 0) { scene.remove(slicks[i].mesh); slicks.splice(i, 1); } }
      },
      destroy() { if (win.removeEventListener) win.removeEventListener('keydown', onKey); for (const b of boxes) scene.remove(b.m); for (const s of slicks) scene.remove(s.mesh); },
      report: () => ({ held: held.get(player) || null, taken, oilHits, blocked, slicks: slicks.length, boxes: boxes.length }),
      use: () => use(player),
      selfTest: async () => {
        const r = mulberry(1); let backBoost = 0, frontBoost = 0; for (let i = 0; i < 400; i++) { if (rollItem(r, 8, 8) === 'boost') backBoost++; if (rollItem(r, 1, 8) === 'boost') frontBoost++; }
        const car = { pos: { x: 1, z: 1 }, vel: new THREE.Vector3(10, 0, 0), shieldLeft: 0, boostLeft: 0 }, owner = { pos: { x: 0, z: 0 } };
        const slick = { x: 0, z: 0, owner, used: new Set() }, a = slickHit(car, slick), again = slickHit(car, slick);
        const car2 = { pos: { x: 0, z: 1 }, vel: new THREE.Vector3(10, 0, 0), shieldLeft: 3 }, b = slickHit(car2, { x: 0, z: 0, owner, used: new Set() });
        const bo = { boostLeft: 0, pos: { x: 0, z: 0 } }; useItem(bo, 'boost', { x: 0, z: 1 }); const oil = useItem({ pos: { x: 0, z: 10 } }, 'oil', { x: 0, z: 1 });
        return { ok: backBoost > frontBoost * 1.5 && a === 'slowed' && car.vel.x < 5 && again === 'none' && b === 'blocked' && car2.shieldLeft === 0 && bo.boostLeft === 2 && Math.abs(oil.z - 6) < 1e-9, detail: `boost back ${backBoost} front ${frontBoost}` };
      },
    };
  },
};
