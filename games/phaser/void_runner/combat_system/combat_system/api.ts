/**
 * HTTP client for submitting combat events to the backend for
 * multiplayer validation. Reads window.API_BASE_URL (set by the
 * host page before module load) and falls back to localhost:8000.
 */

export interface CombatApiClientOptions {
  baseUrl?: string;
  timeoutMs?: number;
  token?: string | null;
}

const DEFAULT_TIMEOUT_MS = 4000;

function resolveBaseUrl(): string {
  const fromWindow = (window as any).API_BASE_URL;
  return (typeof fromWindow === 'string' && fromWindow.length > 0)
    ? fromWindow
    : 'http://localhost:8000';
}

export class CombatApiClient {
  private baseUrl: string;
  private timeoutMs: number;
  private token: string | null;

  constructor(options: CombatApiClientOptions = {}) {
    this.baseUrl = (options.baseUrl ?? resolveBaseUrl()).replace(/\/+$/, '');
    this.timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS;
    this.token = options.token ?? null;
  }

  setToken(token: string | null): void {
    this.token = token;
  }

  private async post<T>(path: string, body: unknown): Promise<T | null> {
    try {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), this.timeoutMs);
      const headers: Record<string, string> = { 'Content-Type': 'application/json' };
      if (this.token) headers['Authorization'] = `Bearer ${this.token}`;
      const res = await fetch(`${this.baseUrl}${path}`, {
        method: 'POST',
        headers,
        body: JSON.stringify(body ?? {}),
        signal: controller.signal,
      });
      clearTimeout(timer);
      if (!res.ok) return null;
      return (await res.json()) as T;
    } catch {
      // Combat is latency-sensitive: never block gameplay on network failure.
      return null;
    }
  }

  submitFireEvent(event: {
    playerId: string;
    x: number;
    y: number;
    timestamp: number;
    targetX?: number;
    targetY?: number;
  }): Promise<{ accepted: boolean } | null> {
    return this.post<{ accepted: boolean }>('/combat/fire', event);
  }

  submitHitEvent(event: {
    attackerId: string;
    victimId: string;
    damage: number;
    timestamp: number;
  }): Promise<{ accepted: boolean; health: number; shield: number } | null> {
    return this.post<{ accepted: boolean; health: number; shield: number }>('/combat/hit', event);
  }

  submitVitals(vitals: {
    playerId: string;
    health: number;
    shield: number;
  }): Promise<{ accepted: boolean } | null> {
    return this.post<{ accepted: boolean }>('/combat/vitals', vitals);
  }
}