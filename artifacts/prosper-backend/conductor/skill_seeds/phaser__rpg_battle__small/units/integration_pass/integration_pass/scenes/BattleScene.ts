import Phaser from 'phaser';
import { W, H, label, button, bar, floatText, cfgOf, hex, sfx, Btn } from '../../../ui_system/Ui';
import { Run, Battle, Unit, Ev, mulberry } from '../../../rpg_system/Battle';
import { SKILLS, BLESSINGS, SkillId, ENCOUNTERS } from '../../../rpg_system/Data';

interface Spr { u: Unit; img: Phaser.GameObjects.Image; home: { x: number; y: number }; hp: ReturnType<typeof bar>; mp?: ReturnType<typeof bar>; txt: Phaser.GameObjects.Text; intent?: Phaser.GameObjects.Text }

export class BattleScene extends Phaser.Scene {
  run!: Run; battle!: Battle; rng!: () => number;
  sprites = new Map<number, Spr>(); extras: Phaser.GameObjects.GameObject[] = [];
  buttons: Btn[] = []; msg!: Phaser.GameObjects.Text; who!: Phaser.GameObjects.Text; arrow!: Phaser.GameObjects.Text; hint!: Phaser.GameObjects.Text; potionTxt!: Phaser.GameObjects.Text;
  mode: 'wait' | 'command' | 'target' = 'wait'; autoGuard = -1; pending: SkillId | 'item' | null = null; actor: Unit | null = null; score = 0; live = true;
  constructor() { super('Battle'); }

  create() {
    const cfg = cfgOf(this);
    this.live = true; this.sprites.clear(); this.extras = []; this.buttons = []; this.mode = 'wait'; this.score = 0;
    this.add.tileSprite(0, 0, W, H, 't0').setOrigin(0).setTileScale(4); this.add.rectangle(0, 0, W, 400, 0x000000, 0.35).setOrigin(0);
    this.add.rectangle(0, 400, W, 140, 0x0c0d1a, 0.96).setOrigin(0).setDepth(5); this.add.rectangle(0, 400, W, 3, hex(cfg.accent)).setOrigin(0).setDepth(6);
    this.msg = label(this, W / 2, 26, '', 18).setDepth(20); this.who = label(this, 110, 430, '', 16, cfg.accent).setDepth(10); this.hint = label(this, W / 2, 522, '', 13, '#9aa3d6').setDepth(10);
    this.potionTxt = label(this, 850, 430, '', 14, '#ff8a8a').setDepth(10);
    this.arrow = label(this, 0, 0, '▶', 24, cfg.accent).setDepth(15).setVisible(false);
    this.tweens.add({ targets: this.arrow, scaleX: 0.7, duration: 350, yoyo: true, repeat: -1 });
    this.run = new Run({ difficulty: cfg.difficulty, encounters: cfg.encounters, potions: cfg.potions }); this.rng = mulberry((Date.now() & 0xffffff) | 1);
    // commands: 1 = first skill, 2 = second skill, 3 = guard, 4 = potion; clicking an empty field picks the nearest target
    const xs = [130, 295, 460, 625, 790];
    for (let i = 0; i < 5; i++) this.buttons.push(button(this, xs[i], 482, "", () => this.command(i)));
    this.buttons.forEach((b) => { b.img.setDepth(10).setDisplaySize(156, 44); b.text.setDepth(11); });
    this.input.keyboard?.on('keydown', (e: KeyboardEvent) => { const k = '12345'.indexOf(e.key); if (k >= 0) this.command(k); if (e.key === 'e' || e.key === 'E') this.command(4); if (e.key === 'Escape' && this.mode === 'target') this.cancel(); });
    this.input.on('pointerdown', (p: Phaser.Input.Pointer) => { if (this.mode === 'target' && p.y < 400) this.pickAt(p.x, p.y); });
    this.events.once('shutdown', () => { this.live = false; });
    this.startBattle();
  }

  private wait(ms: number) { return new Promise<void>((r) => this.time.delayedCall(ms, () => r())); }
  private say(t: string) { this.msg.setText(t); }

