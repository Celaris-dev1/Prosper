import Phaser from 'phaser';
import { W, H, label, button, bar, floatText, cfgOf, hex, sfx, Btn } from '../../../ui_system/Ui';
import { Economy, BUILDINGS, UPGRADES, fmt } from '../../../econ_system/Economy';
import { SAVE_KEY } from './MainMenuScene';

const GROWTH: Record<string, number> = { easy: 1.12, normal: 1.15, hard: 1.19 };
const TS = 48;                                                       // a 16px tile shown at x3
// house art per building: roof row + wall row tile ids (tiny-town)
const ART: Record<string, { roof: number[]; wall: number[] }> = {
  bakery: { roof: [64, 65, 66], wall: [84, 85, 87] }, farm: { roof: [52, 53, 54], wall: [72, 74, 75] }, mill: { roof: [60, 61, 62], wall: [84, 86, 75] },
  tavern: { roof: [64, 65, 66], wall: [88, 89, 91] }, smithy: { roof: [48, 49, 50], wall: [76, 90, 79] }, market: { roof: [52, 53, 54], wall: [88, 90, 91] }, castle: { roof: [48, 49, 50], wall: [76, 78, 79] },
};
const SLOT = (i: number) => ({ x: (i % 2 === 0 ? 1 : 6) * TS, y: (Math.floor(i / 2) * 3 + 0.4) * TS });

export class TownScene extends Phaser.Scene {
  eco!: Economy; houses = new Map<string, { objs: Phaser.GameObjects.Image[]; count: Phaser.GameObjects.Text; deco: Phaser.GameObjects.Image[]; slot: { x: number; y: number } }>();
  rows: { id: string; img: Phaser.GameObjects.Image; name: Phaser.GameObjects.Text; cost: Phaser.GameObjects.Text; rate: Phaser.GameObjects.Text }[] = [];
  upBtns: Btn[] = []; coinsT!: Phaser.GameObjects.Text; incomeT!: Phaser.GameObjects.Text; goalBar!: ReturnType<typeof bar>; goalT!: Phaser.GameObjects.Text; expandBtn!: Btn; hint!: Phaser.GameObjects.Text;
  gold: Phaser.GameObjects.Image | null = null; goldTimer = 25; saveTimer = 4; sureT = 0; ended = false; shown: Record<string, number> = {}; lastClick = 0;
  constructor() { super('Town'); }

  create(data: { load?: boolean }) {
    const cfg = cfgOf(this); this.ended = false; this.houses.clear(); this.rows = []; this.upBtns = []; this.gold = null; this.goldTimer = 25; this.sureT = 0; this.shown = {};
    this.eco = new Economy({ goal: cfg.goal, growth: GROWTH[cfg.difficulty] || 1.15, click: cfg.clickPower });
    if (data && data.load) { try { this.eco.load(JSON.parse(localStorage.getItem(SAVE_KEY) || 'null')); } catch { /* fresh game */ } }
    this.drawTown(); this.drawPanel(cfg);
    this.input.on('pointerdown', (p: Phaser.Input.Pointer) => { if (p.x < 480 && !this.ended) this.work(p.x, p.y); });
    this.input.keyboard?.on('keydown', (e: KeyboardEvent) => { const k = '1234567'.indexOf(e.key); if (k >= 0) this.buy(BUILDINGS[k].id); if (e.key === 'u' || e.key === 'U') this.buyUpgrade(0); if (e.key === ' ') { this.work(240, 270); e.preventDefault(); } });
    this.events.once('shutdown', () => this.save());
    this.refresh(true);
  }

  // ── the town on the left ──────────────────────────────────────────────────
  private drawTown() {
    const grass = [0, 0, 0, 1, 0, 2, 0, 0], road = [25, 25, 14];
    for (let ty = 0; ty < 11; ty++) for (let tx = 0; tx < 10; tx++) {
      const road_ = tx === 4 || tx === 5, id = road_ ? 'dirt' : grass[(tx * 7 + ty * 3 + 1) % grass.length];
      this.add.image(tx * TS, ty * TS, 't' + (road_ ? (tx === 4 ? 24 : 26) : id)).setOrigin(0).setScale(3);
    }
    BUILDINGS.forEach((b, i) => {
      const slot = SLOT(i), art = ART[b.id], objs: Phaser.GameObjects.Image[] = [];
      art.roof.forEach((t, k) => objs.push(this.add.image(slot.x + k * TS, slot.y, 't' + t).setOrigin(0).setScale(3)));
      art.wall.forEach((t, k) => objs.push(this.add.image(slot.x + k * TS, slot.y + TS, 't' + t).setOrigin(0).setScale(3)));
      const deco = [this.add.image(slot.x - 6, slot.y + TS * 1.55, 't16').setOrigin(0.5, 1).setScale(3).setVisible(false), this.add.image(slot.x + TS * 3 + 6, slot.y + TS * 2, 't81').setOrigin(0.5, 1).setScale(3).setVisible(false)];
      const count = label(this, slot.x + TS * 1.5, slot.y + TS * 2.15, '', 13, '#fff').setDepth(5);
      this.houses.set(b.id, { objs, count, deco, slot });
    });
    this.add.image(5 * TS, 10 * TS + 4, 't83').setOrigin(0.5, 1).setScale(3);
  }
  private poseHouse(id: string, owned: number, pop = false) {
    const h = this.houses.get(id)!; h.objs.forEach((o) => o.setAlpha(owned > 0 ? 1 : 0.18).setTint(owned > 0 ? 0xffffff : 0x8899aa));
    h.count.setText(owned > 0 ? `${BUILDINGS.find((b) => b.id === id)!.name} x${owned}` : '');
    h.deco[0].setVisible(owned >= 10); h.deco[1].setVisible(owned >= 25);
    if (pop) this.tweens.add({ targets: h.objs, scaleX: 3.3, scaleY: 3.3, duration: 90, yoyo: true });
  }

