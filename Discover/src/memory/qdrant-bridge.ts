import { QdrantClient } from '@qdrant/js-client-rest';
import { config } from '../config.js';
import { logger } from '../logger.js';
import type { QdrantPayload, StreamMessage } from '../types.js';
import { Redis } from 'ioredis';
import crypto from 'node:crypto';

/**
 * MemoryBridge: consumes the research:{id}:content stream and batches
 * vectorized content into Qdrant. Supports hybrid search (dense vector +
 * payload filters).
 */
export interface SearchResultHit {
  score: number;
  url: string;
  title: string;
  snippet: string;
  researchId: string;
  chunkIndex?: number;
  chunkCount?: number;
}

export class MemoryBridge {
  private qdrant: QdrantClient;
  private redis: Redis;
  private buffer: Array<{ id: string; vector: number[]; payload: QdrantPayload }> = [];
  private flushTimer: NodeJS.Timeout | null = null;
  private available = false;
  private embedDim = config.embeddingDim;
  private subscriptions = new Set<string>();
  private sub: Redis | null = null;

  constructor() {
    this.qdrant = new QdrantClient({ url: config.qdrantUrl });
    this.redis = new Redis(config.redisUrl, { maxRetriesPerRequest: null });
  }

  async init(): Promise<boolean> {
    try {
      // Probe the real embedding dimension from whichever provider is available.
      // A FAILED probe must never trigger a destructive recreate: transient
      // provider hiccups (rate limits) are common under concurrent load, and a
      // collection wiped on those grounds destroys all indexed memory.
      let probedDim: number | null = null;
      try {
        const probe = await embed('dimension probe');
        probedDim = probe.length;
        logger.info({ dim: probedDim }, 'embedding dimension detected');
      } catch {
        logger.warn('embedding probe failed; trusting existing collection dim');
      }

      const collections = await this.qdrant.getCollections();
      const exists = collections.collections.some((c) => c.name === config.qdrantCollection);
      let needsCreate = !exists;

      if (exists) {
        const info = (await this.qdrant.getCollection(config.qdrantCollection)) as unknown as {
          config?: { params?: { vectors?: { size?: number } } };
        };
        const existingDim = info.config?.params?.vectors?.size;
        if (probedDim === null) {
          // Unknown probe dim → adopt the live collection's dim, never destroy it.
          if (existingDim) activeDim = existingDim;
          this.embedDim = activeDim;
          logger.warn({ dim: activeDim }, 'adopting existing collection dim (probe failed)');
        } else if (existingDim && existingDim !== probedDim) {
          // Only recreate on a CONFIRMED provider dim change.
          await this.qdrant.deleteCollection(config.qdrantCollection);
          logger.warn({ old: existingDim, new: probedDim }, 'collection dim mismatch — recreating');
          needsCreate = true;
        }
      }

      if (needsCreate) {
        const dim = probedDim ?? activeDim;
        await this.qdrant.createCollection(config.qdrantCollection, {
          vectors: { size: dim, distance: 'Cosine' },
        });
        await this.qdrant.createPayloadIndex(config.qdrantCollection, {
          field_name: 'researchId',
          field_schema: 'keyword',
        });
        await this.qdrant.createPayloadIndex(config.qdrantCollection, {
          field_name: 'depth',
          field_schema: 'integer',
        });
        logger.info({ collection: config.qdrantCollection, dim }, 'qdrant collection created');
      }
      this.available = true;
      logger.info('memory bridge connected to qdrant');
      return true;
    } catch (err) {
      logger.warn(
        { err: String((err as Error)?.message ?? err) },
        'qdrant unavailable — memory bridge disabled'
      );
      this.available = false;
      return false;
    }
  }

  /** Subscribe to all research content channels; batches into Qdrant. */
  async startConsumer(): Promise<void> {
    if (!this.available) return;

    this.sub = new Redis(config.redisUrl, { maxRetriesPerRequest: null });
    await this.sub.psubscribe('research:*:content');
    this.sub.on('pmessage', (_pattern, channel, message) => {
      try {
        const msg = JSON.parse(message) as StreamMessage;
        if (msg.type === 'content_scraped') {
          const researchId = String(channel).split(':')[1] ?? 'unknown';
          void this.enqueue(researchId, msg.data);
        }
      } catch {
        /* ignore malformed */
      }
    });

    // periodic flush
    this.flushTimer = setInterval(() => void this.flush(), 2000);
    logger.info('memory bridge consuming content stream');
  }

