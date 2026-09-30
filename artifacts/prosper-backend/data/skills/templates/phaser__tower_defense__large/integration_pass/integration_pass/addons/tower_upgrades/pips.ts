import Phaser from 'phaser';

/** Small pips (dots) under a tower showing its current upgrade level. */
export function drawPips(
  scene: Phaser.Scene,
  tower: any,
  level: number,
  maxLevel: number,
  container: Phaser.GameObjects.Container,
): void {
  const existing = container.getData(`pips_${tower.gx}_${tower.gy}`) as Phaser.GameObjects.Graphics | undefined;
  if (existing) { try { existing.destroy(); } catch { } }
  const g = scene.add.graphics().setDepth(7);
  const n = Math.min(maxLevel, Math.max(0, level));
  const r = 4;
  const gap = 11;
  const startX = tower.x - ((n - 1) * gap) / 2;
  const y = tower.y + 26;
  for (let i = 0; i < n; i++) {
    g.fillStyle(0x7fd8ff, 1);
    g.fillCircle(startX + i * gap, y, r);
    g.lineStyle(1, 0x0b0820, 1);
    g.strokeCircle(startX + i * gap, y, r);
  }
  container.setData(`pips_${tower.gx}_${tower.gy}`, g);
}

export function clearPips(container: Phaser.GameObjects.Container, tower: any): void {
  const key = `pips_${tower.gx}_${tower.gy}`;
  const g = container.getData(key) as Phaser.GameObjects.Graphics | undefined;
  if (g) { try { g.destroy(); } catch { } container.setData(key, null); }
}
