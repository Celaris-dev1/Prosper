/**
 * Finite state machine for the wave director.
 *
 * States:
 *  - IDLE:        waiting to begin (before first intermission).
 *  - INTERMISSION: countdown between waves.
 *  - SPAWNING:   enemies are being released for the current wave.
 *  - ACTIVE:     all spawned; waiting for the wave to be cleared.
 *  - VICTORY:    final wave cleared (or wave table exhausted).
 *  - DEFEAT:     player died.
 *
 * Edge case rule: if the player dies on the same frame the last enemy dies,
 * DEFEAT takes priority over VICTORY.
 */

export type DirectorStateName =
  | 'IDLE'
  | 'INTERMISSION'
  | 'SPAWNING'
  | 'ACTIVE'
  | 'VICTORY'
  | 'DEFEAT';

export class DirectorState {
  private current: DirectorStateName = 'IDLE';
  private terminal = false;

  get name(): DirectorStateName {
    return this.current;
  }

  get isTerminal(): boolean {
    return this.terminal;
  }

  get isRunningWave(): boolean {
    return this.current === 'SPAWNING' || this.current === 'ACTIVE';
  }

  /** True when a wave or intermission is in progress (blocks double wave-starts). */
  get canStartWave(): boolean {
    return this.current === 'IDLE' || this.current === 'INTERMISSION';
  }

  /**
   * Attempt a transition. Returns true if the transition happened.
   * Terminal states (VICTORY/DEFEAT) are absorbing; DEFEAT wins ties.
   */
  transition(next: DirectorStateName): boolean {
    if (this.terminal) {
      // Defeat takes priority: once defeated, nothing overrides it.
      if (this.current === 'DEFEAT') return false;
      // Already victorious; only DEFEAT may still override on the same frame.
      if (next === 'DEFEAT') {
        this.current = 'DEFEAT';
        return true;
      }
      return false;
    }
    if (next === 'VICTORY' || next === 'DEFEAT') {
      this.current = next;
      this.terminal = true;
      return true;
    }
    this.current = next;
    return true;
  }

  reset(): void {
    this.current = 'IDLE';
    this.terminal = false;
  }
}