#!/usr/bin/env node
/**
 * Prosper Agent Service — Discover-engine port.
 *
 * Replaces the lost Mint-era agent service (v3.3) on port 3001 with the
 * crawl engine from ~/Discover: BFS frontier on a real BullMQ queue,
 * Playwright + stealth scraping, link scoring, robots.txt politeness.
 *
 * Speaks the exact /crawl contract that routes/learn.py expects:
 *   POST /crawl {seeds, query, max_depth, max_pages, same_origin,
 *                respect_robots, per_host_delay_ms, seed_search_limit}
 *   → {sources: [{url, title, content}], metadata: {...}}
 *
 * Also mirrors the legacy game-session endpoints as 410 stubs so old
 * clients fail loudly instead of hanging on a missing route.
 */
'use strict';

const http = require('http');
const path = require('path');
const { chromium } = require(path.resolve(__dirname, '..', 'node_modules', 'playwright'));
const { Queue, Worker } = require(path.resolve(__dirname, '..', 'node_modules', 'bullmq'));
const Redis = require(path.resolve(__dirname, '..', 'node_modules', 'ioredis'));

const PORT = parseInt(process.env.AGENT_PORT || '3001', 10);
// the backend sends PROSPER_SECRET_KEY (routes/search.py); the older names still work
const SECRET = process.env.PROSPER_SECRET_KEY || process.env.X_PROSPER_SECRET || process.env.PROSPER_SECRET || 'prospernwo';
const REDIS_URL = process.env.REDIS_URL || 'redis://localhost:6379/0';
const QUEUE_NAME = 'prosper-crawl';
const WORKER_CONCURRENCY = parseInt(process.env.WORKER_CONCURRENCY || '4', 10);

// ── Discover defaults ─────────────────────────────────────────────
const DEFAULTS = {
  maxDepth: 5,
  maxPages: 500,
  maxBranchesPerPage: 15,
  domainDelayMs: 1500,
  requestTimeoutMs: 20000,
};

const log = (...a) => console.log('[agent]', ...a);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ═══════════════════════════════════════════════════════════════════
// STEALTH — ported from ~/Discover/src/scraper/stealth.ts
// ═══════════════════════════════════════════════════════════════════

const DEFAULT_UAs = [
  'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
  'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
  'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
];
const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];

