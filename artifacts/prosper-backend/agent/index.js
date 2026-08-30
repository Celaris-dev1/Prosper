/**
 * Prosper Agent Service v3.3 — The Hands
 * Node.js + puppeteer-extra (stealth) + whatsapp-web.js
 *
 * 3.25 changes:
 *   - generateLuma3D: REST API primary (LUMA_API_KEY), Puppeteer fallback
 *   - generateLumaVideo: REST API primary, Puppeteer fallback
 *   - /act route: SSE progress events (Accept: text/event-stream)
 *   - BUG FIX: style flag embedded in prompt text (was: broken --style flag)
 *
 * Puppeteer Capabilities:
 *  - Stealth scraping (bypasses bot detection)
 *  - Deep web research via DuckDuckGo
 *  - Session/cookie persistence per site
 *  - File upload/download
 *  - Screenshot + PDF generation
 *  - Multi-step automation sequences
 *  - Social media posting/reading
 *  - Proxy support
 *
 * WhatsApp Capabilities:
 *  - Send/receive messages (1:1 + groups)
 *  - Send media (images, docs, audio)
 *  - Bulk messaging
 *  - Read unread chats
 *  - Get contact info
 */

require('dotenv').config();

const express         = require('express');
const puppeteer       = require('puppeteer-extra');
const StealthPlugin   = require('puppeteer-extra-plugin-stealth');
const AnonPlugin      = require('puppeteer-extra-plugin-anonymize-ua');
const { Client, LocalAuth, MessageMedia } = require('whatsapp-web.js');
const qrcode          = require('qrcode-terminal');
const cors            = require('cors');
const fs              = require('fs');
const path            = require('path');
const crypto          = require('crypto');
const { ProsperScraper } = require('./scraper');
const { ProsperCrawler, CRAWLER_DEFAULTS } = require('./crawler');
const { registerGameRoutes } = require('./game_session');

/**
 * Validate a session/cookie filename. Permitted: 1–64 chars, [a-zA-Z0-9_-].
 * Anything else is rejected to prevent path traversal and arbitrary file
 * read/write under SESSIONS_DIR (e.g. session="../../etc/shadow").
 */
function safeSessionName(name) {
  if (!name || typeof name !== 'string') return null;
  if (!/^[a-zA-Z0-9_-]{1,64}$/.test(name)) return null;
  return name;
}

/**
 * Constant-time secret comparison. Avoids leaking the secret one byte at a
 * time via response-time timing differences.
 */
function safeEqual(a, b) {
  if (typeof a !== 'string' || typeof b !== 'string') return false;
  const ab = Buffer.from(a);
  const bb = Buffer.from(b);
  if (ab.length !== bb.length) return false;
  return crypto.timingSafeEqual(ab, bb);
}

/**
 * Per-task download directory helper. Avoids "latest file in shared dir" races
 * when multiple /act calls run concurrently.
 */
function makeTaskDownloadDir() {
  const id = `${Date.now()}_${Math.random().toString(36).slice(2, 10)}`;
  const dir = path.join(DOWNLOADS_DIR, id);
  fs.mkdirSync(dir, { recursive: true });
  return dir;
}

async function setPageDownloadDir(page, dir) {
  // Chrome DevTools Protocol: tell this page to dump downloads into `dir`.
  const client = await page.target().createCDPSession();
  await client.send('Page.setDownloadBehavior', {
    behavior: 'allow',
    downloadPath: dir,
  });
}

async function waitForDownload(dir, { timeoutMs = 120000, pollMs = 500 } = {}) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    const files = fs.readdirSync(dir).filter(f => !f.endsWith('.crdownload'));
    if (files.length > 0) {
      // Pick the largest stable file in the per-task dir.
      const stats = files.map(f => ({
        name: f,
        full: path.join(dir, f),
        size: fs.statSync(path.join(dir, f)).size,
      })).sort((a, b) => b.size - a.size);
      return stats[0].full;
    }
    await new Promise(r => setTimeout(r, pollMs));
  }
  return null;
}

/**
 * Wait for a download to complete in the specified directory.
 * Returns the path of the downloaded file, or null on timeout.
 * Handles .crdownload (Chrome partial download) files properly.
 */
async function waitForDownload(dir, { timeoutMs = 120000, pollMs = 500, stableMs = 2000 } = {}) {
  const start = Date.now();
  let lastSize = -1;
  let stableCount = 0;

  while (Date.now() - start < timeoutMs) {
    try {
      const files = fs.readdirSync(dir).filter(f => !f.endsWith('.crdownload'));
      if (files.length > 0) {
        // Get the most recently modified file
        const filesWithStats = files.map(f => {
          const full = path.join(dir, f);
          const stats = fs.statSync(full);
          return { name: f, full: path.join(dir, f), size: stats.size, mtime: stats.mtimeMs };
        }).sort((a, b) => b.mtime - a.mtime);

        const latest = filesWithStats[0];
        const fullPath = latest.full;

        // Check if file size has stabilized (not still being written)
        const currentSize = fs.statSync(fullPath).size;
        if (currentSize === lastSize) {
          stableCount++;
          if (stableCount >= stableMs / 500) { // stable for required time
            return fullPath;
          }
        } else {
          stableCount = 0;
          lastSize = currentSize;
        }
      }
    } catch (e) {
      // Ignore fs errors, continue polling
    }
    await new Promise(r => setTimeout(r, 500));
  }
  return null;
}

/**
 * Extract assets from OpenGameArt.org
 */
async function extractOpenGameArt(page, query, max_results, downloadDir) {
  const downloads = [];
  try {
    // First, search for content
    await page.goto(`https://opengameart.org/search?q=${encodeURIComponent(query)}`, { waitUntil: 'networkidle2', timeout: 60000 });
    await page.waitForTimeout(3000);

    // Get content links from search results
    const contentLinks = await page.$$eval('a[href*="/content/"]', (els, maxResults) =>
      els.slice(0, maxResults).map(el => el.href)
    , max_results);

    console.log(`[OpenGameArt] Found ${contentLinks.length} content links`);

    for (const link of contentLinks) {
      try {
        await page.goto(link, { waitUntil: 'networkidle2', timeout: 30000 });
        await page.waitForTimeout(2000);

        // Find actual download links on the content page
        const downloadBtn = await page.$('a[href*="/download/"]:not([href*="#"])');
        if (downloadBtn) {
          const downloadUrl = await downloadBtn.evaluate(el => el.href);
          if (downloadUrl) {
            const fileName = downloadUrl.split('/').pop() || `opengameart_${Date.now()}`;
            const filePath = path.join(downloadDir, fileName);

            // Use CDP to download with Browser.setDownloadBehavior (correct API)
            const client = await page.target().createCDPSession();
            await client.send('Browser.setDownloadBehavior', {
              behavior: 'allow',
              downloadPath: downloadDir
            });

            await page.goto(downloadUrl, { waitUntil: 'networkidle2', timeout: 60000 });

            // Wait for actual file download completion
            const downloadedFile = await waitForDownload(downloadDir, { timeoutMs: 60000 });
            if (downloadedFile) {
              const finalName = path.basename(downloadedFile);
              downloads.push({
                filename: finalName,
                path: downloadedFile,
                source: 'opengameart',
                url: link
              });
              console.log(`[OpenGameArt] Downloaded: ${finalName}`);
            }
          }
        }
      } catch (e) {
        console.warn(`Failed to download from ${link}:`, e.message);
      }
    }
  } catch (e) {
    console.warn('OpenGameArt extraction error:', e.message);
  }
  return downloads;
}

/**
 * Extract assets from Kenney.nl
 */
async function extractKenney(page, query, max_results, downloadDir) {
  const downloads = [];
  try {
    const links = await page.$$eval('a[href*="/assets/"]', (els, maxResults) =>
      els.slice(0, maxResults).map(el => el.href)
    , max_results);

    for (const link of links) {
      try {
        await page.goto(link, { waitUntil: 'networkidle2', timeout: 30000 });
        await page.waitForTimeout(1000);

        // Find download links
        const downloadLinks = await page.$$eval('a[href$=".zip"], a[href$=".tar.gz"]', (els, maxResults) =>
          els.slice(0, maxResults).map(el => el.href)
        , 2);

        for (const dlUrl of downloadLinks) {
          try {
            const fileName = dlUrl.split('/').pop() || `kenney_${Date.now()}.zip`;
            const filePath = path.join(downloadDir, fileName);

            const client = await page.target().createCDPSession();
            await client.send('Browser.setDownloadBehavior', {
              behavior: 'allow',
              downloadPath: downloadDir
            });

            await page.goto(dlUrl, { waitUntil: 'networkidle2', timeout: 60000 });

            // Wait for actual file download completion
            const downloadedFile = await waitForDownload(downloadDir, { timeoutMs: 60000 });
            if (downloadedFile) {
              const finalName = path.basename(downloadedFile);
              downloads.push({
                filename: finalName,
                path: downloadedFile,
                source: 'kenney',
                url: link
              });
              console.log(`[Kenney] Downloaded: ${finalName}`);
            }
          } catch (e) {
            console.warn(`Failed to download from ${dlUrl}:`, e.message);
          }
        }
      } catch (e) {
        console.warn(`Failed to process Kenney link ${link}:`, e.message);
      }
    }
  } catch (e) {
    console.warn('Kenney extraction error:', e.message);
  }
  return downloads;
}

/**
 * Extract assets from itch.io free games
 */
