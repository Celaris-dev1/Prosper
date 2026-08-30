# discovery

Deep Research Crawler & Knowledge Engine for AI research agents.

A sovereign BFS web crawler + content extraction engine that replaces external
search APIs: it crawls from seed URLs, extracts structured content, streams
every page to agents in real time, and persists everything into vector memory.

Core principle: **the AI agent controls strategy; discovery controls execution.**

## Architecture

```
Agent (MCP / HTTP / WebSocket)
        │
┌───────▼────────────────────────────────┐
│  API Gateway (:3001)   MCP stdio server │
│  Express + WS + Redis pub/sub           │
├─────────────────────────────────────────┤
│  BullMQ BFS engine    Worker pool       │
│  scoring / dedup      Playwright+stealth│
│  politeness limits    Cheerio extractors│
├─────────────────────────────────────────┤
│  Redis 7 (frontier/state/dedup/pubsub)  │
│  Qdrant (vector memory, hybrid search)  │
└─────────────────────────────────────────┘
```

## Quick start

One shot — deps, build, tunnel, launch:

```bash
npm run ship          # start (or no-op if healthy)
npm run ship:force    # restart with rebuild
npm run stop          # stop
```

That's it: Redis/Qdrant/SearXNG are brought up via docker compose, `.env` is
created from `.env.example` if missing, the project builds, a Cloudflare
tunnel to the MCP endpoint is started (if `cloudflared` is installed), and the
UI comes up on :3001.

> Full setup guide, configuration reference, API/MCP usage and troubleshooting:
> **[docs/SETUP.md](docs/SETUP.md)**

### HTTP API

```bash
curl -X POST http://localhost:3001/research/start \
  -H "Content-Type: application/json" \
  -d '{"seedUrls":["https://example.com/article"],"maxDepth":3,"maxPages":50}'
# → {"researchId":"res_...","websocketUrl":"ws://localhost:3001/?researchId=res_..."}

wscat -c "ws://localhost:3001/?researchId=res_..."   # live content stream
curl http://localhost:3001/research/res_...           # status + stats
curl -X POST http://localhost:3001/research/res_.../{pause|resume|stop}
curl -X POST http://localhost:3001/memory/search \
  -H "Content-Type: application/json" \
  -d '{"query":"climate policy","researchId":"res_..."}'
```

## MCP — agent integration

`discovery` ships as an MCP server so any MCP-compatible agent can discover and
drive it. The server runs over stdio and talks to workers through Redis, so it
works independently of the HTTP process:

```bash
node dist/mcp/server.js     # or: npm run mcp
```

Tools exposed:

| Tool | Purpose |
|---|---|
| `start_research` | Launch a crawl (seeds, depth/page/branch limits) |
| `get_research` | Live status + stats |
| `list_researches` | Recent jobs |
| `get_research_content` | Pull scraped pages (paginated, no WS needed) |
| `pause_research` / `resume_research` / `stop_research` | Lifecycle control |
| `search_memory` | Hybrid semantic search over ingested content |

### Register with Claude Desktop

```json
{
  "mcpServers": {
    "discovery": { "command": "node", "args": ["/path/to/Discover/dist/mcp/server.js"] }
  }
}
```

### Register with opencode

```json
{
  "mcp": {
    "discovery": { "type": "local", "command": ["node", "/path/to/Discover/dist/mcp/server.js"] }
  }
}
```

## Configuration

Copy `.env.example` to `.env`. Highlights:

- `REDIS_URL`, `QDRANT_URL`, `PORT`
- `DEFAULT_MAX_DEPTH/MAX_PAGES/MAX_BRANCHES_PER_PAGE/DOMAIN_DELAY_MS`
- `PROXY_LIST` — comma-separated proxies, rotated per browser context (needed for X/IG/Reddit permalink scraping at scale)
- `OPENAI_API_KEY` — real embeddings; omit for the built-in deterministic local embedder
- `YOUTUBE_API_KEY`, `X_SESSION_COOKIE`, `INSTAGRAM_SESSION_COOKIE` — optional platform extractors

## Extraction pipeline

Per URL: platform detection → best extractor.

- **General web**: static fetch → Cheerio readability-style extraction; thin/JS pages fall back to headless Chromium with stealth patches (webdriver/plugins/canvas), UA rotation, resource blocking, context recycling.
- **Reddit**: public `.json` API (posts, comments, scores).
- **X / Instagram**: session-cookie framework (operator supplies cookies).
- **YouTube**: Data API v3.

Every page streams out as `{type:"content_scraped", data:{url,title,text,links,...}}`,
lands in a pull-based Redis buffer, and is embedded + upserted into Qdrant with
payload filters (`researchId`, `depth`) for later retrieval.

## Verification

```bash
node scripts/e2e-test.mjs        # 11-check live E2E suite
node scripts/mcp-smoke.mjs       # MCP handshake + tools + start/get
node scripts/inspect-queue.mjs   # BullMQ queue inspector
```