/** Anti-detection init script — runs before page scripts. */
const STEALTH_INIT = () => {
  Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
  Object.defineProperty(navigator, 'plugins', {
    get: () => {
      const arr = [
        { name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer', description: 'Portable Document Format' },
        { name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai', description: '' },
        { name: 'Native Client', filename: 'internal-nacl-plugin', description: '' },
      ];
      const withApi = Object.assign(arr, {
        item: (i) => arr[i],
        namedItem: (name) => arr.find((p) => p.name === name),
      });
      return withApi;
    },
  });
  const chromeObj = window.chrome || {};
  chromeObj.runtime = chromeObj.runtime || { connect: () => {}, sendMessage: () => {} };
  chromeObj.csi = chromeObj.csi || (() => ({ startE: Date.now(), onloadT: Date.now(), pageT: Math.random() * 4000 }));
  chromeObj.loadTimes = chromeObj.loadTimes || (() => ({
    requestTime: Date.now() / 1000, startLoadTime: Date.now() / 1000,
    commitLoadTime: Date.now() / 1000, finishDocumentLoadTime: Date.now() / 1000,
    finishLoadTime: Date.now() / 1000, firstPaintTime: Date.now() / 1000,
    firstPaintAfterLoadTime: 0, navigationType: 'Other',
    wasFetchedViaSpdy: false, wasNpnNegotiated: true, npnNegotiatedProtocol: 'h2',
    wasAlternateProtocolAvailable: false, connectionInfo: 'h2',
  }));
  window.chrome = chromeObj;

  Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
  Object.defineProperty(navigator, 'platform', { get: () => 'Win32' });
  Object.defineProperty(navigator, 'hardwareConcurrency', { get: () => pick([4, 8, 12, 16]) });
  Object.defineProperty(navigator, 'deviceMemory', { get: () => pick([4, 8, 16]) });

  const spoofWebGLProto = (proto) => {
    if (!proto) return;
    const orig = proto.getParameter;
    proto.getParameter = function (param) {
      if (param === 37445) return 'Google Inc. (NVIDIA)';
      if (param === 37446) return 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)';
      if (param === 7936) return 'Google Inc. ';
      if (param === 7937) return 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060)';
      return orig.call(this, param);
    };
  };
  spoofWebGLProto(window.WebGLRenderingContext && WebGLRenderingContext.prototype);
  spoofWebGLProto(window.WebGL2RenderingContext && WebGL2RenderingContext.prototype);

  // AudioContext fingerprint noise
  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  if (AudioCtx) {
    const origGetChannelData = AudioBuffer.prototype.getChannelData;
    AudioBuffer.prototype.getChannelData = function (channel) {
      const data = origGetChannelData.call(this, channel);
      for (let i = 0; i < data.length; i += 500) data[i] += Math.random() * 1e-7;
      return data;
    };
  }

  // canvas noise
  const origToDataURL = HTMLCanvasElement.prototype.toDataURL;
  HTMLCanvasElement.prototype.toDataURL = function (...args) {
    const ctx = this.getContext('2d');
    if (ctx) {
      const shift = {
        r: Math.floor(Math.random() * 3), g: Math.floor(Math.random() * 3), b: Math.floor(Math.random() * 3),
      };
      const w = Math.min(this.width, 4), h = Math.min(this.height, 4);
      if (w > 0 && h > 0) {
        const data = ctx.getImageData(0, 0, w, h);
        for (let i = 0; i < data.data.length; i += 4) {
          data.data[i] = Math.min(255, data.data[i] + shift.r);
          data.data[i + 1] = Math.min(255, data.data[i + 1] + shift.g);
          data.data[i + 2] = Math.min(255, data.data[i + 2] + shift.b);
        }
        ctx.putImageData(data, 0, 0);
      }
    }
    return origToDataURL.apply(this, args);
  };
};

// Resource blocking — images/media/fonts + analytics hosts (Discover's list)
const RESOURCE_BLOCK_TYPES = new Set(['image', 'media', 'font']);
const BLOCK_URL_PATTERNS = [
  /google-analytics\.com/i, /googletagmanager\.com/i, /doubleclick\.net/i,
  /facebook\.net/i, /hotjar\.com/i, /segment\.io/i, /sentry\.io/i,
];

async function applyStealth(page) {
  await page.addInitScript(STEALTH_INIT);
}

async function attachResourceBlocking(page) {
  await page.route('**/*', (route) => {
    const req = route.request();
    if (RESOURCE_BLOCK_TYPES.has(req.resourceType())) return route.abort();
    if (BLOCK_URL_PATTERNS.some((re) => re.test(req.url()))) return route.abort();
    return route.continue();
  });
}

function contextOptions() {
  return {
    userAgent: pick(DEFAULT_UAs),
    viewport: {
      width: 1280 + Math.floor(Math.random() * 320),
      height: 720 + Math.floor(Math.random() * 280),
    },
    locale: 'en-US',
    extraHTTPHeaders: { 'Accept-Language': 'en-US,en;q=0.9' },
    // behind an inspecting proxy (corporate network, sandbox) the browser needs to trust its CA: AGENT_IGNORE_HTTPS_ERRORS=1
    ...(process.env.AGENT_IGNORE_HTTPS_ERRORS === '1' ? { ignoreHTTPSErrors: true } : {}),
  };
}

// ═══════════════════════════════════════════════════════════════════
// URL utils + scoring — ported from Discover utils/url.ts + scoring.ts
// ═══════════════════════════════════════════════════════════════════

