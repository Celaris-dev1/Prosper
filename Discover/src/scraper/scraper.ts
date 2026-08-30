import type { BrowserPool } from './browser-pool.js';
import type { ContentKind, ScrapedContent } from '../types.js';
import { extractArticle } from './extractors/article.js';
import { extractRedditJson } from './extractors/reddit.js';
import { extractInstagram, extractX } from './extractors/social.js';
import { extractYouTube } from './extractors/youtube.js';
import { randomUserAgent } from './stealth.js';
import { humanize } from './humanize.js';
import { isInstagram, isReddit, isX, isYouTube, normalizeUrl } from '../utils/url.js';
import { wordCount } from '../utils/text.js';
import { logger } from '../logger.js';

const MIN_TEXT_LENGTH = 120;

export class ScraperEngine {
  private browserPool: BrowserPool;
  private fetchFn: typeof fetch;

  constructor(browserPool: BrowserPool, fetchFn: typeof fetch = fetch) {
    this.browserPool = browserPool;
    this.fetchFn = fetchFn;
  }

  async close(): Promise<void> {
    await this.browserPool.close();
  }

  /** Route to the right extractor for the platform. */
  async scrape(url: string, timeoutMs: number): Promise<ScrapedContent> {
    const kind = detectKind(url);
    if (kind === 'reddit') {
      const r = await this.scrapeReddit(url, timeoutMs);
      if (r) return r;
      // fall through to generic handling if JSON API fails
      return this.scrapeGeneric(url, timeoutMs, 'reddit');
    }
    if (kind === 'youtube') {
      const y = await extractYouTube(this.fetchFn, url, timeoutMs);
      if (y) return this.toContent(url, y, 'youtube', 'youtube-api', 200);
      return this.scrapeGeneric(url, timeoutMs, 'youtube');
    }
    if (kind === 'social') {
      const s =
        (await extractX(this.fetchFn, url, timeoutMs)) ??
        (await extractInstagram(this.fetchFn, url, timeoutMs));
      if (s) return this.toContent(url, s, 'social', 'social-session', 200);
      return this.scrapeGeneric(url, timeoutMs, 'social');
    }
    return this.scrapeGeneric(url, timeoutMs, 'article');
  }

  private async scrapeReddit(url: string, timeoutMs: number): Promise<ScrapedContent | null> {
    const r = await extractRedditJson(this.fetchFn, url, timeoutMs);
    if (!r) return null;
    return this.toContent(url, r, 'reddit', 'reddit-json', 200);
  }

  /** Static fetch → Cheerio; falls back to headless browser when content looks empty/JS-rendered. */
  private async scrapeGeneric(
    url: string,
    timeoutMs: number,
    kindFallback: ContentKind
  ): Promise<ScrapedContent> {
    // 1) static attempt
    try {
      const res = await this.fetchWithTimeout(url, timeoutMs, {
        headers: {
          'User-Agent': randomUserAgent(),
          Accept: 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
          'Accept-Language': 'en-US,en;q=0.9',
        },
        redirect: 'follow',
      });
      const contentType = res.headers.get('content-type') ?? '';
      const status = res.status;

      if (!res.ok) {
        logger.debug({ url, status }, 'static fetch non-ok, trying browser');
      } else if (contentType.includes('text/html') || contentType.includes('xml')) {
        const html = await res.text();
        const article = extractArticle(html, res.url || url);
        if (article.text.length >= MIN_TEXT_LENGTH) {
          return {
            url,
            finalUrl: res.url || url,
            title: article.title,
            text: article.text,
            links: article.links,
            metadata: article.metadata,
            kind: kindFallback === 'article' ? 'article' : kindFallback,
            fetchedVia: 'static',
            statusCode: status,
            wordCount: article.wordCount,
            scrapedAt: new Date().toISOString(),
          };
        }
        logger.debug(
          { url, textLen: article.text.length },
          'static extraction thin, trying browser'
        );
      }
    } catch (err) {
      logger.debug({ url, err: String(err) }, 'static fetch failed, trying browser');
    }

    // 2) browser fallback
    return this.scrapeWithBrowser(url, timeoutMs, kindFallback);
  }

  private async scrapeWithBrowser(
    url: string,
    timeoutMs: number,
    kindFallback: ContentKind
  ): Promise<ScrapedContent> {
    const { page } = await this.browserPool.acquirePage();
    try {
      const response = await page.goto(url, {
        waitUntil: 'domcontentloaded',
        timeout: timeoutMs,
      });

      // give SPA/hydration a moment, then behave human before extraction
      await page.waitForTimeout(1200);
      await humanize(page);

      const finalUrl = page.url();
      const html = await page.content();
      const status = response?.status() ?? 0;
      const article = extractArticle(html, finalUrl || url);

      // collect rendered links too
      const links = article.links.length > 0 ? article.links : await collectLinks(page);

      return {
        url,
        finalUrl,
        title: article.title || (await page.title()),
        text: article.text,
        links,
        metadata: article.metadata,
        kind: kindFallback,
        fetchedVia: 'browser',
        statusCode: status,
        wordCount: article.wordCount || wordCount(article.text),
        scrapedAt: new Date().toISOString(),
      };
    } finally {
      await this.browserPool.release(page);
    }
  }

  private async fetchWithTimeout(
    url: string,
    timeoutMs: number,
    init: RequestInit
  ): Promise<Response> {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      return await this.fetchFn(url, { ...init, signal: controller.signal });
    } finally {
      clearTimeout(timer);
    }
  }

  private toContent(
    url: string,
    extracted: {
      title: string;
      text: string;
      links: import('../types.js').LinkCandidate[];
      metadata: Record<string, string>;
      wordCount: number;
    },
    kind: ContentKind,
    via: ScrapedContent['fetchedVia'],
    statusCode: number
  ): ScrapedContent {
    return {
      url,
      title: extracted.title,
      text: extracted.text,
      links: extracted.links.filter((l) => normalizeUrl(l.url)),
      metadata: extracted.metadata,
      kind,
      fetchedVia: via,
      statusCode,
      wordCount: extracted.wordCount,
      scrapedAt: new Date().toISOString(),
    };
  }
}

async function collectLinks(
  page: import('playwright').Page
): Promise<import('../types.js').LinkCandidate[]> {
  return page.evaluate(() => {
    const out: Array<{ url: string; anchorText: string }> = [];
    for (const a of Array.from(document.querySelectorAll('a[href]'))) {
      const href = (a as HTMLAnchorElement).href;
      if (!href || !href.startsWith('http')) continue;
      out.push({ url: href.split('#')[0], anchorText: (a.textContent ?? '').trim().slice(0, 200) });
    }
    return out.slice(0, 300);
  });
}

export function detectKind(url: string): ContentKind | 'article' {
  if (isReddit(url)) return 'reddit';
  if (isX(url) || isInstagram(url)) return 'social';
  if (isYouTube(url)) return 'youtube';
  return 'article';
}
