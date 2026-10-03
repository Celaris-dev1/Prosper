// Platformer HUD on the runtime's UI kit.
export class Hud {
  constructor(game) {
    const ui = this.ui = game.ui;
    this.level = ui.chip('tl', 'LEVEL', '1');
    this.coins = ui.chip('tc', 'COINS', '0/0');
    this.lives = ui.chip('tr', 'LIVES', '♥♥♥');
    this.time = ui.chip('tr', 'TIME', '0:00');
  }
  update({ level, name, coins, total, lives, time }) {
    this.level.set(`${level} ${name}`);
    this.coins.set(`${coins}/${total}`);
    this.lives.set('♥'.repeat(Math.max(0, lives)) + '♡'.repeat(Math.max(0, 3 - lives)));
    const m = Math.floor(time / 60); this.time.set(`${m}:${String(Math.floor(time % 60)).padStart(2, '0')}`);
  }
}
