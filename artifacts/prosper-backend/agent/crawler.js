/**
 * Prosper Crawler — crawler.js  v3.0
 *
 * Upgrades over v2.7:
 *  1. robots.txt 1-hour TTL — rules are re-fetched after expiry so stale
 *     disallow rules don't block newly permitted paths.
 *  2. Parallel page fetches — BFS batches N pages concurrently (default 4)
 *     while still honouring the per-host throttle for each host.
 *  3. JS/SPA detection — detects React/Vue/Angular shells and waits for
 *     networkidle2 before extraction.
 *  4. Readability.js extraction — reuses scraper.js extractContent which
 *     now uses Mozilla Readability as the primary extractor.
 *  5. Structured data — tables → Markdown, code blocks fenced (via scraper).
 *  6. Query-relevance scoring on crawled sources (TF-IDF, credibility).
 *  7. Content cap raised to 15 000 chars (matches scraper v3).
 */

const {
  extractContent,
  shouldSkipUrl,
  fingerprint,
  humanDelay,
  tfidf,
  credibilityScore,
  isSPA,
} = require('./scraper')

// ── Config ────────────────────────────────────────────────
const CRAWLER_DEFAULTS = {
  maxDepth:          2,
  maxPages:          50,
  perHostDelayMs:    1500,
  pageTimeoutMs:     25000,
  totalTimeoutMs:    300000,
  sameOrigin:        true,
  respectRobots:     true,
  userAgent:         'ProsperBot/3.0 (+https://prosper.local)',
  maxLinksPerPage:   30,
  contentLenCap:     15000,    // raised from 8 000
  concurrency:       4,        // parallel BFS page fetches
  robotsTtlMs:       3600000,  // 1 hour robots.txt cache TTL
  spaWaitExtra:      2000,
}

// ── Tiny robots.txt parser ────────────────────────────────
function parseRobots(text) {
  const groups = []
  let cur = null
  const lines = text.split(/\r?\n/)
  for (let raw of lines) {
    const hash = raw.indexOf('#')
    if (hash !== -1) raw = raw.slice(0, hash)
    const line = raw.trim()
    if (!line) continue
    const idx = line.indexOf(':')
    if (idx === -1) continue
    const field = line.slice(0, idx).trim().toLowerCase()
    const value = line.slice(idx + 1).trim()
    if (field === 'user-agent') {
      if (!cur || cur.rules.length || cur.crawlDelay !== undefined) {
        cur = { agents: [], rules: [], crawlDelay: undefined }
        groups.push(cur)
      }
      cur.agents.push(value.toLowerCase())
    } else if (cur && (field === 'disallow' || field === 'allow')) {
      cur.rules.push({ type: field, pattern: value })
    } else if (cur && field === 'crawl-delay') {
      const n = parseFloat(value)
      if (!Number.isNaN(n)) cur.crawlDelay = n
    }
  }
  return groups
}

function patternToRegex(pattern) {
  if (!pattern) return /^$a/
  let re = '^'
  for (let i = 0; i < pattern.length; i++) {
    const c = pattern[i]
    if (c === '*') re += '.*'
    else if (c === '$' && i === pattern.length - 1) re += '$'
    else re += c.replace(/[.+?^${}()|[\]\\]/g, '\\$&')
  }
  return new RegExp(re)
}

function pickGroup(groups, ua) {
  const lowerUa = ua.toLowerCase()
  let exact = null, star = null
  for (const g of groups) {
    for (const a of g.agents) {
      if (a === '*') { star = star || g }
      else if (lowerUa.includes(a)) { exact = exact || g }
    }
  }
  return exact || star
}

function isAllowedByGroup(group, path) {
  if (!group) return true
  let best = null
  for (const rule of group.rules) {
    if (patternToRegex(rule.pattern).test(path)) {
      if (!best || rule.pattern.length > best.pattern.length) best = rule
    }
  }
  if (!best) return true
  return best.type === 'allow'
}