  async enqueue(
    researchId: string,
    content: Extract<StreamMessage, { type: 'content_scraped' }>['data']
  ): Promise<void> {
    if (!this.available) return;
    if (!content.text || content.text.length < 50) return;

    // Chunk the page into paragraph-level pieces so short, relevant facts in
    // long pages aren't diluted by whole-page embeddings. Each chunk becomes its
    // own point (with parent URL + chunk index) so semantic search can match on
    // the segment that actually contains the answer.
    const chunks = chunkText(content.title + '\n' + content.text, {
      size: config.chunkSize,
      overlap: config.chunkOverlap,
    });

    for (let i = 0; i < chunks.length; i++) {
      const vector = await embed(chunks[i]);
      this.buffer.push({
        id: crypto.randomUUID(),
        vector,
        payload: {
          url: content.url,
          title: content.title,
          text: chunks[i],
          metadata: content.metadata,
          researchId,
          depth: content.depth,
          parentUrl: content.parentId,
          extractedAt: content.scrapedAt,
          chunkIndex: chunks.length > 1 ? i : undefined,
          chunkCount: chunks.length > 1 ? chunks.length : undefined,
        },
      });
    }

    if (this.buffer.length >= 32) void this.flush();
  }

  async flush(): Promise<void> {
    if (this.buffer.length === 0) return;
    const batch = this.buffer.splice(0, this.buffer.length);
    try {
      await this.qdrant.upsert(config.qdrantCollection, {
        wait: false,
        points: batch.map((b) => ({
          id: b.id,
          vector: b.vector,
          payload: b.payload as unknown as Record<string, unknown>,
        })),
      });
      logger.debug({ count: batch.length }, 'flushed points to qdrant');
    } catch (err) {
      const detail =
        (err as { data?: unknown })?.data ??
        (err as { response?: { data?: unknown } })?.response?.data ??
        (err as { body?: unknown })?.body ??
        String((err as Error)?.message ?? err);
      logger.warn(
        { err: String((err as Error)?.message ?? err), detail: String(detail).slice(0, 300), count: batch.length },
        'qdrant flush failed'
      );
      // drop batch to avoid unbounded memory; raw content still streamed to agent
    }
  }

  /**
   * Hybrid search: dense vectors + payload filters.
   *
   * Scoped to one researchId → direct top-K within that corpus.
   * Global (or explicit multi-research list) → grouped ranking + quota:
   *   1. one grouped query (group_by researchId) ranks researches by their best
   *      point AND returns each one's top hits directly — no raw scan window
   *      that a large corpus could monopolize,
   *   2. the best-aligned researches' hits are flattened, score-sorted, and
   *      capped per research so a big corpus can't drown out smaller ones.
   */
  async search(
    query: string,
    opts: { researchId?: string; researchIds?: string[]; limit?: number; maxPerResearch?: number }
  ): Promise<{
    query: string;
    count: number;
    lowConfidence?: boolean;
    results: SearchResultHit[];
  }> {
    if (!this.available) throw new Error('qdrant unavailable');
    const limit = opts.limit ?? 10;
    const vector = await embed(query, 'query');
    const maxPerResearch = opts.maxPerResearch ?? config.searchMaxPerResearch;

    // Single-research scope: direct top-K within that corpus, no diversity logic.
    if (opts.researchId) {
      const points = await this.#queryPoints(vector, this.#buildFilter(opts.researchId), limit * 2);
      const results = points
        .filter((p) => p.score >= config.minSearchScore)
        .slice(0, limit)
        .map((p) => this.#toResult(p));
      return {
        query,
        count: results.length,
        lowConfidence: points.length > 0 && points[0].score < config.confidentScore,
        results,
      };
    }

    // Global or caller-specified multi-research scope: grouped ranking + quota.
    const explicitIds =
      opts.researchIds && opts.researchIds.length > 0 ? opts.researchIds : null;
    const wantGroups = explicitIds ? explicitIds.length : Math.max(config.searchScopeCount * 2, 10);
    // Fetch enough hits per research that the final cap can fill the requested limit.
    const groupSize = Math.max(maxPerResearch, Math.ceil(limit / Math.max(config.searchScopeCount, 1)));

    const groups = await this.#topPerResearch(
      vector,
      this.#buildFilter(explicitIds ?? undefined),
      wantGroups,
      groupSize
    );
    if (groups.length === 0) {
      return { query, count: 0, lowConfidence: true, results: [] };
    }
    const topScore = groups[0].points[0]?.score ?? 0;

    const rankedGroups = explicitIds
      ? groups
      : groups
          .filter((g) => (g.points[0]?.score ?? 0) >= config.minSearchScore)
          .slice(0, config.searchScopeCount);

    if (rankedGroups.length === 0) {
      // Nothing above the floor — surface coherent RELATED content from the
      // single best-aligned research instead of scattered weak hits.
      const re = await this.#queryPoints(vector, this.#buildFilter(groups[0].id), limit);
      const results = re.map((p) => this.#toResult(p));
      return { query, count: results.length, lowConfidence: true, results };
    }

    const results = rankedGroups
      .flatMap((g) => g.points)
      .sort((a, b) => b.score - a.score)
      .filter((p) => p.score >= config.minSearchScore)
      .slice(0, limit)
      .map((p) => this.#toResult(p));

    return {
      query,
      count: results.length,
      lowConfidence: topScore < config.confidentScore,
      results,
    };
  }

  #buildFilter(researchId?: string | string[]): Record<string, unknown> | undefined {
    const must: Record<string, unknown>[] = [];
    let mustNot: Record<string, unknown>[] | undefined;
    const excluded = config.excludedResearchIds;

    if (typeof researchId === 'string') {
      must.push({ key: 'researchId', match: { value: researchId } });
    } else if (Array.isArray(researchId)) {
      must.push({ key: 'researchId', match: { any: researchId } });
      if (excluded.length > 0) {
        mustNot = [{ key: 'researchId', match: { any: excluded } }];
      }
    } else if (excluded.length > 0) {
      mustNot = [{ key: 'researchId', match: { any: excluded } }];
    }

    if (must.length === 0 && !mustNot) return undefined;
    const filter: Record<string, unknown> = {};
    if (must.length > 0) filter.must = must;
    if (mustNot && mustNot.length > 0) filter.must_not = mustNot;
    return filter;
  }

  async #queryPoints(
    vector: number[],
    filter: Record<string, unknown> | undefined,
    limit: number
  ): Promise<Array<{ score: number; payload: Partial<QdrantPayload> }>> {
    const response = await this.qdrant.query(config.qdrantCollection, {
      query: vector,
      filter: filter as never,
      limit,
      with_payload: ['url', 'title', 'text', 'researchId', 'chunkIndex', 'chunkCount'],
    });
    return response.points
      .map((r) => ({ score: r.score, payload: r.payload as Partial<QdrantPayload> }))
      .sort((a, b) => b.score - a.score);
  }

