// Headless survival: layout and clock checks, then whole games (days of gathering, nights of zombies) with bots using
// the real World/Base/Survivor/Zombie/Nights code. Idle must lose; a gathering, building, fighting bot must win.
import * as THREE from 'three';
import { makeLayout, clockAt, CAMP, SIZE, CELL, World } from '../../conductor/skill_seeds/threejs__survival_3d__small/units/world_system/World.js';
import { Base, KINDS, canAfford, pay } from '../../conductor/skill_seeds/threejs__survival_3d__small/units/build_system/Build.js';
import { Survivor, SURV } from '../../conductor/skill_seeds/threejs__survival_3d__small/units/player_controller/Survivor.js';
import { Nights, hordeSize } from '../../conductor/skill_seeds/threejs__survival_3d__small/units/enemy_ai/Nights.js';

const mk = () => ({ scene: new THREE.Scene(), audio: { play() {} }, assets: { model: () => new THREE.Group(), batch: () => new THREE.Group(), animator: () => ({ play() {}, update() {} }) } });

function layoutChecks() {
  return [1, 7, 99, 4242].map((seed) => {
    const L = makeLayout(seed), all = [...L.trees, ...L.rocks]; let nearCamp = 0, overlap = 0, outside = 0;
    for (const a of all) { if (Math.hypot(a.x - CAMP.x, a.z - CAMP.z) < 6) nearCamp++; if (a.x < 2 || a.z < 2 || a.x > SIZE - 2 || a.z > SIZE - 2) outside++; for (const b of all) if (a !== b && Math.hypot(a.x - b.x, a.z - b.z) < 2.3) overlap++; }
    const ids = new Set(all.map((n) => n.id));
    return { seed, trees: L.trees.length, rocks: L.rocks.length, nearCamp, overlap, outside, uniqueIds: ids.size === all.length, again: JSON.stringify(makeLayout(seed)) === JSON.stringify(L) };
  });
}

function clockChecks() {
  const c = (t) => clockAt(t, 100, 60);
  return { dawn: c(0), noon: c(50), dusk: c(97), midnight: c(130), lateNight: c(158), nextDay: c(165), nights: [c(10).night, c(110).night, c(170).night, c(330).night], monotonicDark: (() => { let ok = true; for (let t = 0; t < 100; t += 1) if (c(t + 1).dark + 1e-9 < c(t).dark) ok = false; return ok; })() };
}

