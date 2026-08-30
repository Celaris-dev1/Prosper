/**
 * discovery MCP Server — remote Streamable HTTP transport.
 *
 * Mounts the discovery MCP tools behind a Streamable HTTP endpoint so that
 * remote MCP clients (e.g. Claude on the web / claude.ai) can drive the crawler.
 *
 * The endpoint is served by the main discovery API process on :3001/mcp, and is
 * typically exposed to the internet via a TLS tunnel (ngrok / cloudflared) since
 * claude.ai requires a public HTTPS URL.
 */
import { randomUUID } from 'node:crypto';
import type { Express } from 'express';
import { StreamableHTTPServerTransport } from '@modelcontextprotocol/sdk/server/streamableHttp.js';
import { logger } from '../logger.js';
import type { CrawlStateManager } from '../crawler/state.js';
import type { CrawlQueue } from '../crawler/queue.js';
import type { MemoryBridge } from '../memory/qdrant-bridge.js';
import { buildDiscoveryMcpServer } from './factory.js';

const transports = new Map<string, StreamableHTTPServerTransport>();

interface HttpDeps {
  state: CrawlStateManager;
  memory: MemoryBridge;
  crawlQueue: CrawlQueue;
}

/**
 * Mount the remote MCP endpoint on an Express app at GET/POST/DELETE /mcp.
 * Stateful: each session gets its own transport + McpServer wired to the shared
 * backend (Redis / Qdrant), issued an MCP-Session-Id by the server.
 */
export function mountMcpHttpRoutes(app: Express, deps: HttpDeps): void {
  const newTransport = (): StreamableHTTPServerTransport => {
    const transport = new StreamableHTTPServerTransport({
      sessionIdGenerator: () => randomUUID(),
      onsessioninitialized: (sessionId) => {
        transports.set(sessionId, transport);
        logger.info({ sessionId }, 'mcp http session initialized');
      },
    });
    // Each transport gets its own McpServer instance (SDK binds a Server to a
    // single transport). Tools share the same backend state/memory/queue.
    void buildDiscoveryMcpServer(deps).connect(transport);
    return transport;
  };

  app.get('/mcp', async (req, res) => {
    try {
      const transport = newTransport();
      await transport.handleRequest(req, res, req.body);
    } catch (err) {
      logger.error({ err: String(err) }, 'mcp http GET failed');
      if (!res.headersSent) res.status(500).end();
    }
  });

  app.post('/mcp', async (req, res) => {
    const sessionId = req.headers['mcp-session-id'] as string | undefined;
    const transport = sessionId ? transports.get(sessionId) : undefined;

    try {
      await (transport ?? newTransport()).handleRequest(req, res, req.body);
    } catch (err) {
      logger.error({ err: String(err) }, 'mcp http POST failed');
      if (!res.headersSent) res.status(500).end();
    }
  });

  app.delete('/mcp', async (req, res) => {
    const sessionId = req.headers['mcp-session-id'] as string | undefined;
    if (sessionId) {
      const transport = transports.get(sessionId);
      if (transport) {
        await transport.close();
        transports.delete(sessionId);
        logger.info({ sessionId }, 'mcp http session closed');
      }
    }
    res.status(200).json({ ok: true });
  });
}
