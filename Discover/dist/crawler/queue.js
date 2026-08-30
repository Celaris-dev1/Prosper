import { Redis } from 'ioredis';
import { FlowProducer, Queue, Worker } from 'bullmq';
import { config } from '../config.js';
import { logger } from '../logger.js';
import { robotsCheck, robotsCrawlDelay } from './robots.js';
import { ScraperEngine } from '../scraper/scraper.js';
import { BrowserPool } from '../scraper/browser-pool.js';
import { baseDomainOf, domainOf, isHttpUrl, normalizeUrl } from '../utils/url.js';
import { scoreLinks, toBullPriority } from './scoring.js';
import { publishStreamMessage } from '../api/stream.js';
const QUEUE_NAME = 'discovery-crawl';
export class CrawlQueue {
    state;
    scraper;
    browserPool;
    queue;
    worker;
    flows;
    connection;
    constructor(state, opts = {}) {
        this.state = state;
        this.browserPool = new BrowserPool();
        this.scraper = new ScraperEngine(this.browserPool);
        this.connection = new Redis(config.redisUrl, { maxRetriesPerRequest: null });
        const defaultJobOptions = {
            attempts: 3,
            backoff: { type: 'exponential', delay: 2000 },
            removeOnComplete: { age: 3600, count: 5000 },
            removeOnFail: { age: 3600 },
        };
        this.queue = new Queue(QUEUE_NAME, {
            connection: this.connection.duplicate(),
            defaultJobOptions,
        });
        if (opts.runWorker !== false) {
            this.worker = new Worker(QUEUE_NAME, async (job) => this.processJob(job.data), {
                connection: this.connection.duplicate(),
                concurrency: Number(process.env.WORKER_CONCURRENCY ?? 4),
                limiter: { max: 20, duration: 1000 },
            });
            this.worker.on('failed', (job, err) => {
                if (job && job.attemptsMade >= (job.opts.attempts ?? 1)) {
                    logger.warn({ url: job.data.url, err: err.message }, 'job permanently failed');
                }
            });
        }
        else {
            // API-only mode: no local worker; scale-out workers consume the queue.
            this.worker = null;
        }
        this.flows = new FlowProducer({ connection: this.connection.duplicate() });
    }
    get queueClient() {
        return this.queue;
    }
    // ---- lifecycle ----------------------------------------------------------
    /**
     * Start a research: register it, mark seeds visited, enqueue seed jobs.
     * Returns the number of seed jobs enqueued.
     */
    async addSeedJobs(researchId, cfg) {
        await this.state.initStats(researchId, 0);
        let enqueued = 0;
        const batch = new Set();
        for (const raw of cfg.seedUrls) {
            const normalized = normalizeUrl(raw);
            if (!normalized || !isHttpUrl(raw))
                continue;
            if (batch.has(normalized))
                continue;
            batch.add(normalized);
            await this.state.trackDepth(researchId, normalized, 0);
            await this.queue.add('crawl', { researchId, url: raw, normalizedUrl: normalized, depth: 0 }, { priority: toBullPriority(100) });
            await this.state.incOutstanding(researchId);
            await this.state.bumpStat(researchId, 'queued');
            enqueued++;
        }
        return enqueued;
    }
    /** Core BFS worker step: scrape → emit → branch. Every exit path decrements outstanding. */
    async processJob(data) {
        const { researchId, depth } = data;
        let cfg = {
            seedUrls: [],
            ...config.defaults,
        };
        try {
            const record = await this.state.getResearch(researchId);
            if (!record)
                return { ok: false, skipped: true };
            if (record.status === 'paused') {
                // re-queue for later
                await sleep(3000).then(() => undefined);
                throw new Error('research paused — retry later');
            }
            if (record.status === 'stopped' || record.status === 'failed') {
                return { ok: false, skipped: true };
            }
            cfg = record.config;
            const normalized = data.normalizedUrl ?? normalizeUrl(data.url) ?? data.url;
            // dedup guard (double-check under concurrency)
            const fresh = await this.state.markVisitedIfNew(researchId, normalized);
            if (!fresh)
                return { ok: false, skipped: true };
            // page budget check
            const stats = await this.state.getStats(researchId);
            if (stats.visited >= cfg.maxPages) {
                return { ok: false, skipped: true };
            }
            // depth limit
            if (depth > cfg.maxDepth) {
                return { ok: false, skipped: true };
            }
            // domain politeness (per base-domain delay; robots.txt Crawl-delay overrides)
            const baseDomain = baseDomainOf(normalized);
            let delayMs = cfg.domainDelayMs;
            if (cfg.respectRobots !== false) {
                const robotsDelay = await robotsCrawlDelay(data.url);
                if (robotsDelay !== null && robotsDelay > delayMs)
                    delayMs = robotsDelay;
                const verdict = await robotsCheck(normalized, true);
                if (!verdict.allowed) {
                    logger.info({ url: normalized, rule: verdict.rule }, 'blocked by robots.txt');
                    return { ok: false, skipped: true };
                }
            }
            if (baseDomain) {
                await this.state.acquireDomainSlot(baseDomain, delayMs);
            }
            // blocked domains guard
            if (cfg.blockedDomains?.some((d) => domainOf(normalized).endsWith(d))) {
                return { ok: false, skipped: true };
            }
            const content = await this.scraper.scrape(data.url, cfg.requestTimeoutMs);
            await this.state.bumpStat(researchId, 'visited');
            await this.state.setDepthReachedIfGreater(researchId, depth);
            await publishContent(this.state, researchId, content, depth, data.parentUrl);
            // branch out
            if (depth < cfg.maxDepth && content.links.length > 0) {
                await this.branchOut(researchId, content, normalized, depth, cfg);
            }
            return { ok: true };
        }
        catch (err) {
            await this.state.bumpStat(researchId, 'failed').catch(() => { });
            await publishStreamMessage(researchId, {
                type: 'page_failed',
                data: { url: data.url, error: String(err?.message ?? err), depth },
            }).catch(() => { });
            return { ok: false, failed: true };
        }
        finally {
            const outstanding = await this.state.decOutstanding(researchId).catch(() => 1);
            if (outstanding <= 0) {
                const statsNow = await this.state.getStats(researchId);
                if (statsNow.visited >= cfg.maxPages) {
                    await this.completeIfDone(researchId, 'limits_reached');
                }
                else {
                    await this.completeIfDone(researchId, 'frontier_empty');
                }
            }
        }
    }
    /** Score links and enqueue the top maxBranchesPerPage children. */
    async branchOut(researchId, content, parentNormalized, parentDepth, cfg) {
        const scored = scoreLinks(content.links, parentNormalized, parentDepth, cfg).slice(0, cfg.maxBranchesPerPage);
        if (scored.length === 0)
            return 0;
        let added = 0;
        for (const link of scored) {
            const normalized = normalizeUrl(link.url);
            if (!normalized || !isHttpUrl(link.url))
                continue;
            if (await this.state.isVisited(researchId, normalized))
                continue;
            if (cfg.respectRobots !== false) {
                const verdict = await robotsCheck(normalized, true).catch(() => ({ allowed: true }));
                if (!verdict.allowed)
                    continue;
            }
            await this.queue.add('crawl', {
                researchId,
                url: link.url,
                normalizedUrl: normalized,
                depth: parentDepth + 1,
                parentUrl: parentNormalized,
                anchorText: link.anchorText,
            }, { priority: toBullPriority(link.score), delay: Math.min(parentDepth * 250, 2000) });
            await this.state.incOutstanding(researchId);
            added++;
        }
        if (added > 0) {
            await this.state.bumpStat(researchId, 'branchesSpawned', added);
        }
        return added;
    }
    async completeIfDone(researchId, reason) {
        const record = await this.state.getResearch(researchId);
        if (!record ||
            (record.status !== 'running' && record.status !== 'queued' && record.status !== 'paused'))
            return;
        const outstanding = await this.state.getOutstanding(researchId);
        if (outstanding > 0)
            return;
        await this.state.setStatus(researchId, 'completed', new Date().toISOString());
        const stats = await this.state.getStats(researchId);
        await publishStreamMessage(researchId, { type: 'research_completed', data: { stats, reason } });
        logger.info({ researchId, stats }, 'research completed');
    }
    async pauseResearch(id) {
        const rec = await this.state.updateResearch(id, { status: 'paused' });
        return rec !== null;
    }
    async resumeResearch(id) {
        const rec = await this.state.updateResearch(id, { status: 'running' });
        return rec !== null;
    }
    async stopResearch(id) {
        await this.state.setStatus(id, 'stopped', new Date().toISOString());
        try {
            const jobs = await this.queue.getJobs(['waiting', 'delayed'], 0, 5000);
            const doomed = jobs.filter((j) => j.data.researchId === id);
            await Promise.all(doomed.map((j) => j.remove()));
        }
        catch (err) {
            logger.warn({ id, err: String(err) }, 'error removing pending jobs on stop');
        }
        const stats = await this.state.getStats(id);
        await publishStreamMessage(id, {
            type: 'research_completed',
            data: { stats, reason: 'stopped' },
        });
        return true;
    }
    async close() {
        if (this.worker)
            await this.worker.close();
        await this.queue.close();
        await this.flows.close();
        await this.scraper.close();
        await this.connection.quit().catch(() => this.connection.disconnect());
    }
}
function sleep(ms) {
    return new Promise((r) => setTimeout(r, ms));
}
async function publishContent(state, researchId, content, depth, parentId) {
    const message = {
        type: 'content_scraped',
        data: {
            url: content.url,
            title: content.title,
            text: content.text,
            links: content.links.slice(0, 50),
            kind: content.kind,
            depth,
            parentId,
            metadata: content.metadata,
            wordCount: content.wordCount,
            scrapedAt: content.scrapedAt,
        },
    };
    await publishStreamMessage(researchId, message);
    // pull-based buffer for agents (MCP/HTTP) that don't hold a WS connection
    await state.redisClient.lpush(`research:${researchId}:buffer`, JSON.stringify(message));
    await state.redisClient.ltrim(`research:${researchId}:buffer`, 0, 499);
    await state.redisClient.expire(`research:${researchId}:buffer`, 60 * 60 * 24 * 7);
}
