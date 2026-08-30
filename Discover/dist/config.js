import 'dotenv/config';
import path from 'node:path';
/**
 * Generic big-tech / AI-hub landing pages that are almost never the right
 * seed for competitive research about a specific tool category (web crawlers,
 * MCP servers, scraping APIs, etc.). Query-derived seeds on these hosts are
 * dropped before they become crawl targets.
 */
const DEFAULT_SEED_EXCLUDE_DOMAINS = 'openai.com,gemini.google.com,chatgpt.com,ibm.com,ai.google,cloud.google.com,' +
    'aistudio.google.com,stanford.edu,mit.edu,amazon.com,microsoft.com,google.com,meta.ai';
function num(name, fallback) {
    const v = process.env[name];
    if (!v)
        return fallback;
    const n = Number(v);
    return Number.isFinite(n) ? n : fallback;
}
export const config = {
    port: num('PORT', 3001),
    redisUrl: process.env.REDIS_URL ?? 'redis://localhost:6379',
    qdrantUrl: process.env.QDRANT_URL ?? 'http://localhost:6333',
    searxngUrl: process.env.SEARXNG_URL ?? 'http://localhost:8888',
    defaults: {
        maxDepth: num('DEFAULT_MAX_DEPTH', 5),
        maxPages: num('DEFAULT_MAX_PAGES', 500),
        maxBranchesPerPage: num('DEFAULT_MAX_BRANCHES_PER_PAGE', 15),
        domainDelayMs: num('DEFAULT_DOMAIN_DELAY_MS', 1500),
        requestTimeoutMs: num('DEFAULT_REQUEST_TIMEOUT_MS', 20000),
    },
    userAgentPoolPath: path.resolve(process.cwd(), process.env.USER_AGENT_POOL_PATH ?? './config/useragents.txt'),
    proxies: (process.env.PROXY_LIST ?? '')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
    openaiApiKey: process.env.OPENAI_API_KEY ?? '',
    embeddingModel: process.env.EMBEDDING_MODEL ?? 'text-embedding-3-small',
    embeddingDim: num('EMBEDDING_DIM', 1536),
    // NVIDIA NIM hosted embeddings (used when no OpenAI key). Cloud-hosted and
    // fast; avoids running a heavy local model on CPU-only boxes.
    nvidiaApiKey: process.env.NVIDIA_API_KEY ?? '',
    nvidiaEmbedModel: process.env.NVIDIA_EMBED_MODEL ?? 'nvidia/nemotron-3-embed-1b',
    nvidiaEmbedBaseUrl: process.env.NVIDIA_EMBED_BASE_URL ?? 'https://integrate.api.nvidia.com/v1',
    // Domains never used as query-derived seeds (generic big-tech / AI-hub hubs
    // that are wrong answers for specific-tool competitive research).
    seedExcludeDomains: (process.env.SEED_EXCLUDE_DOMAINS ?? DEFAULT_SEED_EXCLUDE_DOMAINS)
        .split(',')
        .map((s) => s.trim().replace(/^www\./, '').toLowerCase())
        .filter(Boolean),
    // vector-memory tuning
    /** Approx. characters per paragraph-level chunk when indexing pages. */
    chunkSize: num('EMBED_CHUNK_SIZE', 1200),
    /** Overlap characters between adjacent chunks to preserve context at boundaries. */
    chunkOverlap: num('EMBED_CHUNK_OVERLAP', 150),
    /** Below this cosine score, search returns "no confident match" instead of forcing results. */
    minSearchScore: num('EMBED_MIN_SEARCH_SCORE', 0.15),
    /** When the global top hit is below this, fall back to scoped "related" results from the best-aligned research instead of scattered weak hits. */
    confidentScore: num('EMBED_CONFIDENT_SCORE', 0.28),
    /** Comma-separated researchIds excluded from global (unscoped) search. */
    excludedResearchIds: (process.env.EXCLUDED_RESEARCH_IDS ?? '')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
    /** Global search: max number of best-aligned researches the results may draw from. */
    searchScopeCount: num('EMBED_SEARCH_RESEARCHES', 3),
    /** Global search: max results contributed by any single research (diversity cap). */
    searchMaxPerResearch: num('EMBED_MAX_PER_RESEARCH', 4),
    logLevel: process.env.LOG_LEVEL ?? 'info',
    qdrantCollection: 'research_content',
};
