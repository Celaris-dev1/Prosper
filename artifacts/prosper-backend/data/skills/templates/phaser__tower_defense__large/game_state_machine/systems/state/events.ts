import { GameState } from './schema';

/** Payloads emitted through the state event bus. */
export interface StateEventPayloads {
  state_changed: { from: GameState; to: GameState };
  invalid_transition: { from: GameState; to: GameState; reason: string };
  pause_toggled: { paused: boolean };
  victory: { score: number };
  defeat: { score: number; reason: string };
  restart: Record<string, never>;
}

export type StateEventName = keyof StateEventPayloads;
export type StateListener<K extends StateEventName> = (payload: StateEventPayloads[K]) => void;

type AnyListener = (payload: unknown) => void;

/**
 * Typed publish/subscribe bus for game state events. Listeners are isolated:
 * a throwing listener is logged and skipped rather than breaking the emit loop.
 */
export class StateEventBus {
  private listeners = new Map<StateEventName, Set<AnyListener>>();
  private log: string[] = [];

  on<K extends StateEventName>(event: K, listener: StateListener<K>): this {
    let set = this.listeners.get(event);
    if (!set) {
      set = new Set();
      this.listeners.set(event, set);
    }
    set.add(listener as AnyListener);
    return this;
  }

  off<K extends StateEventName>(event: K, listener: StateListener<K>): this {
    this.listeners.get(event)?.delete(listener as AnyListener);
    return this;
  }

  once<K extends StateEventName>(event: K, listener: StateListener<K>): this {
    const wrapped: StateListener<K> = (payload) => {
      this.off(event, wrapped);
      listener(payload);
    };
    return this.on(event, wrapped);
  }

  emit<K extends StateEventName>(event: K, payload: StateEventPayloads[K]): void {
    const set = this.listeners.get(event);
    if (!set || set.size === 0) return;
    for (const listener of Array.from(set)) {
      try {
        listener(payload);
      } catch (err) {
        const msg = `state event listener error on '${event}': ${String(err)}`;
        this.log.push(msg);
      }
    }
  }

  listenerCount(event?: StateEventName): number {
    if (event !== undefined) return this.listeners.get(event)?.size ?? 0;
    let total = 0;
    for (const set of this.listeners.values()) total += set.size;
    return total;
  }

  clear(): void {
    this.listeners.clear();
    this.log = [];
  }

  /** Recent internal error log entries (for diagnostics / HUD debug). */
  recentLog(): readonly string[] {
    return this.log.slice(-20);
  }
}

/** Shared singleton bus for the state machine unit. */
export const stateEvents = new StateEventBus();