  // ── set-up ─────────────────────────────────────────────────────────────────
  private startBattle() {
    for (const s of this.sprites.values()) { s.img.destroy(); s.hp.destroy(); s.mp?.destroy(); s.txt.destroy(); s.intent?.destroy(); }
    this.sprites.clear(); this.extras.forEach((o) => o.destroy()); this.extras = [];
    this.battle = this.run.start(this.rng); const b = this.battle;
    b.party.forEach((u, i) => this.addSprite(u, 175 + (i % 2) * 40, 100 + i * 100));
    const n = b.enemies.length, ys = n === 1 ? [210] : n === 2 ? [155, 275] : [112, 212, 312];
    b.enemies.forEach((u, i) => this.addSprite(u, 740 - (i % 2) * 50, ys[i] || 200 + i * 60));
    this.say(this.run.encounter === this.run.total - 1 ? 'The Crimson Demon blocks the way!' : `Fight ${this.run.encounter + 1} of ${this.run.total}`);
    sfx(this, 'handleCoins', 0.3);
    this.time.delayedCall(700, () => this.advance());
  }
  private addSprite(u: Unit, x: number, y: number) {
    const px = (u.side === 'party' ? 4 : 5) * u.scale, hh = 8 * px, img = this.add.image(x, y, 't' + u.tile).setScale(px).setDepth(3).setInteractive({ useHandCursor: true }); if (u.side === 'enemy') img.setFlipX(true);
    const bw = 96, hp = bar(this, x - bw / 2, y + hh + 4, bw, 9, u.side === 'party' ? 0x4cd964 : 0xe74c3c), txt = label(this, x, y + hh + 20, '', 12).setDepth(4);
    hp.objs.forEach((o) => o.setDepth(4)); let mp;
    if (u.side === 'party') { mp = bar(this, x - bw / 2, y + hh + 32, bw, 6, 0x4a90e2); mp.objs.forEach((o) => o.setDepth(4)); }
    const intent = u.side === 'enemy' ? label(this, x, y - hh - 10, '', 12, '#ffb36b').setDepth(4) : undefined;
    const s: Spr = { u, img, home: { x, y }, hp, mp, txt, intent }; this.sprites.set(u.uid, s);
    img.on('pointerdown', () => { if (this.mode === 'target') this.target(u); });
    this.refresh(s);
  }
  private refresh(s: Spr) {
    const u = s.u; s.hp.set(u.hp / u.max.hp); s.mp?.set(u.mp / Math.max(1, u.max.mp));
    s.txt.setText(`${u.name} ${u.side === 'party' ? 'L' + u.level + ' ' : ''}${u.hp}/${u.max.hp}${u.side === 'party' ? '  MP ' + u.mp : ''}${u.burn > 0 ? ' 🔥' : ''}${u.guard ? ' 🛡' : ''}`);
    if (s.intent) s.intent.setText(u.hp > 0 && u.intent ? '» ' + SKILLS[u.intent].name : '');
  }
  private refreshAll() { for (const s of this.sprites.values()) this.refresh(s); this.potionTxt.setText(`POTIONS ${this.battle.potions}`); }

