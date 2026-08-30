export interface CrawlConfig {
  seedUrls: string[];
  maxDepth: number;
  maxPages: number;
  maxBranchesPerPage: number;
  domainDelayMs: number;
  requestTimeoutMs: number;
  allowedDomains?: string[];
  blockedDomains?: string[];
  respectRobots?: boolean;
}

export type ContentKind = 'article' | 'reddit' | 'social' | 'youtube' | 'unknown';

export interface LinkCandidate {
  url: string;
  anchorText: string;
}

export interface ScrapedContent {
  url: string;
  finalUrl?: string;
  title: string;
  text: string;
  links: LinkCandidate[];
  metadata: Record<string, string>;
  kind: ContentKind;
  fetchedVia: 'static' | 'browser' | 'reddit-json' | 'youtube-api' | 'social-session';
  statusCode: number;
  wordCount: number;
  scrapedAt: string;
}

export type ResearchStatus = 'queued' | 'running' | 'paused' | 'completed' | 'stopped' | 'failed';

export interface ResearchStats {
  queued: number;
  visited: number;
  failed: number;
  depthReached: number;
  branchesSpawned: number;
}

export interface ResearchRecord {
  id: string;
  config: CrawlConfig;
  status: ResearchStatus;
  startedAt: string;
  endedAt?: string;
  stats: ResearchStats;
}

/** Job payload pushed onto the BullMQ BFS queue. */
export interface CrawlJobData {
  researchId: string;
  url: string;
  normalizedUrl: string;
  depth: number;
  parentUrl?: string;
  anchorText?: string;
}

/** Messages streamed to the agent over WebSocket / Redis pub-sub. */
export type StreamMessage =
  | { type: 'research_started'; data: ResearchRecord }
  | {
      type: 'content_scraped';
      data: {
        url: string;
        title: string;
        text: string;
        links: LinkCandidate[];
        kind: ContentKind;
        depth: number;
        parentId?: string;
        metadata: Record<string, string>;
        wordCount: number;
        scrapedAt: string;
      };
    }
  | { type: 'page_failed'; data: { url: string; error: string; depth: number } }
  | { type: 'stats'; data: ResearchStats & { researchId: string } }
  | {
      type: 'research_completed';
      data: { stats: ResearchStats; reason: 'limits_reached' | 'frontier_empty' | 'stopped' };
    };

export interface QdrantPayload {
  url: string;
  title: string;
  text: string;
  metadata: Record<string, string>;
  researchId: string;
  depth: number;
  parentUrl?: string;
  extractedAt: string;
  /** Set when the point is a paragraph-level chunk of a scraped page. */
  chunkIndex?: number;
  chunkCount?: number;
}
