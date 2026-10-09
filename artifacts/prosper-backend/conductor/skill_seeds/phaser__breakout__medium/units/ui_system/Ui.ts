// Small Phaser helpers shared by the scenes: sound, buttons, bars, floating text and the knobs loaded from config.json.
import Phaser from 'phaser';

export const W = 960, H = 540;
export interface Cfg { title: string; difficulty: string; lives: number; paddleWidth: number; levels: number; powerups: boolean; accent: string; accent2: string }
export const DEFAULT_CFG: Cfg = { title: 'BRICK BREAK', difficulty: 'normal', lives: 3, paddleWidth: 110, levels: 5, powerups: true, accent: '#ffb347', accent2: '#5ad1ff' };
export const cfgOf = (scene: Phaser.Scene): Cfg => ({ ...DEFAULT_CFG, ...(scene.cache.json.get('config') || {}) });
export const hex = (c: string) => parseInt(c.replace('#', ''), 16);
/** Lighten (k > 0, towards white) or darken (k < 0, towards black) a 0xRRGGBB colour. */
export const shade = (c: number, k: number) => {
  const f = (v: number) => Math.round(k >= 0 ? v + (255 - v) * k : v * (1 + k));
  return (f((c >> 16) & 255) << 16) | (f((c >> 8) & 255) << 8) | f(c & 255);
};

export function sfx(scene: Phaser.Scene, key: string, volume = 0.6, rate = 1) {
  try { if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume, rate: rate * (0.96 + Math.random() * 0.08) }); } catch { /* audio is optional */ }
}

export const FONT = { fontFamily: 'monospace', color: '#ffffff' };
export const label = (scene: Phaser.Scene, x: number, y: number, text: string, size = 16, color = '#ffffff') =>
  scene.add.text(x, y, text, { ...FONT, fontSize: size + 'px', color, stroke: '#000', strokeThickness: 3 }).setOrigin(0.5);

// A rounded button texture shared by every button ('btn'); the label is a separate text object on top.
export function makeButtonTexture(scene: Phaser.Scene, key = 'btn', w = 180, h = 46, fill = 0x2a2f4a, line = 0xffcf5a) {
  if (scene.textures.exists(key)) return;
  const g = scene.add.graphics(); g.fillStyle(fill, 1).fillRoundedRect(0, 0, w, h, 8).lineStyle(2, line, 1).strokeRoundedRect(1, 1, w - 2, h - 2, 8);
  g.generateTexture(key, w, h); g.destroy();
}
export interface Btn { img: Phaser.GameObjects.Image; text: Phaser.GameObjects.Text; set(enabled: boolean, text?: string): void; destroy(): void }
export function button(scene: Phaser.Scene, x: number, y: number, text: string, onClick: () => void, key = 'btn'): Btn {
  const img = scene.add.image(x, y, key).setInteractive({ useHandCursor: true });
  const t = label(scene, x, y, text, 15);
  let on = true;
  img.on('pointerover', () => { if (on) img.setTint(0xbbd0ff); }).on('pointerout', () => img.clearTint()).on('pointerdown', () => { if (on) onClick(); });
  return { img, text: t, set(e: boolean, s?: string) { on = e; img.setAlpha(e ? 1 : 0.4); t.setAlpha(e ? 1 : 0.5); if (s !== undefined) t.setText(s); }, destroy() { img.destroy(); t.destroy(); } };
}

export function bar(scene: Phaser.Scene, x: number, y: number, w: number, h: number, color: number) {
  const back = scene.add.rectangle(x, y, w, h, 0x000000, 0.7).setOrigin(0, 0.5), fill = scene.add.rectangle(x, y, w, h - 2, color).setOrigin(0, 0.5);
  return { back, fill, set(f: number) { fill.width = Math.max(0, (w) * Phaser.Math.Clamp(f, 0, 1)); }, destroy() { back.destroy(); fill.destroy(); }, objs: [back, fill] };
}

export function floatText(scene: Phaser.Scene, x: number, y: number, text: string, color = '#ffffff', size = 24) {
  const t = label(scene, x, y, text, size, color).setDepth(50);
  scene.tweens.add({ targets: t, y: y - 46, alpha: 0, duration: 900, ease: 'Cubic.easeOut', onComplete: () => t.destroy() });
}

export const best = {
  get(key: string) { try { return Number(localStorage.getItem('prosper.best.' + key)) || 0; } catch { return 0; } },
  set(key: string, v: number) { try { localStorage.setItem('prosper.best.' + key, String(v)); } catch { /* private mode */ } },
};
