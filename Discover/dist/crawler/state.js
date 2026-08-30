import { Redis } from 'ioredis';
import { config } from '../config.js';
const RESEARCH_KEY = (id) => `research:${id}`;
const RESEARCH_STATS = (id) => `research:${id}:stats`;
const VISITED_KEY = (id) => `research:${id}:visited`;
const DEPTH_KEY = (id) => `research:${id}:depth`;
const DOMAIN_LAST = 'crawl:domain:lastHit';
export class CrawlStateManager {
    redis;
    constructor(redisUrl) {
        this.redis = new Redis(redisUrl ?? config.redisUrl, { maxRetriesPerRequest: null });
    }
    get client() {
        return this.redis;
    }
    /** Raw redis access for cross-module helpers (content buffering). */
    get redisClient() {
        return this.redis;
    }
    async quit() {
        await this.redis.quit().catch(() => this.redis.disconnect());
    }
    // ---- research lifecycle -------------------------------------------------
    async createResearch(id, record) {
        await this.redis.set(RESEARCH_KEY(id), JSON.stringify(record));
    }
    async getResearch(id) {
        const raw = await this.redis.get(RESEARCH_KEY(id));
        if (!raw)
            return null;
        try {
            return JSON.parse(raw);
        }
        catch {
            return null;
        }
    }
    async updateResearch(id, patch) {
        const current = await this.getResearch(id);
        if (!current)
            return null;
        const next = { ...current, ...patch };
        await this.redis.set(RESEARCH_KEY(id), JSON.stringify(next));
        return next;
    }
    async setStatus(id, status, endedAt) {
        const current = await this.getResearch(id);
        if (!current)
            return;
        const next = { ...current, status };
        if (endedAt)
            next.endedAt = endedAt;
        await this.redis.set(RESEARCH_KEY(id), JSON.stringify(next));
    }
    async listResearches(limit = 50) {
        const keys = await this.redis.keys('research:*');
        // keep only bare record keys: research:<id> (exclude :stats/:depth/:buffer/…)
        const ids = keys.filter((k) => k.split(':').length === 2).slice(0, limit);
        const records = await Promise.all(ids.map((id) => this.getResearch(id.replace('research:', ''))));
        return records.filter((r) => r !== null);
    }
    // ---- stats ---------------------------------------------------------------
    async initStats(id, queuedCount) {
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
    async getStats(id) {
        const h = await this.redis.hgetall(RESEARCH_STATS(id));
        return {
            queued: Number(h.queued ?? 0),
            visited: Number(h.visited ?? 0),
            failed: Number(h.failed ?? 0),
            depthReached: Number(h.depthReached ?? 0),
            branchesSpawned: Number(h.branchesSpawned ?? 0),
        };
    }
    async bumpStat(id, field, by = 1) {
        return this.redis.hincrby(RESEARCH_STATS(id), field, by);
    }
    async setDepthReachedIfGreater(id, depth) {
        const key = RESEARCH_STATS(id);
        const cur = Number((await this.redis.hget(key, 'depthReached')) ?? 0);
        if (depth > cur)
            await this.redis.hset(key, 'depthReached', depth);
    }
    // ---- outstanding jobs (per-research completion tracking) ------------------
    async incOutstanding(id) {
        await this.redis.incr(`research:${id}:outstanding`);
    }
    /** Returns the remaining outstanding count after decrementing. */
    async decOutstanding(id) {
        const n = await this.redis.decr(`research:${id}:outstanding`);
        return Number.isFinite(n) ? n : 0;
    }
    async getOutstanding(id) {
        const n = await this.redis.get(`research:${id}:outstanding`);
        return Math.max(0, Number(n ?? 0));
    }
    // ---- dedup / frontier ----------------------------------------------------
    /** Returns true if the URL was newly seen (should be scraped). */
    async markVisitedIfNew(researchId, normalizedUrl) {
        const added = await this.redis.sadd(VISITED_KEY(researchId), normalizedUrl);
        return added === 1;
    }
    async isVisited(researchId, normalizedUrl) {
        return (await this.redis.sismember(VISITED_KEY(researchId), normalizedUrl)) === 1;
    }
    async visitedCount(researchId) {
        return this.redis.scard(VISITED_KEY(researchId));
    }
    async trackDepth(researchId, url, depth) {
        await this.redis.hset(DEPTH_KEY(researchId), url, String(depth));
        await this.redis.expire(DEPTH_KEY(researchId), 60 * 60 * 24 * 7);
    }
    async getDepth(researchId, url) {
        const d = await this.redis.hget(DEPTH_KEY(researchId), url);
        return d === null ? null : Number(d);
    }
    // ---- domain politeness -----------------------------------------------------
    /**
     * Reserve a crawl slot for a domain. Waits until at least domainDelayMs has
     * passed since the last hit for that base domain. Returns ms waited.
     */
    async acquireDomainSlot(baseDomain, delayMs) {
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
    async closeResearchKeys(id) {
        await this.redis.del(RESEARCH_KEY(id), RESEARCH_STATS(id), VISITED_KEY(id), DEPTH_KEY(id), `research:${id}:outstanding`);
    }
}
export function sleep(ms) {
    return new Promise((r) => setTimeout(r, Math.max(0, ms)));
}
