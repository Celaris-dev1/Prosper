import { FALLBACK_SCENE_KEY, SCENE_KEYS } from './config';

/**
 * Scene registry: validates that a scene key exists in the running Phaser game
 * before any transition attempt. Unknown keys fall back to main_menu.
 */
export class SceneRegistry {
  private sceneKeys: Set<string>;
  private fallbackKey: string;
  private transitionLog: string[] = [];

  constructor(knownKeys?: string[]) {
    const keys = knownKeys && knownKeys.length > 0
      ? knownKeys
      : Object.values(SCENE_KEYS) as string[];
    this.sceneKeys = new Set(keys);
    this.fallbackKey = keys.includes(FALLBACK_SCENE_KEY) ? FALLBACK_SCENE_KEY : keys[0];
  }

  /** True if the key is a registered, known scene key. */
  isValid(key: string): boolean {
    return typeof key === 'string' && this.sceneKeys.has(key);
  }

  /** Resolve a requested key to a valid key, falling back to main_menu. */
  resolve(key: string): string {
    if (this.isValid(key)) {
      this.transitionLog.push(`${key}:ok`);
      return key;
    }
    this.transitionLog.push(`${String(key)}:fallback->${this.fallbackKey}`);
    return this.fallbackKey;
  }

  /**
   * Safely start a scene on a Phaser.Scene manager handle.
   * Validates the key AND that the scene manager actually has the scene
   * installed before transitioning.
   */
  safeStart(scene: Phaser.Scene, key: string): string {
    const resolved = this.resolve(key);
    const manager = scene.scene as unknown as {
      isActive(k: string): boolean;
      start(k: string, data?: unknown): void;
      get(k: string): unknown;
      isSleeping(k: string): boolean;
      isPaused(k: string): boolean;
    };
    if (typeof manager.get !== 'function' || !manager.get(resolved)) {
      // Scene not installed in this game instance; do nothing rather than crash.
      this.transitionLog.push(`${resolved}:not-installed`);
      return resolved;
    }
    if (manager.isActive(resolved)) {
      this.transitionLog.push(`${resolved}:already-active`);
      return resolved;
    }
    manager.start(resolved);
    this.transitionLog.push(`${resolved}:started`);
    return resolved;
  }

  /** Safe shutdown: stop a scene if it is active or paused, ignore otherwise. */
  safeShutdown(scene: Phaser.Scene, key: string): boolean {
    const manager = scene.scene as unknown as {
      isActive(k: string): boolean;
      isPaused(k: string): boolean;
      isSleeping(k: string): boolean;
      stop(k: string): void;
    };
    if (!this.isValid(key)) return false;
    if (manager.isActive(key) || manager.isPaused(key) || manager.isSleeping(key)) {
      manager.stop(key);
      this.transitionLog.push(`${key}:stopped`);
      return true;
    }
    return false;
  }

  keys(): string[] {
    return Array.from(this.sceneKeys);
  }

  log(): string[] {
    return this.transitionLog.slice();
  }
}

/** Shared default registry instance for the boot unit. */
export const sceneRegistry = new SceneRegistry();