import { Entity } from './types';
import { ENTITY_TYPES } from './constants';
import { TransformComponent, RenderComponent, HealthComponent } from './components';

let entityCounter = 0;

export function createEntity(type: string, x: number, y: number): Entity {
    const id = `${type}_${entityCounter++}`;
    const entity: Entity = {
        id,
        type,
        position: { x, y },
        size: { width: 32, height: 32 },
        active: true
    };
    return entity;
}

export function createPlayer(x: number, y: number): Entity {
    const entity = createEntity(ENTITY_TYPES.PLAYER, x, y);
    // Attach components (simplified: we store them in a map on the entity)
    (entity as any).components = {
        transform: new TransformComponent(x, y, 32, 32),
        render: new RenderComponent('#00ff00'),
        health: new HealthComponent(100)
    };
    return entity;
}

export function createEnemy(x: number, y: number): Entity {
    const entity = createEntity(ENTITY_TYPES.ENEMY, x, y);
    (entity as any).components = {
        transform: new TransformComponent(x, y, 32, 32),
        render: new RenderComponent('#ff0000'),
        health: new HealthComponent(50)
    };
    return entity;
}