import { ProgressState } from './ProgressState.js';

interface HudImageLike {
  setOrigin?(x: number, y?: number): this;
  setScale?(value: number): this;
  setScrollFactor?(value: number): this;
  setDepth?(value: number): this;
  setTexture?(key: string): this;
  setVisible?(visible: boolean): this;
}

interface HudTextLike {
  setOrigin?(x: number, y?: number): this;
  setScrollFactor?(value: number): this;
  setDepth?(value: number): this;
  setText?(text: string): this;
}

interface HudSceneLike {
  add?: {
    image?: (x: number, y: number, key: string) => HudImageLike;
    text?: (x: number, y: number, text: string, style?: Record<string, unknown>) => HudTextLike;
  };
  textures?: { exists?: (key: string) => boolean };
}

export interface HudOverlayOptions {
  width?: number;
  maxLives?: number;
  depth?: number;
}

export class HudOverlay {
  private readonly textNodes: HudTextLike[] = [];
  private readonly heartIcons: HudImageLike[] = [];
  private readonly width: number;
  private readonly depth: number;

  constructor(
    private readonly scene: HudSceneLike,
    private readonly progress: ProgressState,
    options: HudOverlayOptions = {},
  ) {
    this.width = Number.isFinite(options.width) ? Math.max(320, Number(options.width)) : 960;
    this.depth = Number.isFinite(options.depth) ? Number(options.depth) : 100;
    const addText = scene.add?.text;
    if (typeof addText !== 'function') return;

    this.addText(24, 22, '');
    this.addText(this.width * 0.34, 22, '');
    this.addText(this.width * 0.58, 22, '');
    this.addText(this.width - 220, 22, '');

    const heartTextureExists = this.hasTexture('hud_heart');
    const emptyTextureExists = this.hasTexture('hud_heart_empty');
    const maxLives = Math.max(1, Math.min(20, Math.floor(options.maxLives ?? progress.maxLives)));
    const addImage = scene.add?.image;
    if (heartTextureExists && emptyTextureExists && typeof addImage === 'function') {
      for (let i = 0; i < maxLives; i++) {
        try {
          const icon = addImage.call(scene.add, 26 + i * 28, 62, 'hud_heart');
          icon.setOrigin?.(0, 0.5);
          icon.setScale?.(0.34);
          icon.setScrollFactor?.(0);
          icon.setDepth?.(this.depth);
          this.heartIcons.push(icon);
        } catch {
          this.heartIcons.length = 0;
          break;
        }
      }
    }
    this.refresh();
  }

  refresh(): void {
    const labels = [
      `SCORE ${this.progress.score}`,
      `CRYSTALS ${this.progress.crystals}`,
      `LIVES ${this.progress.lives}/${this.progress.maxLives}`,
      `LEVEL ${this.progress.level.toUpperCase()}`,
    ];
    this.textNodes.forEach((node, index) => node.setText?.(labels[index] ?? ''));

    if (this.heartIcons.length > 0) {
      const fullExists = this.hasTexture('hud_heart');
      const emptyExists = this.hasTexture('hud_heart_empty');
      this.heartIcons.forEach((icon, index) => {
        if (fullExists && emptyExists) icon.setTexture?.(index < this.progress.lives ? 'hud_heart' : 'hud_heart_empty');
        icon.setVisible?.(true);
      });
    }
  }

  destroy(): void {
    for (const node of this.textNodes) (node as HudTextLike & { destroy?: () => void }).destroy?.();
    for (const icon of this.heartIcons) (icon as HudImageLike & { destroy?: () => void }).destroy?.();
    this.textNodes.length = 0;
    this.heartIcons.length = 0;
  }

  private addText(x: number, y: number, text: string): void {
    try {
      const node = this.scene.add?.text?.(x, y, text, {
        fontFamily: 'Arial, sans-serif',
        fontSize: '18px',
        color: '#ffffff',
        stroke: '#20202a',
        strokeThickness: 4,
      });
      if (!node) return;
      node.setOrigin?.(0, 0.5);
      node.setScrollFactor?.(0);
      node.setDepth?.(this.depth);
      this.textNodes.push(node);
    } catch {
      // Text remains a graceful fallback when the renderer cannot create it.
    }
  }

  private hasTexture(key: string): boolean {
    try {
      return this.scene.textures?.exists?.(key) === true;
    } catch {
      return false;
    }
  }
}