/**
 * ServerValidator: client-side half of server-validated multiplayer combat.
 * Reports shots/hits to the backend for authoritative validation.
 * All payloads are sanitized and clamped; requests are rate-limited to
 * avoid flooding the endpoint.
 */
export class ServerValidator {
  private readonly baseUrl: string;
  private readonly maxPayload = 512;
  private readonly minIntervalMs = 50;
  private lastSent = -Infinity;
  private inFlight = false;
  private queue: Array<Record<string, unknown>> = [];

  constructor(baseUrl?: string) {
    this.baseUrl = (baseUrl ?? (window as any).API_BASE_URL ?? 'http://localhost:8000').replace(/\/+$/, '');
  }

  /** Clamp and sanitize a numeric coordinate to a safe finite value. */
  private clampCoord(value: unknown, max = 100000): number {
    const n = Number(value);
    if (!Number.isFinite(n)) return 0;
    return Math.max(-max, Math.min(max, Math.round(n * 100) / 100));
  }

  private sanitize(payload: Record<string, unknown>): Record<string, unknown> {
    const clean: Record<string, unknown> = {};
    for (const [key, value] of Object.entries(payload)) {
      if (!/^[a-zA-Z0-9_]{1,32}$/.test(key)) continue; // drop malformed keys
      if (typeof value === 'number') clean[key] = this.clampCoord(value);
      else if (typeof value === 'string') clean[key] = value.slice(0, 64);
      else if (typeof value === 'boolean') clean[key] = value;
    }
    const encoded = JSON.stringify(clean);
    if (encoded.length > this.maxPayload) return {};
    return clean;
  }

  /** Report a shot event; rate-limited, fire-and-forget with error swallow. */
  reportShot(role: 'player' | 'enemy', x: number, y: number, vx: number, vy: number): void {
    const payload = this.sanitize({ role, x, y, vx, vy, t: Date.now() });
    if (Object.keys(payload).length === 0) return;
    const now = Date.now();
    if (now - this.lastSent < this.minIntervalMs) {
      if (this.queue.length < 8) this.queue.push(payload);
      return;
    }
    this.lastSent = now;
    this.send(payload);
  }

  /** Report a validated hit event. */
  reportHit(role: 'player' | 'enemy', damage: number, targetId: string): void {
    const payload = this.sanitize({ role, damage, targetId, t: Date.now() });
    if (Object.keys(payload).length === 0) return;
    this.send(payload);
  }

  private send(payload: Record<string, unknown>): void {
    if (this.inFlight) {
      if (this.queue.length < 8) this.queue.push(payload);
      return;
    }
    this.inFlight = true;
    fetch(`${this.baseUrl}/api/combat/validate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      credentials: 'omit',
    })
      .catch(() => undefined)
      .finally(() => {
        this.inFlight = false;
        const next = this.queue.shift();
        if (next) this.send(next);
      });
  }
}