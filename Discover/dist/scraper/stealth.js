import fs from 'node:fs';
import { config } from '../config.js';
import { logger } from '../logger.js';
const RESOURCE_BLOCK_TYPES = new Set(['image', 'media', 'font']);
const BLOCK_URL_PATTERNS = [
    /google-analytics\.com/i,
    /googletagmanager\.com/i,
    /doubleclick\.net/i,
    /facebook\.net/i,
    /hotjar\.com/i,
    /segment\.io/i,
    /sentry\.io/i,
];
export function loadUserAgents() {
    try {
        const raw = fs.readFileSync(config.userAgentPoolPath, 'utf-8');
        const uas = raw
            .split('\n')
            .map((s) => s.trim())
            .filter(Boolean);
        return uas.length > 0 ? uas : DEFAULT_UAs;
    }
    catch {
        return DEFAULT_UAs;
    }
}
const DEFAULT_UAs = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
];
export function randomUserAgent() {
    const pool = loadUserAgents();
    return pool[Math.floor(Math.random() * pool.length)];
}
export function pickProxy() {
    if (config.proxies.length === 0)
        return undefined;
    return config.proxies[Math.floor(Math.random() * config.proxies.length)];
}
/** Apply anti-detection patches to a context/page pair. */
export async function applyStealth(page) {
    await page.addInitScript(() => {
        // navigator.webdriver
        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
        // plugins: emulate a couple of chrome plugins
        Object.defineProperty(navigator, 'plugins', {
            get: () => {
                const arr = [
                    {
                        name: 'Chrome PDF Plugin',
                        filename: 'internal-pdf-viewer',
                        description: 'Portable Document Format',
                    },
                    {
                        name: 'Chrome PDF Viewer',
                        filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai',
                        description: '',
                    },
                    { name: 'Native Client', filename: 'internal-nacl-plugin', description: '' },
                ];
                const withApi = Object.assign(arr, {
                    item(i) {
                        return arr[i];
                    },
                    namedItem(name) {
                        return arr.find((p) => p.name === name);
                    },
                });
                return withApi;
            },
        });
        // chrome object deepening (csi + loadTimes are probed by bot detectors)
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const chromeObj = window.chrome ?? {};
        chromeObj.runtime = chromeObj.runtime ?? { connect: () => { }, sendMessage: () => { } };
        chromeObj.csi =
            chromeObj.csi ??
                (() => ({ startE: Date.now(), onloadT: Date.now(), pageT: Math.random() * 4000 }));
        chromeObj.loadTimes =
            chromeObj.loadTimes ??
                (() => ({
                    requestTime: Date.now() / 1000,
                    startLoadTime: Date.now() / 1000,
                    commitLoadTime: Date.now() / 1000,
                    finishDocumentLoadTime: Date.now() / 1000,
                    finishLoadTime: Date.now() / 1000,
                    firstPaintTime: Date.now() / 1000,
                    firstPaintAfterLoadTime: 0,
                    navigationType: 'Other',
                    wasFetchedViaSpdy: false,
                    wasNpnNegotiated: true,
                    npnNegotiatedProtocol: 'h2',
                    wasAlternateProtocolAvailable: false,
                    connectionInfo: 'h2',
                }));
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        window.chrome = chromeObj;
        // languages + platform consistency
        Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
        Object.defineProperty(navigator, 'platform', { get: () => 'Win32' });
        // hardware fingerprint jitter
        const cores = [4, 8, 12, 16][Math.floor(Math.random() * 4)];
        Object.defineProperty(navigator, 'hardwareConcurrency', { get: () => cores });
        Object.defineProperty(navigator, 'deviceMemory', {
            get: () => [4, 8, 16][Math.floor(Math.random() * 3)],
        });
        // WebGL vendor/renderer spoofing (headless SwiftShader is a dead giveaway)
        const spoofWebGLProto = (proto) => {
            if (!proto)
                return;
            const p = proto;
            const orig = p.getParameter;
            p.getParameter = function (param) {
                if (param === 37445)
                    return 'Google Inc. (NVIDIA)'; // UNMASKED_VENDOR_WEBGL
                if (param === 37446)
                    return 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)'; // UNMASKED_RENDERER_WEBGL
                if (param === 7936)
                    return 'Google Inc. '; // VENDOR
                if (param === 7937)
                    return 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060)'; // RENDERER
                return orig.call(this, param);
            };
        };
        spoofWebGLProto(WebGLRenderingContext?.prototype);
        spoofWebGLProto(WebGL2RenderingContext?.prototype);
        // AudioContext fingerprint noise
        const AudioCtx = window.AudioContext ??
            window.webkitAudioContext;
        if (AudioCtx) {
            const origGetChannelData = AudioBuffer.prototype.getChannelData;
            AudioBuffer.prototype.getChannelData = function (channel) {
                const data = origGetChannelData.call(this, channel);
                for (let i = 0; i < data.length; i += 500) {
                    data[i] += Math.random() * 1e-7;
                }
                return data;
            };
        }
        // canvas noise
        const origToDataURL = HTMLCanvasElement.prototype.toDataURL;
        HTMLCanvasElement.prototype.toDataURL = function (...args) {
            const ctx = this.getContext('2d');
            if (ctx) {
                const shift = {
                    r: Math.floor(Math.random() * 3),
                    g: Math.floor(Math.random() * 3),
                    b: Math.floor(Math.random() * 3),
                };
                const data = ctx.getImageData(0, 0, Math.min(this.width, 4), Math.min(this.height, 4));
                for (let i = 0; i < data.data.length; i += 4) {
                    data.data[i] = Math.min(255, data.data[i] + shift['r']);
                    data.data[i + 1] = Math.min(255, data.data[i + 1] + shift['g']);
                    data.data[i + 2] = Math.min(255, data.data[i + 2] + shift['b']);
                }
                ctx.putImageData(data, 0, 0);
            }
            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            return origToDataURL.apply(this, args);
        };
        // iframe contentWindow consistency (contentDocument edge probe)
        const origHTMLIFrameElement = Object.getOwnPropertyDescriptor(HTMLIFrameElement.prototype, 'contentWindow');
        if (origHTMLIFrameElement?.get) {
            Object.defineProperty(HTMLIFrameElement.prototype, 'contentWindow', {
                get: function () {
                    const frame = origHTMLIFrameElement.get.call(this);
                    if (frame) {
                        try {
                            void frame.length;
                        }
                        catch {
                            /* cross-origin */
                        }
                    }
                    return frame;
                },
            });
        }
        // permissions query consistency
        const origQuery = window.navigator.permissions?.query;
        if (origQuery) {
            window.navigator.permissions.query = (parameters) => {
                if (parameters.name === 'notifications') {
                    return Promise.resolve({ state: Notification.permission });
                }
                return origQuery.call(window.navigator.permissions, parameters);
            };
        }
    });
}
/** Attach request interception that blocks heavy/analytics resources. */
export async function attachResourceBlocking(page) {
    await page.route('**/*', (route) => {
        const req = route.request();
        if (RESOURCE_BLOCK_TYPES.has(req.resourceType()))
            return route.abort();
        const url = req.url();
        if (BLOCK_URL_PATTERNS.some((re) => re.test(url)))
            return route.abort();
        return route.continue();
    });
}
export function contextOptions(opts = {}) {
    return {
        userAgent: opts.userAgent ?? randomUserAgent(),
        viewport: {
            width: 1280 + Math.floor(Math.random() * 320),
            height: 720 + Math.floor(Math.random() * 280),
        },
        locale: 'en-US',
        timezoneId: 'America/New_York',
        extraHTTPHeaders: {
            'Accept-Language': 'en-US,en;q=0.9',
        },
    };
}
export function logStealthSetup() {
    logger.debug('stealth patches ready');
}