async function extractItchFree(page, query, max_results, downloadDir) {
  const downloads = [];
  try {
    const links = await page.$$eval('a.game_link', els =>
      els.slice(0, max_results).map(el => el.href)
    );

    for (const link of links) {
      try {
        await page.goto(link, { waitUntil: 'networkidle2', timeout: 30000 });
        await page.waitForTimeout(1000);

        // Find download buttons for free assets
        const downloadBtns = await page.$$eval('a.buy_btn, a.download_btn, a[href*="download"]', els =>
          els.map(el => el.href).filter(h => h)
        );

        for (const dlUrl of downloadBtns.slice(0, 1)) {
          try {
            const fileName = `itch_${Date.now()}`;
            const filePath = path.join(downloadDir, fileName);

            const client = await page.target().createCDPSession();
            await client.send('Browser.setDownloadBehavior', {
              behavior: 'allow',
              downloadPath: downloadDir
            });

            await page.goto(dlUrl, { waitUntil: 'networkidle2', timeout: 60000 });

            // Wait for actual file download completion
            const downloadedFile = await waitForDownload(downloadDir, { timeoutMs: 60000 });
            if (downloadedFile) {
              const finalName = path.basename(downloadedFile);
              downloads.push({
                filename: finalName,
                path: downloadedFile,
                source: 'itch.io',
                url: link
              });
            }
          } catch (e) {
            console.warn(`Failed to download from ${dlUrl}:`, e.message);
          }
        }
      } catch (e) {
        console.warn(`Failed to process itch.io link ${link}:`, e.message);
      }
    }
  } catch (e) {
    console.warn('itch.io extraction error:', e.message);
  }
  return downloads;
}

/**
 * Extract audio from Freesound.org
 */
async function extractFreesound(page, query, max_results, downloadDir) {
  const downloads = [];
  try {
    // Freesound requires login for downloads, so we'll just collect metadata
    const sounds = await page.$$eval('.sample_player_small', els =>
      els.slice(0, max_results).map(el => ({
        title: el.querySelector('.sample_description')?.textContent?.trim() || '',
        url: el.querySelector('a')?.href || '',
        preview: el.querySelector('audio')?.src || ''
      }))
    );

    for (const sound of sounds) {
      downloads.push({
        filename: `${sound.title.replace(/[^a-zA-Z0-9]/g, '_')}.mp3`,
        path: null, // Would need login to download
        source: 'freesound',
        metadata: sound
      });
    }
  } catch (e) {
    console.warn('Freesound extraction error:', e.message);
  }
  return downloads;
}

/**
 * Extract music from Incompetech
 * Note: Incompetech offers CC-BY licensed music, we can download the MP3 files
 */
async function extractIncompetech(page, query, max_results, downloadDir) {
  const downloads = [];
  try {
    const links = await page.$$eval('a[href*="/music/royalty-free/"]', els =>
      els.slice(0, max_results).map(el => ({
        title: el.textContent?.trim() || '',
        url: el.href
      }))
    );

    for (const link of links) {
      try {
        // Navigate to the music page to find the actual download link
        await page.goto(link.url, { waitUntil: 'networkidle2', timeout: 30000 });
        await page.waitForTimeout(2000);

        // Find the actual MP3 download link
        const downloadLink = await page.$eval('a[href$=".mp3"]', el => el.href).catch(() => null);
        if (downloadLink) {
          try {
            const client = await page.target().createCDPSession();
            await client.send('Browser.setDownloadBehavior', {
              behavior: 'allow',
              downloadPath: downloadDir
            });

            const fileName = `${link.title.replace(/[^a-zA-Z0-9]/g, '_')}.mp3`;
            const filePath = path.join(downloadDir, fileName);

            await page.goto(downloadLink, { waitUntil: 'networkidle2', timeout: 60000 });
            const downloadedFile = await waitForDownload(downloadDir, { timeoutMs: 60000 });

            if (downloadedFile) {
              const finalName = path.basename(downloadedFile);
              const finalPath = path.join(downloadDir, finalName);
              if (downloadedFile !== finalPath) {
                fs.renameSync(downloadedFile, finalPath);
              }
              downloads.push({
                filename: finalName,
                path: finalPath,
                source: 'incompetech',
                metadata: { title: link.title, url: link.url }
              });
            }
          } catch (e) {
            console.warn(`Failed to download Incompetech ${link.url}:`, e.message);
          }
        }
      } catch (e) {
        console.warn(`Failed to process Incompetech link ${link.url}:`, e.message);
      }
    }
  } catch (e) {
    console.warn('Incompetech extraction error:', e.message);
  }
  return downloads;
}

/**
 * Generic extraction for unknown sources
 */
async function extractGeneric(page, query, max_results, downloadDir) {
  const downloads = [];
  try {
    // Find all links that might be downloads
    const links = await page.$$eval('a[href]', els =>
      els
        .map(el => el.href)
        .filter(h => h.match(/\.(zip|tar\.gz|png|jpg|mp3|ogg|wav|glb|gltf|fbx|obj|blend)$/i))
        .slice(0, max_results)
    );

    for (const link of links) {
      try {
        const fileName = link.split('/').pop() || `download_${Date.now()}`;
        const filePath = path.join(downloadDir, fileName);

        const client = await page.target().createCDPSession();
        await client.send('Browser.setDownloadBehavior', {
          behavior: 'allow',
          downloadPath: downloadDir
        });

        await page.goto(link, { waitUntil: 'networkidle2', timeout: 60000 });

        // Wait for actual file download completion
        const downloadedFile = await waitForDownload(downloadDir, { timeoutMs: 60000 });
        if (downloadedFile) {
          const finalName = path.basename(downloadedFile);
          downloads.push({
            filename: path.basename(downloadedFile),
            path: downloadedFile,
            source: 'generic',
            url: link
          });
          console.log(`[Generic] Downloaded: ${path.basename(downloadedFile)}`);
        }
      } catch (e) {
        console.warn(`Failed to download ${link}:`, e.message);
      }
    }
  } catch (e) {
    console.warn('Generic extraction error:', e.message);
  }
  return downloads;
}

/**
 * Luma Genie 3D — Prosper 3.25
 * Primary: Luma REST API (LUMA_API_KEY required).
 * Fallback: Puppeteer browser automation (original v3.2 behaviour).
 *
 * @param {object} page     - Puppeteer page (used only for fallback)
 * @param {string} prompt   - Generation prompt
 * @param {object} [opts]
 * @param {Function} [opts.onProgress] - SSE-style callback(event, data)
 */
async function generateLuma3D(page, prompt, opts = {}) {
  const { onProgress } = opts;
  const LUMA_API_KEY = process.env.LUMA_API_KEY || '';

  // ── Primary: Luma REST API ──────────────────────────────────────────────
  if (LUMA_API_KEY) {
    console.log(`[Luma3D-API] Generating 3D for: "${prompt}"`);
    try {
      const https = require('https');
      const https2 = require('http');

      const startResp = await fetch('https://api.lumalabs.ai/dream-machine/v1/generations/3d', {
        method:  'POST',
        headers: {
          'Authorization': `Bearer ${LUMA_API_KEY}`,
          'Content-Type':  'application/json',
        },
        body: JSON.stringify({ prompt }),
      });
      if (!startResp.ok) throw new Error(`Luma API ${startResp.status}: ${await startResp.text()}`);
      const startData  = await startResp.json();
      const genId      = startData.id || startData.generation_id;
      if (!genId) throw new Error('No generation_id returned from Luma 3D API');

      console.log(`[Luma3D-API] generation_id=${genId} — polling ...`);
      if (onProgress) onProgress('generation_started', { generation_id: genId, type: '3d' });

      const POLL_INTERVAL = 3000;
      const POLL_TIMEOUT  = 300000;
      const deadline      = Date.now() + POLL_TIMEOUT;

      while (Date.now() < deadline) {
        await new Promise(r => setTimeout(r, POLL_INTERVAL));
        const pollResp = await fetch(
          `https://api.lumalabs.ai/dream-machine/v1/generations/${genId}`,
          { headers: { 'Authorization': `Bearer ${LUMA_API_KEY}` } }
        );
        if (!pollResp.ok) throw new Error(`Poll ${pollResp.status}`);
        const data  = await pollResp.json();
        const state = (data.state || data.status || '').toLowerCase();

        if (onProgress) onProgress('progress', { generation_id: genId, state, type: '3d' });
        console.log(`[Luma3D-API] state=${state}`);

        if (state === 'completed') {
          const assets   = data.assets || {};
          const modelUrl = assets.model_3d || assets.glb || data.model_url || '';
          return {
            status:        'COMPLETED',
            engine:        'Luma-API',
            generation_id: genId,
            model_url:     modelUrl,
            prompt,
          };
        }
        if (state === 'failed') {
          const reason = data.failure_reason || data.error || 'unknown';
          throw new Error(`Luma 3D generation failed: ${reason}`);
        }
      }
      throw new Error(`Luma 3D timed out after ${POLL_TIMEOUT / 1000}s`);

    } catch (apiErr) {
      console.warn(`[Luma3D-API] Failed (${apiErr.message}); falling back to Puppeteer.`);
    }
  }

  // ── Fallback: Puppeteer browser automation ─────────────────────────────
  console.log(`[Luma3D-Puppeteer] Generating 3D for: "${prompt}"`);
  const taskDir = makeTaskDownloadDir();
  await setPageDownloadDir(page, taskDir);

  await page.goto('https://lumalabs.ai/genie?view=create', { waitUntil: 'networkidle2' });
  await page.waitForSelector('textarea[placeholder*="Describe"]');
  await page.type('textarea', prompt, { delay: 50 });
  await page.keyboard.press('Enter');

  console.log('Waiting for 3D previews to generate...');
  await page.waitForSelector('button[aria-label*="Download"]', { timeout: 120000 });
  const downloadButton = await page.$('button[aria-label*="Download"]');
  await downloadButton.click();

  const file = await waitForDownload(taskDir, { timeoutMs: 60000 });
  return {
    status:    file ? 'DOWNLOADED' : 'NO_FILE',
    engine:    'Luma-Puppeteer',
    file_path: file,
    prompt,
  };
}

// ── Stealth Mode ───────────────────────────────────────────
puppeteer.use(StealthPlugin());
puppeteer.use(AnonPlugin({ makeWindows: true }));

