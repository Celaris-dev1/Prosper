# discovery — Setup & User Guide

discovery is a self-hosted deep-research crawler + knowledge engine for AI
agents. It crawls the web from seed URLs, extracts structured content, streams
every page in real time, and persists everything into semantic vector memory
(Qdrant) that agents can search.

> Core principle: **the AI agent controls strategy; discovery controls
> execution.**

---

## 1. Prerequisites

| Requirement | Notes |
|---|---|
| Node.js **>= 20** | `node -v` to check |
| Docker + Docker Compose | Runs Redis, Qdrant, and SearXNG containers |
| ~2 GB free RAM | More if headless browser fallbacks trigger |
| (optional) `cloudflared` | Only needed for the public MCP tunnel URL |
| (optional) API keys | `NVIDIA_API_KEY` / `OPENAI_API_KEY` for real embeddings |

## 2. One-shot setup & start

```bash
npm run ship
```

That single command does everything, in order:

1. Ensures Redis, Qdrant, and SearXNG are running (docker compose; skips if up)
2. Runs `npm install` if `node_modules/` is missing
3. Creates `.env` from `.env.example` if you don't have one yet
4. Compiles TypeScript if `src/` is newer than the build
5. Starts a Cloudflare quick tunnel to the MCP endpoint (if `cloudflared` is
   installed; reuses an existing tunnel so the URL stays stable)
6. Launches discovery on **http://localhost:3001**

You should see something like:

```
✓ redis
✓ qdrant
✓ searxng
✓ build
✓ MCP tunnel → https://xxxx-xxxx.trycloudflare.com/mcp
✓ discovery ready → http://localhost:3001 (UI)
✓ cloud MCP → https://xxxx-xxxx.trycloudflare.com/mcp
```

**Restart** with `npm run ship` (no-op if already healthy) or
`npm run ship:force` to rebuild and restart.

**Stop:** `npm run stop`.

First-time tip: before your first real run, edit `.env` and set
`NVIDIA_API_KEY` (hosted embeddings, no local GPU needed). Without any key,
discovery falls back to a built-in deterministic hash embedder — functional,
but far weaker retrieval.

## 3. The web UI — http://localhost:3001

- **Dashboard** — start a research, watch live stats (pages scraped, branches
  spawned, memory points, running), inspect the research list, open a research
  to see its live feed, generate an AI report, or ask it questions.
- **Memory** — semantic search over *everything* ever ingested, optionally
  scoped to one `res_...` research.

The research input accepts either a natural-language question
("research about electric trucks") or paste seed URLs, one per line.

## 4. HTTP API

```bash
# start a research (query-based seeds or explicit seedUrls)
curl -X POST http://localhost:3001/research/start \
  -H "Content-Type: application/json" \
  -d '{"query":"best open source web crawlers and mcp servers"}'

# explicit seeds
curl -X POST http://localhost:3001/research/start \
  -H "Content-Type: application/json" \
  -d '{"seedUrls":["https://firecrawl.dev/pricing"],"maxDepth":3,"maxPages":50}'

# status + stats
curl http://localhost:3001/research/res_...

# lifecycle
curl -X POST http://localhost:3001/research/res_.../pause    # | resume | stop

# semantic search over memory (scoped or global)
curl -X POST http://localhost:3001/memory/search \
  -H "Content-Type: application/json" \
  -d '{"query":"scraping api pricing","limit":10}'
```

`/memory/search` global mode is alignment-scoped and diversity-capped: the top
best-aligned researches each contribute at most `EMBED_MAX_PER_RESEARCH`
results, so one large research can't drown out smaller, more relevant ones.
Pass `researchId` to scope to one corpus, `researchIds` for a list, or
`maxPerResearch` to override the cap.

## 5. MCP — AI agent integration

### 5a. Local (stdio)

```bash
node dist/mcp/server.js        # or: npm run mcp
```

Register with any MCP client:

```json
{ "mcpServers": { "discovery": { "command": "node", "args": ["/abs/path/Discover/dist/mcp/server.js"] } } }
```

### 5b. Cloud (Streamable HTTP over the tunnel)

`npm run ship` prints a public URL automatically
(`https://xxxx-xxxx.trycloudflare.com/mcp`). Point a remote MCP client at it.
The URL is stable across discovery restarts as long as the tunnel process
stays up; it changes if the tunnel itself restarts (quick tunnels are
ephemeral). On a fresh machine, install `cloudflared`:

```bash
# debian/ubuntu
curl -fsSL https://pkg.cloudflare.com/cloudflared-ascii.sh | sudo bash
```

### Tools

