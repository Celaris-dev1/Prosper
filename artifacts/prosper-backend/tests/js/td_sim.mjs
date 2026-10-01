// Headless tower defense: validates every map (contiguous path, buildable space) and plays whole games with a greedy
// bot using the real Board, TowerSystem and WaveSystem, so balance and the economy are tested, not assumed.
import * as THREE from 'three';
import { MAPS, CELL, pathCells, layout, buildableCells } from '../../conductor/skill_seeds/threejs__strategy_3d__small/units/path_system/Maps.js';
import { Board } from '../../conductor/skill_seeds/threejs__strategy_3d__small/units/path_system/Board.js';
import { TowerSystem, TOWERS, upgradeCost, MAX_LEVEL, statsOf } from '../../conductor/skill_seeds/threejs__strategy_3d__small/units/tower_system/Towers.js';
import { WaveSystem, WAVES, ENEMIES } from '../../conductor/skill_seeds/threejs__strategy_3d__small/units/wave_system/Waves.js';

const mk = () => ({ scene: new THREE.Scene(), assets: { model: () => new THREE.Group(), batch: () => new THREE.Group(), animator: () => ({ play() {}, update() {} }) } });
const cam = new THREE.PerspectiveCamera();

function mapChecks() {
  return MAPS.map((m) => {
    const p = pathCells(m), L = layout(m), seen = new Set(); let gaps = 0, outside = 0, dup = 0;
    for (let i = 0; i < p.length; i++) {
      const [x, y] = p[i]; if (x < 0 || y < 0 || x >= m.w || y >= m.h) outside++;
      if (seen.has(x + ',' + y)) dup++; seen.add(x + ',' + y);
      if (i && Math.abs(x - p[i - 1][0]) + Math.abs(y - p[i - 1][1]) !== 1) gaps++;
    }
    const build = buildableCells(m), nearPath = build.filter(([x, y]) => [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dy]) => L.onPath.has((x + dx) + ',' + (y + dy)))).length;
    return { id: m.id, length: p.length, gaps, outside, dup, buildable: build.length, nearPath, blockedOnPath: [...L.blocked].filter((k) => L.onPath.has(k)).length };
  });
}

function play(mapId, { bot = true, hpScale = 1, gold = 150, lives = 20 } = {}) {
  const game = mk(), map = MAPS.find((m) => m.id === mapId), board = new Board(game, map), towers = new TowerSystem(game, board), waves = new WaveSystem(game, board, { hpScale });
  let g = gold, L = lives, t = 0, built = 0;
  // cells ranked by how much path they cover within the arrow range
  const cover = (gx, gy) => { const c = board.centre(gx, gy); let n = 0; for (let d = 0; d < board.walker.length; d += 0.5) { const p = board.walker.at(d); if (Math.hypot(p.x - c.x, p.z - c.z) <= 5.2) n++; } return n; };
  const spots = buildableCells(map).map(([x, y]) => ({ x, y, c: cover(x, y) })).sort((a, b) => b.c - a.c);
  const spend = () => {
    for (;;) {
      const mix = ['arrow', 'cannon', 'frost'][built % 3 === 2 ? 2 : built % 2], cost = TOWERS[mix].cost;
      const up = towers.towers.filter((x) => x.level < MAX_LEVEL).sort((a, b) => a.level - b.level)[0];
      const upC = up ? upgradeCost(up.type, up.level) : Infinity, spot = spots.find((s) => board.buildable(s.x, s.y));
      if (towers.towers.length < 7 + waves.index && spot && g >= cost) { g -= cost; towers.place(mix, spot.x, spot.y); built++; }
      else if (up && g >= upC && towers.towers.length >= 4) { g -= upC; towers.upgrade(up); }
      else if (spot && g >= cost && towers.towers.length < 14) { g -= cost; towers.place(mix, spot.x, spot.y); built++; }
      else break;
    }
  };
  const dt = 1 / 30; let leaked = 0, kills = 0, wavesCleared = 0;
  for (let w = 0; w < WAVES.length && L > 0; w++) {
    if (bot) spend();
    waves.startNext();
    for (let s = 0; waves.running && s < 600 * 30 && L > 0; s++, t += dt) {
      waves.update(dt, cam); towers.update(dt, waves.enemies);
      for (const [k, e] of waves.events.splice(0)) { if (k === 'kill') { g += e.def.reward; kills++; } else if (k === 'leak') { L -= e.def.leak; leaked += e.def.leak; } else if (k === 'cleared') wavesCleared++; }
      towers.events.length = 0;
    }
    g += 0;
  }
  return { map: mapId, bot, won: L > 0 && wavesCleared === WAVES.length, lives: L, leaked, kills, towers: towers.towers.length, seconds: Math.round(t), wavesCleared };
}

function economy() {
  const out = {};
  for (const [id, d] of Object.entries(TOWERS)) {
    const total = [1, 2].reduce((n, l) => n + upgradeCost(id, l), d.cost);
    out[id] = { sellBackBelowCost: Math.floor(d.cost * 0.7) < d.cost, upgradeToMax: total, stats: [1, 2, 3].map((l) => statsOf(id, l)).map((s) => +(s.damage / s.rate).toFixed(1)), maxLevelCostInfinite: upgradeCost(id, MAX_LEVEL) === Infinity };
  }
  return out;
}

const res = { maps: mapChecks(), economy: economy(), bots: MAPS.map((m) => play(m.id, { gold: 175 })), idle: MAPS.map((m) => play(m.id, { bot: false, gold: 175 })), hard: play("meadow", { hpScale: 1.25, gold: 149, lives: 14 }) };
console.log(JSON.stringify(res));