const app    = express();
const PORT   = process.env.PORT || 3001;
const SECRET = process.env.PROSPER_SECRET_KEY || '';

if (!SECRET || SECRET === 'CHANGE_ME_IN_ENV') {
  console.error('FATAL: PROSPER_SECRET_KEY is unset or default. Refusing to boot.');
  process.exit(1);
}

const SESSIONS_DIR  = process.env.AGENT_SESSIONS_DIR  || '/home/prosper/Desktop/Prosper/artifacts/prosper-backend/agent/sessions';
const DOWNLOADS_DIR = process.env.AGENT_DOWNLOADS_DIR || '/home/prosper/Desktop/Prosper/artifacts/prosper-backend/agent/downloads';
[SESSIONS_DIR, DOWNLOADS_DIR].forEach(d => fs.mkdirSync(d, { recursive: true }));

app.use(express.json({ limit: '100mb' }));
app.use(cors());

// ── Auth Middleware ────────────────────────────────────────
const requireSecret = (req, res, next) => {
  if (req.path === '/health') return next();
  const secret = req.headers['x-prosper-secret'];
  if (!safeEqual(secret || '', SECRET)) {
    return res.status(401).json({ error: 'Unauthorized. Invalid X-Prosper-Secret.' });
  }
  next();
};
app.use(requireSecret);

// ══════════════════════════════════════════════════════════
// BROWSER POOL
// ══════════════════════════════════════════════════════════
let browser = null;
let _pageOpenCount = 0;
const MAX_PAGES_BEFORE_RESTART = 50;

// IMPORTANT: --disable-web-security and --disable-features=IsolateOrigins,...
// were REMOVED. Leaving them on means any malicious page the agent visits via
// /scrape, /browse, /screenshot, or /sequence can read responses from any
// other origin in the same browser session — including any stored auth.
const LAUNCH_ARGS = [
  '--no-sandbox',
  '--disable-setuid-sandbox',
  '--disable-dev-shm-usage',
  '--disable-accelerated-2d-canvas',
  '--no-first-run',
  '--no-zygote',
  '--disable-gpu', '--js-flags=--max-old-space-size=256',
  '--window-size=1280,900', '--disable-features=TranslateUI',
];

// Async mutex: serialise concurrent getBrowser() calls so we never spawn two browsers.
let _browserLock = Promise.resolve();
async function getBrowser(proxy = null) {
  // Default to a proxy from env if the caller didn't specify one. This lets
  // every existing getBrowser() call site route through a residential/
  // datacenter-rotating proxy automatically — needed because hosts like
  // Hugging Face Spaces run on shared infrastructure with well-known IP
  // ranges that some sites block outright, regardless of how well-behaved
  // the crawler itself is (robots.txt respect, rate limiting, real UA).
  // Set PROSPER_PROXY_URL to e.g. "http://user:pass@proxy-host:port".
  if (!proxy && process.env.PROSPER_PROXY_URL) {
    proxy = process.env.PROSPER_PROXY_URL;
  }
  let release;
  const next = new Promise(r => (release = r));
  const prev = _browserLock;
  _browserLock = next;
  await prev;
  try {
    if (!browser || !browser.isConnected()) {
      const args = [...LAUNCH_ARGS];
      if (proxy) args.push(`--proxy-server=${proxy}`);
      browser = await puppeteer.launch({
        headless: 'new',
        executablePath: process.env.PUPPETEER_EXECUTABLE_PATH || undefined,
        args,
      });
      console.log('Stealth browser launched');
    }
    _pageOpenCount++;
    if (_pageOpenCount > MAX_PAGES_BEFORE_RESTART) {
      console.log('⚠️  Browser restarted to reclaim memory');
      await browser.close();
      browser = null;
      _pageOpenCount = 0;
    }
    return browser;
  } finally {
    release();
  }
}

async function newPage(b, cookieFile = null) {
  const page = await b.newPage();
  await page.setViewport({ width: 1280, height: 900 });
  await page.setDefaultTimeout(30000);
  await page.setDefaultNavigationTimeout(30000);

  // Load saved cookies if session file exists
  if (cookieFile) {
    const safe = safeSessionName(cookieFile);
    if (!safe) {
      throw new Error(`Invalid session name: ${cookieFile}. Allowed: [a-zA-Z0-9_-]{1,64}`);
    }
    const cookiePath = path.join(SESSIONS_DIR, `${safe}.json`);
    if (fs.existsSync(cookiePath)) {
      const cookies = JSON.parse(fs.readFileSync(cookiePath, 'utf8'));
      await page.setCookie(...cookies);
      console.log(`Loaded session: ${safe}`);
    }
  }
  return page;
}

async function saveCookies(page, cookieFile) {
  const safe = safeSessionName(cookieFile);
  if (!safe) {
    throw new Error(`Invalid session name: ${cookieFile}. Allowed: [a-zA-Z0-9_-]{1,64}`);
  }
  const cookies   = await page.cookies();
  const cookiePath = path.join(SESSIONS_DIR, `${safe}.json`);
  fs.writeFileSync(cookiePath, JSON.stringify(cookies, null, 2));
  console.log(`Session saved: ${safe}`);
}

async function humanDelay(min = 500, max = 1500) {
  const ms = Math.floor(Math.random() * (max - min) + min);
  await new Promise(r => setTimeout(r, ms));
}

// ══════════════════════════════════════════════════════════
// 1. SCRAPE — Full recursive deep scraper (ProsperScraper)
// ══════════════════════════════════════════════════════════
app.post('/scrape', async (req, res) => {
  const {
    query,
    depth        = 'Standard',   // Standard | Deep | Recursive
    max_sources  = 10,
    proxies      = [],
  } = req.body;

  if (!query) return res.status(400).json({ error: 'query is required' });

  const b = await getBrowser();

  try {
    const scraper = new ProsperScraper(b, {
      maxSourcesRoot: max_sources,
      proxies,
    });
    const output = await scraper.deepScrape(query, depth);
    res.json({ ...output, status: 'SCRAPED' });
  } catch (err) {
    console.error('Scrape error:', err.message);
    res.status(500).json({ error: err.message });
  }
});

// ══════════════════════════════════════════════════════════
// 1b. SCRAPE/STREAM — SSE streaming version of /scrape
// Sources are pushed to the client as they are scraped rather than
// waiting for all sources to finish. The final "done" event carries
// the full scored output identical to /scrape.
//
// Usage (EventSource / curl):
//   curl -N -X POST /scrape/stream \
//     -H "X-Prosper-Secret: $KEY" \
//     -H "Content-Type: application/json" \
//     -d '{"query":"...", "depth":"Deep"}'
//
// Events emitted:
//   data: {"event":"start",   "data":{...}}
//   data: {"event":"links_found", "data":{...}}
//   data: {"event":"source",  "data":{source object}}
//   data: {"event":"subtopics","data":{...}}
//   data: {"event":"adaptive_skip","data":{...}}
//   data: {"event":"done",    "data":{full output}}
//   data: {"event":"error",   "data":{"message":"..."}}
// ══════════════════════════════════════════════════════════
app.post('/scrape/stream', async (req, res) => {
  const {
    query,
    depth       = 'Standard',
    max_sources = 10,
    proxies     = [],
  } = req.body;

  if (!query) return res.status(400).json({ error: 'query is required' });

  // Set SSE headers
  res.setHeader('Content-Type',  'text/event-stream');
  res.setHeader('Cache-Control', 'no-cache');
  res.setHeader('Connection',    'keep-alive');
  res.setHeader('X-Accel-Buffering', 'no');
  res.flushHeaders();

  const send = (event, data) => {
    res.write(`data: ${JSON.stringify({ event, data })}\n\n`);
  };

  const b = await getBrowser();
  try {
    const scraper = new ProsperScraper(b, { maxSourcesRoot: max_sources, proxies });
    scraper.onStream(send);
    await scraper.deepScrape(query, depth);
  } catch (err) {
    send('error', { message: err.message });
  } finally {
    res.end();
  }
});

// ══════════════════════════════════════════════════════════
// 1c. CRAWL — Real BFS web crawler
// Accepts either an explicit `seeds: [url, ...]` list, or a `query`
// (which is dispatched to the search engines first to seed the queue).
// Honours robots.txt, per-host throttle, depth + page caps.
// Output shape matches /scrape so the orchestrator can hand it to the
// same synthesis pipeline.
// ══════════════════════════════════════════════════════════
app.post('/crawl', async (req, res) => {
  const {
    seeds              = [],
    query              = null,
    max_depth          = CRAWLER_DEFAULTS.maxDepth,
    max_pages          = CRAWLER_DEFAULTS.maxPages,
    per_host_delay_ms  = CRAWLER_DEFAULTS.perHostDelayMs,
    page_timeout_ms    = CRAWLER_DEFAULTS.pageTimeoutMs,
    total_timeout_ms   = CRAWLER_DEFAULTS.totalTimeoutMs,
    same_origin        = CRAWLER_DEFAULTS.sameOrigin,
    respect_robots     = CRAWLER_DEFAULTS.respectRobots,
    user_agent         = CRAWLER_DEFAULTS.userAgent,
    seed_search_limit  = 8,
  } = req.body || {};

  if ((!Array.isArray(seeds) || seeds.length === 0) && !query) {
    return res.status(400).json({ error: 'either `seeds` (array of URLs) or `query` is required' });
  }

  // Light input validation — depth/pages ceilings so a misconfigured
  // caller can't ask for a million-page crawl.
  const safeMaxDepth = Math.min(Math.max(parseInt(max_depth, 10) || 0, 0), 5);
  const safeMaxPages = Math.min(Math.max(parseInt(max_pages, 10) || 1, 1), 500);
  const safeDelay    = Math.min(Math.max(parseInt(per_host_delay_ms, 10) || 1500, 250), 60000);
  const safeTotalMs  = Math.min(Math.max(parseInt(total_timeout_ms, 10) || 300000, 5000), 1800000); // ≤30 min

  const b = await getBrowser();

  // If only a query was given, do a quick multi-engine search to seed the BFS.
  let seedList = Array.isArray(seeds) ? seeds.slice() : [];
  if (query) {
    try {
      const seeder = new ProsperScraper(b, { maxSourcesRoot: seed_search_limit });
      const links  = await seeder.multiSearch(query, seed_search_limit);
      for (const l of links) seedList.push(l.url);
    } catch (e) {
      console.error('Seed search failed:', e.message);
    }
  }

  if (!seedList.length) {
    return res.status(502).json({ error: 'no seed URLs (search engines returned nothing)' });
  }

  try {
    const crawler = new ProsperCrawler(b, {
      maxDepth:        safeMaxDepth,
      maxPages:        safeMaxPages,
      perHostDelayMs:  safeDelay,
      pageTimeoutMs:   parseInt(page_timeout_ms, 10) || CRAWLER_DEFAULTS.pageTimeoutMs,
      totalTimeoutMs:  safeTotalMs,
      sameOrigin:      !!same_origin,
      respectRobots:   !!respect_robots,
      userAgent:       String(user_agent || CRAWLER_DEFAULTS.userAgent).slice(0, 200),
    });
    const out = await crawler.crawl(seedList);
    res.json({ ...out, query, status: 'CRAWLED' });
  } catch (err) {
    console.error('Crawl error:', err.message);
    res.status(500).json({ error: err.message });
  }
});