  // ── turn flow ──────────────────────────────────────────────────────────────
  private async advance() {
    if (!this.live) return;
    const b = this.battle; this.mode = 'wait'; this.setButtons(null);
    const u = b.next(); await this.play(b.events.splice(0)); if (!this.live) return;
    if (!u) return this.finish();
    this.actor = u; this.arrow.setVisible(false);
    if (u.side === 'enemy') {
      const sk = SKILLS[u.intent || u.skills[0]]; this.say(`${u.name} uses ${sk.name}!`); this.pointAt(u);
      await this.wait(550); b.enemyAct(); await this.play(b.events.splice(0)); if (b.over) return this.finish(); return this.advance();
    }
    if (this.autoGuard === b.round) { this.say(`${u.name} guards`); b.heroAct('guard'); await this.play(b.events.splice(0)); if (!this.live) return; return b.over ? this.finish() : this.advance(); }
    this.say(`${u.name} — choose a command`); this.who.setText(u.name.toUpperCase());
    this.pointAt(u);
    this.mode = 'command'; this.setButtons(u); this.hint.setText('keys 1-5 or click a command');
  }
  private pointAt(u: Unit) { const s = this.sprites.get(u.uid)!, w = 8 * (u.side === 'party' ? 4 : 5) * u.scale; this.arrow.setText(u.side === 'party' ? '▶' : '◀').setPosition(s.home.x + (u.side === 'party' ? -w - 14 : w + 14), s.home.y).setVisible(true); }
  private setButtons(u: Unit | null) {
    const b = this.battle;
    if (!u) { this.buttons.forEach((x) => { x.text.setText(''); x.set(false); x.img.setVisible(false); x.text.setVisible(false); }); this.who.setText(''); this.hint.setText(''); return; }
    this.buttons.forEach((x) => { x.img.setVisible(true); x.text.setVisible(true); });
    const [a, c] = u.skills.map((k) => SKILLS[k]);
    this.buttons[0].set(u.mp >= a.mp, `1 ${a.name}${a.mp ? ' ' + a.mp : ''}`); this.buttons[1].set(u.mp >= c.mp, `2 ${c.name}${c.mp ? ' ' + c.mp : ''}`);
    this.buttons[2].set(true, '3 Guard'); this.buttons[3].set(b.potions > 0, `4 Potion x${b.potions}`); this.buttons[4].set(true, 'End Round');
  }
  private command(i: number) {
    if (this.mode === 'target') this.cancel();
    if (this.mode !== 'command' || !this.actor) return;
    const u = this.actor, b = this.battle;
    if (!this.buttons[i].img.visible || this.buttons[i].img.alpha < 1) { sfx(this, 'error_004', 0.4); return; }
    sfx(this, 'click_001', 0.5);
    if (i === 4) { this.autoGuard = b.round; return this.act('guard'); }       // End Round: this hero and every hero still waiting guard, then the enemies move
    const skill: SkillId | 'item' = i === 0 ? u.skills[0] : i === 1 ? u.skills[1] : i === 2 ? 'guard' : 'item';
    const kind = skill === 'item' ? 'ally' : SKILLS[skill].target;
    if (kind === 'enemy') { const live = b.alive('enemy'); if (live.length === 1) return this.act(skill, live[0]); }
    if (kind === 'enemy' || kind === 'ally') { this.pending = skill; this.mode = 'target'; this.hint.setText(kind === 'enemy' ? 'pick a target (click an enemy, Esc cancels)' : 'pick an ally (click a hero, Esc cancels)'); this.say(kind === 'enemy' ? 'Choose a target' : 'Choose an ally'); return; }
    this.act(skill);
  }
  private cancel() { this.mode = 'command'; this.pending = null; this.hint.setText('keys 1-5 or click a command'); this.say(`${this.actor?.name} — choose a command`); }
  private pickAt(x: number, y: number) {
    const side = this.pending === 'item' || (this.pending && SKILLS[this.pending as SkillId].target === 'ally') ? 'party' : 'enemy';
    let best: Unit | null = null, bd = 1e9;
    for (const s of this.sprites.values()) if (s.u.side === side && s.u.hp > 0) { const d = Phaser.Math.Distance.Between(x, y, s.home.x, s.home.y); if (d < bd) { bd = d; best = s.u; } }
    if (best) this.target(best);
  }
  private target(u: Unit) {
    const side = this.pending === 'item' || (this.pending && SKILLS[this.pending as SkillId].target === 'ally') ? 'party' : 'enemy';
    if (u.side !== side || u.hp <= 0 || !this.pending) return; this.act(this.pending, u);
  }
  private async act(skill: SkillId | 'item', target?: Unit) {
    const b = this.battle; this.mode = 'wait'; this.pending = null;
    if (!b.heroAct(skill, target)) { sfx(this, 'error_004', 0.4); this.mode = 'command'; return; }
    this.arrow.setVisible(false); this.setButtons(null);
    await this.play(b.events.splice(0)); if (!this.live) return;
    if (b.over) return this.finish(); this.advance();
  }

  // ── animation of battle events ─────────────────────────────────────────────
  private async play(events: Ev[]) {
    for (const e of events) {
      if (!this.live) return;
      if (e.type === 'hit') {
        const a = this.sprites.get(e.src.uid)!, d = this.sprites.get(e.dst.uid)!, dir = e.src.side === 'party' ? 1 : -1;
        const sk = SKILLS[e.skill]; this.say(`${e.src.name} ${sk.name} → ${e.dst.name}`);
        if (sk.target !== 'allEnemies' || e === events.find((x) => x.type === 'hit')) this.tweens.add({ targets: a.img, x: a.home.x + 40 * dir, duration: 110, yoyo: true });
        sfx(this, e.crit ? 'impactMetal_heavy_000' : sk.stat === 'mag' ? 'zap1' : e.src.side === 'party' ? 'knifeSlice' : 'impactPunch_medium_000', 0.6);
        await this.wait(120); this.flash(d.img); sfx(this, 'impactPunch_medium_000', 0.35);
        floatText(this, d.home.x, d.home.y - 40, (e.crit ? '!' : '') + e.amount, e.dst.side === 'party' ? '#ff6b6b' : '#ffd23f', e.crit ? 32 : 24);
        this.tweens.add({ targets: d.img, x: d.home.x + 8 * dir, duration: 40, yoyo: true, repeat: 3, onComplete: () => d.img.setX(d.home.x) });
        if (e.amount >= e.dst.max.hp * 0.3) this.cameras.main.shake(150, 0.004);
        this.refresh(d); await this.wait(360);
      } else if (e.type === 'heal' || e.type === 'item') {
        const d = this.sprites.get(e.dst.uid)!; sfx(this, 'powerUp1', 0.5); if (e.type === 'item') this.say(`${e.src.name} uses a potion`);
        floatText(this, d.home.x, d.home.y - 40, '+' + e.amount, '#6df28a'); this.refresh(d); this.refreshAll(); await this.wait(420);
      } else if (e.type === 'burn') {
        const d = this.sprites.get(e.dst.uid)!; floatText(this, d.home.x, d.home.y - 40, '-' + e.amount, '#ff9a3c', 20); this.flash(d.img, 0xff9a3c); this.refresh(d); await this.wait(280);
      } else if (e.type === 'guard') {
        const s = this.sprites.get(e.src.uid)!; floatText(this, s.home.x, s.home.y - 40, 'GUARD', '#9fd0ff', 20); this.refresh(s); await this.wait(300);
      } else if (e.type === 'down') {
        const d = this.sprites.get(e.dst.uid)!; sfx(this, 'impactSoft_heavy_000', 0.5); this.refresh(d);
        this.tweens.add({ targets: [d.img], alpha: e.dst.side === 'enemy' ? 0 : 0.25, angle: e.dst.side === 'enemy' ? 0 : 90, duration: 450 }); d.intent?.setText(''); await this.wait(300);
      } else if (e.type === 'levelup') { sfx(this, 'confirmation_001', 0.6); const s = this.sprites.get(e.dst.uid)!; floatText(this, s.home.x, s.home.y - 60, 'LEVEL UP!', '#ffcf5a', 22); this.refresh(s); await this.wait(500); }
    }
    this.refreshAll();
  }
  private flash(img: Phaser.GameObjects.Image, tint = 0xffffff) { img.setTintFill(tint); this.time.delayedCall(90, () => img.clearTint()); }

