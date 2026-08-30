import type { LinkCandidate } from '../../types.js';
import { collapseWhitespace, wordCount } from '../../utils/text.js';

interface RedditListingChild {
  kind: 't1' | 't3' | 'more';
  data: {
    id?: string;
    title?: string;
    selftext?: string;
    author?: string;
    score?: number;
    ups?: number;
    num_comments?: number;
    created_utc?: number;
    permalink?: string;
    url_overridden_by_dest?: string;
    body?: string;
    replies?: RedditListing | string;
    link_id?: string;
    parent_id?: string;
  };
}

interface RedditListing {
  data?: { children?: RedditListingChild[] };
}

/**
 * Reddit extractor: consumes the public `.json` endpoint (no auth).
 * Extracts post + top comments with upvote/comment metadata.
 */
export async function extractRedditJson(
  fetchFn: typeof fetch,
  url: string,
  timeoutMs: number
): Promise<{
  title: string;
  text: string;
  links: LinkCandidate[];
  metadata: Record<string, string>;
  wordCount: number;
} | null> {
  const jsonUrl = buildRedditJsonUrl(url);
  if (!jsonUrl) return null;

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetchFn(jsonUrl, {
      headers: { 'User-Agent': 'discovery-research-bot/0.1 (research crawler)' },
      signal: controller.signal,
      redirect: 'follow',
    });
    if (!res.ok) return null;

    const listings = (await res.json()) as RedditListing[];
    if (!Array.isArray(listings) || listings.length === 0) return null;

    const post = listings[0]?.data?.children?.find((c) => c.kind === 't3')?.data;
    if (!post) return null;

    const parts: string[] = [];
    if (post.title) parts.push(post.title);
    if (post.selftext && post.selftext.trim()) parts.push(post.selftext.trim());

    let commentCount = 0;
    const comments = listings[1]?.data?.children ?? [];
    for (const child of comments.slice(0, 50)) {
      if (child.kind !== 't1' || !child.data.body) continue;
      commentCount++;
      const score = child.data.score ?? child.data.ups ?? 0;
      parts.push(
        `[comment by ${child.data.author ?? 'unknown'}, score ${score}] ${collapseWhitespace(child.data.body).slice(0, 800)}`
      );
    }

    const links: LinkCandidate[] = [];
    if (post.permalink)
      links.push({
        url: `https://www.reddit.com${post.permalink}`,
        anchorText: post.title ?? 'permalink',
      });
    if (post.url_overridden_by_dest) {
      links.push({ url: post.url_overridden_by_dest, anchorText: 'link post destination' });
    }

    const metadata: Record<string, string> = {
      platform: 'reddit',
      author: post.author ?? '',
      upvotes: String(post.score ?? post.ups ?? 0),
      comments: String(post.num_comments ?? commentCount),
      createdAt: post.created_utc ? new Date(post.created_utc * 1000).toISOString() : '',
    };

    const text = collapseWhitespace(parts.join('\n\n'));
    return {
      title: collapseWhitespace(post.title ?? 'reddit post'),
      text,
      links,
      metadata,
      wordCount: wordCount(text),
    };
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

export function buildRedditJsonUrl(url: string): string | null {
  try {
    const u = new URL(url);
    u.hostname = 'www.reddit.com';
    // strip query, keep path; ensure no trailing .json duplication
    u.search = '';
    u.hash = '';
    const path = u.pathname.replace(/\/+$/, '');
    return `${u.protocol}//www.reddit.com${path}.json?limit=50`;
  } catch {
    return null;
  }
}
