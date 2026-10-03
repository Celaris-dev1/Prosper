// Blood moon: every `every`-th night the horde is bigger and faster; living through it pays a bonus.

export const isBloodMoon = (night, every = 3) => every > 0 && (night + 1) % every === 0;
export const scalePlan = (plan, extra = 0.5) => Math.ceil(plan * (1 + extra));

export const addon = {
  id: 'blood_moon',
  needs: ['nights', 'me', 'addScore', 'isPlaying', 'toast', 'play'],
  install(host, opts) {
    const every = opts.every || 3, extra = opts.extraHorde ?? 0.5, speedUp = opts.speedUp || 1.3, bonus = opts.bonus || 250;
    let active = false, moons = 0, survived = 0;
    host.on('start', () => { active = false; moons = 0; survived = 0; });
    host.on('dusk', (n) => {
      if (!isBloodMoon(n, every)) { active = false; return; }
      active = true; moons++; const nights = host.cap('nights')(); nights.plan = scalePlan(nights.plan, extra);
      host.cap('toast')('BLOOD MOON: a bigger, faster horde'); host.cap('play')('dusk', { volume: 0.7 });
    });
    host.on('dawn', () => { if (active && !host.cap('me').dead) { survived++; host.cap('addScore')(bonus); host.cap('toast')(`BLOOD MOON SURVIVED +${bonus}`); } active = false; });
    return {
      update() {
        if (!active) return;
        for (const z of host.cap('nights')().zombies) if (!z._moon) { z._moon = true; z.speed *= speedUp; }
      },
      report: () => ({ active, moons, survived }),
      selfTest: async () => ({ ok: !isBloodMoon(0) && !isBloodMoon(1) && isBloodMoon(2) && isBloodMoon(5) && scalePlan(10) === 15 && scalePlan(7, 0.5) === 11, detail: 'nights 3 and 6 are blood moons' }),
    };
  },
};