| Tool | Purpose |
|---|---|
| `start_research` | Launch a crawl (query or seedUrls, depth/page/branch limits) |
| `get_research` | Live status + stats |
| `list_researches` | Recent researches |
| `get_research_content` | Pull scraped pages (paginated, no WS needed) |
| `pause_research` / `resume_research` / `stop_research` | Lifecycle control |
| `search_memory` | Hybrid semantic search over ingested content |

## 6. Configuration (.env)

| Variable | Default | Purpose |
|---|---|---|
| `PORT` | 3001 | HTTP/WS/MCP port |
| `REDIS_URL`, `QDRANT_URL`, `SEARXNG_URL` | localhost | Backend services |
| `DEFAULT_MAX_DEPTH` / `MAX_PAGES` / `MAX_BRANCHES_PER_PAGE` | 5 / 500 / 15 | Crawl limits |
| `DEFAULT_DOMAIN_DELAY_MS` | 1500 | Politeness delay per domain |
| `PROXY_LIST` | — | Comma-separated proxies, rotated per request |
| `OPENAI_API_KEY` | — | OpenAI embeddings (provider tier 1) |
| `NVIDIA_API_KEY`, `NVIDIA_EMBED_MODEL`, `NVIDIA_EMBED_BASE_URL` | — / nemotron-3-embed-1b / api.nvidia.com | Hosted embeddings (tier 2, recommended) |
| `OLLAMA_URL`, `OLLAMA_EMBED_MODEL` | localhost / mxbai-embed-large | Local embeddings (tier 3) |
| `EMBED_CHUNK_SIZE` / `EMBED_CHUNK_OVERLAP` | 1200 / 150 | Paragraph-level page chunking |
| `EMBED_MIN_SEARCH_SCORE` | 0.15 | Below this, hits are dropped |
| `EMBED_CONFIDENT_SCORE` | 0.28 | Below this, results marked low-confidence |
| `EMBED_SEARCH_RESEARCHES` | 3 | Max best-aligned researches in global search |
| `EMBED_MAX_PER_RESEARCH` | 4 | Per-research diversity cap (global search) |
| `EXCLUDED_RESEARCH_IDS` | — | Comma-separated ids hidden from global search |
| `SEED_EXCLUDE_DOMAINS` | generic AI hubs | Domains never used as query-derived seeds |
| `LOG_LEVEL` | info | pino log level |
| LLM keys (`NVIDIA_API_KEY`/`GROQ_API_KEY`/`GEMINI_API_KEY`/`CEREBRAS_API_KEY`) | — | AI reports + Q&A (failover chain) |

Embedding provider order: **OpenAI → NVIDIA → Ollama → built-in hash**.

## 7. How query-based seeding works

When you pass a `query` instead of explicit seeds, discovery:

1. **Distills** the natural language into topic keywords (drops filler like
   "best/top/open", keeps "scraping mcp servers")
2. Searches SearXNG with those keywords
3. **Filters** the hits: drops blocked domains (`SEED_EXCLUDE_DOMAINS`) and any
   page that doesn't share a topic token with the query (host/slug/title/snippet)
4. Enqueues only qualifying URLs as seeds

If nothing qualifies, the research fails cleanly with "search returned no
results" rather than crawling junk.

## 8. Troubleshooting

| Symptom | Fix |
|---|---|
| `memory search failed: Bad Request` | Qdrant 400 = vector dimension mismatch. Check `npm run ship:force` recreates the collection at the probed dim (this is automatic and now never destructive on probe failures). |
| Dashboard shows 0 pages/branches | Restart: `/stats` now reads live stats hashes (fixed). |
| `search returned no results` | Query too generic or all hits filtered — add a `seedUrls` list or rephrase with specific terms. |
| Tunnel URL stops working | Tunnel process died or machine restarted — run `npm run ship` to relaunch; the URL changes (quick tunnels are ephemeral). |
| Slow scraping | Lower `DEFAULT_MAX_PAGES`, raise `DEFAULT_DOMAIN_DELAY_MS`, or add `PROXY_LIST`. |
| Headless browser not launching | Playwright needs `npx playwright install chromium` once. |

## 9. Security notes

- `.env` is gitignored — never commit API keys.
- The Cloudflare quick tunnel is **public by default** (anyone with the URL can
  call your MCP tools). Only run it on networks you trust, and consider it
  ephemeral dev access, not a hardened remote deployment.
- `robots.txt` is respected by default (`respectRobots`).

## 10. Verification

```bash
node scripts/e2e-test.mjs        # 11-check live E2E suite
node scripts/mcp-smoke.mjs       # MCP handshake + tools + start/get
node scripts/inspect-queue.mjs   # BullMQ queue inspector
```
