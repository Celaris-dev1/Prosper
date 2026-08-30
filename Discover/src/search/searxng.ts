import { config } from '../config.js';
import { logger } from '../logger.js';
import { isHttpUrl, normalizeUrl } from '../utils/url.js';
import { filterSeeds, distillKeywords } from './seed-filter.js';

export interface SearchResult {
  url: string;
  title: string;
  snippet: string;
  engine: string;
  score: number;
}

interface SearxngResult {
  url?: string;
  title?: string;
  content?: string;
  engines?: string[];
  score?: number;
}

/**
 * SearXNG bridge: turns a natural-language query into seed URLs.
 * Uses the local SearXNG JSON API — self-hosted, no external key needed.
 */
export async function searchWeb(
  query: string,
  opts: { limit?: number; categories?: string; language?: string } = {}
): Promise<SearchResult[]> {
  const base = process.env.SEARXNG_URL ?? config.searxngUrl;
  const limit = opts.limit ?? 10;

  const params = new URLSearchParams({
    q: query,
    format: 'json',
    language: opts.language ?? 'en',
    safesearch: '1',
  });
  if (opts.categories) params.set('categories', opts.categories);

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 12000);
  try {
    const res = await fetch(`${base}/search?${params}`, {
      signal: controller.signal,
      headers: { 'User-Agent': 'discovery-research-bot/0.1' },
    });
    if (!res.ok) {
      throw new Error(`searxng returned ${res.status} (is json format enabled?)`);
    }
    const json = (await res.json()) as { results?: SearxngResult[] };
    const results = json.results ?? [];

    const seen = new Set<string>();
    const out: SearchResult[] = [];
    for (const r of results) {
      if (!r.url) continue;
      const normalized = normalizeUrl(r.url);
      if (!normalized || !isHttpUrl(r.url) || seen.has(normalized)) continue;
      seen.add(normalized);
      out.push({
        url: r.url,
        title: (r.title ?? '').trim(),
        snippet: (r.content ?? '').trim().slice(0, 300),
        engine: (r.engines ?? []).join(','),
        score: r.score ?? 0,
      });
      if (out.length >= limit) break;
    }
    logger.info({ query, hits: out.length }, 'searxng search complete');
    return out;
  } finally {
    clearTimeout(timer);
  }
}

/**
 * Query → ranked seed URLs (deduped, normalized). Results are passed through a
 * quality gate that drops generic big-tech/AI-hub hosts (OpenAI, Gemini, IBM)
 * and off-topic pages, so a natural-language query only ever yields seeds that
 * are plausibly about the query's topic.
 */
export async function queryToSeeds(query: string, limit = 8): Promise<string[]> {
  // Fetch extra candidates so the relevance filter can still fill the limit.
  // The query is distilled into topic keywords so SearXNG matches on the real
  // subject (e.g. "scraping mcp servers") rather than filler words ("best").
  const keywords = distillKeywords(query) || query;
  const results = await searchWeb(keywords, { limit: Math.max(limit * 3, 24) });
  const filtered = filterSeeds(
    query,
    results.map((r) => ({ url: r.url, title: r.title, snippet: r.snippet }))
  );
  return filtered.slice(0, limit);
}
