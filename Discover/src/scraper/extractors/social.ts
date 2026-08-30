import type { Redis } from 'ioredis';
import type { LinkCandidate } from '../../types.js';
import { collapseWhitespace, wordCount } from '../../utils/text.js';

/**
 * SocialExtractor framework: X/Twitter + Instagram via session-based access.
 * Sessions can be injected at runtime (POST /admin/sessions, stored in Redis)
 * or via env (X_SESSION_COOKIE / INSTAGRAM_SESSION_COOKIE).
 */

export interface SessionEntry {
  platform: 'x' | 'instagram';
  cookie?: string;
  csrfToken?: string;
}

let redisClient: Redis | null = null;

/** Wire a Redis client so runtime-injected sessions are picked up. */
export function setSessionStore(client: Redis): void {
  redisClient = client;
}

async function loadSessionsFromRedis(platform: string): Promise<SessionEntry[]> {
  if (!redisClient) return [];
  try {
    const raw = await redisClient.get(`sessions:${platform}`);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as Array<{ cookie?: string; csrfToken?: string }>;
    return parsed
      .filter((s) => s.cookie)
      .map((s) => ({ platform: platform as 'x' | 'instagram', ...s }));
  } catch {
    return [];
  }
}

export async function loadSessions(): Promise<SessionEntry[]> {
  const [xSessions, igSessions] = await Promise.all([
    loadSessionsFromRedis('x'),
    loadSessionsFromRedis('instagram'),
  ]);

  // env fallback when no runtime sessions exist
  if (xSessions.length === 0 && process.env.X_SESSION_COOKIE) {
    xSessions.push({
      platform: 'x',
      cookie: process.env.X_SESSION_COOKIE,
      csrfToken: extractCsrf(process.env.X_SESSION_COOKIE),
    });
  }
  if (igSessions.length === 0 && process.env.INSTAGRAM_SESSION_COOKIE) {
    igSessions.push({
      platform: 'instagram',
      cookie: process.env.INSTAGRAM_SESSION_COOKIE,
      csrfToken: extractCsrf(process.env.INSTAGRAM_SESSION_COOKIE),
    });
  }
  return [...xSessions, ...igSessions];
}

function extractCsrf(cookieHeader: string): string | undefined {
  const m = cookieHeader.match(/(?:ct0|csrftoken)=([^;]+)/);
  return m?.[1];
}

/**
 * X/Twitter: internal GraphQL endpoint structure. Requires a valid auth_token +
 * ct0 cookie pair; without sessions this returns null (framework only).
 */
export async function extractX(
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
  const sessions = (await loadSessions()).filter((s) => s.platform === 'x');
  if (sessions.length === 0) return null;

  // Extract tweet id from URL: /<user>/status/<id>
  const m = url.match(/\/status\/(\d+)/);
  if (!m) return null;
  const tweetId = m[1];

  const session = sessions[Math.floor(Math.random() * sessions.length)];
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    // TweetDetail GraphQL endpoint shape (operation id rotates; kept configurable)
    const endpoint =
      process.env.X_GRAPHQL_ENDPOINT ??
      'https://x.com/i/api/graphql/xOhkmRac04YFZmOzU9PJHg/TweetDetail';

    const variables = encodeURIComponent(
      JSON.stringify({
        focalTweetId: tweetId,
        with_rux_injections: false,
        includePromotedContent: false,
        withCommunity: false,
        withQuickPromoteEligibilityTweetFields: false,
        withBirdwatchNotes: false,
        withVoice: false,
      })
    );
    const features = encodeURIComponent(
      JSON.stringify({
        rweb_tipjar_consumption_enabled: true,
        responsive_web_graphql_exclude_directive_enabled: true,
        verified_phone_label_enabled: false,
        creator_subscriptions_tweet_preview_api_enabled: true,
        responsive_web_graphql_timeline_navigation_enabled: true,
        responsive_web_graphql_skip_user_profile_image_extensions_enabled: false,
        communities_web_enable_tweet_community_results_fetch: true,
      })
    );

    const res = await fetchFn(`${endpoint}?variables=${variables}&features=${features}`, {
      headers: {
        authorization: process.env.X_BEARER_TOKEN
          ? `Bearer ${process.env.X_BEARER_TOKEN}`
          : 'Bearer AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA',
        'x-csrf-token': session.csrfToken ?? '',
        cookie: session.cookie ?? '',
        'content-type': 'application/json',
      },
      signal: controller.signal,
    });
    if (!res.ok) return null;

    const json = (await res.json()) as Record<string, unknown>;
    const text = findTweetText(json);
    if (!text) return null;

    return {
      title: collapseWhitespace(text.slice(0, 80)),
      text: collapseWhitespace(text),
      links: [{ url, anchorText: 'tweet permalink' }],
      metadata: { platform: 'x', tweetId },
      wordCount: wordCount(text),
    };
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

function findTweetText(node: unknown, depth = 0): string | null {
  if (depth > 12 || node === null || typeof node !== 'object') return null;
  if (Array.isArray(node)) {
    for (const item of node) {
      const found = findTweetText(item, depth + 1);
      if (found) return found;
    }
    return null;
  }
  const obj = node as Record<string, unknown>;
  if (typeof obj.full_text === 'string' && obj.full_text.length > 0) return obj.full_text;
  for (const value of Object.values(obj)) {
    const found = findTweetText(value, depth + 1);
    if (found) return found;
  }
  return null;
}

/**
 * Instagram: mobile web emulation framework. Requires session cookie;
 * without it this returns null (framework only).
 */
export async function extractInstagram(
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
  const sessions = (await loadSessions()).filter((s) => s.platform === 'instagram');
  if (sessions.length === 0) return null;

  const shortcode = url.match(/\/(p|reel)\/([\w-]+)/)?.[2];
  if (!shortcode) return null;

  const session = sessions[Math.floor(Math.random() * sessions.length)];
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetchFn(`https://www.instagram.com/p/${shortcode}/?__a=1&__d=dis`, {
      headers: {
        'user-agent':
          'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Instagram 275.0.0',
        cookie: session.cookie ?? '',
        'x-csrftoken': session.csrfToken ?? '',
      },
      signal: controller.signal,
    });
    if (!res.ok) return null;

    const json = (await res.json()) as {
      items?: Array<{
        caption?: { text?: string };
        user?: { username?: string };
        like_count?: number;
        comment_count?: number;
      }>;
    };
    const item = json.items?.[0];
    if (!item?.caption?.text) return null;

    const text = collapseWhitespace(item.caption.text);
    return {
      title: text.slice(0, 80),
      text,
      links: [{ url, anchorText: 'instagram post' }],
      metadata: {
        platform: 'instagram',
        author: item.user?.username ?? '',
        likes: String(item.like_count ?? 0),
        comments: String(item.comment_count ?? 0),
      },
      wordCount: wordCount(text),
    };
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}
