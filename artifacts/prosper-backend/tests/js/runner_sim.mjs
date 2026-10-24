// Runner: the generator always leaves a way through, a careful bot runs far on every seed, idling crashes fast.
import { Street, Runner, stepRun, botActions, KIND, LANES, RUN } from '../../conductor/skill_seeds/threejs__runner_3d__small/units/track/Track.js';

function play(seed, { bot = true, limit = 3000, density = 1 } = {}) {
  const street = new Street(seed, { density }), runner = new Runner(), run = { runner, maxSpeed: RUN.maxSpeed, accel: RUN.accel }, rows = [];
  const dt = 1 / 60; let t = 0, prevAct = {}, held = { left: 0, right: 0 };
  while (!runner.dead && runner.s < limit && t < 600) {
    while (!rows.length || rows[rows.length - 1].s < runner.s + 140) rows.push(street.next(runner.speed));
    while (rows.length && rows[0].s < runner.s - 20) rows.shift();
    if (bot) {   // a key press per lane change, repeated every 0.15 s while the bot still wants to move
      const a = botActions(runner, rows), L = a.left && (held.left -= dt) <= 0, R = a.right && (held.right -= dt) <= 0;
      if (L) held.left = 0.15; if (!a.left) held.left = 0; if (R) held.right = 0.15; if (!a.right) held.right = 0;
      runner.act({ left: L, right: R, jump: a.jump, slide: a.slide }); prevAct = a;
    }
    stepRun(run, rows, dt); t += dt;
  }
  const crash = runner.events.find((e) => e[0] === 'crash');
  return { seed, s: Math.round(runner.s), coins: runner.coins, dead: runner.dead, crash: crash ? crash[1] : null, t: Math.round(t), speed: +runner.speed.toFixed(1) };
}

const out = { rows: { checked: 0, blocked: 0, kinds: {} }, bot: [], idle: [], dense: [] };
for (let seed = 1; seed <= 20; seed++) {
  const st = new Street(seed);
  for (let i = 0; i < 200; i++) {
    const row = st.next(RUN.startSpeed + i * 0.1); out.rows.checked++;
    for (const o of row.items) out.rows.kinds[o.kind] = (out.rows.kinds[o.kind] || 0) + 1;
    const passable = LANES.some((l) => { const o = row.items.find((x) => x.lane === l); return !o || KIND[o.kind].how !== 'dodge'; });
    if (!passable) out.rows.blocked++;
  }
}
for (let seed = 1; seed <= 12; seed++) out.bot.push(play(seed));
for (let seed = 1; seed <= 4; seed++) out.idle.push(play(seed, { bot: false }));
for (let seed = 1; seed <= 4; seed++) out.dense.push(play(seed, { density: 1.3, limit: 2000 }));
const a = play(5), b = play(5); out.deterministic = a.s === b.s && a.coins === b.coins;
console.log(JSON.stringify(out));