// ══════════════════════════════════════════════════════════
// 2. BROWSE — Visit URL + extract full content
// ══════════════════════════════════════════════════════════
app.post('/browse', async (req, res) => {
  const { url, session = null, wait_for = null } = req.body;
  if (!url) return res.status(400).json({ error: 'url is required' });

  const b    = await getBrowser();
  const page = await newPage(b, session);
  try {
    await page.goto(url, { waitUntil: 'domcontentloaded' });
    if (wait_for) await page.waitForSelector(wait_for, { timeout: 10000 }).catch(() => {});

    // JS-hydrated docs (Docusaurus/React/etc.): the DOM shell is in place at
    // domcontentloaded, but innerText is still ~empty. Wait for 2 consecutive
    // content samples >= 200 chars (or up to 8s) before extracting.
    for (let i = 0; i < 8; i++) {
      const snapshot = await page.evaluate(() => (document.body.innerText || '').replace(/\s+/g, ' ').trim().length).catch(() => 0);
      if (snapshot >= 200) break;
      await new Promise(r => setTimeout(r, 1000));
    }

    const result = await page.evaluate(() => {
      ['script','style'].forEach(t => document.querySelectorAll(t).forEach(e => e.remove()));
      return {
        title: document.title,
        url: window.location.href,
        content: document.body.innerText.replace(/\s+/g, ' ').trim().slice(0, 10000),
        links: Array.from(document.querySelectorAll('a[href]'))
          .slice(0, 30)
          .map(a => ({ text: a.innerText.trim(), href: a.href })),
      };
    });

    if (session) await saveCookies(page, session);
    res.json({ ...result, status: 'OK' });
  } catch (e) {
    res.status(500).json({ error: e.message });
  } finally {
    await page.close();
  }
});

// ══════════════════════════════════════════════════════════
// 3. SCREENSHOT — Full page PNG (base64)
// ══════════════════════════════════════════════════════════
app.post('/screenshot', async (req, res) => {
  const { url, full_page = true, format = 'png' } = req.body;
  if (!url) return res.status(400).json({ error: 'url is required' });

  const b    = await getBrowser();
  const page = await newPage(b);
  try {
    await page.goto(url, { waitUntil: 'networkidle2', timeout: 30000 });
    const screenshot = await page.screenshot({ fullPage: full_page, encoding: 'base64', type: format });
    res.json({ url, screenshot_base64: screenshot, format, status: 'OK' });
  } catch (e) {
    res.status(500).json({ error: e.message });
  } finally {
    await page.close();
  }
});

// ══════════════════════════════════════════════════════════
// 4. PDF — Generate PDF of any page
// ══════════════════════════════════════════════════════════
app.post('/pdf', async (req, res) => {
  const { url, filename = 'output.pdf' } = req.body;
  if (!url) return res.status(400).json({ error: 'url is required' });

  const b    = await getBrowser();
  const page = await newPage(b);
  try {
    await page.goto(url, { waitUntil: 'networkidle2' });
    const outPath = path.join(DOWNLOADS_DIR, filename);
    await page.pdf({ path: outPath, format: 'A4', printBackground: true });
    const pdfBase64 = fs.readFileSync(outPath).toString('base64');
    res.json({ url, filename, path: outPath, pdf_base64: pdfBase64, status: 'OK' });
  } catch (e) {
    res.status(500).json({ error: e.message });
  } finally {
    await page.close();
  }
});

// ══════════════════════════════════════════════════════════
// 5. INTERACT — Click, type, select, hover, scroll
// ══════════════════════════════════════════════════════════
app.post('/interact', async (req, res) => {
  const { url, action, selector, value, session = null } = req.body;
  if (!url || !action) return res.status(400).json({ error: 'url and action required' });

  const b    = await getBrowser();
  const page = await newPage(b, session);
  try {
    await page.goto(url, { waitUntil: 'domcontentloaded' });
    await page.waitForSelector(selector, { timeout: 10000 });

    switch (action) {
      case 'click':
        await page.click(selector);
        break;
      case 'type':
        await page.click(selector, { clickCount: 3 });
        await page.type(selector, value, { delay: 40 + Math.random() * 30 });
        break;
      case 'select':
        await page.select(selector, value);
        break;
      case 'hover':
        await page.hover(selector);
        break;
      case 'scroll':
        await page.evaluate(sel => {
          document.querySelector(sel)?.scrollIntoView({ behavior: 'smooth' });
        }, selector);
        break;
      case 'clear':
        await page.$eval(selector, el => el.value = '');
        break;
      default:
        return res.status(400).json({ error: `Unknown action: ${action}` });
    }

    await humanDelay(300, 800);
    if (session) await saveCookies(page, session);

    const currentUrl = page.url();
    res.json({ action, selector, url: currentUrl, status: 'DONE' });
  } catch (e) {
    res.status(500).json({ error: e.message });
  } finally {
    await page.close();
  }
});

/**
 * Luma Dream Machine Video Generation — Prosper 3.25
 * Primary: Luma REST API (LUMA_API_KEY required).
 * Fallback: Puppeteer browser automation (original v3.2 behaviour).
 *
 * BUG FIX (3.25): style is now embedded into the prompt string instead of
 * being appended as `--style <value>`. The Dream Machine textarea does NOT
 * support `--style` flags; they were silently ignored in v3.2.
 *
 * @param {object} page     - Puppeteer page (used only for fallback)
 * @param {string} prompt   - Generation prompt
 * @param {string} [style]  - Style hint embedded in prompt (e.g. "cinematic")
 * @param {object} [opts]
 * @param {Function} [opts.onProgress] - SSE-style callback(event, data)
 */
async function generateLumaVideo(page, prompt, style = 'cinematic', opts = {}) {
  const { onProgress } = opts;
  const LUMA_API_KEY    = process.env.LUMA_API_KEY || '';
  const LUMA_VID_MODEL  = process.env.LUMA_VIDEO_MODEL || 'ray-2';

  // Style is embedded into the prompt — NOT as a --style flag (bug fix)
  const effectivePrompt = style ? `${prompt}, ${style} style` : prompt;

  // ── Primary: Luma REST API ──────────────────────────────────────────────
  if (LUMA_API_KEY) {
    console.log(`[LumaVideo-API] Generating video for: "${effectivePrompt}"`);
    try {
      const startResp = await fetch('https://api.lumalabs.ai/dream-machine/v1/generations', {
        method:  'POST',
        headers: {
          'Authorization': `Bearer ${LUMA_API_KEY}`,
          'Content-Type':  'application/json',
        },
        body: JSON.stringify({
          prompt:       effectivePrompt,
          model:        LUMA_VID_MODEL,
          aspect_ratio: '16:9',
        }),
      });
      if (!startResp.ok) throw new Error(`Luma API ${startResp.status}: ${await startResp.text()}`);
      const startData = await startResp.json();
      const genId     = startData.id || startData.generation_id;
      if (!genId) throw new Error('No generation_id returned from Luma Video API');

      console.log(`[LumaVideo-API] generation_id=${genId} — polling ...`);
      if (onProgress) onProgress('generation_started', { generation_id: genId, type: 'video' });

      const POLL_INTERVAL = 3000;
      const POLL_TIMEOUT  = 300000;
      const deadline      = Date.now() + POLL_TIMEOUT;

      while (Date.now() < deadline) {
        await new Promise(r => setTimeout(r, POLL_INTERVAL));
        const pollResp = await fetch(
          `https://api.lumalabs.ai/dream-machine/v1/generations/${genId}`,
          { headers: { 'Authorization': `Bearer ${LUMA_API_KEY}` } }
        );
        if (!pollResp.ok) throw new Error(`Poll ${pollResp.status}`);
        const data  = await pollResp.json();
        const state = (data.state || data.status || '').toLowerCase();

        if (onProgress) onProgress('progress', { generation_id: genId, state, type: 'video' });
        console.log(`[LumaVideo-API] state=${state}`);

        if (state === 'completed') {
          const assets    = data.assets || {};
          const videoUrl  = assets.video || data.video_url || '';
          const thumbUrl  = assets.image || data.thumbnail_url || '';
          return {
            status:        'VIDEO_GENERATED',
            engine:        'Luma-API',
            generation_id: genId,
            video_url:     videoUrl,
            thumbnail_url: thumbUrl,
            prompt:        effectivePrompt,
            model:         data.model || LUMA_VID_MODEL,
          };
        }
        if (state === 'failed') {
          const reason = data.failure_reason || data.error || 'unknown';
          throw new Error(`Luma video generation failed: ${reason}`);
        }
      }
      throw new Error(`Luma video timed out after ${POLL_TIMEOUT / 1000}s`);

    } catch (apiErr) {
      console.warn(`[LumaVideo-API] Failed (${apiErr.message}); falling back to Puppeteer.`);
    }
  }

  // ── Fallback: Puppeteer browser automation ─────────────────────────────
  // BUG FIX: use effectivePrompt (style embedded) instead of `--style` flag
  console.log(`[LumaVideo-Puppeteer] Generating video for: "${effectivePrompt}"`);
  const taskDir = makeTaskDownloadDir();
  await setPageDownloadDir(page, taskDir);

  await page.goto('https://lumalabs.ai/dream-machine/creations', { waitUntil: 'networkidle2' });
  await page.waitForSelector('textarea[placeholder*="Describe"]');
  await page.type('textarea', effectivePrompt, { delay: 30 });
  await page.keyboard.press('Enter');

  console.log('Waiting for AI video to render...');
  await page.waitForSelector('button[aria-label*="Download"]', { timeout: 300000 });
  const downloadButton = await page.$('button[aria-label*="Download"]');
  await downloadButton.click();

  const file = await waitForDownload(taskDir, { timeoutMs: 120000 });
  return {
    status:    file ? 'VIDEO_GENERATED' : 'NO_FILE',
    engine:    'Luma-Puppeteer',
    file_path: file,
    prompt:    effectivePrompt,
  };
}

