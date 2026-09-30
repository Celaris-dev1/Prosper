/**
 * RunEvents — typed pub/sub event bus for run-progression events.
 * Consumed by UI scenes (battle_field, victory, game_over) via integration_pass.
 */
export type RunEventName =
  | 'run:started'
  | 'battle:started'
  | 'battle:won'
  | 'battle:lost'
  | 'reward:offered'
  | 'reward:picked'
  | 'reward:skipped'
  | 'run:victory'
  | 'run:corrupted'
  | 'run:reset';

export interface RunEventPayloadMap {
  'run:started': { runId: string; battleCount: number };
  'battle:started': { battleIndex: number; isBoss: boolean; enemyId: string };
  'battle:won': { battleIndex: number; isBoss: boolean };
  'battle:lost': { battleIndex: number };
  'reward:offered': { options: string[] };
  'reward:picked': { cardId: string };
  'reward:skipped': { options: string[] };
  'run:victory': { runId: string };
  'run:corrupted': { reason: string };
  'run:reset': { runId: string };
}

type Handler<K extends RunEventName> = (payload: RunEventPayloadMap[K]) => void;

export class RunEvents {
  private handlers: { [K in RunEventName]?: Array<(payload: never) => void> } = {};

  on<K extends RunEventName>(event: K, handler: Handler<K>): () => void {
    const list = (this.handlers[event] ?? []) as Array<(payload: never) => void>;
    list.push(handler as (payload: never) => void);
    this.handlers[event] = list;
    return () => this.off(event, handler);
  }

  off<K extends RunEventName>(event: K, handler: Handler<K>): void {
    const list = this.handlers[event] as Array<(payload: never) => void> | undefined;
    if (!list) return;
    const idx = list.indexOf(handler as (payload: never) => void);
    if (idx >= 0) list.splice(idx, 1);
  }

  emit<K extends RunEventName>(event: K, payload: RunEventPayloadMap[K]): void {
    const list = this.handlers[event] as Array<(p: RunEventPayloadMap[K]) => void> | undefined;
    if (!list) return;
    for (const h of [...list]) {
      try {
        h(payload);
      } catch (err) {
        // A faulty UI listener must never break run progression.
        console.warn(`[RunEvents] handler for '${event}' threw`, err);
      }
    }
  }

  clear(): void {
    this.handlers = {};
  }
}