import type { CrawlConfig, LinkCandidate } from '../types.js';
import { isSameDomain } from '../utils/url.js';
import { isJunkAnchor } from '../scraper/extractors/article.js';

export interface ScoredLink {
  url: string;
  anchorText: string;
  score: number;
}

const JUNK_EXTENSIONS =
  /\.(jpg|jpeg|png|gif|webp|svg|ico|css|js|mjs|json|xml|rss|atom|pdf|zip|gz|tar|rar|7z|mp3|mp4|avi|mov|wmv|flv|woff2?|ttf|eot)(\?|$)/i;

export function isCrawlableUrl(url: string): boolean {
  if (JUNK_EXTENSIONS.test(url)) return false;
  if (/mailto:|tel:|javascript:/i.test(url)) return false;
  return true;
}

/**
 * Branch scoring: anchor text length, depth signals, same-domain bonus.
 * Higher score = scrape sooner. BullMQ picks lower numbers first for LIFO
 * semantics, so we invert: priority value = -score.
 */
export function scoreLinks(
  links: LinkCandidate[],
  parentUrl: string,
  parentDepth: number,
  cfg: CrawlConfig
): ScoredLink[] {
  const scored: ScoredLink[] = [];
  const seen = new Set<string>();

  for (const link of links) {
    if (!isCrawlableUrl(link.url)) continue;

    let score = 0;

    // anchor text signal: descriptive anchors are usually content links
    const anchor = link.anchorText.trim();
    if (!isJunkAnchor(anchor)) {
      score += Math.min(30, anchor.length);
      // longer descriptive anchors get a small boost
      if (anchor.split(/\s+/).length >= 4) score += 10;
    }

    // same-domain bonus (stays on topic) — but allow cross-domain unless restricted
    const sameDomain = isSameDomain(parentUrl, link.url);
    if (sameDomain) {
      score += 20;
    } else if (cfg.allowedDomains && cfg.allowedDomains.length > 0) {
      continue; // hard restriction
    }

    // depth decay: shallower branches matter more
    score += Math.max(0, 25 - parentDepth * 5);

    // penalize very long URLs (often filters/calendars/tags)
    if (link.url.length > 160) score -= 15;
    // penalize query-string heavy URLs
    try {
      const qs = new URL(link.url).searchParams;
      if ([...qs.keys()].length > 3) score -= 10;
    } catch {
      continue;
    }

    if (seen.has(link.url)) continue;
    seen.add(link.url);
    scored.push({ url: link.url, anchorText: anchor, score });
  }

  scored.sort((a, b) => b.score - a.score);
  return scored;
}

/** BullMQ priority: lower number runs first → invert score. */
export function toBullPriority(score: number): number {
  return Math.max(1, 100 - Math.min(99, Math.round(score)));
}
