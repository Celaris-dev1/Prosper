import Phaser from 'phaser';

export const SCENE_KEYS = Object.freeze({
  PRELOADER: 'preloader',
  MENU: 'main_menu',
  GAME: 'game',
  GAME_OVER: 'game_over',
  VICTORY: 'victory',
} as const);

export type SceneKey = (typeof SCENE_KEYS)[keyof typeof SCENE_KEYS];

const REGISTERED_SCENES = new Set<string>(Object.values(SCENE_KEYS));

export interface ScreenFlowOptions {
  fallbackKey?: SceneKey;
  transitionDelayMs?: number;
}

export class ScreenFlow {
  private readonly scene: Phaser.Scene;
  private readonly fallbackKey: SceneKey;
  private readonly transitionDelayMs: number;
  private transitioning = false;
  private transitionTimer?: Phaser.Time.TimerEvent;

  constructor(scene: Phaser.Scene, options: ScreenFlowOptions = {}) {
    this.scene = scene;
    this.fallbackKey = options.fallbackKey ?? SCENE_KEYS.MENU;
    this.transitionDelayMs = Math.max(0, options.transitionDelayMs ?? 0);
  }

  get isTransitioning(): boolean {
    return this.transitioning;
  }

  canTransitionTo(key: unknown): key is SceneKey {
    if (typeof key !== 'string' || !REGISTERED_SCENES.has(key)) return false;
    try {
      return this.scene.scene.manager.keys[key] !== undefined;
    } catch {
      return false;
    }
  }

  transitionTo(key: unknown, data?: Record<string, unknown>): boolean {
    if (this.transitioning || !this.canTransitionTo(key)) return false;

    this.transitioning = true;
    const execute = (): void => {
      this.transitionTimer = undefined;
      try {
        if (!this.canTransitionTo(key)) {
          this.recoverToMenu();
          return;
        }
        this.scene.scene.start(key, data);
      } catch {
        this.recoverToMenu();
      }
    };

    if (this.transitionDelayMs > 0) {
      this.transitionTimer = this.scene.time.delayedCall(this.transitionDelayMs, execute);
    } else {
      execute();
    }
    return true;
  }

  recoverToMenu(): boolean {
    this.transitionTimer?.remove(false);
    this.transitionTimer = undefined;
    this.transitioning = false;
    if (!this.canTransitionTo(this.fallbackKey)) return false;

    this.transitioning = true;
    try {
      this.scene.scene.start(this.fallbackKey);
      return true;
    } catch {
      this.transitioning = false;
      return false;
    }
  }

  reset(): void {
    this.transitionTimer?.remove(false);
    this.transitionTimer = undefined;
    this.transitioning = false;
  }
}