  // ── the shop on the right ─────────────────────────────────────────────────
  private drawPanel(cfg: ReturnType<typeof cfgOf>) {
    this.add.rectangle(480, 0, 480, 540, 0x16261b).setOrigin(0); this.add.rectangle(480, 0, 3, 540, hex(cfg.accent)).setOrigin(0);
    this.coinsT = label(this, 720, 34, '0', 38, cfg.accent); this.incomeT = label(this, 720, 70, '', 16, '#bfe3b4');
    this.goalBar = bar(this, 500, 96, 440, 10, 0x7ad66b); this.goalT = label(this, 720, 112, '', 12, '#9fc79a');
    BUILDINGS.forEach((b, i) => {
      const y = 146 + i * 46, img = this.add.image(715, y, 'row').setInteractive({ useHandCursor: true }); img.on('pointerdown', () => this.buy(b.id));
      this.add.image(500, y, 't' + ART[b.id].roof[1]).setScale(2.4); this.add.image(500, y + 9, 't' + ART[b.id].wall[1]).setScale(1.2).setAlpha(0);
      const name = this.add.text(526, y - 14, '', { fontFamily: 'monospace', fontSize: '15px', color: '#fff' }), rate = this.add.text(526, y + 3, '', { fontFamily: 'monospace', fontSize: '11px', color: '#9fc79a' });
      const cost = this.add.text(930, y - 8, '', { fontFamily: 'monospace', fontSize: '16px', color: '#ffd23f' }).setOrigin(1, 0);
      img.on('pointerover', () => img.setTint(0xd0ffd0)).on('pointerout', () => img.clearTint());
      this.rows.push({ id: b.id, img, name, cost, rate });
    });
    for (let i = 0; i < 3; i++) { const bt = button(this, 560 + i * 155, 484, '', () => this.buyUpgrade(i)); bt.img.setDisplaySize(150, 52); bt.text.setFontSize(11).setWordWrapWidth(138).setAlign('center'); this.upBtns.push(bt); }
    this.expandBtn = button(this, 715, 522, 'EXPAND TOWN', () => this.expand(), 'btn'); this.expandBtn.img.setDisplaySize(300, 26); this.expandBtn.text.setFontSize(12);
    this.hint = label(this, 715, 453, 'upgrades (key U buys the first)', 11, '#9fc79a');
  }

  // ── actions ───────────────────────────────────────────────────────────────
  private work(x: number, y: number) {
    const v = this.eco.click(); floatText(this, x, y - 10, '+' + fmt(v), '#ffd23f', 20);
    const now = this.time.now; if (now - this.lastClick > 90) { sfx(this, 'handleCoins', 0.25); this.lastClick = now; }
    const c = this.add.image(x, y, 't93').setScale(2.5).setDepth(20); this.tweens.add({ targets: c, y: y - 40, alpha: 0, duration: 450, onComplete: () => c.destroy() });
  }
  private buy(id: string) {
    if (this.ended) return;
    if (!this.eco.buy(id)) { sfx(this, 'error_004', 0.4); this.tweens.add({ targets: this.rows.find((r) => r.id === id)!.img, x: 718, duration: 40, yoyo: true, repeat: 2, onComplete: () => this.rows.find((r) => r.id === id)!.img.setX(715) }); return; }
    sfx(this, 'confirmation_002', 0.5); this.poseHouse(id, this.eco.owned[id], true); this.refresh(true);
  }
  private buyUpgrade(i: number) {
    const u = this.eco.available().sort((a, b) => a.cost - b.cost)[i]; if (!u) return;
    if (!this.eco.upgrade(u.id)) { sfx(this, 'error_004', 0.4); return; }
    sfx(this, 'maximize_003', 0.5); floatText(this, 715, 440, u.name + '!', '#7ad66b', 18); this.refresh(true);
  }
  private expand() {
    if (!this.eco.expansionReady) { sfx(this, 'error_004', 0.4); return; }
    if (this.sureT <= 0) { this.sureT = 3; this.expandBtn.set(true, 'SURE? RESETS THE TOWN'); return; }
    this.eco.expand(); this.sureT = 0; sfx(this, 'powerUp3', 0.6); floatText(this, 240, 270, `EXPANDED  x${this.eco.bonus.toFixed(2)}`, '#7ad66b', 26);
    for (const b of BUILDINGS) this.poseHouse(b.id, 0); this.refresh(true);
  }
  private save() { try { localStorage.setItem(SAVE_KEY, JSON.stringify(this.eco.save())); } catch { /* private mode */ } }

