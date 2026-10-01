// Headless play of the platformer's levels with a simple bot, using the real Level + Hero physics (moving platforms,
// springs, coyote time, step-up). Proves every level can be finished and reports the static solvability check.
import * as THREE from 'three';
import { LEVELS, layout, unreachable, reachable, HERO } from '../../conductor/skill_seeds/threejs__platformer_3d__small/units/level_system/LevelData.js';
import { Level } from '../../conductor/skill_seeds/threejs__platformer_3d__small/units/level_system/Level.js';
import { Hero } from '../../conductor/skill_seeds/threejs__platformer_3d__small/units/player_controller/Hero.js';

const game = { scene: new THREE.Scene(), assets: { model: () => new THREE.Group(), animator: () => ({ play() {}, update() {} }) } };

function play(index, maxSeconds = 300) {
  const level = new Level(game, LEVELS[index], index);
  const hero = new Hero(game); hero.lives = 6; hero.attach(level);
  const dt = 1 / 60, P = level.platforms;
  let t = 0, cur = 0, jumps = 0, falls = 0, hold = 0, waited = 0;
  const under = () => P.findIndex((p) => hero.onGround && Math.abs(hero.pos.x - p.x) <= p.w / 2 + 0.05 && Math.abs(hero.pos.z - p.z) <= p.d / 2 + 0.05 && Math.abs(hero.pos.y - p.y) < 0.2);
  const log = [];
  for (; t < maxSeconds && !hero.complete && !hero.dead; t += dt) {
    level.update(dt);
    const u = under(); if (u >= 0) cur = u;
    const next = P[Math.min(cur + 1, P.length - 1)];
    // head for the next platform's centre (its current position: it may be moving)
    const aim = cur >= P.length - 1 && level.goal ? { x: level.goal.x, z: level.goal.z } : next;      // on the last platform: walk to the flag
    let wx = aim.x - hero.pos.x, wz = aim.z - hero.pos.z; const dist = Math.hypot(wx, wz) || 1; wx /= dist; wz /= dist;
    let press = false, move = 1;
    if (hero.onGround) {
      const px = hero.pos.x + wx * 0.5, pz = hero.pos.z + wz * 0.5;
      const here = level.groundAt(hero.pos.x, hero.pos.z, hero.pos.y, 0.35).y;
      const flat = level.groundAt(px, pz, hero.pos.y, 0.35).y, high = level.groundAt(px, pz, hero.pos.y, 1.4).y;
      const noGroundAhead = flat < hero.pos.y - 0.45;
      const stepUp = high > hero.pos.y + 0.4 && flat < high - 0.01;
      // distance from the edge of the next platform's box (can we make the gap right now?)
      const dx = Math.max(0, Math.abs(hero.pos.x - next.x) - next.w / 2), dz = Math.max(0, Math.abs(hero.pos.z - next.z) - next.d / 2);
      const gapNow = Math.hypot(dx, dz), rise = next.y - hero.pos.y;
      const v0 = P[cur].spring ? HERO.springJump : HERO.jump, disc = v0 * v0 - 2 * HERO.gravity * rise;
      const reach = disc > 0 ? HERO.speed * (v0 + Math.sqrt(disc)) / HERO.gravity * 0.75 : 0;
      if (stepUp) press = true;
      else if (noGroundAhead) { if (gapNow <= reach) press = true; else { move = 0; waited += dt; } }   // wait for the moving platform
      if (P[cur].spring && !press && here === hero.pos.y && next.y > hero.pos.y && gapNow > reach * 0.6) { /* springs fire on touch */ }
    }
    if (press) { jumps++; hold = 0.55; }
    hold = Math.max(0, hold - dt);
    hero.update(dt, new THREE.Vector3(wx * move, 0, wz * move), press, hold > 0);
    for (const [k] of hero.events.splice(0)) if (k === 'fell') { falls++; if (log.length < 6) log.push(['fell', +t.toFixed(1), cur]); }
  }
  const g = level.goal; const dbg = { hero: [+hero.pos.x.toFixed(2), +hero.pos.y.toFixed(2), +hero.pos.z.toFixed(2)], goal: g ? [+g.x.toFixed(2), +g.y.toFixed(2), +g.z.toFixed(2)] : null, onGround: hero.onGround };
  return { dbg, level: LEVELS[index].name, done: hero.complete, dead: hero.dead, t: +t.toFixed(1), coins: hero.coins, totalCoins: level.totalCoins, falls, jumps, waited: +waited.toFixed(1), platforms: P.length, reached: cur, par: LEVELS[index].par, log };
}

const out = { static: LEVELS.map((d) => ({ name: d.name, unreachable: unreachable(d), steps: d.steps.length })), play: LEVELS.map((_, i) => play(i)) };
// the checker must also reject a gap that cannot be jumped
const L = layout({ theme: 'grass', steps: [{ w: 2, d: 2 }, { gap: 9, w: 1, d: 1 }] });
out.rejects = { tooWide: !reachable(L[0], L[1]) };
out.hero = HERO;
console.log(JSON.stringify(out));
