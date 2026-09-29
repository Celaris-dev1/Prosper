import { PickupFactory, type PickupDefinition } from './PickupFactory.js';
import { ProgressState } from './ProgressState.js';

export interface CollectibleEvent {
  id: string;
  kind: 'crystal' | 'heart';
  scoreValue?: number;
}

export interface CollectibleCallbacks {
  onCollected?: (event: CollectibleEvent, state: ProgressState) => void;
  onGameOver?: (state: ProgressState) => void;
}

export class CollectibleSystem {
  readonly factory: PickupFactory;

  constructor(
    private readonly scene: ConstructorParameters<typeof PickupFactory>[0],
    readonly progress: ProgressState,
    private readonly callbacks: CollectibleCallbacks = {},
  ) {
    this.factory = new PickupFactory(scene);
  }

  createPickup(definition: unknown) {
    return this.factory.create(definition);
  }

  collect(input: unknown): boolean {
    if (!input || typeof input !== 'object' || Array.isArray(input)) return false;
    const data = input as Partial<CollectibleEvent>;
    if (
      typeof data.id !== 'string' || data.id.trim().length === 0 || data.id.length > 160 ||
      (data.kind !== 'crystal' && data.kind !== 'heart') ||
      (data.scoreValue !== undefined &&
        (typeof data.scoreValue !== 'number' || !Number.isFinite(data.scoreValue) || data.scoreValue < 0))
    ) return false;

    const event: CollectibleEvent = {
      id: data.id,
      kind: data.kind,
      scoreValue: data.scoreValue,
    };
    if (!this.progress.markCollected(event.id)) return false;

    if (event.kind === 'crystal') this.progress.addCrystal(event.scoreValue ?? 10);
    else this.progress.addLife(1);

    try {
      this.callbacks.onCollected?.(event, this.progress);
    } catch {
      // Observer failures must not undo valid progress.
    }
    return true;
  }

  loseLife(amount = 1): boolean {
    if (typeof amount !== 'number' || !Number.isFinite(amount) || amount <= 0 || this.progress.isGameOver) return false;
    const previousLives = this.progress.lives;
    this.progress.loseLife(amount);
    if (previousLives > 0 && this.progress.isGameOver) {
      try {
        this.callbacks.onGameOver?.(this.progress);
      } catch {
        // The zero-life state remains authoritative even if a UI observer fails.
      }
    }
    return this.progress.lives !== previousLives;
  }

  restoreCheckpoint(snapshot: unknown): boolean {
    return this.progress.restore(snapshot);
  }

  checkpoint(): ReturnType<ProgressState['snapshot']> {
    return this.progress.snapshot();
  }

  collectPickup(definition: unknown): boolean {
    if (!PickupFactory.isValidDefinition(definition)) return false;
    const item = definition as PickupDefinition;
    return this.collect({
      id: item.id,
      kind: item.kind,
      scoreValue: item.scoreValue,
    });
  }
}