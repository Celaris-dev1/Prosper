import { GameState, Entity } from './types';
import { eventEmitter, GameEvents } from './events';

class StateManager {
    private state: GameState;

    constructor() {
        this.state = {
            score: 0,
            level: 1,
            entities: new Map<string, Entity>(),
            isRunning: false
        };
    }

    getState(): GameState {
        return this.state;
    }

    addEntity(entity: Entity) {
        this.state.entities.set(entity.id, entity);
        eventEmitter.emit({ type: GameEvents.ENTITY_CREATED, payload: entity });
    }

    removeEntity(id: string) {
        const entity = this.state.entities.get(id);
        if (entity) {
            this.state.entities.delete(id);
            eventEmitter.emit({ type: GameEvents.ENTITY_DESTROYED, payload: entity });
        }
    }

    updateScore(points: number) {
        this.state.score += points;
        eventEmitter.emit({ type: GameEvents.SCORE_CHANGED, payload: this.state.score });
    }

    startGame() {
        this.state.isRunning = true;
    }

    endGame() {
        this.state.isRunning = false;
        eventEmitter.emit({ type: GameEvents.GAME_OVER });
    }
}

export const stateManager = new StateManager();