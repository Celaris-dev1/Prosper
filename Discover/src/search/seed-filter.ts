import { config } from '../config.js';

const STOPWORDS = new Set(
  'a,an,the,of,to,in,for,and,or,on,with,from,by,at,is,are,be,was,were,it,its,as,into,about,over,under,that,this,these,those,than,then,so,such,how,what,why,when,where,which,who,whom,can,could,would,should,will,may,might,do,does,did,has,have,had,not,no,nor,but,also,their,they,them,you,your,our,us,we,he,she,me,my,best,list,tools,top,ai,agent,agents,web,source,open,free,online,new,guide,reviews,review,compare,comparison,example,examples,videos,video,blog,official,site,page,get,using,use,used,more,well,good,great,way,ways,things,thing,every,any,own,now,here'.split(
    ','
  )
);

function domainOf(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, '').toLowerCase();
  } catch {
    return '';
  }
}

/** Generic AI-hub / big-tech hosts are never good seeds for specific-tool research. */
export function isExcludedDomain(url: string): boolean {
  const host = domainOf(url);
  if (!host) return true;
  for (const excl of config.seedExcludeDomains) {
    if (!excl) continue;
    if (host === excl || host.endsWith('.' + excl)) return true;
  }
  return false;
}

/** Distinctive content tokens from a query (>=4 chars, dropping stopwords/symbols). */
export function queryTokens(query: string): Set<string> {
  const tokens = (query.toLowerCase().match(/[a-z0-9]{3,}/g) ?? []).filter(
    (t) => t.length >= 4 && !STOPWORDS.has(t)
  );
  return new Set(tokens.length > 0 ? tokens : (query.toLowerCase().match(/[a-z0-9]{4,}/g) ?? []));
}

// Short but highly distinctive technical tokens worth keeping in a search
// query even though they're under 4 chars (e.g. "MCP servers", "API").
const TECHNICAL_TOKENS = new Set(['mcp', 'api', 'rss', 'xml', 'css', 'url', 'db', 'llm']);

/**
 * Turn a natural-language query into a compact keyword string for keyword
 * search engines (SearXNG). Drops filler/navigational words ("best", "top",
 * "list", "great") and keeps the distinctive topic terms, including short
 * technical tokens like "mcp"/"api". This makes the *search* return on-topic
 * results instead of marketing pages that matched on filler words.
 */
export function distillKeywords(query: string, max = 6): string {
  const words = (query.toLowerCase().match(/[a-z0-9]{2,}/g) ?? []).filter(
    (t) => !STOPWORDS.has(t)
  );
  const kept: string[] = [];
  for (const w of words) {
    if (kept.includes(w)) continue;
    if (TECHNICAL_TOKENS.has(w) || w.length >= 3) kept.push(w);
    if (kept.length >= max) break;
  }
  return kept.join(' ');
}

/**
 * Stem-aware token match: shares a distinctive topic with the query if either
 * side is a prefix of the other (min 4 chars), so "scraping" ~ "scraperapi",
 * "crawl" ~ "crawl4ai", "mcp" ~ "mcp-servers".
 */
function tokenMatches(a: string, b: string): boolean {
  if (a === b) return true;
  const [s, l] = a.length <= b.length ? [a, b] : [b, a];
  return s.length >= 4 && l.startsWith(s);
}

function tokenOverlap(a: Set<string>, b: Set<string>): number {
  let n = 0;
  for (const t of a) for (const u of b) if (tokenMatches(t, u)) n++;
  return n;
}

/**
 * Lightweight relevance gate: a candidate seed should share at least one
 * distinctive topic token with the query, across its hostname, path slug,
 * title, and snippet. If we can't extract a host we reject it. A weak/ambiguous
 * set of query tokens (no content words) is treated as "can't judge" and passes
 * so we never over-filter.
 */
export function isRelevantToQuery(query: string, seed: { url: string; title?: string; snippet?: string }): boolean {
  const tokens = queryTokens(query);
  if (tokens.size === 0) return true; // nothing distinctive to check against
  const { url } = seed;
  const host = domainOf(url);
  const slug = decodeURIComponent(url.split(/[?#]/)[0]).toLowerCase();
  const candidate = queryTokens(`${host} ${slug} ${seed.title ?? ''} ${seed.snippet ?? ''}`);
  // require sharing at least one distinctive token to avoid unrelated generic pages
  return tokenOverlap(tokens, candidate) >= 1;
}

export interface SeedCandidate {
  url: string;
  title?: string;
  snippet?: string;
}

/**
 * Query → qualifying seed list. Applies the domain blocklist and a topical
 * relevance gate (over host, slug, title, and snippet) so SearXNG's
 * generic/marketing hits (OpenAI, Gemini, IBM, dictionaries, retailers) never
 * become crawl seeds.
 */
export function filterSeeds(query: string, candidates: SeedCandidate[]): string[] {
  const out: string[] = [];
  for (const c of candidates) {
    if (isExcludedDomain(c.url)) continue;
    if (!isRelevantToQuery(query, c)) continue;
    out.push(c.url);
  }
  return out;
}
