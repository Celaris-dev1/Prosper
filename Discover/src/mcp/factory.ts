import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { z } from 'zod';
import { config } from '../config.js';
import type { CrawlStateManager } from '../crawler/state.js';
import type { CrawlQueue } from '../crawler/queue.js';
import type { MemoryBridge } from '../memory/qdrant-bridge.js';

export interface DiscoveryMcpDeps {
  state: CrawlStateManager;
  memory: MemoryBridge;
  crawlQueue: CrawlQueue;
}

function parseCrawlConfig(args: {
  seedUrls: string[];
  maxDepth?: number;
  maxPages?: number;
  maxBranchesPerPage?: number;
  domainDelayMs?: number;
  requestTimeoutMs?: number;
  respectRobots?: boolean;
}) {
  const seedUrls = args.seedUrls.map((s) => s.trim()).filter((s) => /^https?:\/\//i.test(s));
  if (seedUrls.length === 0) throw new Error('seedUrls must contain at least one http(s) URL');
  return {
    seedUrls,
    maxDepth: clampInt(args.maxDepth, 1, 20, config.defaults.maxDepth),
    maxPages: clampInt(args.maxPages, 1, 50000, config.defaults.maxPages),
    maxBranchesPerPage: clampInt(
      args.maxBranchesPerPage,
      1,
      100,
      config.defaults.maxBranchesPerPage
    ),
    domainDelayMs: clampInt(args.domainDelayMs, 0, 60000, config.defaults.domainDelayMs),
    requestTimeoutMs: clampInt(
      args.requestTimeoutMs,
      2000,
      120000,
      config.defaults.requestTimeoutMs
    ),
    respectRobots: args.respectRobots ?? true,
  };
}

function clampInt(v: unknown, min: number, max: number, fallback: number): number {
  const n = Math.floor(Number(v));
  if (!Number.isFinite(n)) return fallback;
  return Math.min(max, Math.max(min, n));
}

/**
 * Registers all discovery MCP tools on a server. Shared by the stdio entrypoint
 * (dist/mcp/server.js) and the remote Streamable HTTP endpoint (dist/api/server.js /mcp).
 * The crawlQueue must be wired to the shared Redis queue the workers consume.
 */
export function buildDiscoveryMcpServer(deps: DiscoveryMcpDeps): McpServer {
  const { state, memory, crawlQueue } = deps;
  const queue = crawlQueue.queueClient;

  const server = new McpServer({
    name: 'discovery',
    version: '0.1.0',
  });

  server.registerTool(
    'start_research',
    {
      title: 'Start deep research crawl',
      description:
        'Launch a breadth-first web research crawl from seed URLs. discovery scrapes each page ' +
        '(static-first, headless-browser fallback, stealth patches), extracts title/text/links/metadata, ' +
        'branches into promising links up to the configured limits, and streams every page into long-term ' +
        'vector memory. Returns a researchId used by all other tools.',
      inputSchema: {
        query: z
          .string()
          .optional()
          .describe('Search query — discovery finds seed URLs via SearXNG, then crawls'),
        seedUrls: z
          .array(z.string().url())
          .optional()
          .describe('Explicit seed URLs (used instead of query when provided)'),
        maxDepth: z.number().int().min(1).max(20).optional().default(config.defaults.maxDepth),
        maxPages: z.number().int().min(1).max(2000).optional().default(50),
        maxBranchesPerPage: z.number().int().min(1).max(100).optional(),
        domainDelayMs: z.number().int().min(0).max(60000).optional(),
        requestTimeoutMs: z.number().int().min(2000).max(120000).optional(),
        respectRobots: z.boolean().optional().default(true),
      },
    },
    async (args) => {
      let seedUrls = args.seedUrls?.filter((s) => /^https?:\/\//i.test(s)) ?? [];
      if (seedUrls.length === 0 && args.query) {
        const { queryToSeeds } = await import('../search/searxng.js');
        seedUrls = await queryToSeeds(args.query, 8);
        if (seedUrls.length === 0) {
          return err(`search returned no results for "${args.query}"`);
        }
      }
      if (seedUrls.length === 0) return err('provide query or seedUrls');
      const cfg = { ...parseCrawlConfig({ ...args, seedUrls }), seedUrls };
      const id = `res_${Date.now()}${Math.floor(Math.random() * 1000)
        .toString()
        .padStart(3, '0')}`;
      await state.createResearch(id, {
        id,
        config: cfg,
        status: 'running',
        startedAt: new Date().toISOString(),
        stats: { queued: 0, visited: 0, failed: 0, depthReached: 0, branchesSpawned: 0 },
      });
      const enqueued = await crawlQueue.addSeedJobs(id, cfg);
      if (enqueued === 0) {
        await state.setStatus(id, 'failed', new Date().toISOString());
        return err('no valid seed urls could be enqueued');
      }
      return ok({
        researchId: id,
        status: 'running',
        enqueuedSeeds: cfg.seedUrls,
        config: cfg,
        note: 'Poll get_research for stats; pull pages with get_research_content; semantic search with search_memory.',
      });
    }
  );

  server.registerTool(
    'get_research',
    {
      title: 'Get research status',
      description:
        'Live status and stats of a research: queued/visited/failed page counts, max depth reached, branches spawned, current status.',
      inputSchema: { researchId: z.string().min(1) },
    },
    async ({ researchId }) => {
      const rec = await state.getResearch(researchId);
      if (!rec) return err(`research ${researchId} not found`);
      const stats = await state.getStats(researchId);
      return ok({ ...rec, stats });
    }
  );

  server.registerTool(
    'list_researches',
    {
      title: 'List researches',
      description: 'List recent research jobs with their status and config.',
      inputSchema: {},
    },
    async () => ok(await state.listResearches())
  );

  server.registerTool(
    'get_research_content',
    {
      title: 'Pull scraped content',
      description:
        'Retrieve scraped page content for a research (newest first). Each item has url, title, text, links, kind, depth. ' +
        'Use offset to paginate through results without holding a WebSocket.',
      inputSchema: {
        researchId: z.string().min(1),
        limit: z.number().int().min(1).max(100).optional().default(10),
        offset: z.number().int().min(0).optional().default(0),
      },
    },
    async ({ researchId, limit, offset }) => {
      const exists = await state.getResearch(researchId);
      if (!exists) return err(`research ${researchId} not found`);
      const items = await state.redisClient.lrange(
        `research:${researchId}:buffer`,
        offset,
        offset + limit - 1
      );
      const parsed = items.map((raw) => {
        try {
          const m = JSON.parse(raw) as { data?: Record<string, unknown> };
          const d = m.data ?? {};
          return {
            url: d.url,
            title: d.title,
            text: typeof d.text === 'string' ? d.text.slice(0, 4000) : '',
            wordCount: d.wordCount,
            kind: d.kind,
            depth: d.depth,
            scrapedAt: d.scrapedAt,
            linkCount: Array.isArray(d.links) ? (d.links as unknown[]).length : 0,
          };
        } catch {
          return null;
        }
      });
      return ok(parsed.filter(Boolean), { count: parsed.filter(Boolean).length, offset });
    }
  );

  for (const action of ['pause', 'resume', 'stop'] as const) {
    server.registerTool(
      `${action}_research`,
      {
        title: `${action[0].toUpperCase()}${action.slice(1)} research`,
        description:
          action === 'stop'
            ? 'Stop a running research and drop its queued jobs.'
            : `Pause/resume a research's crawl loop.`,
        inputSchema: { researchId: z.string().min(1) },
      },
      async ({ researchId }) => {
        const rec = await state.getResearch(researchId);
        if (!rec) return err(`research ${researchId} not found`);
        if (action === 'stop') {
          await state.setStatus(researchId, 'stopped', new Date().toISOString());
          const jobs = await queue.getJobs(['waiting', 'delayed'], 0, 5000);
          await Promise.all(
            jobs.filter((j) => j.data.researchId === researchId).map((j) => j.remove())
          );
        } else {
          await state.setStatus(researchId, action === 'pause' ? 'paused' : 'running');
        }
        return ok({ researchId, action, done: true });
      }
    );
  }

  server.registerTool(
    'search_memory',
    {
      title: 'Search research memory',
      description:
        'Hybrid semantic search over everything discovery has ingested (dense vectors + payload filters). ' +
        'Optionally scope to one researchId (or a list via researchIds). Global search is alignment-scoped and ' +
        'diversity-capped so large researches cannot drown out smaller relevant ones; override the per-research ' +
        'cap with maxPerResearch. Returns ranked url/title/snippet hits.',
      inputSchema: {
        query: z.string().min(2),
        researchId: z.string().optional(),
        researchIds: z.array(z.string().min(1)).max(10).optional(),
        limit: z.number().int().min(1).max(50).optional().default(10),
        maxPerResearch: z.number().int().min(1).max(20).optional(),
      },
    },
    async ({ query, researchId, researchIds, limit, maxPerResearch }) => {
      try {
        const results = await memory.search(query, { researchId, researchIds, limit, maxPerResearch });
        return ok(results);
      } catch (e) {
        return err(`memory search failed: ${String((e as Error)?.message ?? e)}`);
      }
    }
  );

  return server;
}

function ok(data: unknown, extra?: Record<string, unknown>) {
  return {
    content: [
      { type: 'text' as const, text: JSON.stringify({ ok: true, data, ...extra }, null, 2) },
    ],
  };
}

function err(message: string) {
  return {
    content: [{ type: 'text' as const, text: JSON.stringify({ ok: false, error: message }) }],
    isError: true,
  };
}
