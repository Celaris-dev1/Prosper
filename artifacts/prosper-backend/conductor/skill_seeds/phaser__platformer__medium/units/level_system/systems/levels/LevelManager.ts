import { getLevelDefinition, type LevelDefinition, type LevelId } from './levelData.js';
import { LevelFactory, type BuiltLevel } from './LevelFactory.js';

export interface LevelActor {
  x: number;
  y: number;
  body?: { x: number; y: number; width: number; height: number; velocity?: { x: number; y: number } };
  setPosition?(x: number, y: number): unknown;
  setVelocity?(x: number, y: number): unknown;
}

export type LevelManagerState =
  | { status: 'ready'; levelId: LevelId }
  | { status: 'error'; levelId: LevelId; message: string };

export class LevelManager {
  private readonly factory: LevelFactory;
  private current: BuiltLevel | null = null;
  private checkpoint: { x: number; y: number } | null = null;
  private checkpointActivated = false;
  private goalTriggered = false;
  private state: LevelManagerState | null = null;

  constructor(factory = new LevelFactory()) {
    this.factory = factory;
  }

  load(scene: Parameters<LevelFactory['build']>[0], levelId: LevelId): BuiltLevel {
    this.checkpoint = null;
    this.checkpointActivated = false;
    this.goalTriggered = false;

    let definition: LevelDefinition;
    try {
      definition = getLevelDefinition(levelId);
      this.current = this.factory.build(scene, definition);
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Unable to load level.';
      this.state = { status: 'error', levelId, message };
      throw error;
    }

    if (this.current.errorState) {
      this.state = { status: 'error', levelId, message: this.current.errorState.message };
    } else {
      this.state = { status: 'ready', levelId };
    }
    return this.current;
  }

  getState(): LevelManagerState | null {
    return this.state ? { ...this.state } : null;
  }

  getCurrentLevel(): BuiltLevel | null {
    return this.current;
  }

  getNextLevelId(): LevelId | null {
    if (!this.current) return null;
    const order: LevelId[] = ['surface', 'cave', 'fortress'];
    const index = order.indexOf(this.current.definition.id);
    return index >= 0 && index < order.length - 1 ? order[index + 1] : null;
  }

  update(deltaMs: number, actor?: LevelActor): void {
    if (!this.current || this.current.errorState) return;
    this.factory.update(this.current, deltaMs);
    if (!actor) return;

    this.factory.clampActor(actor, this.current);
    if (this.factory.isOutOfBounds(actor, this.current)) this.respawn(actor);
  }

  activateCheckpoint(actor?: LevelActor): boolean {
    if (!this.current || this.current.errorState || this.checkpointActivated) return false;
    const point = this.current.definition.checkpoint;
    const centerX = (point.col + 0.5) * 64;
    const centerY = (point.row + 0.5) * 64;
    if (actor && Math.hypot(actor.x - centerX, actor.y - centerY) > 64 * 1.1) return false;
    this.checkpoint = { x: centerX, y: centerY };
    this.checkpointActivated = true;
    return true;
  }

  respawn(actor: LevelActor): { x: number; y: number } | null {
    if (!this.current || this.current.errorState) return null;
    const spawn = this.checkpoint ?? this.current.spawn;
    actor.setPosition?.(spawn.x, spawn.y);
    if (actor.body) {
      actor.body.x = spawn.x - actor.body.width / 2;
      actor.body.y = spawn.y - actor.body.height / 2;
      if (actor.body.velocity) {
        actor.body.velocity.x = 0;
        actor.body.velocity.y = 0;
      }
    }
    return { ...spawn };
  }

  triggerGoal(): { levelId: LevelId; nextLevelId: LevelId | null } | null {
    if (!this.current || this.current.errorState || this.goalTriggered) return null;
    this.goalTriggered = true;
    return {
      levelId: this.current.definition.id,
      nextLevelId: this.getNextLevelId(),
    };
  }

  resetTriggers(): void {
    this.checkpointActivated = false;
    this.goalTriggered = false;
  }
}