  // ── end of battle ──────────────────────────────────────────────────────────
  private async finish() {
    const b = this.battle; this.setButtons(null); this.arrow.setVisible(false); this.mode = 'wait';
    if (b.over === 'lose') { this.say('The party has fallen…'); await this.wait(900); if (this.live) this.scene.start('GameOver', { won: false, score: this.scoreNow(), line: `fell in fight ${this.run.encounter + 1} of ${this.run.total}` }); return; }
    this.say(`Victory! +${b.enemies.reduce((n, e) => n + e.xp, 0)} XP`); sfx(this, 'jingles_NES05', 0.5);
    await this.wait(500); await this.play(b.award()); await this.wait(500);
    this.run.encounter++;
    if (this.run.finished) { await this.wait(400); if (this.live) this.scene.start('GameOver', { won: true, score: this.scoreNow(), line: 'the Crimson Demon is no more' }); return; }
    this.run.rest(); this.refreshAll(); this.offer();
  }
  private scoreNow() { const r = this.run; return r.encounter * 100 + r.party.filter((p) => p.hp > 0).length * 50 + Math.round(r.party.reduce((n, p) => n + p.hp, 0) / 10) + r.potions * 10 + (r.finished ? 500 : 0); }

  // after every fight: pick one of three blessings
  private offer() {
    const ids = this.run.offers(this.rng), cfg = cfgOf(this), items: Phaser.GameObjects.GameObject[] = [];
    const shade = this.add.rectangle(0, 0, W, H, 0x000000, 0.7).setOrigin(0).setDepth(30); items.push(shade);
    items.push(label(this, W / 2, 90, 'REST AND CHOOSE A BLESSING', 26, cfg.accent).setDepth(31)); items.push(label(this, W / 2, 130, 'The party recovers a little between fights.', 15, '#cfd6ff').setDepth(31));
    ids.forEach((id, i) => {
      const bl = BLESSINGS.find((x) => x.id === id)!, x = W / 2 - 280 + i * 280, y = 290;
      const card = this.add.image(x, y, 'btn_big').setScale(1, 3).setInteractive({ useHandCursor: true }).setDepth(31); items.push(card);
      items.push(label(this, x, y - 30, bl.name.toUpperCase(), 22).setDepth(32)); items.push(this.add.text(x, y + 10, bl.info, { ...{ fontFamily: 'monospace', color: '#cfd6ff' }, fontSize: '14px', wordWrap: { width: 220 }, align: 'center' }).setOrigin(0.5).setDepth(32));
      items.push(label(this, x, y + 60, String(i + 1), 14, '#9aa3d6').setDepth(32));
      const pick = () => { items.forEach((o) => o.destroy()); sfx(this, 'confirmation_001'); this.run.bless(id); this.refreshAll(); this.startBattle(); };
      card.on('pointerdown', pick); this.input.keyboard?.once('keydown-' + ['ONE', 'TWO', 'THREE'][i], () => { if (items[0].active) pick(); });
    });
    this.extras.push(...items);
  }
}