  update(_t: number, dtMs: number) {
    if (this.ended) return; const dt = Math.min(0.25, dtMs / 1000);
    this.eco.tick(dt);
    this.goldTimer -= dt; if (this.goldTimer <= 0 && !this.gold) this.spawnGold();
    this.saveTimer -= dt; if (this.saveTimer <= 0) { this.saveTimer = 4; this.save(); }
    if (this.sureT > 0) { this.sureT -= dt; if (this.sureT <= 0) this.refresh(true); }
    this.refresh(false);
    if (this.eco.won) { this.ended = true; this.save(); const m = this.eco.time / 60; this.scene.start('GameOver', { score: Math.max(100, Math.round(60000 / (m + 1))), minutes: +m.toFixed(1), total: fmt(this.eco.total), clicks: this.eco.clicks }); }
  }
  private spawnGold() {
    const x = 60 + Math.random() * 360, y = 60 + Math.random() * 420;
    const g = this.add.image(x, y, 't93').setScale(5).setDepth(30).setInteractive({ useHandCursor: true }); this.gold = g;
    this.tweens.add({ targets: g, y: y - 14, duration: 500, yoyo: true, repeat: -1 }); this.tweens.add({ targets: g, scale: 5.6, duration: 350, yoyo: true, repeat: -1 });
    const done = () => { if (this.gold === g) this.gold = null; g.destroy(); this.goldTimer = 40 + Math.random() * 35; };
    g.on('pointerdown', () => { const v = this.eco.golden(); sfx(this, 'powerUp3', 0.6); floatText(this, x, y - 20, 'GOLDEN +' + fmt(v), '#ffd23f', 24); done(); });
    this.time.delayedCall(9000, () => { if (this.gold === g) done(); });
  }

  // ── redraw numbers (cheap: only when something changed) ───────────────────
  private refresh(force: boolean) {
    const e = this.eco, key = (k: string, v: number) => { const r = Math.floor(v * 10); if (!force && this.shown[k] === r) return false; this.shown[k] = r; return true; };
    if (key('coins', e.coins)) this.coinsT.setText(fmt(e.coins));
    if (key('inc', e.income)) this.incomeT.setText(`+${fmt(e.income)}/s   click +${fmt(e.clickValue)}${e.expansions ? `   town x${e.bonus.toFixed(2)}` : ''}`);
    this.goalBar.set(e.total / e.goal); if (key('goal', e.total / 1000)) this.goalT.setText(`GOAL ${fmt(e.total)} / ${fmt(e.goal)}`);
    for (const r of this.rows) {
      const b = BUILDINGS.find((x) => x.id === r.id)!, c = e.cost(r.id), ok = e.coins >= c;
      r.name.setText(`${BUILDINGS.indexOf(b) + 1} ${b.name}  x${e.owned[r.id]}`); r.rate.setText(`+${fmt(e.rate(r.id))}/s each · ${b.blurb}`); r.cost.setText(fmt(c)).setColor(ok ? '#ffd23f' : '#7a7a6a'); r.img.setAlpha(ok ? 1 : 0.7);
    }
    const av = e.available().sort((a, b) => a.cost - b.cost);
    this.upBtns.forEach((bt, i) => { const u = av[i]; if (!u) { bt.img.setVisible(false); bt.text.setVisible(false); return; } bt.img.setVisible(true); bt.text.setVisible(true); bt.set(e.coins >= u.cost, `${u.name}\n${u.blurb} · ${fmt(u.cost)}`); });
    if (e.expansionReady) this.expandBtn.set(true, this.sureT > 0 ? 'SURE? RESETS THE TOWN' : `EXPAND TOWN: +25% income forever`); else this.expandBtn.set(false, `Expansion at ${fmt(25000 * Math.pow(6, e.expansions))} coins earned`);
    for (const b of BUILDINGS) if (force) this.poseHouse(b.id, e.owned[b.id]);
  }
}
