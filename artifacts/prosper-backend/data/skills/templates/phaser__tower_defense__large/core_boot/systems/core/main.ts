import Phaser from 'phaser';
import { GAME_CONFIG, SCENE_KEYS, isSceneKey } from './config';
import { SceneRegistry } from './scene_registry';
import { BootScene } from './boot_scene';

export { SCENE_KEYS, GAME_CONFIG, SceneRegistry, BootScene };
export { ASSET_MANIFEST, loadAllAssets } from './asset_manifest';
export { ErrorHandler } from './error_handler';

/**
 * CoreBoot — the single entry point integration_pass calls to create the
 * Phaser game. Responsibilities:
 *  - double-boot prevention (a second call returns the existing game)
 *  - scene registration against the declared scene graph only
 *  - resize handling (Phaser Scale.FIT + explicit refresh)
 *  - safe shutdown cleanup of the boot scene
 */
export class CoreBoot {
  private static booted = false;
  private static game: Phaser.Game | null = null;

  /** True when a game instance has already been created by this module. */
  static isBooted(): boolean {
    return CoreBoot.booted || !!(window as any).__BASTION_PASS_BOOTED__;
  }

  /**
   * Create the game. `sceneClasses` maps declared scene keys (other than
   * 'preloader', which this unit provides) to Phaser.Scene subclasses.
   * Unknown keys are ignored; the boot scene always starts the flow.
   */
  static boot(
    sceneClasses: Record<string, new (...args: any[]) => Phaser.Scene> = {},
    parent?: HTMLElement
  ): Phaser.Game | null {
    if (CoreBoot.isBooted()) {
      return CoreBoot.game;
    }
    CoreBoot.booted = true;
    (window as any).__BASTION_PASS_BOOTED__ = true;

    const registry = SceneRegistry.active();
    registry.register(SCENE_KEYS.preloader, BootScene as any, true);
    for (const [key, Ctor] of Object.entries(sceneClasses)) {
      if (!isSceneKey(key)) continue; // whitelist: declared keys only
      registry.register(key, Ctor as any, true);
    }

    const sceneInstances: Phaser.Scene[] = [];
    for (const key of registry.keys()) {
      const Ctor = registry.get(key);
      if (!Ctor) continue;
      if (key === SCENE_KEYS.preloader) {
        sceneInstances.push(new (Ctor as any)(registry));
      } else {
        sceneInstances.push(new (Ctor as any)());
      }
    }

    const config: Phaser.Types.Core.GameConfig = {
      ...GAME_CONFIG,
      parent: parent ?? undefined,
      scene: sceneInstances,
    };

    const game = new Phaser.Game(config);
    CoreBoot.game = game;
    (window as any).game = game;

    // Resize handling: FIT mode handles scaling; refresh on window resize.
    window.addEventListener('resize', () => {
      try { game.scale.refresh(); } catch { /* game may be destroyed */ }
    });

    // Safe shutdown cleanup when the boot scene shuts down.
    game.events.once('destroy', () => {
      CoreBoot.game = null;
      CoreBoot.booted = false;
      try { (window as any).__BASTION_PASS_BOOTED__ = false; } catch { }
    });

    return game;
  }

  /** Tear the game down cleanly (used by integration_pass on hot reload). */
  static shutdown(): void {
    const game = CoreBoot.game;
    if (!game) return;
    const boot = game.scene.getScene(SCENE_KEYS.preloader) as any;
    if (boot && typeof boot.shutdownCleanup === 'function') {
      try { boot.shutdownCleanup(); } catch { }
    }
    game.destroy(true);
    CoreBoot.game = null;
    CoreBoot.booted = false;
    try { (window as any).__BASTION_PASS_BOOTED__ = false; } catch { }
  }
}

/** Convenience functional API. */
export function bootGame(
  sceneClasses?: Record<string, new (...args: any[]) => Phaser.Scene>,
  parent?: HTMLElement
): Phaser.Game | null {
  return CoreBoot.boot(sceneClasses, parent);
}