// ══════════════════════════════════════════════════════════
// 6. ACT — High-level action automation (Luma, etc.)
//
// 3.25 upgrade:
//   - luma_genie and video_gen now use SSE for live progress events.
//     If the client sends Accept: text/event-stream the route streams
//     progress updates while the generation is running, then emits a
//     final "result" event and closes. Falls back to plain JSON if not
//     SSE (e.g. from the orchestrator Python side).
//   - Luma functions now receive an onProgress callback for polling updates.
// ══════════════════════════════════════════════════════════
app.post('/act', async (req, res) => {
  const { action, prompt, style, session = null } = req.body;
  if (!action) return res.status(400).json({ error: 'action is required' });

  // Detect whether the caller wants SSE streaming
  const wantsSSE = (req.headers['accept'] || '').includes('text/event-stream');

  if (wantsSSE) {
    res.setHeader('Content-Type',      'text/event-stream');
    res.setHeader('Cache-Control',     'no-cache');
    res.setHeader('Connection',        'keep-alive');
    res.setHeader('X-Accel-Buffering', 'no');
    res.flushHeaders();
  }

  const sendSSE = (event, data) => {
    if (wantsSSE) {
      res.write(`data: ${JSON.stringify({ event, data })}\n\n`);
    }
  };

  const onProgress = (event, data) => sendSSE(event, data);

  const b    = await getBrowser();
  const page = await newPage(b, session);

  try {
    switch (action) {
      case 'luma_genie': {
        const lumaResult = await generateLuma3D(page, prompt, { onProgress });
        if (wantsSSE) {
          sendSSE('result', lumaResult);
          return res.end();
        }
        return res.json(lumaResult);
      }

      case 'video_gen': {
        const videoResult = await generateLumaVideo(page, prompt, style || 'cinematic', { onProgress });
        if (wantsSSE) {
          sendSSE('result', videoResult);
          return res.end();
        }
        return res.json(videoResult);
      }

      case 'whatsapp_send': {
        const { phone, message } = req.body;
        if (!waClient || waStatus !== 'CONNECTED') {
          if (wantsSSE) { sendSSE('error', { message: 'WhatsApp not connected.' }); return res.end(); }
          return res.status(503).json({ error: 'WhatsApp not connected.' });
        }
        const chatId = phone.replace(/[^0-9]/g, '') + '@c.us';
        await waClient.sendMessage(chatId, message);
        const result = { status: 'SENT', phone };
        if (wantsSSE) { sendSSE('result', result); return res.end(); }
        return res.json(result);
      }

      case 'asset_search_and_download': {
        const { source, url, query, asset_type, license_filter, max_results, download_dir, allowed_licenses } = req.body;
        if (wantsSSE) sendSSE('progress', { stage: 'navigating', source, query });

        try {
          await page.goto(url, { waitUntil: 'networkidle2', timeout: 60000 });
          await page.waitForTimeout(2000);

          if (wantsSSE) sendSSE('progress', { stage: 'searching', source, query });

          // Wait for content to load
          await page.waitForTimeout(3000);

          // Extract download links based on source
          let downloads = [];
          if (source === 'opengameart') {
            downloads = await extractOpenGameArt(page, query, max_results || 5, download_dir);
          } else if (source === 'kenney') {
            downloads = await extractKenney(page, query, max_results || 5, download_dir);
          } else if (source === 'itch_free') {
            downloads = await extractItchFree(page, query, max_results || 5, download_dir);
          } else if (source === 'freesound') {
            downloads = await extractFreesound(page, query, max_results || 5, download_dir);
          } else if (source === 'incompetech') {
            downloads = await extractIncompetech(page, query, max_results || 5, download_dir);
          } else {
            // Generic extraction
            downloads = await extractGeneric(page, query, max_results || 5, download_dir);
          }

          if (wantsSSE) sendSSE('progress', { stage: 'complete', count: downloads.length });

          const result = { success: true, downloaded_files: downloads, source, query };
          if (wantsSSE) { sendSSE('result', result); return res.end(); }
          return res.json(result);
        } catch (e) {
          if (wantsSSE) { sendSSE('error', { message: e.message }); return res.end(); }
          return res.status(500).json({ error: e.message, success: false });
        }
      }

      default:
        if (wantsSSE) { sendSSE('error', { message: `Unknown action: ${action}` }); return res.end(); }
        return res.status(400).json({ error: `Unknown high-level action: ${action}` });
    }
  } catch (e) {
    if (wantsSSE) { sendSSE('error', { message: e.message }); return res.end(); }
    res.status(500).json({ error: e.message });
  } finally {
    await page.close();
  }
});

// ══════════════════════════════════════════════════════════
// 7. SEQUENCE — Multi-step automation pipeline
// ══════════════════════════════════════════════════════════
app.post('/sequence', async (req, res) => {
  const { steps = [], session = null, proxy = null } = req.body;
  if (!steps.length) return res.status(400).json({ error: 'steps array required' });

  const b       = await getBrowser(proxy);
  const page    = await newPage(b, session);
  const results = [];
  let lastExtracted = {};

  try {
    for (const step of steps) {
      try {
        switch (step.action) {

          case 'goto':
            await page.goto(step.url, { waitUntil: 'domcontentloaded' });
            results.push({ step: 'goto', url: step.url, status: 'OK' });
            break;

          case 'wait_for':
            await page.waitForSelector(step.selector, { timeout: step.timeout || 10000 });
            results.push({ step: 'wait_for', selector: step.selector, status: 'OK' });
            break;

          case 'click':
            await page.waitForSelector(step.selector, { timeout: 8000 });
            await page.click(step.selector);
            await humanDelay(300, 700);
            results.push({ step: 'click', selector: step.selector, status: 'OK' });
            break;

          case 'type':
            await page.waitForSelector(step.selector, { timeout: 8000 });
            await page.click(step.selector, { clickCount: 3 });
            await page.type(step.selector, step.value, { delay: 45 });
            results.push({ step: 'type', selector: step.selector, status: 'OK' });
            break;

          case 'select':
            await page.select(step.selector, step.value);
            results.push({ step: 'select', selector: step.selector, value: step.value, status: 'OK' });
            break;

          case 'extract':
            const text = await page.$eval(step.selector, el => el.innerText || el.value || el.src || '').catch(() => '');
            lastExtracted[step.key || step.selector] = text;
            results.push({ step: 'extract', selector: step.selector, value: text, status: 'OK' });
            break;

          case 'extract_all':
            const texts = await page.$$eval(step.selector, els => els.map(e => e.innerText.trim()));
            lastExtracted[step.key || step.selector] = texts;
            results.push({ step: 'extract_all', selector: step.selector, count: texts.length, values: texts, status: 'OK' });
            break;

          case 'screenshot':
            const ss = await page.screenshot({ encoding: 'base64', type: 'png' });
            results.push({ step: 'screenshot', screenshot_base64: ss, status: 'OK' });
            break;

          case 'wait':
            await humanDelay(step.ms || 1000, (step.ms || 1000) + 500);
            results.push({ step: 'wait', ms: step.ms, status: 'OK' });
            break;

          case 'scroll_down':
            await page.evaluate(() => window.scrollBy(0, window.innerHeight));
            results.push({ step: 'scroll_down', status: 'OK' });
            break;

          case 'upload_file':
            const input = await page.$(step.selector);
            await input.uploadFile(step.filepath);
            results.push({ step: 'upload_file', filepath: step.filepath, status: 'OK' });
            break;

          case 'press_key':
            await page.keyboard.press(step.key || 'Enter');
            results.push({ step: 'press_key', key: step.key, status: 'OK' });
            break;

          default:
            results.push({ step: step.action, error: 'Unknown action', status: 'SKIPPED' });
        }
      } catch (e) {
        results.push({ step: step.action, error: e.message, status: 'FAILED' });
        if (step.abort_on_fail) break;
      }
    }

    if (session) await saveCookies(page, session);

    res.json({
      steps_total: steps.length,
      steps_ok: results.filter(r => r.status === 'OK').length,
      extracted: lastExtracted,
      results,
      final_url: page.url(),
      status: 'SEQUENCE_COMPLETE',
    });
  } finally {
    await page.close();
  }
});

