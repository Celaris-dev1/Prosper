import Phaser from 'phaser';

/** Shape of the run state passed between scenes. */
export interface RunStateData {
  deckIds: string[];
  hp: number;
  maxHp: number;
  battleIndex: number;
  totalBattles: number;
  rewardsTaken: number;
}

/** Scenes that absolutely require a valid run state to enter. */
const RUN_STATE_SCENES = new Set<string>(['battle_field', 'reward', 'victory']);

export function isValidRunState(data: unknown): data is RunStateData {
  if (!data || typeof data !== 'object') return false;
  const d = data as Record<string, unknown>;
  return Array.isArray(d.deckIds) &&
    typeof d.hp === 'number' && Number.isFinite(d.hp) &&
    typeof d.maxHp === 'number' && Number.isFinite(d.maxHp) &&
    typeof d.battleIndex === 'number' && Number.isFinite(d.battleIndex) &&
    typeof d.totalBattles === 'number' && Number.isFinite(d.totalBattles) &&
    typeof d.rewardsTaken === 'number' && Number.isFinite(d.rewardsTaken);
}

/**
 * Central scene transition helper. Validates state-passing requirements:
 * entering a run-dependent scene without a valid run state is BLOCKED and
 * logged, instead of crashing mid-scene.
 */
export class SceneRouter {
  private scene: Phaser.Scene;
  /** Timestamps of last transition per target key, for debouncing. */
  private lastTransition = new Map<string, number>();
  private static DEBOUNCE_MS = 350;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  /** Debounce guard for rapid double-clicks on menu/transition buttons. */
  isDebounced(targetKey: string, now: number): boolean {
    const last = this.lastTransition.get(targetKey) ?? 0;
    if (now - last < SceneRouter.DEBOUNCE_MS) return true;
    this.lastTransition.set(targetKey, now);
    return false;
  }

  /**
   * Transition to `targetKey`. If the target requires a run state and the
   * supplied data is missing/invalid, the transition is blocked and an
   * error is logged. Returns true when the transition was initiated.
   */
  goTo(targetKey: string, data?: unknown, now: number = Date.now()): boolean {
    if (this.isDebounced(targetKey, now)) {
      return false;
    }
    if (RUN_STATE_SCENES.has(targetKey) && !isValidRunState(data)) {
      // eslint-disable-next-line no-console
      console.error(
        `[SceneRouter] Transition to '${targetKey}' BLOCKED: missing or invalid run state.`,
        data,
      );
      return false;
    }
    // Clean any stale HUD references stored on the game registry so a
    // restarted scene never renders against destroyed display objects.
    try {
      this.scene.game.registry.remove('hudRefs');
      this.scene.game.registry.remove('activeHud');
    } catch {
      /* registry always exists in a live game; ignore in tests */
    }
    this.scene.scene.start(targetKey, data ?? {});
    return true;
  }
}