function normalizeUrl(raw) {
  try {
    const u = new URL(raw);
    u.hash = '';
    u.username = ''; u.password = '';
    // strip common tracking params
    ['utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'ref', 'fbclid'].forEach((p) => u.searchParams.delete(p));
    return u.toString();
  } catch { return null; }
}

const domainOf = (url) => { try { return new URL(url).hostname; } catch { return null; } };
const baseDomainOf = (url) => {
  const d = domainOf(url);
  if (!d) return null;
  const parts = d.split('.');
  return parts.length > 2 ? parts.slice(-2).join('.') : d;
};

const JUNK_EXTENSIONS = /\.(jpg|jpeg|png|gif|webp|svg|ico|css|js|mjs|json|xml|rss|atom|pdf|zip|gz|tar|rar|7z|mp3|mp4|avi|mov|wmv|flv|woff2?|ttf|eot)(\?|$)/i;

function isCrawlableUrl(url) {
  if (JUNK_EXTENSIONS.test(url)) return false;
  if (/mailto:|tel:|javascript:/i.test(url)) return false;
  return true;
}

/** Discover's branch scoring: anchor text, same-domain bonus, depth decay. */
function scoreLinks(links, parentUrl, parentDepth, cfg) {
  const scored = [];
  const seen = new Set();
  for (const link of links) {
    if (!isCrawlableUrl(link.url)) continue;
    let score = 0;
    const anchor = (link.anchorText || '').trim();
    if (anchor) {
      score += Math.min(30, anchor.length);
      if (anchor.split(/\s+/).length >= 4) score += 10;
    }
    const sameDomain = baseDomainOf(parentUrl) === baseDomainOf(link.url);
    if (sameDomain) score += 20;
    else if (cfg.same_origin) continue; // hard restriction
    score += Math.max(0, 25 - parentDepth * 5);
    if (link.url.length > 160) score -= 15;
    try {
      const qs = new URL(link.url).searchParams;
      if ([...qs.keys()].length > 3) score -= 10;
    } catch { continue; }
    if (seen.has(link.url)) continue;
    seen.add(link.url);
    scored.push({ url: link.url, anchorText: anchor, score });
  }
  scored.sort((a, b) => b.score - a.score);
  return scored;
}

// ── robots.txt (subset of Discover's robots.ts: cached fetch + check) ──
const robotsCache = new Map();

async function fetchRobots(origin) {
  if (robotsCache.has(origin)) return robotsCache.get(origin);
  let rules = null;
  try {
    const { execSync } = require('child_process');
    const body = execSync(`curl -s -m 8 ${JSON.stringify(origin + '/robots.txt')}`, { encoding: 'utf-8', maxBuffer: 1 << 20 });
    rules = parseRobots(body);
  } catch { /* unreachable or missing → allow */ }
  robotsCache.set(origin, rules);
  return rules;
}

function parseRobots(body) {
  const disallow = [];
  const allow = [];
  let crawlDelay = null;
  let inStar = false;
  for (const line of body.split('\n')) {
    const m = line.match(/^\s*(user-agent|disallow|allow|crawl-delay)\s*:\s*(.*?)\s*$/i);
    if (!m) continue;
    const [, key, val] = m;
    const k = key.toLowerCase();
    if (k === 'user-agent') inStar = val === '*';
    else if (inStar) {
      if (k === 'disallow' && val) disallow.push(new RegExp('^' + val.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*')));
      else if (k === 'allow' && val) allow.push(new RegExp('^' + val.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*')));
      else if (k === 'crawl-delay') crawlDelay = parseFloat(val);
    }
  }
  return { disallow, allow, crawlDelay };
}

async function robotsCheck(url) {
  try {
    const u = new URL(url);
    const rules = await fetchRobots(u.origin);
    if (!rules || rules.disallow.length === 0) return { allowed: true };
    const p = u.pathname + u.search;
    for (const re of rules.allow) if (re.test(p)) return { allowed: true };
    for (const re of rules.disallow) if (re.test(p)) return { allowed: false };
  } catch { /* fallthrough */ }
  return { allowed: true };
}

// ═══════════════════════════════════════════════════════════════════
// SCRAPER — Playwright stealth page scrape
// ═══════════════════════════════════════════════════════════════════

class BrowserPool {
  constructor(size = 2) {
    this.size = size;
    this.browsers = [];
  }
  async acquire() {
    if (this.browsers.length < this.size) {
      const browser = await chromium.launch({ headless: true, ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}), ...(process.env.AGENT_PROXY ? { proxy: { server: process.env.AGENT_PROXY } } : {}), args: ['--no-sandbox', '--disable-blink-features=AutomationControlled'] });
      this.browsers.push(browser);
      return browser;
    }
    return this.browsers[Math.floor(Math.random() * this.browsers.length)];
  }
  async close() {
    for (const b of this.browsers) await b.close().catch(() => {});
    this.browsers = [];
  }
}

async function scrapePage(pool, url, timeoutMs) {
  const browser = await pool.acquire();
  const context = await browser.newContext(contextOptions());
  const page = await context.newPage();
  try {
    await applyStealth(page);
    await attachResourceBlocking(page);
    const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: timeoutMs });
    const status = resp ? resp.status() : 0;
    if (status >= 400) throw new Error(`HTTP ${status}`);

    const data = await page.evaluate(() => {
      const title = (document.title || '').trim();
      // article-ish extraction: prefer main/article, else body text
      const candidates = [...document.querySelectorAll('main, article, [role=main]')];
      let root = null, best = 0;
      for (const c of candidates) {
        const t = (c.innerText || '').length;
        if (t > best) { best = t; root = c; }
      }
      const textEl = root || document.body;
      const text = (textEl.innerText || '').replace(/\n{3,}/g, '\n\n').trim();
      const links = [...document.querySelectorAll('a[href]')].slice(0, 300).map((a) => ({
        url: a.href,
        anchorText: (a.innerText || '').trim().slice(0, 200),
      }));
      return { title, text, links };
    });
    return { url, status, ...data };
  } finally {
    await context.close().catch(() => {});
  }
}

// ═══════════════════════════════════════════════════════════════════
// BFS CRAWL QUEUE — ported from Discover's CrawlQueue (BullMQ)
// ═══════════════════════════════════════════════════════════════════

class CrawlQueue {
  constructor() {
    this.pool = new BrowserPool(2);
    this.connection = new Redis(REDIS_URL, { maxRetriesPerRequest: null });
    this.queue = new Queue(QUEUE_NAME, {
      connection: this.connection.duplicate(),
      defaultJobOptions: {
        attempts: 3,
        backoff: { type: 'exponential', delay: 2000 },
        removeOnComplete: { age: 3600, count: 5000 },
        removeOnFail: { age: 3600 },
      },
    });
    this.worker = new Worker(QUEUE_NAME, async (job) => this.processJob(job.data), {
      connection: this.connection.duplicate(),
      concurrency: WORKER_CONCURRENCY,
      limiter: { max: 20, duration: 1000 },
    });
    this.worker.on('failed', (job, err) => {
      if (job && job.attemptsMade >= (job.opts.attempts || 1)) {
        log(`job permanently failed: ${job.data.url} — ${err.message}`);
      }
    });
    // researchId → { visited: Set, stats, resolve, cfg, outstanding }
    this.runs = new Map();
    this.domainSlots = new Map();
    this.contentBuffer = new Map();
  }

  /** Start a crawl run. Returns a promise resolving with the full source set. */
  startRun(runId, cfg) {
    return new Promise((resolve) => {
      this.runs.set(runId, {
        cfg, resolve, visited: new Set(), outstanding: 0,
        stats: { queued: 0, visited: 0, failed: 0, branchesSpawned: 0, maxDepthReached: 0 },
        startTime: Date.now(),
      });
    });
  }

  async addSeedJobs(runId, cfg) {
    const run = this.runs.get(runId);
    let enqueued = 0;
    const batch = new Set();
    for (const raw of cfg.seedUrls) {
      const normalized = normalizeUrl(raw);
      if (!normalized || !/^https?:/.test(raw)) continue;
      if (batch.has(normalized)) continue;
      batch.add(normalized);
      // NOTE: seeds are NOT marked visited here — the worker's dedup guard
      // is the single source of truth (Discover tracks depth at enqueue,
      // visitedness only when a job actually runs).
      await this.queue.add('crawl', { runId, url: raw, normalizedUrl: normalized, depth: 0 }, { priority: 1 });
      run.outstanding++;
      run.stats.queued++;
      enqueued++;
    }
    return enqueued;
  }

  /** Core BFS worker step: scrape → record → branch. */
  async processJob(data) {
    const { runId, depth } = data;
    const run = this.runs.get(runId);
    if (!run) return { ok: false, skipped: true };
    const cfg = { ...DEFAULTS, ...run.cfg };

    try {
      const normalized = data.normalizedUrl || normalizeUrl(data.url) || data.url;

      // double-check dedup under concurrency
      if (run.visited.has(normalized)) return { ok: false, skipped: true };
      run.visited.add(normalized);

      // page budget
      if (run.stats.visited >= cfg.maxPages) return { ok: false, skipped: true };
      // depth limit
      if (depth > cfg.maxDepth) return { ok: false, skipped: true };

      // robots.txt politeness
      let delayMs = cfg.per_host_delay_ms ?? cfg.domainDelayMs;
      if (cfg.respect_robots !== false) {
        const verdict = await robotsCheck(normalized);
        if (!verdict.allowed) {
          log(`robots.txt disallows: ${normalized}`);
          return { ok: false, skipped: true };
        }
      }

      // per-domain politeness slot
      const baseDomain = baseDomainOf(normalized);
      if (baseDomain) {
        const last = this.domainSlots.get(baseDomain) || 0;
        const wait = last + delayMs - Date.now();
        if (wait > 0) await sleep(Math.min(wait, 5000));
        this.domainSlots.set(baseDomain, Date.now());
      }

      const content = await scrapePage(this.pool, data.url, cfg.requestTimeoutMs);
      run.stats.visited++;
      run.stats.maxDepthReached = Math.max(run.stats.maxDepthReached, depth);

      // record content (the /crawl response payload)
      const buf = this.contentBuffer.get(runId) || [];
      buf.push({ url: content.url, title: content.title, content: content.text, wordCount: content.text.split(/\s+/).length });
      this.contentBuffer.set(runId, buf);

      // branch out (BFS)
      if (depth < cfg.maxDepth && content.links && content.links.length > 0) {
        await this.branchOut(runId, content, normalized, depth, cfg);
      }
      return { ok: true };
    } catch (err) {
      run.stats.failed++;
      log(`scrape failed: ${data.url} — ${String(err.message || err).slice(0, 120)}`);
      return { ok: false, failed: true };
    } finally {
      run.outstanding--;
      if (run.outstanding <= 0) this.completeRun(runId, 'frontier_empty');
    }
  }

  /** Score links and enqueue top maxBranchesPerPage children. */
  async branchOut(runId, content, parentNormalized, parentDepth, cfg) {
    const run = this.runs.get(runId);
    const scored = scoreLinks(content.links, parentNormalized, parentDepth, cfg).slice(0, cfg.maxBranchesPerPage);
    if (scored.length === 0) return 0;
    let added = 0;
    for (const link of scored) {
      const normalized = normalizeUrl(link.url);
      if (!normalized || !/^https?:/.test(link.url)) continue;
      if (run.visited.has(normalized)) continue;
      if (cfg.respect_robots !== false) {
        const verdict = await robotsCheck(normalized).catch(() => ({ allowed: true }));
        if (!verdict.allowed) continue;
      }
      await this.queue.add(
        'crawl',
        { runId, url: link.url, normalizedUrl: normalized, depth: parentDepth + 1, parentUrl: parentNormalized, anchorText: link.anchorText },
        { priority: Math.max(1, 100 - Math.min(99, Math.round(link.score))), delay: Math.min(parentDepth * 250, 2000) }
      );
      run.outstanding++;
      added++;
    }
    run.stats.branchesSpawned += added;
    return added;
  }

  completeRun(runId, reason) {
    const run = this.runs.get(runId);
    if (!run || run.done) return;
    run.done = true;
    const sources = this.contentBuffer.get(runId) || [];
    run.resolve({
      sources,
      metadata: { ...run.stats, reason, elapsed_ms: Date.now() - run.startTime, engine: 'discover-port' },
    });
    this.contentBuffer.delete(runId);
  }

  async close() {
    await this.worker.close();
    await this.queue.close();
    await this.pool.close();
    this.connection.disconnect();
  }
}

// ═══════════════════════════════════════════════════════════════════
// HTTP SERVER — /crawl contract for routes/learn.py
// ═══════════════════════════════════════════════════════════════════

// Minimal DuckDuckGo HTML scrape for query→seed URLs when seeds are empty
// Search APIs, tried in this order when configured: SearXNG (SEARXNG_URL, self-hosted, no key), Brave (BRAVE_API_KEY), Tavily (TAVILY_API_KEY).
// They return result URLs directly, so they work from datacenter IPs where scraping DuckDuckGo's HTML is bot-challenged.
async function searchViaApi(query, limit, timeoutMs) {
  const signal = () => AbortSignal.timeout(Math.min(timeoutMs || 20000, 30000));
  const attempts = [];
  if (process.env.SEARXNG_URL) attempts.push(['searxng', async () => {
    const r = await fetch(`${process.env.SEARXNG_URL.replace(/\/$/, '')}/search?q=${encodeURIComponent(query)}&format=json`, { signal: signal() });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return ((await r.json()).results || []).map((x) => x.url);
  }]);
  if (process.env.BRAVE_API_KEY) attempts.push(['brave', async () => {
    const r = await fetch(`https://api.search.brave.com/res/v1/web/search?q=${encodeURIComponent(query)}&count=${limit}`,
      { headers: { Accept: 'application/json', 'X-Subscription-Token': process.env.BRAVE_API_KEY }, signal: signal() });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return (((await r.json()).web || {}).results || []).map((x) => x.url);
  }]);
  if (process.env.TAVILY_API_KEY) attempts.push(['tavily', async () => {
    const r = await fetch('https://api.tavily.com/search', { method: 'POST', signal: signal(),
      headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + process.env.TAVILY_API_KEY },
      body: JSON.stringify({ query, max_results: limit }) });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return ((await r.json()).results || []).map((x) => x.url);
  }]);
  for (const [name, run] of attempts) {
    try {
      const seen = new Set(), urls = [];
      for (const u of await run()) { if (/^https?:/.test(u || '') && !seen.has(u)) { seen.add(u); urls.push(u); if (urls.length >= limit) break; } }
      if (urls.length) { log(`seed search via ${name}: ${urls.length} urls`); return urls; }
    } catch (e) { log(`seed search via ${name} failed: ${e.message}`); }
  }
  return [];
}

