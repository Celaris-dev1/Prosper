/**
 * Canonical state identifiers and validation for the Bastion Pass top-level
 * game state machine. Scene keys match the declared scene graph exactly.
 */

export enum GameState {
  Menu = 'menu',
  Playing = 'playing',
  Paused = 'paused',
  Victory = 'victory',
  Defeat = 'defeat',
}

export const SCENE_FOR_STATE: Record<GameState, string> = {
  [GameState.Menu]: 'main_menu',
  [GameState.Playing]: 'game',
  [GameState.Paused]: 'game',
  [GameState.Victory]: 'victory',
  [GameState.Defeat]: 'game_over',
};

export const ALL_STATES: readonly GameState[] = Object.values(GameState);

/** Alias used by sibling modules (transitions, machine). */
export const GAME_STATES: readonly GameState[] = ALL_STATES;

export interface StateSchemaEntry {
  state: GameState;
  scene: string;
  /** True while gameplay simulation (waves/enemies/projectiles) may update. */
  simulationActive: boolean;
  /** True while the player may interact with in-game HUD elements. */
  hudInteractive: boolean;
  /** True when the run is over (no further simulation or economy changes). */
  terminal: boolean;
}

export const STATE_SCHEMA: Record<GameState, StateSchemaEntry> = {
  [GameState.Menu]: {
    state: GameState.Menu,
    scene: SCENE_FOR_STATE[GameState.Menu],
    simulationActive: false,
    hudInteractive: false,
    terminal: false,
  },
  [GameState.Playing]: {
    state: GameState.Playing,
    scene: SCENE_FOR_STATE[GameState.Playing],
    simulationActive: true,
    hudInteractive: true,
    terminal: false,
  },
  [GameState.Paused]: {
    state: GameState.Paused,
    scene: SCENE_FOR_STATE[GameState.Paused],
    simulationActive: false,
    hudInteractive: true,
    terminal: false,
  },
  [GameState.Victory]: {
    state: GameState.Victory,
    scene: SCENE_FOR_STATE[GameState.Victory],
    simulationActive: false,
    hudInteractive: false,
    terminal: true,
  },
  [GameState.Defeat]: {
    state: GameState.Defeat,
    scene: SCENE_FOR_STATE[GameState.Defeat],
    simulationActive: false,
    hudInteractive: false,
    terminal: true,
  },
};

export function isGameState(value: unknown): value is GameState {
  return typeof value === 'string' && (ALL_STATES as readonly string[]).includes(value);
}

export function schemaFor(state: GameState): StateSchemaEntry {
  return STATE_SCHEMA[state];
}

/**
 * A request to end the run, gathered over a single frame. Both flags may be
 * true simultaneously; defeat is resolved deterministically in that case.
 */
export interface TransitionRequest {
  win: boolean;
  lose: boolean;
  /** Frame on which the request was collected (for logging/audit). */
  frame: number;
}

/**
 * Resolve simultaneous terminal requests. Defeat wins deterministically over
 * victory when both are requested on the same frame. Returns null when
 * neither terminal condition was requested.
 */
export function resolveTerminalRequest(winRequested: boolean, loseRequested: boolean): GameState | null {
  if (loseRequested) {
    return GameState.Defeat;
  }
  if (winRequested) {
    return GameState.Victory;
  }
  return null;
}