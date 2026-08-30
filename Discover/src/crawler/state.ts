import { Redis } from 'ioredis';
import { config } from '../config.js';
import type { ResearchRecord, ResearchStats } from '../types.js';

const RESEARCH_KEY = (id: string) => `research:${id}`;
const RESEARCH_STATS = (id: string) => `research:${id}:stats`;
const VISITED_KEY = (id: string) => `research:${id}:visited`;
const DEPTH_KEY = (id: string) => `research:${id}:depth`;
const DOMAIN_LAST = 'crawl:domain:lastHit';

export class CrawlStateManager {
  private redis: Redis;

  constructor(redisUrl?: string) {
    this.redis = new Redis(redisUrl ?? config.redisUrl, { maxRetriesPerRequest: null });
  }

  get client(): Redis {
    return this.redis;
  }

  /** Raw redis access for cross-module helpers (content buffering). */
  get redisClient(): Redis {
    return this.redis;
  }

  async quit(): Promise<void> {
    await this.redis.quit().catch(() => this.redis.disconnect());
  }

  // ---- research lifecycle -------------------------------------------------

  async createResearch(id: string, record: ResearchRecord): Promise<void> {
    await this.redis.set(RESEARCH_KEY(id), JSON.stringify(record));
  }

  async getResearch(id: string): Promise<ResearchRecord | null> {
    const raw = await this.redis.get(RESEARCH_KEY(id));
    if (!raw) return null;
    try {
      return JSON.parse(raw) as ResearchRecord;
    } catch {
      return null;
    }
  }

  async updateResearch(id: string, patch: Partial<ResearchRecord>): Promise<ResearchRecord | null> {
    const current = await this.getResearch(id);
    if (!current) return null;
    const next: ResearchRecord = { ...current, ...patch };
    await this.redis.set(RESEARCH_KEY(id), JSON.stringify(next));
    return next;
  }

  async setStatus(id: string, status: ResearchRecord['status'], endedAt?: string): Promise<void> {
    const current = await this.getResearch(id);
    if (!current) return;
    const next: ResearchRecord = { ...current, status };
    if (endedAt) next.endedAt = endedAt;
    await this.redis.set(RESEARCH_KEY(id), JSON.stringify(next));
  }

  async listResearches(limit = 50): Promise<ResearchRecord[]> {
    const keys = await this.redis.keys('research:*');
    // keep only bare record keys: research:<id> (exclude :stats/:depth/:buffer/…)
    const ids = keys.filter((k) => k.split(':').length === 2).slice(0, limit);
    const records = await Promise.all(
      ids.map((id) => this.getResearch(id.replace('research:', '')))
    );
    return records.filter((r): r is ResearchRecord => r !== null);
  }

  // ---- stats ---------------------------------------------------------------

  async initStats(id: string, queuedCount: number): Promise<void> {
    const key = RESEARCH_STATS(id);
    await this.redis
      .multi()
      .hset(key, {
        queued: queuedCount,
        visited: 0,
        failed: 0,
        depthReached: 0,
        branchesSpawned: 0,
      })
      .expire(key, 60 * 60 * 24 * 7)
      .exec();
  }

  async getStats(id: string): Promise<ResearchStats> {
    const h = await this.redis.hgetall(RESEARCH_STATS(id));
    return {
      queued: Number(h.queued ?? 0),
      visited: Number(h.visited ?? 0),
      failed: Number(h.failed ?? 0),
      depthReached: Number(h.depthReached ?? 0),
      branchesSpawned: Number(h.branchesSpawned ?? 0),
    };
  }

  async bumpStat(id: string, field: keyof ResearchStats, by = 1): Promise<number> {
    return this.redis.hincrby(RESEARCH_STATS(id), field, by);
  }

  async setDepthReachedIfGreater(id: string, depth: number): Promise<void> {
    const key = RESEARCH_STATS(id);
    const cur = Number((await this.redis.hget(key, 'depthReached')) ?? 0);
    if (depth > cur) await this.redis.hset(key, 'depthReached', depth);
  }

  // ---- outstanding jobs (per-research completion tracking) ------------------

  async incOutstanding(id: string): Promise<void> {
    await this.redis.incr(`research:${id}:outstanding`);
  }

  /** Returns the remaining outstanding count after decrementing. */
  async decOutstanding(id: string): Promise<number> {
    const n = await this.redis.decr(`research:${id}:outstanding`);
    return Number.isFinite(n) ? n : 0;
  }

  async getOutstanding(id: string): Promise<number> {
    const n = await this.redis.get(`research:${id}:outstanding`);
    return Math.max(0, Number(n ?? 0));
  }

  // ---- dedup / frontier ----------------------------------------------------

  /** Returns true if the URL was newly seen (should be scraped). */
  async markVisitedIfNew(researchId: string, normalizedUrl: string): Promise<boolean> {
    const added = await this.redis.sadd(VISITED_KEY(researchId), normalizedUrl);
    return added === 1;
  }

  async isVisited(researchId: string, normalizedUrl: string): Promise<boolean> {
    return (await this.redis.sismember(VISITED_KEY(researchId), normalizedUrl)) === 1;
  }

  async visitedCount(researchId: string): Promise<number> {
    return this.redis.scard(VISITED_KEY(researchId));
  }

  async trackDepth(researchId: string, url: string, depth: number): Promise<void> {
    await this.redis.hset(DEPTH_KEY(researchId), url, String(depth));
    await this.redis.expire(DEPTH_KEY(researchId), 60 * 60 * 24 * 7);
  }

  async getDepth(researchId: string, url: string): Promise<number | null> {
    const d = await this.redis.hget(DEPTH_KEY(researchId), url);
    return d === null ? null : Number(d);
  }

  // ---- domain politeness -----------------------------------------------------

  /**
   * Reserve a crawl slot for a domain. Waits until at least domainDelayMs has
   * passed since the last hit for that base domain. Returns ms waited.
   */
  async acquireDomainSlot(baseDomain: string, delayMs: number): Promise<number> {
    const now = Date.now();
    const lastRaw = await this.redis.zscore(DOMAIN_LAST, baseDomain);
    const last = lastRaw !== null ? Number(lastRaw) : 0;
    const earliest = last + delayMs;
    if (now < earliest) {
      const waitMs = earliest - now;
      await sleep(waitMs);
    }
    await this.redis.zadd(DOMAIN_LAST, Date.now(), baseDomain);
    return Date.now() - now;
  }

  async closeResearchKeys(id: string): Promise<void> {
    await this.redis.del(
      RESEARCH_KEY(id),
      RESEARCH_STATS(id),
      VISITED_KEY(id),
      DEPTH_KEY(id),
      `research:${id}:outstanding`
    );
  }
}

export function sleep(ms: number): Promise<void> {
  return new Promise((r) => setTimeout(r, Math.max(0, ms)));
}
