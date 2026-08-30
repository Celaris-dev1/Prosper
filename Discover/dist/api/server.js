import express from 'express';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { config } from '../config.js';
import { logger } from '../logger.js';
import { attachStreamWs } from './stream.js';
import { mountMcpHttpRoutes } from '../mcp/http.js';
function parseCrawlConfig(body) {
    const b = (body ?? {});
    const seedUrls = Array.isArray(b.seedUrls)
        ? b.seedUrls.map(String).filter((s) => /^https?:\/\//i.test(s))
        : [];
    const query = typeof b.query === 'string' && b.query.trim().length > 1 ? b.query.trim() : undefined;
    if (seedUrls.length === 0 && !query) {
        throw new Error('provide seedUrls (array of http(s) URLs) or query (search string)');
    }
    return {
        seedUrls: seedUrls.length > 0 ? seedUrls : undefined,
        query,
        maxDepth: clampInt(b.maxDepth, 1, 20, config.defaults.maxDepth),
        maxPages: clampInt(b.maxPages, 1, 50000, config.defaults.maxPages),
        maxBranchesPerPage: clampInt(b.maxBranchesPerPage, 1, 100, config.defaults.maxBranchesPerPage),
        domainDelayMs: clampInt(b.domainDelayMs, 0, 60000, config.defaults.domainDelayMs),
        requestTimeoutMs: clampInt(b.requestTimeoutMs, 2000, 120000, config.defaults.requestTimeoutMs),
        allowedDomains: stringArray(b.allowedDomains),
        blockedDomains: stringArray(b.blockedDomains),
        respectRobots: b.respectRobots === undefined ? true : Boolean(b.respectRobots),
    };
}
function clampInt(v, min, max, fallback) {
    const n = Math.floor(Number(v));
    if (!Number.isFinite(n))
        return fallback;
    return Math.min(max, Math.max(min, n));
}
function stringArray(v) {
    if (!Array.isArray(v))
        return undefined;
    const arr = v
        .map(String)
        .map((s) => s.trim().toLowerCase())
        .filter(Boolean);
    return arr.length > 0 ? arr : undefined;
}
export class CrawlAPIServer {
    app = express();
    server = null;
    deps;
    constructor(deps) {
        this.deps = deps;
        this.setupRoutes();
    }
    setupRoutes() {
        this.app.use(express.json({ limit: '2mb' }));
        // control-panel UI
        const uiDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../ui/public');
        this.app.use('/ui', express.static(uiDir));
        this.app.get('/', (_req, res) => res.sendFile(path.join(uiDir, 'index.html')));
        this.app.get('/health', async (_req, res) => {
            try {
                await this.deps.state.client.ping();
                res.json({ ok: true, redis: true });
            }
            catch {
                res.status(503).json({ ok: false, redis: false });
            }
        });
        this.app.get('/stats', async (_req, res) => {
            const researches = await this.deps.state.listResearches();
            let pages = 0;
            let branches = 0;
            let running = 0;
            for (const r of researches) {
                // Live stats live in the research:<id>:stats hash (the record's embedded
                // stats field is only a zero snapshot from creation and is never updated).
                const s = await this.deps.state.getStats(r.id);
                pages += s.visited;
                branches += s.branchesSpawned;
                if (r.status === 'running')
                    running++;
            }
            let memoryPoints = 0;
            try {
                if (this.deps.memory) {
                    const info = (await this.deps.memory.collectionInfo());
                    memoryPoints = info.points_count ?? 0;
                }
            }
            catch {
                /* qdrant down */
            }
            res.json({ researches: researches.length, running, pages, branches, memoryPoints });
        });
        // ---- runtime session injection (X / Instagram) ----
        this.app.post('/admin/sessions', async (req, res) => {
            const { platform, cookie } = (req.body ?? {});
            if (!platform || !['x', 'instagram'].includes(platform)) {
                res.status(400).json({ error: "platform must be 'x' or 'instagram'" });
                return;
            }
            if (!cookie || typeof cookie !== 'string') {
                res.status(400).json({ error: 'cookie required' });
                return;
            }
            const csrf = cookie.match(/(?:ct0|csrftoken)=([^;]+)/)?.[1] ?? '';
            const existing = await this.deps.state.redisClient.get(`sessions:${platform}`);
            const list = existing ? JSON.parse(existing) : [];
            list.push({ cookie, csrfToken: csrf });
            await this.deps.state.redisClient.set(`sessions:${platform}`, JSON.stringify(list));
            res.json({ ok: true, platform, sessions: list.length });
        });
        this.app.delete('/admin/sessions/:platform', async (req, res) => {
            await this.deps.state.redisClient.del(`sessions:${req.params.platform}`);
            res.json({ ok: true });
        });
        this.app.post('/research/start', async (req, res) => {
            let parsed;
            try {
                parsed = parseCrawlConfig(req.body);
            }
            catch (err) {
                res.status(400).json({ error: err.message });
                return;
            }
            // query → seeds via SearXNG when no explicit seeds given
            let seedUrls = parsed.seedUrls;
            let searchMeta;
            if (!seedUrls && parsed.query) {
                try {
                    const { queryToSeeds } = await import('../search/searxng.js');
                    const seeds = await queryToSeeds(parsed.query, 8);
                    if (seeds.length === 0) {
                        res.status(502).json({ error: `search returned no results for "${parsed.query}"` });
                        return;
                    }
                    seedUrls = seeds;
                    searchMeta = { query: parsed.query, results: seeds.length };
                }
                catch (err) {
                    res.status(502).json({
                        error: `search bridge failed: ${String(err?.message ?? err)}`,
                    });
                    return;
                }
            }
            const cfg = {
                ...parsed,
                seedUrls: seedUrls,
            };
            const id = `res_${Date.now()}${Math.floor(Math.random() * 1000)
                .toString()
                .padStart(3, '0')}`;
            const record = {
                id,
                config: cfg,
                status: 'running',
                startedAt: new Date().toISOString(),
                stats: { queued: 0, visited: 0, failed: 0, depthReached: 0, branchesSpawned: 0 },
            };
            await this.deps.state.createResearch(id, record);
            const enqueued = await this.deps.crawlQueue.addSeedJobs(id, cfg);
            if (enqueued === 0) {
                await this.deps.state.setStatus(id, 'failed', new Date().toISOString());
                res.status(400).json({ error: 'no valid seed urls could be enqueued' });
                return;
            }
            logger.info({ researchId: id, seeds: enqueued, query: parsed.query }, 'research started');
            res.status(201).json({
                researchId: id,
                status: record.status,
                enqueuedSeeds: enqueued,
                seedUrls: cfg.seedUrls,
                search: searchMeta,
                websocketUrl: `ws://localhost:${config.port}/?researchId=${id}`,
            });
        });
        this.app.get('/research/:id', async (req, res) => {
            const rec = await this.deps.state.getResearch(req.params.id);
            if (!rec) {
                res.status(404).json({ error: 'not found' });
                return;
            }
            const stats = await this.deps.state.getStats(rec.id);
            res.json({ ...rec, stats });
        });
        this.app.get('/researches', async (_req, res) => {
            const list = await this.deps.state.listResearches();
            const merged = await Promise.all(list.map(async (rec) => ({ ...rec, stats: await this.deps.state.getStats(rec.id) })));
            res.json(merged);
        });
        for (const action of ['pause', 'resume', 'stop']) {
            this.app.post(`/research/:id/${action}`, async (req, res) => {
                const id = req.params.id;
                const rec = await this.deps.state.getResearch(id);
                if (!rec) {
                    res.status(404).json({ error: 'not found' });
                    return;
                }
                const ok = action === 'pause'
                    ? await this.deps.crawlQueue.pauseResearch(id)
                    : action === 'resume'
                        ? await this.deps.crawlQueue.resumeResearch(id)
                        : await this.deps.crawlQueue.stopResearch(id);
                res.json({ researchId: id, action, ok });
            });
        }
        // ---- AI report + Q&A over a research ----
        this.app.post('/research/:id/report', async (req, res) => {
            const id = req.params.id;
            const rec = await this.deps.state.getResearch(id);
            if (!rec) {
                res.status(404).json({ error: 'not found' });
                return;
            }
            const force = Boolean((req.body ?? {}).force);
            if (!force) {
                const cached = await this.deps.state.redisClient.get(`research:${id}:report`);
                if (cached) {
                    res.json({ report: cached, cached: true });
                    return;
                }
            }
            try {
                const report = await this.deps.synthesizeReport(id);
                await this.deps.state.redisClient.set(`research:${id}:report`, report);
                res.json({ report, cached: false });
            }
            catch (err) {
                res.status(502).json({ error: String(err?.message ?? err) });
            }
        });
        this.app.get('/research/:id/report', async (req, res) => {
            const cached = await this.deps.state.redisClient.get(`research:${req.params.id}:report`);
            if (!cached) {
                res.status(404).json({ error: 'no report yet — generate one first' });
                return;
            }
            res.json({ report: cached, cached: true });
        });
        this.app.post('/research/:id/ask', async (req, res) => {
            const id = req.params.id;
            const { question } = (req.body ?? {});
            if (!question || question.trim().length < 3) {
                res.status(400).json({ error: 'question required' });
                return;
            }
            const rec = await this.deps.state.getResearch(id);
            if (!rec) {
                res.status(404).json({ error: 'not found' });
                return;
            }
            try {
                const answer = await this.deps.answerQuestion(id, question.trim());
                res.json(answer);
            }
            catch (err) {
                res.status(502).json({ error: String(err?.message ?? err) });
            }
        });
        // Qdrant hybrid search over ingested content
        if (this.deps.memory) {
            this.app.post('/memory/search', async (req, res) => {
                try {
                    const { query, researchId, researchIds, limit, maxPerResearch } = (req.body ?? {});
                    if (!query) {
                        res.status(400).json({ error: 'query required' });
                        return;
                    }
                    const results = await this.deps.memory.search(query, {
                        researchId,
                        researchIds,
                        limit: limit ?? 10,
                        maxPerResearch,
                    });
                    res.json(results);
                }
                catch (err) {
                    res.status(500).json({ error: String(err?.message ?? err) });
                }
            });
        }
        // Remote MCP (Streamable HTTP) endpoint — used by claude.ai et al. over a TLS tunnel.
        if (this.deps.memory) {
            mountMcpHttpRoutes(this.app, {
                state: this.deps.state,
                memory: this.deps.memory,
                crawlQueue: this.deps.crawlQueue,
            });
        }
    }
    async start() {
        const server = this.app.listen(config.port, () => {
            logger.info(`discovery API listening on http://localhost:${config.port}`);
        });
        this.server = server;
        attachStreamWs(server);
    }
    async stop() {
        await new Promise((resolve) => {
            if (!this.server)
                return resolve();
            this.server.close(() => resolve());
        });
    }
}
