import { GameEvent } from './types';

type EventListener = (event: GameEvent) => void;

class EventEmitter {
    private listeners: Map<string, EventListener[]> = new Map();

    on(type: string, listener: EventListener) {
        if (!this.listeners.has(type)) {
            this.listeners.set(type, []);
        }
        this.listeners.get(type)!.push(listener);
    }

    off(type: string, listener: EventListener) {
        const arr = this.listeners.get(type);
        if (arr) {
            const idx = arr.indexOf(listener);
            if (idx !== -1) arr.splice(idx, 1);
        }
    }

    emit(event: GameEvent) {
        const arr = this.listeners.get(event.type);
        if (arr) {
            arr.forEach(listener => listener(event));
        }
    }
}

export const eventEmitter = new EventEmitter();
export const GameEvents = {
    ENTITY_CREATED: 'entity_created',
    ENTITY_DESTROYED: 'entity_destroyed',
    SCORE_CHANGED: 'score_changed',
    GAME_OVER: 'game_over'
} as const;