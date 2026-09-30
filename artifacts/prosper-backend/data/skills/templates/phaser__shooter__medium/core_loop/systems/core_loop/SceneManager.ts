import Phaser from 'phaser';

/** Authoritative scene keys for the whole game (matches the declared scene graph). */
export const SCENE_KEYS = {
  preloader: 'preloader',
  mainMenu: 'main_menu',
  game: 'game',
  gameOver: 'game_over',
  victory: 'victory',
} as const;

export type SceneKey = (typeof SCENE_KEYS)[keyof typeof SCENE_KEYS];

const STARTED = '__coreLoopStarted';

/**
 * Global scene transition helpers with guards:
 * - double-start guard (a scene already started this key is not restarted),
 * - missing scene guard (falls back to MainMenu),
 * - auto-pause on browser tab blur, resume on focus,
 * - window resize handling via Phaser Scale FIT mode.
 */
export class SceneManager {
  private game: Phaser.Game;
  private paused = false;
  private blurHandler: () => void;
  private focusHandler: () => void;

  constructor(game: Phaser.Game) {
    this.game = game;
    this.blurHandler = () => this.autoPause();
    this.focusHandler = () => this.autoResume();
    window.addEventListener('blur', this.blurHandler);
    window.addEventListener('focus', this.focusHandler);
    document.addEventListener('visibilitychange', this.blurHandler);
  }

  /** Start a scene safely; never double-starts, falls back to main_menu. */
  start(key: SceneKey, data?: Record<string, unknown>): boolean {
    const mgr = this.game.scene;
    const target = mgr.getScene(key);
    if (!target) {
      console.warn(`[SceneManager] scene "${key}" missing, falling back to main_menu`);
      return this.start(SCENE_KEYS.mainMenu);
    }
    if (target.scene.isActive() || (target as any)[STARTED]) {
      return false; // guard against double starts
    }
    (target as any)[STARTED] = true;
    mgr.start(key, data);
    return true;
  }

  /** Stop the active scene and start another (used for game -> game_over). */
  transition(from: SceneKey, to: SceneKey, data?: Record<string, unknown>): boolean {
    const mgr = this.game.scene;
    const src = mgr.getScene(from);
    if (src && src.scene.isActive()) {
      (src as any)[STARTED] = false;
      mgr.stop(from);
    }
    return this.start(to, data);
  }

  /** Pause the active gameplay scene (does nothing if already paused). */
  pause(): void {
    if (this.paused) return;
    const active = this.game.scene.getActiveScenes();
    for (const s of active) {
      if (s.scene.key === SCENE_KEYS.game) s.scene.pause();
    }
    this.paused = true;
  }

  resume(): void {
    if (!this.paused) return;
    const game = this.game.scene.getScene(SCENE_KEYS.game);
    if (game && game.scene.isPaused()) game.scene.resume();
    this.paused = false;
  }

  private autoPause(): void {
    if (document.hidden || document.visibilityState === 'hidden') this.pause();
  }

  private autoResume(): void {
    if (!document.hidden) this.resume();
  }

  /** Handle window resize: Phaser Scale.FIT does the work; we just refresh. */
  onResize(): void {
    this.game.scale.refresh();
  }

  destroy(): void {
    window.removeEventListener('blur', this.blurHandler);
    window.removeEventListener('focus', this.focusHandler);
    document.removeEventListener('visibilitychange', this.blurHandler);
  }
}

/** Singleton accessor so scenes can use transitions without wiring. */
let instance: SceneManager | null = null;
export function getSceneManager(game: Phaser.Game): SceneManager {
  if (!instance) instance = new SceneManager(game);
  return instance;
}
export function currentSceneManager(): SceneManager | null {
  return instance;
}