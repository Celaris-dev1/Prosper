// Night director: every night a growing horde walks in from the edge of the world; whatever is left at dawn burns up.
import * as THREE from 'three';
import { rng } from '../runtime/index.js';
import { SIZE } from '../world_system/World.js';
import { Zombie } from './Zombie.js';

export const hordeSize = (n, diff = 1) => Math.round((5 + 4 * n) * diff);

export class Nights {
  constructor(game, { seed = 1, hpScale = 1, countScale = 1 } = {}) {
    Object.assign(this, { game, hpScale, countScale });
    this.R = rng(seed * 131 + 7); this.zombies = []; this.events = []; this.spawned = 0; this.plan = 0; this.lastNight = -1; this.wasNight = false;
  }
  _spawnAt() {
    const side = Math.floor(this.R() * 4), u = 3 + this.R() * (SIZE - 6), e = 1.5;
    return new THREE.Vector3(side === 0 ? u : side === 1 ? u : side === 2 ? e : SIZE - e, 0, side === 0 ? e : side === 1 ? SIZE - e : u);
  }
  update(dt, clock) {
    if (clock.isNight && !this.wasNight) { this.lastNight = clock.night; this.plan = hordeSize(clock.night, this.countScale); this.spawned = 0; this.t = 0; this.events.push(['dusk', clock.night]); }
    if (!clock.isNight && this.wasNight) { for (const z of this.zombies) z.burn(); this.events.push(['dawn', this.lastNight]); }
    this.wasNight = clock.isNight;
    if (clock.isNight && this.spawned < this.plan) {
      this.t += dt; const due = Math.min(this.plan, Math.floor(this.t / 45 * this.plan) + 1);
      while (this.spawned < due) {
        const z = new Zombie(this.game, this._spawnAt(), { hp: 40 * this.hpScale * (1 + 0.15 * this.lastNight), speed: 2.3 + 0.12 * this.lastNight, damage: 9 + this.lastNight, variant: ['character-male-b', 'character-male-c', 'character-female-c', 'character-male-e'][this.spawned % 4] });
        this.game.scene.add(z.object); this.zombies.push(z); this.spawned++;
      }
    }
  }
  clear() { for (const z of this.zombies) this.game.scene.remove(z.object); this.zombies = []; this.spawned = 0; this.plan = 0; this.wasNight = false; }
}
