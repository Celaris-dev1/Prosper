import Phaser from 'phaser';

/** Display thresholds and formats shared by the HUD and scenes. */
export const HUD_CONSTANTS = {
  /** Maximum representable score (overflow is clamped, never wraps). */
  SCORE_MAX: 999_999_999,
  /** Maximum simultaneous life icons rendered in the HUD. */
  LIVES_MAX: 5,
  /** Starting lives for a fresh run. */
  LIVES_START: 3,
  /** Minimum ms between non-forced HUD refreshes (refresh timing). */
  REFRESH_MS: 100,
  /** localStorage key for the persistent best score. */
  BEST_SCORE_KEY: 'voidrunner.best_score',
  /** Score text template. */
  SCORE_LABEL: 'SCORE',
  BEST_LABEL: 'BEST',
  /** Font config for HUD text. */
  FONT_FAMILY: 'Arial, sans-serif',
  FONT_SIZE: 20,
  FONT_COLOR: '#ffffff',
  /** Spacing between life icons. */
  LIFE_SPACING: 40,
} as const;

export interface CombatHudOptions {
  scene: Phaser.Scene;
  /** Left margin for the HUD block. Defaults to 16. */
  x?: number;
  /** Top margin for the HUD block. Defaults to 16. */
  y?: number;
  /** Initial lives count. Defaults to HUD_CONSTANTS.LIVES_START. */
  lives?: number;
}

/**
 * In-game combat HUD overlay: lives (icon row), current score, and the
 * persistent best score. Score additions clamp at SCORE_MAX (no overflow),
 * best score is persisted to localStorage, and text refreshes are throttled
 * to REFRESH_MS unless forced.
 */
export class CombatHud {
  readonly scene: Phaser.Scene;

  private score = 0;
  private lives: number;
  private bestScore: number;
  private lastRefresh = 0;
  private dirty = true;
  private destroyed = false;

  private readonly originX: number;
  private readonly originY: number;

  readonly scoreText: Phaser.GameObjects.Text;
  readonly bestText: Phaser.GameObjects.Text;
  readonly lifeIcons: Phaser.GameObjects.Image[] = [];

  constructor(options: CombatHudOptions) {
    if (!options || !options.scene) {
      throw new Error('CombatHud requires a scene.');
    }
    this.scene = options.scene;
    this.originX = options.x ?? 16;
    this.originY = options.y ?? 16;
    this.lives = CombatHud.clampInt(options.lives ?? HUD_CONSTANTS.LIVES_START, 0, HUD_CONSTANTS.LIVES_MAX);
    this.bestScore = CombatHud.loadBestScore();

    const style: Phaser.Types.GameObjects.Text.TextStyle = {
      fontFamily: HUD_CONSTANTS.FONT_FAMILY,
      fontSize: `${HUD_CONSTANTS.FONT_SIZE}px`,
      color: HUD_CONSTANTS.FONT_COLOR,
    };

    this.scoreText = this.scene.add
      .text(this.originX, this.originY, CombatHud.formatScore(this.score, HUD_CONSTANTS.SCORE_LABEL), style)
      .setDepth(100)
      .setScrollFactor(0);

    this.bestText = this.scene.add
      .text(this.originX, this.originY + HUD_CONSTANTS.FONT_SIZE + 6, CombatHud.formatScore(this.bestScore, HUD_CONSTANTS.BEST_LABEL), style)
      .setDepth(100)
      .setScrollFactor(0);

    this.renderLives();
    this.scene.events.once(Phaser.Scenes.Events.SHUTDOWN, this.destroy, this);
    this.scene.events.once(Phaser.Scenes.Events.DESTROY, this.destroy, this);
  }

  /** Current score value. */
  getScore(): number {
    return this.score;
  }

  /** Current lives value. */
  getLives(): number {
    return this.lives;
  }

  /** Persisted best score. */
  getBestScore(): number {
    return this.bestScore;
  }