// ══════════════════════════════════════════════════════════
// 7. SESSION MANAGEMENT
// ══════════════════════════════════════════════════════════
app.get('/sessions', (req, res) => {
  const sessions = fs.readdirSync(SESSIONS_DIR)
    .filter(f => f.endsWith('.json'))
    .map(f => ({
      name: f.replace('.json', ''),
      size: fs.statSync(path.join(SESSIONS_DIR, f)).size,
      modified: fs.statSync(path.join(SESSIONS_DIR, f)).mtime,
    }));
  res.json({ count: sessions.length, sessions });
});

app.delete('/sessions/:name', (req, res) => {
  const safe = safeSessionName(req.params.name);
  if (!safe) {
    return res.status(400).json({ error: 'Invalid session name. Allowed: [a-zA-Z0-9_-]{1,64}' });
  }
  const p = path.join(SESSIONS_DIR, `${safe}.json`);
  if (fs.existsSync(p)) {
    fs.unlinkSync(p);
    res.json({ deleted: safe, status: 'OK' });
  } else {
    res.status(404).json({ error: 'Session not found' });
  }
});

// ══════════════════════════════════════════════════════════
// 8. SOCIAL MEDIA — Post/read (sequence-based)
// ══════════════════════════════════════════════════════════
app.post('/social/post', async (req, res) => {
  /**
   * Generic social media post.
   * Uses saved sessions for auth — must log in manually first via /sequence with session save.
   * Supported: twitter | reddit | linkedin (extend as needed)
   */
  const { platform, content, session, image_path = null } = req.body;
  if (!platform || !content || !session)
    return res.status(400).json({ error: 'platform, content, session required' });

  const PLATFORM_STEPS = {
    twitter: [
      { action: 'goto',      url: 'https://x.com/compose/tweet' },
      { action: 'wait_for',  selector: '[data-testid="tweetTextarea_0"]' },
      { action: 'click',     selector: '[data-testid="tweetTextarea_0"]' },
      { action: 'type',      selector: '[data-testid="tweetTextarea_0"]', value: content },
      { action: 'wait',      ms: 500 },
      { action: 'click',     selector: '[data-testid="tweetButtonInline"]' },
      { action: 'wait',      ms: 2000 },
    ],
    reddit: [
      { action: 'goto',      url: 'https://www.reddit.com/submit?type=text' },
      { action: 'wait_for',  selector: '[placeholder="Title"]' },
      { action: 'type',      selector: '[placeholder="Title"]', value: content.split('\n')[0] },
      { action: 'type',      selector: '.public-DraftEditor-content', value: content },
      { action: 'click',     selector: 'button[type="submit"]' },
      { action: 'wait',      ms: 2000 },
    ],
    linkedin: [
      { action: 'goto',      url: 'https://www.linkedin.com/feed/' },
      { action: 'click',     selector: '.share-box-feed-entry__trigger' },
      { action: 'wait_for',  selector: '.ql-editor' },
      { action: 'type',      selector: '.ql-editor', value: content },
      { action: 'wait',      ms: 500 },
      { action: 'click',     selector: '.share-actions__primary-action' },
      { action: 'wait',      ms: 2000 },
    ],
  };

  const steps = PLATFORM_STEPS[platform.toLowerCase()];
  if (!steps) return res.status(400).json({ error: `Unsupported platform: ${platform}. Use twitter, reddit, linkedin` });

  const b    = await getBrowser();
  const page = await newPage(b, session);
  const results = [];

  try {
    for (const step of steps) {
      try {
        if (step.action === 'goto')     { await page.goto(step.url, { waitUntil: 'domcontentloaded' }); }
        else if (step.action === 'wait_for') { await page.waitForSelector(step.selector, { timeout: 12000 }); }
        else if (step.action === 'click')    { await page.click(step.selector); }
        else if (step.action === 'type')     { await page.type(step.selector, step.value, { delay: 40 }); }
        else if (step.action === 'wait')     { await humanDelay(step.ms, step.ms + 500); }
        results.push({ step: step.action, status: 'OK' });
      } catch (e) {
        results.push({ step: step.action, error: e.message, status: 'FAILED' });
      }
    }
    await saveCookies(page, session);
    res.json({ platform, status: 'POSTED', results });
  } catch (e) {
    res.status(500).json({ error: e.message });
  } finally {
    await page.close();
  }
});

// ══════════════════════════════════════════════════════════
// 9. WHATSAPP — whatsapp-web.js
// ══════════════════════════════════════════════════════════
let waClient = null;
let waStatus = 'DISCONNECTED';
let waQR     = null;

function initWhatsApp() {
  if (waClient) {
    try { waClient.destroy(); } catch(_) {}
  }

  waClient = new Client({
    authStrategy: new LocalAuth({ dataPath: '/app/whatsapp-session' }),
    puppeteer: {
      headless: true,
      executablePath: process.env.PUPPETEER_EXECUTABLE_PATH || undefined,
      args: LAUNCH_ARGS,
    },
  });

  waClient.on('qr', (qr) => {
    waQR    = qr;
    waStatus = 'AWAITING_QR_SCAN';
    console.log('\n📱 WhatsApp QR Code (scan with dedicated phone):');
    qrcode.generate(qr, { small: true });
  });

  waClient.on('authenticated', () => {
    console.log('🔐 WhatsApp authenticated');
    waStatus = 'AUTHENTICATED';
  });

  waClient.on('ready', () => {
    waStatus = 'CONNECTED';
    waQR     = null;
    console.log('✅ WhatsApp ready!');
  });

  waClient.on('disconnected', (reason) => {
    waStatus = 'DISCONNECTED';
    console.log('❌ WhatsApp disconnected:', reason);
  });

  waClient.initialize().catch(e => {
    console.error('WhatsApp init error:', e.message);
    waStatus = 'ERROR';
  });
}

if (process.env.WHATSAPP_ENABLED === 'true') {
  console.log('📱 Initializing WhatsApp...');
  initWhatsApp();
}

// WhatsApp: Status + QR
app.get('/whatsapp/status', (req, res) => {
  res.json({ status: waStatus, has_qr: !!waQR, qr: waQR });
});

// WhatsApp: Manual init
app.post('/whatsapp/init', (req, res) => {
  if (waStatus === 'CONNECTED') return res.json({ status: 'ALREADY_CONNECTED' });
  initWhatsApp();
  res.json({ status: 'INITIALIZING', message: 'Poll GET /whatsapp/status for QR code.' });
});

// WhatsApp: Send message (1:1)
app.post('/whatsapp/send', async (req, res) => {
  const { phone, message } = req.body;
  if (!phone || !message) return res.status(400).json({ error: 'phone and message required' });
  if (!waClient || waStatus !== 'CONNECTED')
    return res.status(503).json({ error: 'WhatsApp not connected. Check /whatsapp/status.' });

  try {
    const chatId = phone.replace(/[^0-9]/g, '') + '@c.us';
    await waClient.sendMessage(chatId, message);
    res.json({ status: 'SENT', phone, preview: message.slice(0, 80) });
  } catch (e) {
    res.status(500).json({ error: e.message });
  }
});

// WhatsApp: Send to group
app.post('/whatsapp/send_group', async (req, res) => {
  const { group_id, message } = req.body;
  if (!group_id || !message) return res.status(400).json({ error: 'group_id and message required' });
  if (!waClient || waStatus !== 'CONNECTED')
    return res.status(503).json({ error: 'WhatsApp not connected.' });

  try {
    await waClient.sendMessage(group_id, message);
    res.json({ status: 'SENT', group_id, preview: message.slice(0, 80) });
  } catch (e) {
    res.status(500).json({ error: e.message });
  }
});

// WhatsApp: Send media (image, doc, audio)
app.post('/whatsapp/send_media', async (req, res) => {
  const { phone, filepath, caption = '', mimetype = null } = req.body;
  if (!phone || !filepath) return res.status(400).json({ error: 'phone and filepath required' });
  if (!waClient || waStatus !== 'CONNECTED')
    return res.status(503).json({ error: 'WhatsApp not connected.' });

  try {
    const chatId = phone.replace(/[^0-9]/g, '') + '@c.us';
    const media  = MessageMedia.fromFilePath(filepath);
    if (mimetype) media.mimetype = mimetype;
    await waClient.sendMessage(chatId, media, { caption });
    res.json({ status: 'MEDIA_SENT', phone, filepath, caption });
  } catch (e) {
    res.status(500).json({ error: e.message });
  }
});

// WhatsApp: Bulk send (same message to multiple numbers)
app.post('/whatsapp/bulk_send', async (req, res) => {
  const { phones, message, delay_ms = 2000 } = req.body;
  if (!phones?.length || !message) return res.status(400).json({ error: 'phones (array) and message required' });
  if (!waClient || waStatus !== 'CONNECTED')
    return res.status(503).json({ error: 'WhatsApp not connected.' });

  const results = [];
  for (const phone of phones) {
    try {
      const chatId = phone.replace(/[^0-9]/g, '') + '@c.us';
      await waClient.sendMessage(chatId, message);
      results.push({ phone, status: 'SENT' });
    } catch (e) {
      results.push({ phone, status: 'FAILED', error: e.message });
    }
    await new Promise(r => setTimeout(r, delay_ms)); // Rate limiting
  }
  res.json({ total: phones.length, results, status: 'BULK_COMPLETE' });
});

