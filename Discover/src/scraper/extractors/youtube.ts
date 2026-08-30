import type { LinkCandidate } from '../../types.js';
import { collapseWhitespace, wordCount } from '../../utils/text.js';

/**
 * YouTube extractor: official Data API v3 (free tier). Requires
 * YOUTUBE_API_KEY env. Falls back to null when no key is configured.
 */
export async function extractYouTube(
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
  const apiKey = process.env.YOUTUBE_API_KEY ?? '';
  if (!apiKey) return null;

  const videoId = parseVideoId(url);
  if (!videoId) return null;

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const endpoint =
      `https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics` +
      `&id=${encodeURIComponent(videoId)}&key=${apiKey}`;
    const res = await fetchFn(endpoint, { signal: controller.signal });
    if (!res.ok) return null;

    const json = (await res.json()) as {
      items?: Array<{
        snippet?: {
          title?: string;
          description?: string;
          channelTitle?: string;
          publishedAt?: string;
          tags?: string[];
        };
        statistics?: { viewCount?: string; likeCount?: string; commentCount?: string };
      }>;
    };
    const video = json.items?.[0];
    if (!video?.snippet) return null;

    const parts = [video.snippet.title ?? '', video.snippet.description ?? ''].filter(Boolean);
    const text = collapseWhitespace(parts.join('\n\n'));

    return {
      title: collapseWhitespace(video.snippet.title ?? 'youtube video'),
      text,
      links: [],
      metadata: {
        platform: 'youtube',
        videoId,
        channel: video.snippet.channelTitle ?? '',
        publishedAt: video.snippet.publishedAt ?? '',
        views: video.statistics?.viewCount ?? '',
        likes: video.statistics?.likeCount ?? '',
        comments: video.statistics?.commentCount ?? '',
      },
      wordCount: wordCount(text),
    };
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

export function parseVideoId(url: string): string | null {
  try {
    const u = new URL(url);
    if (u.hostname === 'youtu.be') return u.pathname.slice(1).split('/')[0] || null;
    return u.searchParams.get('v') ?? url.match(/\/(?:shorts|embed)\/([\w-]+)/)?.[1] ?? null;
  } catch {
    return null;
  }
}