// ── URL canonicalisation ──────────────────────────────────
function canon(rawUrl, base = null) {
  try {
    const u = new URL(rawUrl, base || undefined)
    if (u.protocol !== 'http:' && u.protocol !== 'https:') return null
    u.hash = ''
    const drop = ['utm_source','utm_medium','utm_campaign','utm_term','utm_content','gclid','fbclid','mc_cid','mc_eid']
    for (const k of drop) u.searchParams.delete(k)
    let s = u.toString()
    if (s.endsWith('/') && u.pathname !== '/') s = s.slice(0, -1)
    return s
  } catch (_) {
    return null
  }
}

// ── Concurrency pool ──────────────────────────────────────
function createPool(limit) {
  let active = 0
  const queue = []
  function run() {
    if (!queue.length || active >= limit) return
    active++
    const { fn, resolve, reject } = queue.shift()
    Promise.resolve().then(fn).then(
      v => { active--; resolve(v); run() },
      e => { active--; reject(e);  run() }
    )
  }
  return function schedule(fn) {
    return new Promise((resolve, reject) => { queue.push({ fn, resolve, reject }); run() })
  }
}

// ══════════════════════════════════════════════════════════
// MAIN CRAWLER CLASS
// ══════════════════════════════════════════════════════════
class ProsperCrawler {
  constructor(browser, options = {}) {
    this.browser         = browser
    this.opts            = { ...CRAWLER_DEFAULTS, ...options }
    this.visited         = new Set()
    this.seenFps         = new Set()
    this.results         = []
    this.errors          = []
    this.skipped         = []
    this.lastHostFetch   = new Map()   // host → last fetch timestamp
    this.robotsCache     = new Map()   // host → { group, fetchedAt }
    this.startedAt       = 0
    this._pool           = createPool(this.opts.concurrency)
    this._streamCb       = null
  }

  onStream(cb) { this._streamCb = cb; return this }
  _emit(event, data) { if (this._streamCb) this._streamCb(event, data) }

  _expired() {
    return Date.now() - this.startedAt >= this.opts.totalTimeoutMs
  }

  // ── robots.txt with TTL ─────────────────────────────────
  async _robotsFor(host, scheme) {
    if (!this.opts.respectRobots) return null

    const cached = this.robotsCache.get(host)
    // Honour TTL — re-fetch if the cached entry is older than robotsTtlMs
    if (cached && (Date.now() - cached.fetchedAt) < this.opts.robotsTtlMs) {
      return cached.group
    }

    const url = `${scheme}//${host}/robots.txt`
    try {
      const ctrl = AbortSignal.timeout(8000)
      const resp = await fetch(url, {
        headers: { 'User-Agent': this.opts.userAgent },
        signal:  ctrl,
        redirect: 'follow',
      })
      if (!resp.ok) {
        this.robotsCache.set(host, { group: null, fetchedAt: Date.now() })
        return null
      }
      const text   = (await resp.text()).slice(0, 500_000)
      const groups = parseRobots(text)
      const group  = pickGroup(groups, this.opts.userAgent)
      this.robotsCache.set(host, { group, fetchedAt: Date.now() })
      return group
    } catch (_) {
      this.robotsCache.set(host, { group: null, fetchedAt: Date.now() })
      return null
    }
  }

  async _allowedByRobots(parsedUrl) {
    const group = await this._robotsFor(parsedUrl.host, parsedUrl.protocol)
    return isAllowedByGroup(group, parsedUrl.pathname + parsedUrl.search)
  }

  // ── Per-host throttle ──────────────────────────────────
  async _throttle(host) {
    const last = this.lastHostFetch.get(host) || 0
    const wait = this.opts.perHostDelayMs - (Date.now() - last)
    if (wait > 0) await new Promise(r => setTimeout(r, wait))
    this.lastHostFetch.set(host, Date.now())
  }

