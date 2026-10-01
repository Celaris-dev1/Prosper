// Headless RPG runs: a sensible bot, a guard-spam bot and an attack-only bot play whole runs with the real Battle/Run rules.
import { Run, mulberry } from '../../conductor/skill_seeds/phaser__rpg_battle__small/units/rpg_system/Battle.ts';
import { SKILLS } from '../../conductor/skill_seeds/phaser__rpg_battle__small/units/rpg_system/Data.ts';

function play(seed, policy, opts = {}) {
  const rng = mulberry(seed), run = new Run(opts); let turns = 0;
  while (!run.finished) {
    const b = run.start(rng);
    for (let guard = 0; guard < 600; guard++) {
      const u = b.next(); b.events.length = 0; if (!u) break; turns++;
      if (u.side === 'enemy') b.enemyAct(); else policy(b, u);
      b.events.length = 0;
    }
    if (b.over === 'lose') return { won: false, encounter: run.encounter, turns };
    b.award(); run.encounter++; if (run.finished) break;
    run.rest(); run.bless(run.offers(rng)[0]);
  }
  return { won: true, encounter: run.encounter, turns, alive: run.party.filter((p) => p.hp > 0).length };
}

const smart = (b, u) => {
  const hurt = b.alive('party').sort((a, c) => a.hp / a.max.hp - c.hp / c.max.hp)[0], foes = b.alive('enemy').sort((a, c) => a.hp - c.hp);
  if (u.id === 'cleric' && hurt.hp / hurt.max.hp < 0.5 && u.mp >= 8) return b.heroAct('heal', hurt);
  if (hurt.hp / hurt.max.hp < 0.3 && b.potions > 0) return b.heroAct('item', hurt);
  if (u.id === 'mage' && foes.length >= 3 && u.mp >= 18) return b.heroAct('blizzard');
  if (u.id === 'mage' && u.mp >= 10) return b.heroAct('fire', foes[foes.length - 1]);
  if (u.id === 'knight' && foes.length >= 3 && u.mp >= 8) return b.heroAct('cleave');
  if (u.id === 'cleric' && u.mp >= 6) return b.heroAct('smite', foes[0]);
  if (u.mp < 10 && u.id !== 'knight' && b.rng() < 0.3) return b.heroAct('guard');
  return b.heroAct(u.skills[0], u.id === 'knight' || u.id === 'cleric' ? foes[0] : foes[foes.length - 1]);
};
const guardSpam = (b, u) => b.heroAct('guard');
const attackOnly = (b, u) => { const foes = b.alive('enemy'); return b.heroAct(u.id === 'knight' ? 'slash' : u.skills[0], foes[0]) || b.heroAct('guard'); };

const seeds = Array.from({ length: 40 }, (_, i) => i + 1), rate = (p, o) => seeds.map((s) => play(s, p, o)).filter((r) => r.won).length / seeds.length;
const out = { smartNormal: rate(smart, {}), smartEasy: rate(smart, { difficulty: 'easy' }), smartHard: rate(smart, { difficulty: 'hard' }), guard: rate(guardSpam, {}), attackOnly: rate(attackOnly, {}), short: play(1, smart, { encounters: 3 }), sample: play(2, smart, {}) };
console.log(JSON.stringify(out));
if (process.env.RPG_DEBUG) { const hist = {}; for (const s of seeds) { const r = play(s, smart, {}); if (!r.won) hist[r.encounter] = (hist[r.encounter] || 0) + 1; } console.error('loss at encounter', JSON.stringify(hist)); }
