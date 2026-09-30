export type EconomyEventType =
  | 'gold_credited'
  | 'gold_debited'
  | 'gold_rejected'
  | 'gold_bug'
  | 'lives_lost'
  | 'lives_gained'
  | 'lives_changed';

export interface EconomyEvent {
  type: EconomyEventType;
  amount: number;
  balance: number;
  reason: string;
  source?: string;
  timestamp: number;
}

export type EconomyListener = (event: EconomyEvent) => void;

/**
 * Tiny typed event bus for economy activity so HUD/audio systems can react
 * without coupling to the ledger internals.
 */
export class EconomyEventBus {
  private listeners = new Map<EconomyEventType, Set<EconomyListener>>();
  private anyListeners = new Set<EconomyListener>();

  on(type: EconomyEventType, listener: EconomyListener): () => void {
    let set = this.listeners.get(type);
    if (!set) {
      set = new Set();
      this.listeners.set(type, set);
    }
    set.add(listener);
    return () => set!.delete(listener);
  }

  onAny(listener: EconomyListener): () => void {
    this.anyListeners.add(listener);
    return () => this.anyListeners.delete(listener);
  }

  emit(type: EconomyEventType, amount: number, balance: number, reason: string, source?: string): void {
    const event: EconomyEvent = {
      type,
      amount,
      balance,
      reason,
      source,
      timestamp: Date.now()
    };
    const set = this.listeners.get(type);
    if (set) for (const l of set) l(event);
    for (const l of this.anyListeners) l(event);
  }

  clear(): void {
    this.listeners.clear();
    this.anyListeners.clear();
  }
}

/** Shared bus instance for the running game. */
export const economyEvents = new EconomyEventBus();