  /**
   * One grouped query returning each research's top `groupSize` matching points
   * (group_by researchId). Every research competes with its own best hits
   * regardless of corpus size, and each group is already capped — no raw scan
   * window that a large corpus could monopolize.
   */
  async #topPerResearch(
    vector: number[],
    filter: Record<string, unknown> | undefined,
    count: number,
    groupSize = 1
  ): Promise<Array<{ id: string; points: Array<{ score: number; payload: Partial<QdrantPayload> }> }>> {
    const response = await this.qdrant.queryGroups(config.qdrantCollection, {
      query: vector,
      filter: filter as never,
      group_by: 'researchId',
      group_size: groupSize,
      limit: count,
      with_payload: ['url', 'title', 'text', 'researchId', 'chunkIndex', 'chunkCount'],
    });
    return (response.groups ?? [])
      .map((g) => ({
        id: String(g.id),
        points: (g.hits ?? []).map((h) => ({
          score: h.score,
          payload: h.payload as Partial<QdrantPayload>,
        })),
      }))
      .filter((g) => g.points.length > 0)
      .sort((a, b) => b.points[0].score - a.points[0].score);
  }

  #toResult(p: { score: number; payload: Partial<QdrantPayload> }): {
    score: number;
    url: string;
    title: string;
    snippet: string;
    researchId: string;
    chunkIndex?: number;
    chunkCount?: number;
  } {
    const pl = p.payload;
    return {
      score: Math.round(p.score * 100) / 100,
      url: pl.url ?? '',
      title: pl.title ?? '',
      snippet: (pl.text ?? '').slice(0, 300),
      researchId: pl.researchId ?? '',
      chunkIndex: pl.chunkIndex,
      chunkCount: pl.chunkCount,
    };
  }

  /** Collection stats for dashboards. */
  async collectionInfo(): Promise<{ points_count: number }> {
    const info = (await this.qdrant.getCollection(config.qdrantCollection)) as unknown as {
      points_count?: number;
    };
    return { points_count: info.points_count ?? 0 };
  }

  async close(): Promise<void> {
    if (this.flushTimer) clearInterval(this.flushTimer);
    await this.flush().catch(() => {});
    for (const s of this.subscriptions) this.subscriptions.delete(s);
    if (this.sub) {
      const sub = this.sub;
      await sub.quit().catch(() => sub.disconnect());
    }
    await this.redis.quit().catch(() => this.redis.disconnect());
  }
}

