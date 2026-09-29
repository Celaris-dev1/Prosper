import Phaser from 'phaser';
import { HUD, clampScore, formatScore } from '../constants';

export interface CombatHudOptions {
  scene: Phaser.Scene;
  initialLives?: number;
  initialScore?: number;
  /** Storage adapter; defaults to window.localStorage, injectable for tests. */
  storage?: Pick<Storage, 'getItem' | 'setItem'>;
}

/**
 * Combat HUD overlay: lives (icon row), score, and persistent best score.
 * Lives/score are mutated via addScore()/loseLife()/setLives() and the HUD
 * refreshes lazily — text is only rewritten when a value changes, and
 * update() throttles to HUD.REFRESH_MIN_INTERVAL_MS.
 */
export class CombatHud {
  readonly scene: Phaser.Scene;

  private lives: number;
  private score: number;
  private best: number;
  private lastRefresh = 0;
  private dirty = true;

  private readonly scoreText: Phaser.GameObjects.Text;
  private readonly bestText: Phaser.GameObjects.Text;
  private readonly lifeIcons: Phaser.GameObjects.Image[] = [];
  private readonly storage: Pick<Storage, 'getItem' | 'setItem'>;

  constructor(options: CombatHudOptions) {
    this.scene = options.scene;
    this.storage = options.storage ?? (typeof localStorage !== 'undefined'
      ? localStorage
      : { getItem: () => null, setItem: () => undefined });

    this.score = clampScore(options.initialScore ?? 0);
    this.lives = Math.max(0, Math.floor(options.initialLives ?? 3));
    this.best = this.loadBest();

    const { MARGIN_X, MARGIN_Y } = HUD;
    this.scoreText = options.scene.add
      .text(MARGIN_X, MARGIN_Y, this.scoreLine())
      .setFontSize(HUD.FONT_SIZE)
      .setFontFamily(HUD.FONT_FAMILY)
      .setColor(HUD.COLOR)
      .setDepth(100)
      .setScrollFactor(0);

    this.bestText = options.scene.add
      .text(MARGIN_X, MARGIN_Y + HUD.FONT_SIZE + 6, this.bestLine())
      .setFontSize(HUD.FONT_SIZE)
      .setFontFamily(HUD.FONT_FAMILY)
      .setColor(HUD.BEST_COLOR)
      .setDepth(100)
      .setScrollFactor(0);

    this.renderLives();
    this.refresh();

    options.scene.events.once(Phaser.Scenes.Events.SHUTDOWN, this.destroy, this);
    options.scene.events.once(Phaser.Scenes.Events.DESTROY, this.destroy, this);
  }

  get currentScore(): number { return this.score; }
  get currentBest(): number { return this.best; }
  get currentLives(): number { return this.lives; }

  /** Add points (clamped against overflow). Marks HUD dirty. */
  addScore(points: number): number {
    const before = this.score;
    this.score = clampScore(this.score + (Number.isFinite(points) ? points : 0));
    if (this.score !== before) this.dirty = true;
    if (this.score > this.best) {
      this.best = this.score;
      this.persistBest();
      this.dirty = true;
    }
    return this.score;
  }

  /** Remove one life; returns remaining lives (never below 0). */
  loseLife(): number {
    return this.setLives(this.lives - 1);
  }

  setLives(lives: number): number {
    const next = Math.max(0, Math.min(Math.floor(lives), HUD.MAX_LIFE_ICONS));
    if (next !== this.lives) this.dirty = true;
    this.lives = next;
    return this.lives;
  }

  /** Reset for a new run; keeps best score. */
  reset(initialLives = 3, initialScore = 0): void {
    this.lives = Math.max(0, Math.min(Math.floor(initialLives), HUD.MAX_LIFE_ICONS));
    this.score = clampScore(initialScore);
    this.dirty = true;
    this.refresh(true);
  }

  /** Frame-driven refresh with throttling; force=true bypasses the throttle. */
  update(time: number, force = false): void {
    if (!this.dirty) return;
    if (!force && time - this.lastRefresh < HUD.REFRESH_MIN_INTERVAL_MS) return;
    this.lastRefresh = time;
    this.refresh(true);
  }

  /** Immediately rewrite all HUD elements. */
  refresh(force = false): void {
    if (!force && !this.dirty) return;
    this.scoreText.setText(this.scoreLine());
    this.bestText.setText(this.bestLine());
    this.renderLives();
    this.dirty = false;
  }

  private scoreLine(): string {
    return `${HUD.SCORE_LABEL} ${formatScore(this.score)}`;
  }

  private bestLine(): string {
    return `${HUD.BEST_LABEL} ${formatScore(this.best)}`;
  }

  private renderLives(): void {
    const target = this.lives;
    while (this.lifeIcons.length < target) {
      const icon = this.scene.add
        .image(
          this.scene.scale.width - HUD.MARGIN_X
            - HUD.LIFE_ICON_SPACING * this.lifeIcons.length,
          HUD.MARGIN_Y + 13,
          'hud_life',
        )
        .setOrigin(1, 0.5)
        .setDepth(100)
        .setScrollFactor(0);
      this.lifeIcons.push(icon);
    }
    while (this.lifeIcons.length > target) {
      this.lifeIcons.pop()!.destroy();
    }
    // Low-lives warning tint
    const warn = target > 0 && target <= 1;
    this.lifeIcons.forEach((icon) => icon.setTint(warn ? 0xff4444 : 0xffffff));
  }

  private loadBest(): number {
    try {
      const raw = this.storage.getItem(HUD.BEST_SCORE_STORAGE_KEY);
      return clampScore(raw === null ? 0 : Number(raw));
    } catch {
      return 0;
    }
  }

  private persistBest(): void {
    try {
      this.storage.setItem(HUD.BEST_SCORE_STORAGE_KEY, String(this.best));
    } catch {
      /* storage unavailable (private mode) — best stays in-memory only */
    }
  }

  destroy(): void {
    this.scoreText.destroy();
    this.bestText.destroy();
    this.lifeIcons.forEach((icon) => icon.destroy());
    this.lifeIcons.length = 0;
  }
}