async function searchSeeds(pool, query, limit, timeoutMs) {
  const viaApi = await searchViaApi(query, limit, timeoutMs);
  if (viaApi.length) return viaApi;
  try {
    const content = await scrapePage(pool, `https://duckduckgo.com/html/?q=${encodeURIComponent(query)}`, timeoutMs);
    const urls = [];
    const seen = new Set();
    for (const l of content.links) {
      // ddg html links come as /l/?uddg=<encoded>
      let target = l.url;
      const m = target.match(/[?&]uddg=([^&]+)/);
      if (m) target = decodeURIComponent(m[1]);
      if (!/^https?:/.test(target)) continue;
      if (/duckduckgo\.com$/i.test(domainOf(target) || '')) continue;
      if (seen.has(target)) continue;
      seen.add(target);
      urls.push(target);
      if (urls.length >= limit) break;
    }
    return urls;
  } catch (e) {
    log(`seed search failed: ${e.message}`);
    return [];
  }
}

const crawlQueue = new CrawlQueue();

const server = http.createServer(async (req, res) => {
  const json = (code, body) => {
    res.writeHead(code, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify(body));
  };

  // auth (mirror Prosper's secret header check)
  if (req.headers['x-prosper-secret'] !== SECRET) {
    return json(401, { error: 'unauthorized' });
  }

  if (req.method === 'GET' && req.url === '/health') {
    return json(200, { status: 'healthy', service: 'prosper-agent', engine: 'discover-port', queue: QUEUE_NAME });
  }

  // /scrape is the one-shot search the backend's non-recursive /search calls: find pages for the query and read them, no link following.
  // It is the crawl path at depth 0 over the top results.
  const isScrape = req.method === 'POST' && req.url === '/scrape';
  if (req.method === 'POST' && (req.url === '/crawl' || isScrape)) {
    let body = '';
    req.on('data', (c) => { body += c; });
    req.on('end', async () => {
      try {
        const p = JSON.parse(body || '{}');
        if (isScrape) {
          const n = Math.max(1, Math.min(parseInt(p.max_sources || 5, 10) || 5, 10));
          p.max_depth = 0; p.max_pages = n; p.seed_search_limit = n; p.same_origin = true;
        }
        const runId = 'run_' + Math.random().toString(36).slice(2, 10);
        const cfg = {
          maxDepth: p.max_depth ?? DEFAULTS.maxDepth,
          maxPages: p.max_pages ?? DEFAULTS.maxPages,
          maxBranchesPerPage: DEFAULTS.maxBranchesPerPage,
          domainDelayMs: p.per_host_delay_ms ?? DEFAULTS.domainDelayMs,
          requestTimeoutMs: DEFAULTS.requestTimeoutMs,
          same_origin: p.same_origin ?? true,
          respect_robots: p.respect_robots ?? true,
          seedUrls: (p.seeds || []).slice(0, 50),
        };

        // resolve query → seeds via stealth DDG search
        let seedSearchCount = 0;
        if (cfg.seedUrls.length === 0 && p.query) {
          const found = await searchSeeds(crawlQueue.pool, p.query, p.seed_search_limit || 10, cfg.requestTimeoutMs);
          cfg.seedUrls = found;
          seedSearchCount = found.length;
        }

        if (cfg.seedUrls.length === 0) {
          return json(200, { sources: [], metadata: { reason: 'no_seeds', seedSearchCount: 0 } });
        }

        const done = crawlQueue.startRun(runId, cfg);
        // Safety timeout: never hold the HTTP request longer than 5 min
        const timeout = new Promise((resolve) => setTimeout(() => {
          crawlQueue.completeRun(runId, 'timeout');
          resolve({ sources: [], metadata: { reason: 'timeout' } });
        }, 5 * 60 * 1000));

        await crawlQueue.addSeedJobs(runId, cfg);
        const result = await Promise.race([done, timeout]);
        log(`crawl ${runId}: ${result.sources.length} sources — ${JSON.stringify(result.metadata)}`);
        return json(200, result);
      } catch (e) {
        log('crawl error:', e);
        return json(500, { error: String(e.message || e) });
      }
    });
    return;
  }

  // legacy game-session endpoints from v3.3 → explicit stubs
  if (req.url && (req.url.startsWith('/game/') || req.url.startsWith('/whatsapp'))) {
    return json(410, { error: 'gone', note: 'game-session endpoints not part of the discover-port agent; use /crawl' });
  }

  return json(404, { error: 'not found' });
});

server.listen(PORT, '127.0.0.1', () => {
  log(`Prosper Agent Service (discover-port) on port ${PORT}`);
  log(`queue: ${QUEUE_NAME} @ ${REDIS_URL}, worker concurrency: ${WORKER_CONCURRENCY}`);
  log('stealth: ✅  BFS crawl: ✅  BullMQ: ✅');
});

process.on('SIGINT', async () => {
  log('shutting down…');
  await crawlQueue.close().catch(() => {});
  process.exit(0);
});
