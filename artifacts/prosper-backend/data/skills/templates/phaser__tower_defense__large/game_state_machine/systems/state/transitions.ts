/**
 * Bastion Pass — transition table and validation.
 * Invalid transition requests are logged and ignored (never throw).
 * Defeat and victory requested in the same frame resolve deterministically:
 * defeat wins.
 */
import type { GameState, TransitionRequest } from './schema';
import { GAME_STATES, isGameState } from './schema';

export type TransitionAction =
  | 'start_game'
  | 'open_menu'
  | 'pause'
  | 'resume'
  | 'win'
  | 'lose'
  | 'restart';

export const ACTIONS: readonly TransitionAction[] = [
  'start_game', 'open_menu', 'pause', 'resume', 'win', 'lose', 'restart',
];

/** Allowed (from -> to) pairs per action. */
export const TRANSITION_TABLE: Record<TransitionAction, Partial<Record<GameState, GameState>>> = {
  start_game: { menu: 'playing', defeat: 'playing', victory: 'playing' },
  open_menu: { playing: 'menu', paused: 'menu', victory: 'menu', defeat: 'menu' },
  pause: { playing: 'paused' },
  resume: { paused: 'playing' },
  win: { playing: 'victory', paused: 'victory' },
  lose: { playing: 'defeat', paused: 'defeat' },
  restart: { playing: 'playing', paused: 'playing', victory: 'playing', defeat: 'playing', menu: 'playing' },
};

export interface ResolvedTransition {
  accepted: boolean;
  action: TransitionAction;
  from: GameState;
  to: GameState;
  reason: string;
}

export function isTransitionAction(value: unknown): value is TransitionAction {
  return typeof value === 'string' && (ACTIONS as readonly string[]).includes(value);
}

/**
 * Resolve an action against the current state. Never throws: unknown actions
 * or disallowed pairs return accepted=false with a reason.
 */
export function resolveTransition(
  action: unknown,
  from: GameState,
  frame: number
): ResolvedTransition {
  if (!isTransitionAction(action)) {
    return { accepted: false, action: 'restart', from, to: from, reason: `unknown action ${String(action)}` };
  }
  const target = TRANSITION_TABLE[action][from];
  if (!isGameState(target)) {
    return { accepted: false, action, from, to: from, reason: `action "${action}" not allowed from "${from}"` };
  }
  return { accepted: true, action, from, to: target, reason: `${from} -> ${target} via ${action}` };
}

/**
 * Resolve a frame in which both victory and defeat were requested.
 * Deterministic rule: defeat wins. If only one was requested, that one is
 * resolved normally; if neither, the request is rejected.
 */
export function resolveSameFrameOutcome(
  winRequested: boolean,
  loseRequested: boolean,
  from: GameState,
  frame: number
): ResolvedTransition {
  if (winRequested && loseRequested) {
    const resolved = resolveTransition('lose', from, frame);
    return {
      ...resolved,
      reason: `same-frame win+lose at frame ${frame}: defeat wins (${resolved.reason})`,
    };
  }
  if (loseRequested) {
    return resolveTransition('lose', from, frame);
  }
  if (winRequested) {
    return resolveTransition('win', from, frame);
  }
  return {
    accepted: false,
    action: 'restart',
    from,
    to: from,
    reason: `no outcome requested at frame ${frame}`,
  };
}

/**
 * Human-readable description of a transition request for logs and telemetry.
 */
export function describeRequest(request: TransitionRequest): string {
  const target = isGameState(request.to) ? request.to : String(request.to);
  const source = request.from !== undefined ? ` from "${request.from}"` : '';
  const reason = request.reason !== undefined ? ` (reason: ${request.reason})` : '';
  return `transition request: -> "${target}"${source}${reason}`;
}