// ---- embeddings -------------------------------------------------------------

const EMBED_CACHE = new Map<string, number[]>();

/** Dimension the live Qdrant collection was created with — fallback embedders must match it. */
let activeDim = config.embeddingDim;

type EmbedProvider = 'openai' | 'nvidia' | 'ollama' | 'local';
let detectedProvider: EmbedProvider | null = null;
const ollamaModel = process.env.OLLAMA_EMBED_MODEL ?? 'nomic-embed-text';

async function detectProvider(): Promise<EmbedProvider> {
  if (detectedProvider) return detectedProvider;
  if (config.openaiApiKey) {
    detectedProvider = 'openai';
    return detectedProvider;
  }
  if (config.nvidiaApiKey) {
    detectedProvider = 'nvidia';
    logger.info({ model: config.nvidiaEmbedModel }, 'embeddings via NVIDIA NIM');
    return detectedProvider;
  }
  // Ollama: free local embeddings, far better than hashing
  try {
    const controller = new AbortController();
    const t = setTimeout(() => controller.abort(), 1500);
    const res = await fetch(`${process.env.OLLAMA_URL ?? 'http://localhost:11434'}/api/tags`, {
      signal: controller.signal,
    });
    clearTimeout(t);
    if (res.ok) {
      detectedProvider = 'ollama';
      logger.info({ model: ollamaModel }, 'embeddings via Ollama');
      return detectedProvider;
    }
  } catch {
    /* not running */
  }
  detectedProvider = 'local';
  logger.info(
    'embeddings via built-in local hasher (set OPENAI_API_KEY or run Ollama for better recall)'
  );
  return detectedProvider;
}

/**
 * Embed text. Tiered: OpenAI (if key) → NVIDIA (if key) → Ollama (if running
 * locally) → deterministic feature-hashing fallback. Keeps the pipeline fully
 * offline-capable. NVIDIA/hosted retrieval models distinguish `passage` (documents)
 * from `query` inputs for correct retrieval, defaulting to `passage` here.
 */
export async function embed(text: string, inputType: 'query' | 'passage' = 'passage'): Promise<number[]> {
  const cached = EMBED_CACHE.get(`${inputType}:` + text.slice(0, 256));
  if (cached) return cached;

  const provider = await detectProvider();
  let vector: number[];
  try {
    if (provider === 'openai') vector = await openaiEmbed(text);
    else if (provider === 'nvidia') vector = await nvidiaEmbed(text, inputType);
    else if (provider === 'ollama') vector = await ollamaEmbed(text);
    else vector = localHashEmbed(text, activeDim);
  } catch {
    vector = localHashEmbed(text, activeDim);
  }

  // Keep the fallback dimension in sync with whatever provider succeeded, so a
  // hash-embedding fallback can never mismatch the live Qdrant collection.
  if (vector.length !== activeDim) {
    const prior = activeDim;
    activeDim = vector.length;
    logger.warn({ prior, new: activeDim }, 'embedding dimension updated from provider result');
  }

  if (EMBED_CACHE.size > 5000) EMBED_CACHE.clear();
  EMBED_CACHE.set(`${inputType}:` + text.slice(0, 256), vector);
  return vector;
}

async function ollamaEmbed(text: string): Promise<number[]> {
  const res = await fetch(`${process.env.OLLAMA_URL ?? 'http://localhost:11434'}/api/embeddings`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ model: ollamaModel, prompt: text.slice(0, 8000) }),
  });
  if (!res.ok) throw new Error(`ollama embeddings failed: ${res.status}`);
  const json = (await res.json()) as { embedding?: number[] };
  const v = json.embedding;
  if (!v || v.length === 0) throw new Error('ollama returned empty embedding');
  return normalize(v);
}

function normalize(v: number[]): number[] {
  let n = 0;
  for (const x of v) n += x * x;
  n = Math.sqrt(n) || 1;
  return v.map((x) => x / n);
}

async function openaiEmbed(text: string): Promise<number[]> {
  const res = await fetch('https://api.openai.com/v1/embeddings', {
    method: 'POST',
    headers: {
      authorization: `Bearer ${config.openaiApiKey}`,
      'content-type': 'application/json',
    },
    body: JSON.stringify({
      model: config.embeddingModel,
      input: text.slice(0, 8000),
      dimensions: config.embeddingDim <= 3072 ? config.embeddingDim : undefined,
    }),
  });
  if (!res.ok) throw new Error(`openai embeddings failed: ${res.status}`);
  const json = (await res.json()) as { data?: Array<{ embedding: number[] }> };
  const v = json.data?.[0]?.embedding;
  if (!v) throw new Error('openai embeddings returned no data');
  return v;
}