  /**
   * Add points to the score. Clamps at SCORE_MAX so the counter can never
   * overflow or wrap negative. Marks the HUD dirty for the next refresh.
   */
  addScore(points: number): number {
    const safe = CombatHud.clampInt(points, 0, HUD_CONSTANTS.SCORE_MAX);
    const next = this.score + safe;
    this.score = next > HUD_CONSTANTS.SCORE_MAX ? HUD_CONSTANTS.SCORE_MAX : next;
    this.dirty = true;
    if (this.score > this.bestScore) {
      this.bestScore = this.score;
      CombatHud.saveBestScore(this.bestScore);
    }
    return this.score;
  }

  /** Directly set the score (used when restoring state). */
  setScore(value: number): void {
    this.score = CombatHud.clampInt(value, 0, HUD_CONSTANTS.SCORE_MAX);
    if (this.score > this.bestScore) {
      this.bestScore = this.score;
      CombatHud.saveBestScore(this.bestScore);
    }
    this.dirty = true;
  }

  /** Set the lives count and refresh the icon row. */
  setLives(lives: number): void {
    this.lives = CombatHud.clampInt(lives, 0, HUD_CONSTANTS.LIVES_MAX);
    this.dirty = true;
  }

  /** Remove one life (floors at zero). Returns the new count. */
  loseLife(): number {
    this.setLives(this.lives - 1);
    return this.lives;
  }

  /** True when the player has no lives left. */
  isDead(): boolean {
    return this.lives <= 0;
  }

  /**
   * Frame update with refresh throttling: only rewrites text when dirty and
   * at least REFRESH_MS has passed since the last paint (unless forced).
   */
  update(time: number, force = false): void {
    if (this.destroyed) return;
    if (!this.dirty && !force) return;
    if (!force && time - this.lastRefresh < HUD_CONSTANTS.REFRESH_MS) return;
    this.lastRefresh = time;
    this.dirty = false;
    this.scoreText.setText(CombatHud.formatScore(this.score, HUD_CONSTANTS.SCORE_LABEL));
    this.bestText.setText(CombatHud.formatScore(this.bestScore, HUD_CONSTANTS.BEST_LABEL));
    this.renderLives();
  }

  /** Rebuild the life icon row from the current lives count. */
  private renderLives(): void {
    for (const icon of this.lifeIcons) icon.destroy();
    this.lifeIcons.length = 0;
    if (!this.scene.textures.exists('hud_life')) return;
    const baseY = this.originY + (HUD_CONSTANTS.FONT_SIZE + 6) * 2 + 14;
    for (let i = 0; i < this.lives; i += 1) {
      const icon = this.scene.add
        .image(this.originX + 16 + i * HUD_CONSTANTS.LIFE_SPACING, baseY, 'hud_life')
        .setDepth(100)
        .setScrollFactor(0);
      this.lifeIcons.push(icon);
    }
  }

  destroy(): void {
    if (this.destroyed) return;
    this.destroyed = true;
    this.scoreText.destroy();
    this.bestText.destroy();
    for (const icon of this.lifeIcons) icon.destroy();
    this.lifeIcons.length = 0;
  }

  /** Format a score for display: "SCORE  1,234". */
  static formatScore(value: number, label: string): string {
    const safe = CombatHud.clampInt(value, 0, HUD_CONSTANTS.SCORE_MAX);
    return `${label}  ${safe.toLocaleString('en-US')}`;
  }

  /** Load the persisted best score (0 when unavailable or corrupt). */
  static loadBestScore(): number {
    try {
      const raw = window.localStorage.getItem(HUD_CONSTANTS.BEST_SCORE_KEY);
      const parsed = Number.parseInt(raw ?? '0', 10);
      return Number.isFinite(parsed) ? CombatHud.clampInt(parsed, 0, HUD_CONSTANTS.SCORE_MAX) : 0;
    } catch {
      return 0;
    }
  }

  /** Persist the best score; silently ignores storage failures. */
  static saveBestScore(value: number): void {
    try {
      const safe = CombatHud.clampInt(value, 0, HUD_CONSTANTS.SCORE_MAX);
      window.localStorage.setItem(HUD_CONSTANTS.BEST_SCORE_KEY, String(safe));
    } catch {
      /* storage unavailable (private mode / quota) — best score stays in memory */
    }
  }

  private static clampInt(value: number, min: number, max: number): number {
    if (!Number.isFinite(value)) return min;
    const truncated = Math.trunc(value);
    return Math.min(max, Math.max(min, truncated));
  }
}