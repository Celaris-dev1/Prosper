import Phaser from 'phaser';
import { GAME_WIDTH, GAME_HEIGHT, SCENE_KEYS, REGISTRY, RunResult } from '../../core_config/systems/core/config';
import { playSfx, readBestScore, writeBestScore } from '../../asset_system/systems/assets/audio';
import { addBackdrop } from '../../level_system/systems/level/parallax';

const STYLE: Phaser.Types.GameObjects.Text.TextStyle = {
  fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '28px', color: '#ffffff',
  stroke: '#2b2b44', strokeThickness: 6, align: 'center',
};

// Result screen for both outcomes (win and out of lives).
export class GameOverScene extends Phaser.Scene {
  constructor() {
    super(SCENE_KEYS.GAME_OVER);
  }

  create(): void {
    const r: RunResult = this.registry.get(REGISTRY.LAST_RESULT) ?? {
      won: false, score: 0, coins: 0, totalCoins: 0, stomps: 0, timeMs: 0,
    };
    const best = readBestScore();
    const newBest = r.score > best;
    if (newBest) writeBestScore(r.score);

    addBackdrop(this);
    this.add.text(GAME_WIDTH / 2, 110, r.won ? 'LEVEL COMPLETE!' : 'GAME OVER',
      { ...STYLE, fontSize: '64px', color: r.won ? '#ffd23f' : '#ff6b6b', strokeThickness: 10 }).setOrigin(0.5);
    this.add.image(GAME_WIDTH / 2, 210, r.won ? 'player_jump' : 'player_hit').setScale(0.7);
    const secs = (r.timeMs / 1000).toFixed(1);
    this.add.text(GAME_WIDTH / 2, 320,
      `Score ${r.score}${newBest ? '   NEW BEST!' : `   (best ${Math.max(best, r.score)})`}\n` +
      `Coins ${r.coins}/${r.totalCoins}   Slimes stomped ${r.stomps}   Time ${secs}s`, STYLE).setOrigin(0.5);
    const prompt = this.add.text(GAME_WIDTH / 2, 440, 'SPACE / tap: play again     M: menu', { ...STYLE, fontSize: '22px' }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 700, yoyo: true, repeat: -1 });
    this.cameras.main.fadeIn(300);

    const again = () => { playSfx(this, 'sfx_select'); this.scene.start(SCENE_KEYS.GAME); };
    const kb = this.input.keyboard!;
    kb.once('keydown-SPACE', again);
    kb.once('keydown-ENTER', again);
    kb.once('keydown-M', () => this.scene.start(SCENE_KEYS.MAIN_MENU));
    this.input.once('pointerdown', again);
  }
}