  // ── Page setup ─────────────────────────────────────────
  async _newPage() {
    const page = await this.browser.newPage()
    // If PROSPER_PROXY_URL embeds basic-auth credentials
    // (http://user:pass@host:port), Chromium's --proxy-server flag alone
    // won't authenticate — Puppeteer requires page.authenticate() too.
    const proxyUrl = process.env.PROSPER_PROXY_URL
    if (proxyUrl) {
      try {
        const parsed = new URL(proxyUrl)
        if (parsed.username) {
          await page.authenticate({
            username: decodeURIComponent(parsed.username),
            password: decodeURIComponent(parsed.password || ''),
          })
        }
      } catch (_) {
        // Malformed PROSPER_PROXY_URL — proceed without proxy auth rather
        // than crash the crawl; the proxy itself will likely reject the
        // request, surfacing as a normal fetch failure downstream.
      }
    }
    await page.setViewport({ width: 1280, height: 900 })
    await page.setUserAgent(this.opts.userAgent)
    await page.setDefaultTimeout(this.opts.pageTimeoutMs)
    await page.setDefaultNavigationTimeout(this.opts.pageTimeoutMs)
    await page.setExtraHTTPHeaders({
      'Accept-Language': 'en-US,en;q=0.9',
      'Accept':          'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    })
    return page
  }

  // ── Single-page fetch ──────────────────────────────────
  async _scrape(url) {
    let parsed
    try { parsed = new URL(url) } catch { return { ok: false, reason: 'bad_url' } }

    if (this.opts.respectRobots && !(await this._allowedByRobots(parsed))) {
      return { ok: false, reason: 'robots_disallow' }
    }

    await this._throttle(parsed.host)

    const page = await this._newPage()
    try {
      // Initial fast load
      await page.goto(url, { waitUntil: 'domcontentloaded', timeout: this.opts.pageTimeoutMs })

      // SPA check: if the page looks like an empty JS shell, wait for render
      const spa = await isSPA(page)
      if (spa) {
        await page.waitForNetworkIdle({ idleTime: 500, timeout: this.opts.pageTimeoutMs }).catch(() => {})
        await humanDelay(this.opts.spaWaitExtra, this.opts.spaWaitExtra + 500)
      } else {
        await humanDelay(200, 600)
      }

      const extracted = await extractContent(page, url)
      const fp = fingerprint(extracted.content || '')
      if (this.seenFps.has(fp)) return { ok: false, reason: 'dup_content' }
      this.seenFps.add(fp)

      return {
        ok: true,
        result: {
          url,
          title:       extracted.title,
          description: extracted.description,
          author:      extracted.author,
          date:        extracted.date,
          content:     (extracted.content || '').slice(0, this.opts.contentLenCap),
          word_count:  extracted.word_count,
          links:       (extracted.links || []).slice(0, this.opts.maxLinksPerPage),
          scraped_at:  new Date().toISOString(),
        },
      }
    } catch (e) {
      return { ok: false, reason: `nav_error: ${(e.message || '').slice(0, 80)}` }
    } finally {
      await page.close().catch(() => {})
    }
  }

  // ── Main BFS ───────────────────────────────────────────
  async crawl(seeds, query = '') {
    this.startedAt = Date.now()
    this._emit('start', { seeds: seeds.length })

    const seedUrls = []
    const seedHosts = new Set()
    for (const s of seeds || []) {
      const c = canon(typeof s === 'string' ? s : s.url)
      if (!c) continue
      try { seedHosts.add(new URL(c).host) } catch {}
      seedUrls.push(c)
    }
    if (!seedUrls.length) return this._buildOutput([], seedHosts, query)

    // BFS queue: [{url, depth}]
    const queue = seedUrls.map(u => ({ url: u, depth: 0 }))
    for (const { url } of queue) this.visited.add(url)

    while (queue.length && this.results.length < this.opts.maxPages && !this._expired()) {
      // Pull a batch of up to `concurrency` items from the front of the queue
      const batch = []
      while (batch.length < this.opts.concurrency && queue.length) {
        batch.push(queue.shift())
      }

      // Scrape the batch in parallel (pool enforces concurrency + per-host
      // throttle is still respected inside _scrape via _throttle)
      const jobs = batch.map(item =>
        this._pool(async () => {
          if (shouldSkipUrl(item.url)) {
            this.skipped.push({ url: item.url, reason: 'skip_pattern' })
            return { item, r: { ok: false, reason: 'skip_pattern' } }
          }
          const r = await this._scrape(item.url)
          return { item, r }
        })
      )

      const settled = await Promise.allSettled(jobs)

      for (const s of settled) {
        if (s.status === 'rejected') continue
        const { item, r } = s.value

        if (!r.ok) {
          if (['robots_disallow','skip_pattern','dup_content'].includes(r.reason)) {
            this.skipped.push({ url: item.url, reason: r.reason })
          } else {
            this.errors.push({ url: item.url, reason: r.reason })
          }
          continue
        }

        this.results.push({ ...r.result, depth_level: item.depth, parent: item.depth === 0 ? null : item.url })
        console.log(`  [crawl d=${item.depth}] ${r.result.word_count}w :: ${item.url.slice(0, 80)}`)
        this._emit('source', r.result)

        // Enqueue children
        if (item.depth >= this.opts.maxDepth) continue
        for (const link of r.result.links) {
          if (this.results.length + queue.length >= this.opts.maxPages * 4) break
          const next = canon(link.href, item.url)
          if (!next || this.visited.has(next)) continue

          if (this.opts.sameOrigin) {
            let nh
            try { nh = new URL(next).host } catch { continue }
            if (!seedHosts.has(nh)) continue
          }
          if (shouldSkipUrl(next)) continue

          this.visited.add(next)
          queue.push({ url: next, depth: item.depth + 1 })
        }
      }
    }

    return this._buildOutput([...seedHosts], query)
  }

  _buildOutput(seedHosts, query = '') {
    // Score sources by relevance (if query given), word count, credibility
    const scored = this.results.map(r => {
      const relevance   = query ? tfidf(query, r.content) : 0
      const credibility = credibilityScore(r.url)
      const score =
        relevance * 40 +
        Math.min(30, (r.word_count || 0) / 50) +
        (r.date ? 10 : 0) +
        (r.depth_level === 0 ? 5 : 0) +
        credibility
      return { ...r, score, relevance_score: +relevance.toFixed(3), credibility_score: credibility }
    }).sort((a, b) => b.score - a.score)

    const sources = scored.map(r => ({
      url:               r.url,
      title:             r.title,
      description:       r.description,
      author:            r.author,
      date:              r.date,
      content:           r.content,
      word_count:        r.word_count,
      depth_level:       r.depth_level,
      scraped_at:        r.scraped_at,
      relevance_score:   r.relevance_score,
      credibility_score: r.credibility_score,
    }))

    const domains = [...new Set(sources.map(s => {
      try { return new URL(s.url).host } catch { return s.url }
    }))]

    const output = {
      sources,
      total_sources:  sources.length,
      unique_domains: domains.length,
      seed_hosts:     [...seedHosts],
      errors:         this.errors,
      skipped:        this.skipped,
      metadata: {
        scraped_at:       new Date().toISOString(),
        total_words:      sources.reduce((n, s) => n + (s.word_count || 0), 0),
        domains,
        elapsed_ms:       Date.now() - this.startedAt,
        respected_robots: this.opts.respectRobots,
        user_agent:       this.opts.userAgent,
      },
    }

    this._emit('done', output)
    return output
  }
}

module.exports = { ProsperCrawler, CRAWLER_DEFAULTS, parseRobots, pickGroup, isAllowedByGroup, canon }