// WhatsApp: Read messages from a contact
app.post('/whatsapp/messages', async (req, res) => {
  const { phone, limit = 20 } = req.body;
  if (!waClient || waStatus !== 'CONNECTED')
    return res.status(503).json({ error: 'WhatsApp not connected.' });

  try {
    if (phone) {
      const chatId = phone.replace(/[^0-9]/g, '') + '@c.us';
      const chat   = await waClient.getChatById(chatId);
      const msgs   = await chat.fetchMessages({ limit });
      const messages = msgs.map(m => ({
        id: m.id._serialized,
        from: m.from,
        body: m.body,
        type: m.type,
        timestamp: new Date(m.timestamp * 1000).toISOString(),
        fromMe: m.fromMe,
        hasMedia: m.hasMedia,
      }));
      res.json({ phone, count: messages.length, messages, status: 'OK' });
    } else {
      // Return all recent chats overview
      const chats = await waClient.getChats();
      const overview = chats.slice(0, 20).map(c => ({
        id: c.id._serialized,
        name: c.name,
        isGroup: c.isGroup,
        unread: c.unreadCount,
        last_message: c.lastMessage?.body?.slice(0, 100) || '',
        timestamp: c.lastMessage?.timestamp
          ? new Date(c.lastMessage.timestamp * 1000).toISOString() : null,
      }));
      res.json({ chats_count: overview.length, chats: overview, status: 'OK' });
    }
  } catch (e) {
    res.status(500).json({ error: e.message });
  }
});

// WhatsApp: List groups
app.get('/whatsapp/groups', async (req, res) => {
  if (!waClient || waStatus !== 'CONNECTED')
    return res.status(503).json({ error: 'WhatsApp not connected.' });
  try {
    const chats  = await waClient.getChats();
    const groups = chats
      .filter(c => c.isGroup)
      .map(g => ({ id: g.id._serialized, name: g.name, participants: g.participants?.length || 0 }));
    res.json({ count: groups.length, groups });
  } catch (e) {
    res.status(500).json({ error: e.message });
  }
});

// WhatsApp: Get contacts
app.get('/whatsapp/contacts', async (req, res) => {
  if (!waClient || waStatus !== 'CONNECTED')
    return res.status(503).json({ error: 'WhatsApp not connected.' });
  try {
    const contacts = await waClient.getContacts();
    const filtered = contacts
      .filter(c => c.name && c.number)
      .map(c => ({ name: c.name, number: c.number, isMyContact: c.isMyContact }));
    res.json({ count: filtered.length, contacts: filtered });
  } catch (e) {
    res.status(500).json({ error: e.message });
  }
});

// ══════════════════════════════════════════════════════════
// 10. PHASE 5: ADVANCED CRAWL & EXTRACTION (3.0)
// ══════════════════════════════════════════════════════════

/**
 * Rotate randomised user-agent + extra anti-detection headers.
 * Called internally before any scrape/crawl operation.
 */
const _UA_POOL = [
  'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
  'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36',
  'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
  'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0',
  'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:124.0) Gecko/20100101 Firefox/124.0',
];
function _randomUA() {
  return _UA_POOL[Math.floor(Math.random() * _UA_POOL.length)];
}
async function _applyAntiDetection(page) {
  const ua = _randomUA();
  await page.setUserAgent(ua);
  await page.setExtraHTTPHeaders({
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept-Encoding': 'gzip, deflate, br',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
    'Upgrade-Insecure-Requests': '1',
    'Sec-Ch-Ua': '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"',
    'Sec-Ch-Ua-Mobile': '?0',
    'Sec-Ch-Ua-Platform': '"Windows"',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'none',
    'Sec-Fetch-User': '?1',
  });
  // Hide navigator.webdriver
  await page.evaluateOnNewDocument(() => {
    Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
    window.chrome = { runtime: {} };
    Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
    Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
  });
}

// POST /crawl/smart — LLM-guided extraction
// Navigates to a URL, extracts structured data using a natural language schema.
app.post('/crawl/smart', async (req, res) => {
  const { url, schema, session = null, js_wait_ms = 2000, proxy = null } = req.body;
  if (!url || !schema)
    return res.status(400).json({ error: 'url and schema required' });

  let page;
  try {
    const launchOpts = { headless: 'new', args: ['--no-sandbox', '--disable-setuid-sandbox'] };
    if (proxy) launchOpts.args.push(`--proxy-server=${proxy}`);
    if (!browser || !browser.isConnected()) {
      browser = await puppeteer.launch(launchOpts);
    }
    page = await browser.newPage();
    await _applyAntiDetection(page);

    if (session) {
      const safe = safeSessionName(session);
      if (safe) {
        const sp = path.join(SESSIONS_DIR, `${safe}.json`);
        if (fs.existsSync(sp)) {
          const cookies = JSON.parse(fs.readFileSync(sp, 'utf8'));
          await page.setCookie(...cookies);
        }
      }
    }

    await page.goto(url, { waitUntil: 'networkidle2', timeout: 45000 });
    await new Promise(r => setTimeout(r, js_wait_ms));

    const html = await page.content();
    const text = await page.evaluate(() => document.body.innerText.slice(0, 8000));

    // Build extraction prompt for LLM
    const extractionPrompt = `Extract the following fields from this web page content.
Schema: ${JSON.stringify(schema)}
Page URL: ${url}
Page text (truncated to 8000 chars):
${text}

Return a JSON object matching the schema. If a field cannot be found, use null.
Return ONLY valid JSON, no prose.`;

    // Forward to orchestrator for LLM extraction
    const orchUrl = process.env.ORCHESTRATOR_URL || 'http://orchestrator:8000';
    const secret  = process.env.PROSPER_SECRET_KEY || '';
    let extracted = {};
    try {
      const orchRes = await fetch(`${orchUrl}/think`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Prosper-Secret': secret },
        body: JSON.stringify({ goal: extractionPrompt, mode: 'research' }),
      });
      if (orchRes.ok) {
        const orchJson = await orchRes.json();
        const raw = orchJson.plan || orchJson.response || orchJson.output || '';
        const start = raw.indexOf('{');
        const end   = raw.lastIndexOf('}');
        if (start !== -1 && end > start) {
          extracted = JSON.parse(raw.slice(start, end + 1));
        }
      }
    } catch (e) {
      extracted = { _error: `LLM extraction failed: ${e.message}`, _raw_text: text.slice(0, 500) };
    }

    res.json({ url, extracted, html_length: html.length, status: 'OK' });
  } catch (e) {
    res.status(500).json({ error: e.message });
  } finally {
    if (page) await page.close().catch(() => {});
  }
});

// POST /crawl/intercept — intercept XHR/fetch responses during page load
app.post('/crawl/intercept', async (req, res) => {
  const { url, intercept_pattern, timeout_ms = 15000 } = req.body;
  if (!url || !intercept_pattern)
    return res.status(400).json({ error: 'url and intercept_pattern required' });

  let page;
  try {
    if (!browser || !browser.isConnected()) {
      browser = await puppeteer.launch({ headless: 'new', args: ['--no-sandbox'] });
    }
    page = await browser.newPage();
    await _applyAntiDetection(page);
    await page.setRequestInterception(true);

    const captured = [];
    page.on('request', req => req.continue());
    page.on('response', async response => {
      try {
        const rUrl = response.url();
        if (rUrl.includes(intercept_pattern)) {
          const body = await response.text().catch(() => '');
          captured.push({ url: rUrl, status: response.status(), body: body.slice(0, 5000) });
        }
      } catch (_) {}
    });

    await page.goto(url, { waitUntil: 'networkidle2', timeout: timeout_ms });
    await new Promise(r => setTimeout(r, 2000));

    res.json({ url, captured, count: captured.length, status: 'OK' });
  } catch (e) {
    res.status(500).json({ error: e.message });
  } finally {
    if (page) await page.close().catch(() => {});
  }
});

// POST /crawl/multi — crawl multiple pages concurrently with anti-detection
app.post('/crawl/multi', async (req, res) => {
  const { urls, extract_selector = null, concurrency = 3 } = req.body;
  if (!Array.isArray(urls) || !urls.length)
    return res.status(400).json({ error: 'urls (array) required' });

  if (!browser || !browser.isConnected()) {
    browser = await puppeteer.launch({ headless: 'new', args: ['--no-sandbox', '--disable-setuid-sandbox'] });
  }

  const crawlOne = async (url) => {
    let page;
    try {
      page = await browser.newPage();
      await _applyAntiDetection(page);
      await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });
      await new Promise(r => setTimeout(r, 1000));
      const result = { url, status: 'ok' };
      if (extract_selector) {
        result.text = await page.$$eval(extract_selector, els => els.map(e => e.innerText).join('\n')).catch(() => '');
      } else {
        result.text = await page.evaluate(() => document.body.innerText.slice(0, 3000));
      }
      return result;
    } catch (e) {
      return { url, status: 'error', error: e.message };
    } finally {
      if (page) await page.close().catch(() => {});
    }
  };

  const results = [];
  const pool = urls.slice();
  const workers = Array.from({ length: Math.min(concurrency, pool.length) }, async () => {
    while (pool.length) {
      const url = pool.shift();
      results.push(await crawlOne(url));
    }
  });
  await Promise.all(workers);

  res.json({ count: results.length, results, status: 'OK' });
});

// POST /crawl/scroll — infinite-scroll page extraction
app.post('/crawl/scroll', async (req, res) => {
  const { url, max_scrolls = 10, scroll_delay_ms = 1200, selector = null } = req.body;
  if (!url) return res.status(400).json({ error: 'url required' });

  let page;
  try {
    if (!browser || !browser.isConnected()) {
      browser = await puppeteer.launch({ headless: 'new', args: ['--no-sandbox'] });
    }
    page = await browser.newPage();
    await _applyAntiDetection(page);
    await page.goto(url, { waitUntil: 'networkidle2', timeout: 30000 });

    const allText = [];
    let lastHeight = 0;
    for (let i = 0; i < max_scrolls; i++) {
      const chunk = selector
        ? await page.$$eval(selector, els => els.map(e => e.innerText).join('\n')).catch(() => '')
        : await page.evaluate(() => document.body.innerText.slice(0, 10000));
      allText.push(chunk);
      await page.evaluate(() => window.scrollBy(0, window.innerHeight));
      await new Promise(r => setTimeout(r, scroll_delay_ms));
      const newHeight = await page.evaluate(() => document.body.scrollHeight);
      if (newHeight === lastHeight) break;
      lastHeight = newHeight;
    }
    const unique = [...new Set(allText.join('\n').split('\n'))].join('\n');
    res.json({ url, scrolls: allText.length, text_length: unique.length, text: unique.slice(0, 15000), status: 'OK' });
  } catch (e) {
    res.status(500).json({ error: e.message });
  } finally {
    if (page) await page.close().catch(() => {});
  }
});

