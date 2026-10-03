// Arena HUD on the runtime's UI kit: score, health bar and wave. (The menu, pause and game-over panels come from the kit.)
export class Hud {
  constructor(game, waves) {
    const ui = this.ui = game.ui;
    this.score = ui.chip('tl', 'SCORE', 0);
    this.health = ui.bar('tl', 'HEALTH');
    this.wave = ui.chip('tr', 'WAVE', `1/${waves}`);
    this.waves = waves;
  }
  update(score, health, maxHealth, wave) {
    this.score.set(score); this.health.set(Math.max(0, health) / maxHealth); this.wave.set(`${Math.min(wave, this.waves)}/${this.waves}`);
  }
}
