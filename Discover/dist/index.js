import { config } from './config.js';
import { logger } from './logger.js';
import { CrawlStateManager } from './crawler/state.js';
import { CrawlQueue } from './crawler/queue.js';
import { setSessionStore } from './scraper/extractors/social.js';
import { CrawlAPIServer } from './api/server.js';
import { MemoryBridge } from './memory/qdrant-bridge.js';
import { synthesizeReport, answerQuestion } from './llm/research-ai.js';
const WORKER_ONLY = process.env.WORKER_ONLY === 'true';
const API_ONLY = process.env.API_ONLY === 'true';
async function main() {
    logger.info(WORKER_ONLY
        ? 'discovery worker starting…'
        : API_ONLY
            ? 'discovery api starting…'
            : 'discovery starting…');
    const state = new CrawlStateManager();
    await state.client.ping();
    setSessionStore(state.redisClient);
    const memory = new MemoryBridge();
    const memoryReady = await memory.init();
    if (memoryReady) {
        await memory.startConsumer();
    }
    const crawlQueue = new CrawlQueue(state, { runWorker: !API_ONLY });
    // graceful shutdown
    let shuttingDown = false;
    const shutdown = async (signal) => {
        if (shuttingDown)
            return;
        shuttingDown = true;
        logger.info({ signal }, 'graceful shutdown initiated');
        try {
            if (!WORKER_ONLY && api)
                await api.stop();
            await crawlQueue.close();
            await memory.close();
            await state.quit();
            process.exit(0);
        }
        catch (err) {
            logger.error({ err: String(err) }, 'error during shutdown');
            process.exit(1);
        }
    };
    process.on('SIGINT', () => void shutdown('SIGINT'));
    process.on('SIGTERM', () => void shutdown('SIGTERM'));
    let api = null;
    if (!WORKER_ONLY) {
        api = new CrawlAPIServer({
            crawlQueue,
            state,
            memory: memoryReady ? memory : null,
            synthesizeReport: (id) => synthesizeReport(state, memory, id),
            answerQuestion: (id, q) => answerQuestion(state, memory, id, q),
        });
        await api.start();
        logger.info(`discovery UI + API on http://localhost:${config.port}`);
    }
    if (WORKER_ONLY || API_ONLY) {
        // keep process alive; workers consume from shared Redis
        setInterval(() => undefined, 1 << 30);
    }
    logger.info({
        port: WORKER_ONLY ? null : config.port,
        redis: config.redisUrl,
        qdrant: config.qdrantUrl,
        memory: memoryReady ? 'enabled' : 'disabled',
        mode: WORKER_ONLY ? 'worker' : API_ONLY ? 'api' : 'all-in-one',
    }, 'discovery ready');
}
main().catch((err) => {
    logger.fatal({ err: String(err) }, 'fatal startup error');
    process.exit(1);
});