function run({ seed = 5, nights = 5, mode = 'idle', hp = 1, count = 1, day = 100 }) {
  const game = mk(), world = new World(game, makeLayout(seed)), base = new Base(game), nt = new Nights(game, { seed, hpScale: hp, countScale: count }), me = new Survivor(game);
  me.place(new THREE.Vector3(CAMP.x + 3, 0, CAMP.z + 4)); me.wood = 4;
  const blocked = (x, z, r) => base.blocked(x, z, r) || world.blocked(x, z, r);
  const dt = 1 / 30, hx = base.heart.x, hz = base.heart.z; let t = 0, kills = 0, over = null, stuckT = 0, side = 0, lastP = me.pos.clone(), job = null, built = 0, trapped = 0;
  const horde = (n) => hordeSize(n, count);
  const goTo = (x, z, stop) => {
    const d = Math.hypot(x - me.pos.x, z - me.pos.z); if (d <= stop) return true;
    const w = new THREE.Vector3(x - me.pos.x, 0, z - me.pos.z).normalize();
    if (side > 0) { side -= dt; w.set(-w.z, 0, w.x); }
    return w.lengthSq() ? (me._wish = w, false) : true;
  };
  const maxT = nights * (day + 60) + 5;
  while (t < maxT && !over) {
    t += dt; const c = clockAt(t, day, 60); nt.update(dt, c);
    me._wish = new THREE.Vector3(); let attack = false;
    if (mode !== 'idle' && !me.dead) {
      const live = nt.zombies.filter((z) => !z.dead), near = live.sort((a, b) => me.pos.distanceTo(a.pos) - me.pos.distanceTo(b.pos))[0];
      const nearD = near ? Math.hypot(near.pos.x - me.pos.x, near.pos.z - me.pos.z) : 1e9;
      if (c.isNight || (c.dark > 0.5)) {
        if (near && nearD < 3) { const to = near.pos.clone().sub(me.pos).setY(0).normalize(); me.facing = Math.atan2(to.x, to.z); attack = true; if (nearD > 2) me._wish.copy(to); }
        else if (near && nearD < 12) { me._wish.copy(near.pos.clone().sub(me.pos).setY(0).normalize()); }
        else goTo(hx + 2.5, hz + 2.5, 1);
        if (me.hp < 45 && near && nearD < 2.5) me._wish.copy(me.pos.clone().sub(near.pos).setY(0).normalize());
      } else {
        // day: build what we can afford, otherwise gather
        const want = mode === 'builder' && built < 8 + 2 * c.night ? 'wall' : null;
        const campfire = !base.list.some((s) => s.kind === 'campfire') && canAfford(me, KINDS.campfire.cost);
        if (campfire) { const gx = Math.floor(hx / CELL) + 2, gz = Math.floor(hz / CELL) + 1; if (base.canPlace(gx, gz)) { pay(me, KINDS.campfire.cost); base.place('campfire', gx, gz); } }
        else if (mode === 'builder' && me.wood >= 4 && built < 10 + 3 * c.night) {
          const ring = [[-3, -3], [-2, -3], [-1, -3], [0, -3], [1, -3], [2, -3], [3, -3], [3, -2], [3, -1], [3, 0], [3, 1], [3, 2], [3, 3], [-3, 3], [-3, -2], [-3, -1], [-3, 0], [-3, 1], [-3, 2], [2, 3], [1, 3], [-1, 3], [-2, 3]];
          const hxg = Math.floor(hx / CELL), hzg = Math.floor(hz / CELL), cell = ring.map(([dx, dz]) => [hxg + dx, hzg + dz]).find(([gx, gz]) => base.canPlace(gx, gz));
          if (cell && me.wood >= 4) { pay(me, KINDS.wall.cost); base.place('wall', cell[0], cell[1]); built++; }
        }
        if (me.stone >= 8 && me.sharp < 3) { me.sharp++; me.stone -= 8; }
        if (mode === 'builder' && me.wood >= 3 && me.stone >= 2 && trapped < 4) { const gx = Math.floor(hx / CELL) + 4, gz = Math.floor(hz / CELL) + trapped; if (base.canPlace(gx, gz)) { pay(me, KINDS.trap.cost); base.place('trap', gx, gz); trapped++; } }
        if (!job || !job.alive) job = world.nodes.filter((n) => n.alive && (me.stone >= 12 || n.wood || me.wood >= 40)).sort((a, b) => Math.hypot(a.x - me.pos.x, a.z - me.pos.z) - Math.hypot(b.x - me.pos.x, b.z - me.pos.z))[0];
        if (job) { const d = Math.hypot(job.x - me.pos.x, job.z - me.pos.z); if (d < 2.2) { const to = new THREE.Vector3(job.x - me.pos.x, 0, job.z - me.pos.z).normalize(); me.facing = Math.atan2(to.x, to.z); attack = true; } else goTo(job.x, job.z, 2); }
        if (c.phase > day - 14) goTo(hx + 2.5, hz + 2.5, 1);
      }
    }
    // unstick
    if (me.pos.distanceTo(lastP) < 0.02 * 30 * dt * 0.5 && me._wish.lengthSq() > 0) { stuckT += dt; if (stuckT > 0.4) { side = 0.7; stuckT = 0; } } else stuckT = 0; lastP.copy(me.pos);
    me.update(dt, me._wish, blocked, { attack, dodge: false });
    for (const [kind] of me.events.splice(0)) if (kind === 'strike') {
      const f = me.facingVector(), cone = (e) => { const d = new THREE.Vector3(e.x - me.pos.x, 0, e.z - me.pos.z), l = d.length(); return l <= SURV.range + 0.8 && (l < 0.9 || Math.acos(Math.max(-1, Math.min(1, f.dot(d.normalize())))) <= SURV.arc); };
      const hits = nt.zombies.filter((z) => !z.dead && cone({ x: z.pos.x, z: z.pos.z }));
      if (hits.length) for (const z of hits) { if (z.hurt(me.damage, me.pos, SURV.knockback)) kills++; }
      else { let n = null, nd = 1e9; for (const x of world.nodes) if (x.alive && cone(x)) { const d = Math.hypot(x.x - me.pos.x, x.z - me.pos.z); if (d < nd) { nd = d; n = x; } } if (n) { const r = n.wood ? 'wood' : 'stone'; me[r]++; if (world.hit(n)) me[r] += n.yield; } }
    }
    for (const z of nt.zombies) { z.update(dt, me, base, nt.zombies); if (z.struck) { const [s, d] = z.struck; z.struck = null; base.damage(s, d); } }
    nt.zombies = nt.zombies.filter((z) => !z.gone);
    for (const s of [...base.list]) if (s.kind === 'trap') for (const z of nt.zombies) if (!z.dead && Math.hypot(z.pos.x - s.x, z.pos.z - s.z) < 1.1) { s.t = (s.t || 0) + dt; if (s.t > 0.5) { s.t = 0; if (z.hurt(14, null)) kills++; s.hp -= 4; if (s.hp <= 0) base.remove(s); } }
    if (!me.dead) for (const s of base.list) if (s.kind === 'campfire' && Math.hypot(s.x - me.pos.x, s.z - me.pos.z) < 6) me.heal(KINDS.campfire.heal * dt);
    base.update(dt, t, !c.isNight);
    for (const [k, n] of nt.events.splice(0)) if (k === 'dawn' && n + 1 >= nights) over = 'won';
    if (me.dead) over = 'player-dead'; if (base.heart.hp <= 0) over = 'camp-fell';
  }
  return { mode, seed, nights, result: over || 'timeout', t: Math.round(t), kills, hp: Math.round(me.hp), camp: Math.round(base.heart.hp), structures: base.list.length, wood: me.wood, stone: me.stone, sharp: me.sharp, horde: horde(0) };
}

const res = { layout: layoutChecks(), clock: clockChecks(), idle: run({ mode: 'idle', nights: 5 }), fighter: [3, 8, 21].map((s) => run({ mode: 'fighter', seed: s, nights: 5 })), builder: [3, 8, 21].map((s) => run({ mode: 'builder', seed: s, nights: 5 })), hard: run({ mode: 'builder', seed: 3, nights: 5, hp: 1.35, count: 1.3 }) };
console.log(JSON.stringify(res));
