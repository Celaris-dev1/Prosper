/**
 * Bastion Pass — top-level game state machine.
 * Routes scene transitions between main_menu, gameplay, and game_over/victory.
 * Invalid transition requests are logged and ignored rather than throwing.
 */
import {
  GameState,
  SCENE_FOR_STATE,
  STATE_SCHEMA,
  isGameState,
  schemaFor,
} from './schema';
import {
  resolveTransition,
  resolveSameFrameOutcome,
  describeRequest,
  type TransitionAction,
  type ResolvedTransition,
} from './transitions';
import { StateEventBus } from './events';
import { ResetManager } from './reset_manager';

export interface SceneRouter {
  /** Start (or restart) the scene registered under the given key. */
  startScene(sceneKey: string, data?: Record<string, unknown>): void;
  /** Pause/resume the active scene's update loop. */
  setScenePaused(sceneKey: string, paused: boolean): void;
}

export interface SubsystemController {
  /** Fully reset this subsystem for a new run. */
  reset(): void;
}

/**
 * Route a scene change without ever throwing. The integration layer hands the
 * machine the live Phaser scene rather than a real router, and a Phaser scene
 * has no `startScene`; an unguarded call there aborts construction and takes
 * the whole gameplay scene down with it. A router that cannot route is simply
 * treated as absent, and the machine keeps working as a state tracker.
 */
function routeScene(
  router: SceneRouter | null,
  sceneKey: string,
  data?: Record<string, unknown>
): void {
  if (!router || typeof router.startScene !== 'function') return;
  try {
    router.startScene(sceneKey, data);
  } catch {
    /* the router refused the transition; the machine still tracks state */
  }
}

function routePause(router: SceneRouter | null, sceneKey: string, paused: boolean): void {
  if (!router || typeof router.setScenePaused !== 'function') return;
  try {
    router.setScenePaused(sceneKey, paused);
  } catch {
    /* ignore */
  }
}

/** A request to move the machine to a target state. */
export interface TransitionRequest {
  to: GameState;
  from?: GameState;
  reason?: string;
  data?: Record<string, unknown>;
}

/** Payload emitted when a run ends. */
export interface OutcomePayload {
  outcome: 'win' | 'lose';
  frame: number;
  state: GameState;
  reason?: string;
}

/** Immutable view of the machine for HUDs, save systems, and tests. */
export interface StateMachineSnapshot {
  state: GameState;
  previousState: GameState | null;
  frame: number;
  transitionCount: number;
  rejectedCount: number;
  paused: boolean;
  terminal: boolean;
  scene: string;
}

export function createSnapshot(m: {
  state: GameState;
  previousState: GameState | null;
  frame: number;
  transitionCount: number;
  rejectedCount: number;
}): StateMachineSnapshot {
  const entry = schemaFor(m.state);
  return {
    state: m.state,
    previousState: m.previousState,
    frame: m.frame,
    transitionCount: m.transitionCount,
    rejectedCount: m.rejectedCount,
    paused: m.state === GameState.Paused,
    terminal: entry.terminal,
    scene: entry.scene,
  };
}

export class GameStateMachine {
  readonly events: StateEventBus;
  private router: SceneRouter | null = null;
  private subsystems: SubsystemController[] = [];
  private resetManager: ResetManager;
  private _state: GameState = GameState.Menu;
  private _previousState: GameState | null = null;
  private _frame: number = 0;
  private _transitionCount: number = 0;
  private _rejectedCount: number = 0;
  private _winRequested: boolean = false;
  private _loseRequested: boolean = false;
  private _pendingReason: string | undefined;

  constructor(router?: SceneRouter) {
    this.events = new StateEventBus();
    this.resetManager = new ResetManager();
    if (router) {
      this.router = router;
      routeScene(this.router, SCENE_FOR_STATE[this._state]);
    }
  }

  get state(): GameState {
    return this._state;
  }

  get frame(): number {
    return this._frame;
  }

  attachRouter(router: SceneRouter): void {
    this.router = router;
    routeScene(this.router, SCENE_FOR_STATE[this._state]);
  }

  registerSubsystem(controller: SubsystemController): void {
    this.subsystems.push(controller);
    this.resetManager.register(controller);
  }

  snapshot(): StateMachineSnapshot {
    return createSnapshot({
      state: this._state,
      previousState: this._previousState,
      frame: this._frame,
      transitionCount: this._transitionCount,
      rejectedCount: this._rejectedCount,
    });
  }

  /** Advance one frame; flushes any same-frame win/lose requests. */
  tick(): void {
    this._frame += 1;
    if (this._winRequested || this._loseRequested) {
      const win = this._winRequested;
      const lose = this._loseRequested;
      this._winRequested = false;
      this._loseRequested = false;
      const resolved = resolveSameFrameOutcome(win, lose, this._state, this._frame);
      this.applyResolved(resolved, this._pendingReason);
      this._pendingReason = undefined;
    }
  }

