// Headless bot plays dungeon floors with the real Dungeon, Hero, Orc and swing resolution: walks the flow field to the
// key, fights what blocks the way, then goes to the gate. Proves a floor can be finished and that combat resolves.
import * as THREE from 'three';
import { generate, distanceField } from '../../conductor/skill_seeds/threejs__dungeon_3d__small/units/dungeon_system/Gen.js';
import { Dungeon, S } from '../../conductor/skill_seeds/threejs__dungeon_3d__small/units/dungeon_system/Dungeon.js';
import { Hero, HERO } from '../../conductor/skill_seeds/threejs__dungeon_3d__small/units/player_controller/Hero.js';
import { Orc } from '../../conductor/skill_seeds/threejs__dungeon_3d__small/units/enemy_ai/Orc.js';
import { swingTargets } from '../../conductor/skill_seeds/threejs__dungeon_3d__small/units/combat_system/Combat.js';

const stubAnim = () => ({ play() { return true; }, update() {} });
const game = { scene: new THREE.Scene(), audio: { play() {} }, assets: { model: () => new THREE.Group(), batch: () => new THREE.Group(), animator: stubAnim } };

function playFloor(seed, floor) {
  const data = generate({ seed, floor }), d = new Dungeon(game, data);
  const hero = new Hero(game); hero.place(d.centre(data.start.cx, data.start.cy));
  const orcs = data.spawns.enemies.map((e) => new Orc(game, d.centre(e.x, e.y), { hp: 40, damage: 10 }));
  const dt = 1 / 60; let t = 0, gotKey = false, kills = 0, drank = 0;
  const targetCell = () => (gotKey ? [data.exit.cx, data.exit.cy] : [data.keyRoom.cx, data.keyRoom.cy]);
  for (; t < 400; t += dt) {
    const [tx, ty] = targetCell(), field = distanceField(d.cells, tx, ty), [cx, cy] = d.cell(hero.pos.x, hero.pos.z);
    const flowHero = d.flowFrom(hero.pos.x, hero.pos.z);
    const live = orcs.filter((o) => !o.dead);
    let near = null, nd = 1e9; for (const o of live) { const dd = Math.hypot(o.pos.x - hero.pos.x, o.pos.z - hero.pos.z); if (dd < nd) { nd = dd; near = o; } }
    const wish = new THREE.Vector3(); let attack = false;
    if (near && nd < 3.2) {                                                   // fight: face the orc and swing, step back when hurt
      const to = near.pos.clone().sub(hero.pos).setY(0).normalize(); hero.facing = Math.atan2(to.x, to.z);
      if (nd > 2.0) wish.copy(to); attack = true;
    } else {                                                                  // follow the walking-distance field to the goal
      let best = field[cy][cx], bx = cx, by = cy;
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]]) { const v = field[cy + dy] ? field[cy + dy][cx + dx] : -1; if (v >= 0 && v < best) { best = v; bx = cx + dx; by = cy + dy; } }
      wish.set((bx + 0.5) * S - hero.pos.x, 0, (by + 0.5) * S - hero.pos.z).normalize();
    }
    if (hero.hp < 40 && hero.potions > 0) { hero.potions--; hero.heal(45); drank++; }
    hero.update(dt, wish, d, { attack, dodge: false, potion: false });
    for (const o of orcs) o.update(dt, hero, d, flowHero, orcs);
    for (const [kind] of hero.events.splice(0)) if (kind === 'strike') for (const e of swingTargets(hero, orcs)) if (e.hurt(HERO.damage, hero.pos, HERO.knockback)) kills++;
    for (const it of d.items) if (!it.taken && Math.hypot(it.x - hero.pos.x, it.z - hero.pos.z) < 1.4) { it.taken = true; if (it.kind === 'key') gotKey = true; if (it.kind === 'potion') hero.potions++; }
    if (hero.dead) return { seed, floor, dead: true, t, kills };
    if (gotKey && Math.hypot(d.gate.x - hero.pos.x, d.gate.z - hero.pos.z) < 1.6) return { seed, floor, done: true, t, kills, hp: hero.hp, orcs: orcs.length, drank };
  }
  return { seed, floor, timeout: true, t, gotKey, kills, orcs: orcs.length };
}

// wall collision: the hero never ends inside a wall cell, whatever the input
function wallTest() {
  const data = generate({ seed: 4242, floor: 1 }), d = new Dungeon(game, data), hero = new Hero(game); hero.place(d.centre(data.start.cx, data.start.cy));
  let inside = 0;
  for (let i = 0; i < 6000; i++) { const a = (i * 0.37) % 6.28; hero.update(1 / 60, new THREE.Vector3(Math.sin(a), 0, Math.cos(a)), d, { dodge: i % 90 === 0 }); const [cx, cy] = d.cell(hero.pos.x, hero.pos.z); if (!d.isFloor(cx, cy)) inside++; }
  return { inside };
}

// an orc that cannot see the hero still finds the way along the corridors
function chaseTest() {
  const data = generate({ seed: 77, floor: 1 }), d = new Dungeon(game, data), hero = new Hero(game); hero.place(d.centre(data.start.cx, data.start.cy));
  const far = data.rooms[data.rooms.length - 1], orc = new Orc(game, d.centre(far.cx, far.cy), { hp: 40, damage: 1 }); orc.alerted = true;
  const flow = d.flowFrom(hero.pos.x, hero.pos.z); let closest = 1e9;
  for (let t = 0; t < 120; t += 1 / 60) { orc.update(1 / 60, hero, d, flow, [orc]); closest = Math.min(closest, Math.hypot(orc.pos.x - hero.pos.x, orc.pos.z - hero.pos.z)); if (hero.hp < 100) break; }
  return { closest, hurt: hero.hp < 100 };
}

const plays = []; for (const seed of [11, 222, 3333, 44444, 555]) for (const floor of [1, 3]) plays.push(playFloor(seed, floor));
console.log(JSON.stringify({ plays, wall: wallTest(), chase: chaseTest() }));
