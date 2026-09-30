/**
 * Asset load failure policy: retry-once, then show an error screen.
 * Tracks per-file failure counts and exposes a callback the boot scene uses
 * to render the error state.
 */

export interface LoadFailure {
  key: string;
  path: string;
  attempts: number;
}

export type ErrorReporter = (message: string, failures: LoadFailure[]) => void;

const MAX_ATTEMPTS = 2; // initial load + one retry

export class LoadErrorHandler {
  private failures: Map<string, LoadFailure> = new Map();
  private reporter: ErrorReporter;
  private fatal: boolean = false;

  constructor(reporter?: ErrorReporter) {
    this.reporter = reporter || ((message) => {
      // Default: surface to console without leaking internal paths to UI.
      console.warn('[BastionPass] load error:', message);
    });
  }

  /** Record a failed file. Returns true if a retry should be attempted. */
  recordFailure(key: string, path: string): boolean {
    const existing = this.failures.get(key);
    const attempts = existing ? existing.attempts + 1 : 1;
    this.failures.set(key, { key, path, attempts });
    if (attempts >= MAX_ATTEMPTS) {
      this.fatal = true;
      this.reporter(
        `Failed to load asset "${key}" after ${attempts} attempt(s).`,
        this.list()
      );
      return false;
    }
    return true; // retry once
  }

  /** Convenience alias used by the boot scene. */
  handleLoadError(key: string, path: string = ''): boolean {
    return this.recordFailure(key, path);
  }

  /** Clear failure state for a key after a successful retry. */
  clearFailure(key: string): void {
    this.failures.delete(key);
  }

  isFatal(): boolean {
    return this.fatal;
  }

  list(): LoadFailure[] {
    return Array.from(this.failures.values());
  }

  /** Keys that should be retried (failed exactly once). */
  retryKeys(): string[] {
    return this.list().filter((f) => f.attempts < MAX_ATTEMPTS).map((f) => f.key);
  }

  /** Human-readable summary safe for display (no filesystem paths). */
  summary(): string {
    if (this.failures.size === 0) return 'All assets loaded.';
    const failed = this.list();
    return `Some assets failed to load (${failed.length}). ` +
      (this.fatal ? 'Please refresh the page.' : 'Retrying...');
  }

  reset(): void {
    this.failures.clear();
    this.fatal = false;
  }
}

/** Public alias so importers can use the friendlier name `ErrorHandler`. */
export const ErrorHandler = LoadErrorHandler;
export default LoadErrorHandler;