  /** Request an arbitrary transition by target state. Invalid requests are logged and ignored. */
  requestTransition(request: TransitionRequest): boolean {
    if (!isGameState(request.to)) {
      this.reject(`invalid target state ${String(request.to)}`);
      return false;
    }
    if (request.from !== undefined && request.from !== this._state) {
      this.reject(
        `expected from "${request.from}" but machine is in "${this._state}"`
      );
      return false;
    }
    const action = this.actionForTarget(request.to);
    if (action === null) {
      this.reject(`no action maps "${this._state}" -> "${request.to}"`);
      return false;
    }
    return this.applyAction(action, request.reason, request.data);
  }

  startGame(reason?: string): boolean {
    return this.applyAction('start_game', reason);
  }

  openMenu(reason?: string): boolean {
    return this.applyAction('open_menu', reason);
  }

  pause(reason?: string): boolean {
    return this.applyAction('pause', reason);
  }

  resume(reason?: string): boolean {
    return this.applyAction('resume', reason);
  }

  restart(reason?: string): boolean {
    return this.applyAction('restart', reason);
  }

  /** Queue a victory for this frame. Resolved on tick; defeat wins ties. */
  requestWin(reason?: string): void {
    if (this._state === GameState.Playing || this._state === GameState.Paused) {
      this._winRequested = true;
      this._pendingReason = reason;
    } else {
      this.reject(`win not allowed from "${this._state}"`);
    }
  }

  /** Queue a defeat for this frame. Resolved on tick; defeat wins ties. */
  requestLose(reason?: string): void {
    if (this._state === GameState.Playing || this._state === GameState.Paused) {
      this._loseRequested = true;
      this._pendingReason = reason;
    } else {
      this.reject(`lose not allowed from "${this._state}"`);
    }
  }

  /** Full reset to the main menu for a brand-new run. */
  reset(): void {
    this.resetManager.resetAll();
    this._previousState = this._state;
    this._state = GameState.Menu;
    this._frame = 0;
    this._transitionCount = 0;
    this._rejectedCount = 0;
    this._winRequested = false;
    this._loseRequested = false;
    this._pendingReason = undefined;
    this.events.emit('state_changed', {
      state: this._state,
      previousState: this._previousState,
      frame: this._frame,
    });
    if (this.router) {
      routeScene(this.router, SCENE_FOR_STATE[this._state]);
    }
  }

  private actionForTarget(target: GameState): TransitionAction | null {
    const actions: TransitionAction[] = [
      'start_game', 'open_menu', 'pause', 'resume', 'win', 'lose', 'restart',
    ];
    for (const action of actions) {
      if (resolveTransition(action, this._state, this._frame).accepted &&
          resolveTransition(action, this._state, this._frame).to === target) {
        return action;
      }
    }
    return null;
  }

  private applyAction(
    action: TransitionAction,
    reason?: string,
    data?: Record<string, unknown>
  ): boolean {
    const resolved = resolveTransition(action, this._state, this._frame);
    if (!resolved.accepted) {
      this.reject(resolved.reason);
      return false;
    }
    this.applyResolved(resolved, reason, data);
    return true;
  }

  private applyResolved(
    resolved: ResolvedTransition,
    reason?: string,
    data?: Record<string, unknown>
  ): void {
    if (!resolved.accepted) {
      this.reject(resolved.reason);
      return;
    }
    const wasPlaying = this._state === GameState.Playing;
    const wasPaused = this._state === GameState.Paused;
    this._previousState = this._state;
    this._state = resolved.to;
    this._transitionCount += 1;

    if (this.router) {
      const scene = SCENE_FOR_STATE[this._state];
      if (resolved.action === 'restart' || resolved.action === 'start_game') {
        this.resetManager.resetAll();
      }
      routeScene(this.router, scene, data);
      if (wasPlaying && this._state === GameState.Paused) {
        routePause(this.router, SCENE_FOR_STATE[GameState.Playing], true);
      }
      if (wasPaused && this._state === GameState.Playing) {
        routePause(this.router, SCENE_FOR_STATE[GameState.Playing], false);
      }
    }

    this.events.emit('state_changed', {
      state: this._state,
      previousState: this._previousState,
      frame: this._frame,
      action: resolved.action,
      reason: reason ?? resolved.reason,
    });

    if (this._state === GameState.Victory || this._state === GameState.Defeat) {
      const payload: OutcomePayload = {
        outcome: this._state === GameState.Victory ? 'win' : 'lose',
        frame: this._frame,
        state: this._state,
        reason,
      };
      this.events.emit('run_over', payload);
    }
  }

  private reject(reason: string): void {
    this._rejectedCount += 1;
    this.events.emit('transition_rejected', {
      state: this._state,
      frame: this._frame,
      reason,
    });
  }
}