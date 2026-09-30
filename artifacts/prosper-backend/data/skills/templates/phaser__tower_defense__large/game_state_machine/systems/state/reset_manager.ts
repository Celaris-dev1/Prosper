import { GameState } from './schema';
import { stateEvents, StateEventBus } from './events';

/**
 * Any subsystem (waves, enemies, projectiles, towers, economy, HUD) that holds
 * per-run state registers itself here so a restart can fully reset it.
 */
export interface Resettable {
  name: string;
  reset(): void;
}

export interface ResetReport {
  restarted: boolean;
  resetCount: number;
  failures: string[];
}

/**
 * Coordinates a full restart: resets every registered subsystem in a stable
 * (registration) order, collects per-subsystem failures instead of aborting,
 * and emits a `restart` event so listeners (audio, HUD) can react.
 */
export class ResetManager {
  private subsystems: Resettable[] = [];
  private bus: StateEventBus;

  constructor(bus: StateEventBus = stateEvents) {
    this.bus = bus;
  }

  register(subsystem: Resettable): this {
    if (!subsystem || typeof subsystem.reset !== 'function') return this;
    // Replace an existing registration with the same name (idempotent).
    this.subsystems = this.subsystems.filter((s) => s.name !== subsystem.name);
    this.subsystems.push(subsystem);
    return this;
  }

  unregister(name: string): this {
    this.subsystems = this.subsystems.filter((s) => s.name !== name);
    return this;
  }

  registeredNames(): readonly string[] {
    return this.subsystems.map((s) => s.name);
  }

  /**
   * Fully reset all registered subsystem state. Never throws: a failing
   * subsystem is recorded in the report and the remaining subsystems are
   * still reset, so a restart cannot leave the run half-initialized.
   */
  resetAll(): ResetReport {
    const failures: string[] = [];
    let resetCount = 0;
    for (const subsystem of this.subsystems) {
      try {
        subsystem.reset();
        resetCount += 1;
      } catch (err) {
        failures.push(`${subsystem.name}: ${String(err)}`);
      }
    }
    const restarted = failures.length === 0;
    this.bus.emit('restart', {});
    return { restarted, resetCount, failures };
  }

  /**
   * Convenience helper for the common flow: reset everything, then hand the
   * resulting state back so the machine can transition Menu -> Playing.
   */
  restartRun(): GameState {
    this.resetAll();
    return GameState.Menu;
  }
}