import Phaser from 'phaser';
import { W, H, label, cfgOf, hex, sfx, floatText, FONT } from '../../../ui_system/Ui';
import { Story, STATS, type Stat } from '../../../story_system/Story';
import { SAVE_KEY } from './MainMenuScene';

const BG: Record<string, [number, number]> = { dusk: [0x3b2a4a, 0xe08a5a], night: [0x0a1020, 0x1c2a52], cellar: [0x120d0a, 0x3a2a1e], dawn: [0x4a6fa5, 0xf4cf8a], cliff: [0x1a2236, 0x4c5f86] };
const STAT_COLOR: Record<Stat, string> = { trust: '#7fe0a2', nerve: '#ff9d7a', clues: '#7fb5ff' };

export class StoryScene extends Phaser.Scene {
  private story!: Story;
  private layer!: Phaser.GameObjects.Container;
  private body!: Phaser.GameObjects.Text;
  private full = '';
  private typed = 0;
  private typing = false;
  private statText: Record<Stat, Phaser.GameObjects.Text> = {} as never;
  private choiceObjs: Phaser.GameObjects.GameObject[] = [];
  private busy = false;
  constructor() { super('Story'); }

  create(data: { load?: boolean }) {
    const cfg = cfgOf(this);
    this.story = new Story({ difficulty: (['easy', 'normal', 'hard'].includes(cfg.difficulty) ? cfg.difficulty : 'normal') as 'easy' | 'normal' | 'hard' });
    if (data?.load) { try { const raw = localStorage.getItem(SAVE_KEY); if (raw) this.story.load(JSON.parse(raw)); } catch { /* ignore a bad save */ } }
    this.layer = this.add.container(0, 0);
    this.statText = {} as never;
    STATS.forEach((s, i) => { this.statText[s] = this.add.text(18 + i * 150, 14, '', { ...FONT, fontSize: '15px', color: STAT_COLOR[s], stroke: '#000', strokeThickness: 3 }).setDepth(20); });
    this.add.rectangle(W / 2, 296, W - 40, 100, 0x0b1224, 0.92).setStrokeStyle(2, hex(cfg.accent), 0.9).setDepth(10);
    this.body = this.add.text(48, 256, '', { ...FONT, fontSize: '16px', wordWrap: { width: W - 120 }, lineSpacing: 4 }).setDepth(11);
    this.input.on('pointerdown', () => this.skip());
    this.input.keyboard?.on('keydown-SPACE', () => this.skip());
    [1, 2, 3, 4, 5].forEach((n) => this.input.keyboard?.on('keydown-' + ['ONE', 'TWO', 'THREE', 'FOUR', 'FIVE'][n - 1], () => this.pick(n - 1)));
    this.show();
    (window as any).__story = this.story;
  }

  private skip() { if (this.typing) { this.typed = this.full.length; this.body.setText(this.full); this.typing = false; this.showChoices(); } }

  private show() {
    const n = this.story.node, cfg = cfgOf(this);
    this.layer.removeAll(true);
    const [top, bot] = BG[n.bg] ?? BG.night;
    const g = this.add.graphics(); g.fillGradientStyle(top, top, bot, bot, 1); g.fillRect(0, 0, W, 240); this.layer.add(g);
    if (n.bg === 'night' || n.bg === 'cellar') for (let i = 0; i < 40; i++) this.layer.add(this.add.rectangle((i * 197) % W, (i * 71) % 180, 2, 2, 0xffffff, 0.4 + (i % 4) * 0.12));
    if (n.bg !== 'cellar') this.layer.add(this.add.rectangle(W - 190, 240, 40, 150, 0xd9d4c4).setOrigin(0.5, 1));
    if (n.bg !== 'cellar') this.layer.add(this.add.rectangle(W - 190, 90, 52, 22, 0xf2c46d).setAlpha(n.bg === 'dawn' ? 0.3 : 1));
    this.layer.add(this.add.rectangle(W / 2, 240, W, 40, n.bg === 'cellar' ? 0x2a1d14 : 0x1c2433).setOrigin(0.5, 0));
    if (n.tile) {
      const key = n.portrait && this.textures.exists('p_' + n.portrait) ? 'p_' + n.portrait : 't' + n.tile;
      const p = this.add.image(190, key[0] === 'p' ? 212 : 150, key); if (key[0] === 'p') p.setOrigin(0.5, 1).setScale(174 / p.height); else p.setScale(8);
      this.layer.add(p); p.setAlpha(0); this.tweens.add({ targets: p, alpha: 1, duration: 300 }); this.layer.add(label(this, 190, 226, n.speaker ?? '', 16, cfg.accent).setDepth(5));
    }
    if (n.ending) { const t = this.add.text(W / 2, 70, n.ending.title, { ...FONT, fontSize: '40px', color: cfg.accent, stroke: '#000', strokeThickness: 6 }).setOrigin(0.5); this.layer.add(t); }
    this.refreshStats();
    this.full = n.text; this.typed = 0; this.body.setText(''); this.clearChoices();
    const speed = Number(cfg.textSpeed) || 0;
    if (speed <= 0) { this.body.setText(this.full); this.typing = false; this.showChoices(); return; }
    this.typing = true;
    this.time.removeAllEvents();
    this.time.addEvent({ delay: Math.max(8, 1000 / speed), repeat: this.full.length, callback: () => { if (!this.typing) return; this.typed++; this.body.setText(this.full.slice(0, this.typed)); if (this.typed >= this.full.length) { this.typing = false; this.showChoices(); } } });
  }

