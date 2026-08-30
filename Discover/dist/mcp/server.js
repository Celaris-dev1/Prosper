#!/usr/bin/env node
/**
 * discovery MCP Server (stdio)
 *
 * Exposes the discovery research crawler to any MCP-compatible agent
 * (Claude Desktop, opencode, custom LangGraph agents, …) over stdio.
 *
 * Runs as a thin control-plane client: it enqueues jobs into the shared
 * BullMQ queue via Redis, so it works whether or not the discovery API
 * process is running — workers in the main process execute the crawls.
 *
 * For the remote Streamable HTTP endpoint (claude.ai), see src/mcp/http.ts,
 * which is mounted by the API server on :3001/mcp.
 */
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import { config } from '../config.js';
import { logger } from '../logger.js';
import { CrawlStateManager } from '../crawler/state.js';
import { CrawlQueue } from '../crawler/queue.js';
import { MemoryBridge } from '../memory/qdrant-bridge.js';
import { buildDiscoveryMcpServer } from './factory.js';
async function main() {
    const state = new CrawlStateManager();
    await state.client.ping();
    const memory = new MemoryBridge();
    await memory.init();
    // Shared crawl queue wiring. runWorker:false — MCP is a thin control-plane
    // client; the main discovery process owns the BullMQ workers that execute jobs.
    const crawlQueue = new CrawlQueue(state, { runWorker: false });
    const server = buildDiscoveryMcpServer({ state, memory, crawlQueue });
    const transport = new StdioServerTransport();
    await server.connect(transport);
    const shutdown = async () => {
        try {
            await crawlQueue.close();
            await memory.close();
            await state.quit();
        }
        catch {
            /* best effort */
        }
        process.exit(0);
    };
    process.on('SIGINT', () => void shutdown());
    process.on('SIGTERM', () => void shutdown());
    // keep pino quiet on stdio — logs go to stderr only
    logger.info(`discovery MCP server ready on stdio (redis ${config.redisUrl})`);
}
main().catch((e) => {
    logger.fatal({ err: String(e) }, 'MCP server fatal');
    process.exit(1);
});
