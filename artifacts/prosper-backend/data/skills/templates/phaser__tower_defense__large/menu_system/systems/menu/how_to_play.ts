/**
 * How-to-play overlay for the menu system.
 *
 * Renders a modal-style instructions panel on top of the current scene and
 * exposes a small open/close state machine. The overlay is purely additive:
 * it never mutates scene state beyond the display objects it owns.
 */

/** Keyboard key that closes the how-to-play overlay and returns to the menu. */
export const HOW_TO_PLAY_RETURN_KEY = 'Escape';

export interface HowToPlayLine {
  text: string;
  size?: number;
  color?: string;
}

export const DEFAULT_INSTRUCTIONS: HowToPlayLine[] = [
  { text: 'HOW TO PLAY', size: 28, color: '#ffffff' },
  { text: '', size: 12 },
  { text: 'Move: Arrow keys / WASD', size: 18 },
  { text: 'Jump: Space', size: 18 },
  { text: 'Pause: P', size: 18 },
  { text: 'Return to menu: Escape', size: 18 },
];

interface MinimalDisplayObject {
  destroy?: () => void;
  setDepth?: (depth: number) => any;
  setStrokeStyle?: (w: number, c: number, a?: number) => any;
  setOrigin?: (x: number, y: number) => any;
  setInteractive?: () => any;
  on?: (event: string, cb: () => void) => any;
}

interface MinimalScene {
  scale: { width: number; height: number };
  add: {
    container?: (x?: number, y?: number) => any;
    rectangle?: (x: number, y: number, w: number, h: number, color?: number) => any;
    text?: (x: number, y: number, text: string, style?: any) => any;
    image?: (x: number, y: number, key: string) => any;
  };
}

export class HowToPlayOverlay {
  protected scene: MinimalScene;
  protected container: any = null;
  protected open = false;

  constructor(scene: MinimalScene) {
    this.scene = scene;
  }

  /** True while the overlay is visible. */
  isOpen(): boolean {
    return this.open;
  }

  /** Build (if needed) and reveal the overlay. Idempotent. */
  show(): void {
    if (this.open) return;
    if (!this.container) this.build();
    if (this.container && typeof this.container.setVisible === 'function') {
      this.container.setVisible(true);
    }
    this.open = true;
  }

  /** Hide the overlay. Idempotent. */
  hide(): void {
    if (!this.open) return;
    if (this.container && typeof this.container.setVisible === 'function') {
      this.container.setVisible(false);
    }
    this.open = false;
  }

  /** Toggle overlay visibility. */
  toggle(): void {
    if (this.open) {
      this.hide();
    } else {
      this.show();
    }
  }

  /** Tear down all display objects owned by the overlay. */
  destroy(): void {
    if (this.container && typeof this.container.destroy === 'function') {
      this.container.destroy();
    }
    this.container = null;
    this.open = false;
  }

  /** Construct the panel display objects once. */
  protected build(): void {
    const { width, height } = this.scene.scale;
    const add = this.scene.add;

    let container: any = null;
    if (typeof add.container === 'function') {
      container = add.container(width / 2, height / 2);
    }

    const panelW = Math.min(width * 0.7, 640);
    const panelH = Math.min(height * 0.7, 460);

    if (typeof add.rectangle === 'function') {
      const backdrop = add.rectangle(width / 2, height / 2, width, height, 0x000000);
      if (typeof backdrop.setDepth === 'function') backdrop.setDepth(100);
      if (backdrop.setInteractive) backdrop.setInteractive();
      if (typeof backdrop.setAlpha === 'function') backdrop.setAlpha(0.6);
      if (container && typeof container.add === 'function') {
        container.add(backdrop);
      }
      if (typeof backdrop.on === 'function') {
        backdrop.on('pointerdown', () => this.hide());
      }

      const panel = add.rectangle(0, 0, panelW, panelH, 0x1c2431);
      if (typeof panel.setStrokeStyle === 'function') {
        panel.setStrokeStyle(3, 0xd9b26a, 1);
      }
      if (container && typeof container.add === 'function') {
        container.add(panel);
      }
    }

    if (typeof add.text === 'function') {
      const lines = DEFAULT_INSTRUCTIONS;
      const startY = -panelH / 2 + 40;
      for (let i = 0; i < lines.length; i++) {
        const line = lines[i];
        const label = add.text(0, startY + i * 34, line.text, {
          fontFamily: 'Arial, sans-serif',
          fontSize: `${line.size ?? 18}px`,
          color: line.color ?? '#e8e0c8',
          align: 'center',
        });
        if (typeof label.setOrigin === 'function') label.setOrigin(0.5, 0);
        if (container && typeof container.add === 'function') {
          container.add(label);
        }
      }

      const hint = add.text(0, panelH / 2 - 40, 'Press ESC or click to close', {
        fontFamily: 'Arial, sans-serif',
        fontSize: '14px',
        color: '#9aa4b2',
      });
      if (typeof hint.setOrigin === 'function') hint.setOrigin(0.5);
      if (container && typeof container.add === 'function') {
        container.add(hint);
      }
    }

    this.container = container;
    if (this.container && typeof this.container.setDepth === 'function') {
      this.container.setDepth(100);
    }
    if (this.container && typeof this.container.setVisible === 'function') {
      this.container.setVisible(false);
    }
  }
}

/**
 * Panel facade used by the main menu scene. Kept as a distinct export so the
 * importer (`main_menu_scene.ts`) can type-annotate the created panel.
 */
export class HowToPlayPanel extends HowToPlayOverlay {
  constructor(scene: MinimalScene) {
    super(scene);
  }
}

/**
 * Factory matching the import in `main_menu_scene.ts`.
 * Creates a fresh, unbuilt panel bound to the given scene.
 */
export function createHowToPlayPanel(scene: MinimalScene): HowToPlayPanel {
  return new HowToPlayPanel(scene);
}