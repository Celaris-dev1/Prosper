/**
 * Re-ingest all research content buffers from Redis into Qdrant after a
 * collection wipe (e.g. a destructive init from a stale process).
 * Usage: node scripts/reingest-buffers.mjs
 * Safe to run alongside a live discovery — reads Redis buffers, writes Qdrant.
 */
import { Redis } from 'ioredis';
import { MemoryBridge } from '../dist/memory/qdrant-bridge.js';
import { config } from '../dist/config.js';
import { logger } from '../dist/logger.js';

const redis = new Redis(config.redisUrl, { maxRetriesPerRequest: null });
const bridge = new MemoryBridge();

const started = Date.now();
try {
  const ok = await bridge.init();
  if (!ok) throw new Error('memory bridge unavailable');
  await bridge.startConsumer(); // harmless; needed for flush loop
  await new Promise((r) => setTimeout(r, 500));

  const keys = await redis.keys('research:*:buffer');
  const perResearch = {};
  let totalItems = 0;

  for (const key of keys.sort()) {
    const researchId = key.split(':')[1];
    const items = await redis.lrange(key, 0, -1);
    let okCount = 0;
    for (const raw of items) {
      try {
        const msg = JSON.parse(raw);
        if (msg?.type !== 'content_scraped' || !msg?.data?.text) continue;
        await bridge.enqueue(researchId, msg.data);
        okCount++;
      } catch {
        /* skip malformed item */
      }
    }
    perResearch[researchId] = okCount;
    totalItems += okCount;
    logger.info({ researchId, items: okCount }, 'research buffer re-ingested');
  }

  await bridge.flush();
  await new Promise((r) => setTimeout(r, 500));
  const info = await bridge.collectionInfo();
  logger.info(
    { perResearch, totalItems, points: info.points_count, ms: Date.now() - started },
    're-ingest complete'
  );
} catch (err) {
  logger.error({ err: String((err instanceof Error ? err.message : err) ?? err) }, 're-ingest failed');
  process.exitCode = 1;
} finally {
  await bridge.close().catch(() => {});
  redis.disconnect();
}