/** NVIDIA NIM hosted embeddings (OpenAI-compatible /v1/embeddings). */
async function nvidiaEmbed(text: string, inputType: 'query' | 'passage' = 'passage'): Promise<number[]> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 60000);
  try {
    const res = await fetch(`${config.nvidiaEmbedBaseUrl}/embeddings`, {
      method: 'POST',
      headers: {
        authorization: `Bearer ${config.nvidiaApiKey}`,
        'content-type': 'application/json',
      },
      body: JSON.stringify({
        model: config.nvidiaEmbedModel,
        input: text.slice(0, 8000),
        input_type: inputType,
      }),
      signal: controller.signal,
    });
    if (!res.ok) {
      const body = await res.text().catch(() => '');
      throw new Error(`nvidia embeddings failed: ${res.status} ${body.slice(0, 200)}`);
    }
    const json = (await res.json()) as { data?: Array<{ embedding: number[] }> };
    const v = json.data?.[0]?.embedding;
    if (!v || v.length === 0) throw new Error('nvidia embeddings returned no data');
    return normalize(v);
  } finally {
    clearTimeout(timer);
  }
}

/** Deterministic feature-hashing embedding — no network, stable across runs. */
export function localHashEmbed(text: string, dim: number): number[] {
  const vec = new Float64Array(dim);
  const tokens = text.toLowerCase().match(/[a-z0-9']{2,}/g) ?? [];
  for (let i = 0; i < tokens.length; i++) {
    const token = tokens[i];
    hashToken(token, dim, vec, 1.0);
    // bigram context for light semantic structure
    if (i + 1 < tokens.length) {
      hashToken(token + '_' + tokens[i + 1], dim, vec, 0.5);
    }
  }
  // L2 normalize
  let norm = 0;
  for (let i = 0; i < dim; i++) norm += vec[i] * vec[i];
  norm = Math.sqrt(norm) || 1;
  const out = new Array<number>(dim);
  for (let i = 0; i < dim; i++) out[i] = vec[i] / norm;
  return out;
}

function hashToken(token: string, dim: number, vec: Float64Array, weight: number): void {
  const h = crypto.createHash('md5').update(token).digest();
  const idx = ((h[0] << 8) | h[1]) % dim;
  const sign = h[2] % 2 === 0 ? 1 : -1;
  vec[idx] += sign * weight;
}

/**
 * Split text into paragraph-aligned chunks of roughly `size` characters with
 * `overlap` characters of context carried between adjacent chunks. Preserves
 * paragraph boundaries when possible so semantic units aren't torn apart.
 */
export function chunkText(
  text: string,
  opts: { size: number; overlap: number }
): string[] {
  const { size, overlap } = opts;
  const cleaned = text.replace(/\r\n/g, '\n').trim();
  if (cleaned.length <= size + overlap) return cleaned ? [cleaned] : [];

  // Prefer paragraph boundaries, falling back to sentence-ish and hard splits.
  const paragraphs = cleaned
    .split(/\n\s*\n/)
    .map((p) => p.trim())
    .filter(Boolean);

  const units: string[] = [];
  if (paragraphs.length >= 2) {
    // Merge tiny paragraphs into buffer until it clears the chunk target.
    let buffer = '';
    for (const para of paragraphs) {
      if (buffer && buffer.length + para.length > size) {
        units.push(buffer.trim());
        buffer = para;
      } else {
        buffer = buffer ? buffer + '\n\n' + para : para;
      }
    }
    if (buffer.trim()) units.push(buffer.trim());
  } else {
    // No paragraph breaks — soft-split on sentences.
    units.push(...cleaned.match(/[^.!?]+[.!?]+[\s)]*|.+$/g) ?? []);
  }

  // Coalesce units into final ~size chunks, carrying overlap for context.
  const chunks: string[] = [];
  let current = '';
  for (const u of units) {
    if (current && current.length + u.length > size) {
      chunks.push(current.trim());
      current = overlap > 0 ? current.slice(-overlap) + ' ' + u : u;
    } else {
      current = current ? current + ' ' + u : u;
    }
  }
  if (current.trim()) chunks.push(current.trim());

  return chunks.map((c) => c.trim()).filter((c) => c.length >= 20);
}