// POST /crawl/sitemap — crawl all URLs from a sitemap.xml
app.post('/crawl/sitemap', async (req, res) => {
  const { sitemap_url, max_pages = 50, extract_selector = 'p, h1, h2' } = req.body;
  if (!sitemap_url) return res.status(400).json({ error: 'sitemap_url required' });

  try {
    const r = await fetch(sitemap_url);
    if (!r.ok) return res.status(502).json({ error: `Sitemap fetch failed: ${r.status}` });
    const xml = await r.text();
    const urls = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => m[1]).slice(0, max_pages);
    if (!urls.length) return res.json({ count: 0, pages: [], status: 'NO_URLS' });

    if (!browser || !browser.isConnected()) {
      browser = await puppeteer.launch({ headless: 'new', args: ['--no-sandbox'] });
    }
    const pages = [];
    for (const url of urls) {
      let pg;
      try {
        pg = await browser.newPage();
        await _applyAntiDetection(pg);
        await pg.goto(url, { waitUntil: 'domcontentloaded', timeout: 20000 });
        const text = await pg.$$eval(extract_selector, els => els.map(e => e.innerText).join(' ')).catch(() => '');
        pages.push({ url, text: text.slice(0, 2000), status: 'ok' });
      } catch (e) {
        pages.push({ url, status: 'error', error: e.message });
      } finally {
        if (pg) await pg.close().catch(() => {});
      }
    }
    res.json({ sitemap_url, count: pages.length, pages, status: 'OK' });
  } catch (e) {
    res.status(500).json({ error: e.message });
  }
});

// ══════════════════════════════════════════════════════════
// 11. PUTER.JS SIDECAR — merged inline (was puter-sidecar.js)
//
// Exposes an OpenAI-compatible REST interface backed by puter.com AI.
// No separate process or port 3099 needed — all served here on PORT.
//
// Model routing:
//   deepseek-v4     → deepseek-chat      (plan / think)
//   gpt-5-nano      → gpt-4o-mini        (code / default)
//   gpt-5.4-nano    → gpt-4o             (build / conductor stitch)
//   claude-4-sonnet → claude-sonnet-4-5  (heavy analysis)
//   gemini-2-flash  → gemini-2.0-flash   (vision)
//   *               → gpt-4o-mini        (fallback)
// ══════════════════════════════════════════════════════════
const https = require('https');

const PUTER_API_BASE = process.env.PUTER_API_BASE || 'https://api.puter.com';
const PUTER_TOKEN = process.env.PUTER_AUTH_TOKEN || process.env.PUTER_API_KEY || '';

const MODEL_MAP = {
  'deepseek-v4':       'deepseek/deepseek-chat',
  'deepseek-chat':     'deepseek/deepseek-chat',
  'gpt-5-nano':        'openai/gpt-4o-mini',
  'gpt-5.4-nano':      'openai/gpt-4o',
  'gpt-4o':            'openai/gpt-4o',
  'gpt-4o-mini':       'openai/gpt-4o-mini',
  'claude-4-sonnet':   'anthropic/claude-sonnet-4-5',
  'claude-sonnet-4':   'anthropic/claude-sonnet-4-5',
  'claude-sonnet-4-5': 'anthropic/claude-sonnet-4-5',
  'gemini-2-flash':    'google/gemini-2.0-flash',
  'gemini-2.0-flash':  'google/gemini-2.0-flash',
};
const PUTER_DEFAULT_MODEL = 'openai/gpt-4o-mini';

function _puterRequest(body) {
  return new Promise((resolve, reject) => {
    const payload = JSON.stringify(body);
    const url = new URL('/drivers/call', PUTER_API_BASE);
    const lib  = url.protocol === 'https:' ? https : require('http');
    const req  = lib.request({
      hostname: url.hostname,
      port:     url.port || (url.protocol === 'https:' ? 443 : 80),
      path:     '/drivers/call',
      method:   'POST',
      headers: {
        'Content-Type':   'application/json',
        'Content-Length': Buffer.byteLength(payload),
        ...(PUTER_TOKEN ? { 'Authorization': `Bearer ${PUTER_TOKEN}` } : {}),
      },
    }, (res) => {
      let data = '';
      res.on('data', c => { data += c; });
      res.on('end', () => {
        try { resolve(JSON.parse(data)); }
        catch (e) { reject(e); }
      });
    });
    req.on('error', reject);
    req.write(payload);
    req.end();
  });
}

async function puterChat({ model, messages, temperature = 0.7, max_tokens = 4096 }) {
  const puterModel = MODEL_MAP[model] || PUTER_DEFAULT_MODEL;
  const driver =
    puterModel.startsWith('gemini')   ? 'google-ai'  :
    puterModel.startsWith('claude')   ? 'claude'     :
    puterModel.startsWith('deepseek') ? 'deepseek'   : 'openai';

  const parsed = await _puterRequest({
    interface: 'puter-chat-completion',
    driver,
    test_mode: false,
    call: {
      method: 'complete',
      args:   { messages, model: puterModel, temperature, max_tokens },
    },
  });

  if (!parsed.success) {
    throw new Error(`puter error: ${JSON.stringify(parsed.error || parsed)}`);
  }
  const result  = parsed.result;
  const content = result?.message?.content ||
                  result?.choices?.[0]?.message?.content ||
                  result?.text || '';
  return {
    content,
    model:  puterModel,
    usage:  result?.usage || { prompt_tokens: 0, completion_tokens: 0, total_tokens: 0 },
  };
}

async function puterImage({ prompt, n = 1, size = '1024x1024' }) {
  const parsed = await _puterRequest({
    interface: 'puter-image-generation',
    driver:    'openai-image-gen',
    test_mode: false,
    call: {
      method: 'generate',
      args:   { prompt, n, size },
    },
  });
  if (!parsed.success) {
    throw new Error(`puter image error: ${JSON.stringify(parsed.error || parsed)}`);
  }
  return { data: parsed.result?.data || [] };
}

// POST /v1/chat/completions — OpenAI-compatible
app.post('/v1/chat/completions', async (req, res) => {
  const { model = 'gpt-5-nano', messages = [], temperature, max_tokens, stream } = req.body;
  if (!Array.isArray(messages) || !messages.length) {
    return res.status(400).json({ error: { message: 'messages array required' } });
  }
  try {
    const result = await puterChat({ model, messages, temperature, max_tokens });
    return res.json({
      id:      `chatcmpl-puter-${Date.now()}`,
      object:  'chat.completion',
      created: Math.floor(Date.now() / 1000),
      model:   result.model,
      choices: [{
        index:         0,
        message:       { role: 'assistant', content: result.content },
        finish_reason: 'stop',
      }],
      usage: result.usage,
    });
  } catch (err) {
    console.error('[puter] chat error:', err.message);
    return res.status(502).json({
      error: { message: err.message, type: 'upstream_error', code: 'puter_unavailable' },
    });
  }
});

// POST /v1/images/generations — OpenAI-compatible
app.post('/v1/images/generations', async (req, res) => {
  const { prompt, n = 1, size = '1024x1024' } = req.body;
  if (!prompt) return res.status(400).json({ error: { message: 'prompt required' } });
  try {
    const result = await puterImage({ prompt, n, size });
    return res.json({ created: Math.floor(Date.now() / 1000), data: result.data });
  } catch (err) {
    console.error('[puter] image error:', err.message);
    return res.status(502).json({ error: { message: err.message, type: 'upstream_error' } });
  }
});

// GET /v1/models — list available puter virtual model names
app.get('/v1/models', (req, res) => {
  return res.json({
    object: 'list',
    data: Object.keys(MODEL_MAP).map(id => ({ id, object: 'model', owned_by: 'puter' })),
  });
});

// ══════════════════════════════════════════════════════════
// 12. HEALTH
// ══════════════════════════════════════════════════════════
app.get('/health', (req, res) => {
  const sessions = fs.existsSync(SESSIONS_DIR)
    ? fs.readdirSync(SESSIONS_DIR).filter(f => f.endsWith('.json')).length : 0;

  res.json({
    status: 'online',
    service: 'Prosper Agent v3',
    browser_connected: !!(browser?.isConnected?.()),
    whatsapp: { status: waStatus, has_qr: !!waQR },
    sessions_saved: sessions,
    downloads_dir: DOWNLOADS_DIR,
  });
});

// ── Start ──────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════
// 13. GAME SESSION ROUTES — Prosper 3.3
// ══════════════════════════════════════════════════════════
registerGameRoutes(app, requireSecret, (proxy, extraArgs) => {
  // Return shared browser (or launch fresh with game args)
  if (extraArgs && extraArgs.length) {
    return puppeteer.launch({ headless: true, args: extraArgs });
  }
  return getBrowser(proxy);
});

app.listen(PORT, () => {
  console.log(`\n🤖 Prosper Agent Service v3.3 running on port ${PORT}`);
  console.log(`   Stealth mode: ✅`);
  console.log(`   Session persistence: ✅`);
  console.log(`   WhatsApp: ${process.env.WHATSAPP_ENABLED === 'true' ? '✅ Initializing...' : '⏸️  Set WHATSAPP_ENABLED=true to enable'}`);
});

process.on('SIGTERM', async () => {
  console.log('\nShutting down agent...');
  if (browser) await browser.close().catch(() => {});
  if (waClient) await waClient.destroy().catch(() => {});
  process.exit(0);
});