  private refreshStats() { for (const s of STATS) this.statText[s].setText(s.toUpperCase() + ' ' + this.story.stats[s]); }

  private clearChoices() { this.choiceObjs.forEach((o) => o.destroy()); this.choiceObjs = []; }

  private showChoices() {
    this.clearChoices();
    if (this.story.ended) {
      const b = this.add.image(W / 2, 420, 'btn_big').setInteractive({ useHandCursor: true }).setDepth(12), t = label(this, W / 2, 420, 'SEE YOUR RESULT', 15).setDepth(13);
      b.on('pointerdown', () => this.finish()); this.choiceObjs.push(b, t); this.input.keyboard?.once('keydown-ENTER', () => this.finish());
      return;
    }
    const list = this.story.choices();
    list.forEach(({ i, c, ok }, k) => {
      const y = 372 + k * 44;
      const img = this.add.image(W / 2, y, 'choice').setDepth(12).setAlpha(ok ? 1 : 0.35).setScale(1.1, 0.9);
      const need = c.req ? STATS.filter((s) => c.req![s]).map((s) => s.toUpperCase() + ' ' + this.story.need(c.req!, s)).join(', ') : '';
      const t = this.add.text(W / 2, y, `${i + 1}. ${c.text}${ok || !need ? '' : '  [needs ' + need + ']'}`, { ...FONT, fontSize: '14px', color: ok ? '#ffffff' : '#8a93ad' }).setOrigin(0.5).setDepth(13);
      if (ok) { img.setInteractive({ useHandCursor: true }).on('pointerover', () => img.setTint(0xbbd0ff)).on('pointerout', () => img.clearTint()).on('pointerdown', (_p: unknown, _x: unknown, _y: unknown, e: Phaser.Types.Input.EventData) => { e?.stopPropagation?.(); this.pick(i); }); }
      this.choiceObjs.push(img, t);
    });
  }

  private pick(i: number) {
    if (this.busy || this.typing || this.story.ended) return;
    const before = { ...this.story.stats };
    if (!this.story.choose(i)) { sfx(this, 'error_004'); return; }
    sfx(this, 'click_001');
    this.busy = true;
    for (const s of STATS) { const d = this.story.stats[s] - before[s]; if (d) floatText(this, 60 + STATS.indexOf(s) * 150, 52, (d > 0 ? '+' : '') + d, STAT_COLOR[s], 20); }
    try { localStorage.setItem(SAVE_KEY, JSON.stringify(this.story.save())); } catch { /* private mode */ }
    this.time.delayedCall(220, () => { this.busy = false; this.show(); });
  }

  private finish() {
    const e = this.story.node.ending!;
    sfx(this, 'confirmation_001');
    this.scene.start('GameOver', { title: e.title, verdict: e.verdict, text: this.story.node.text, tier: e.tier, score: this.story.score(), stats: { ...this.story.stats }, steps: this.story.path.length });
  }
}
