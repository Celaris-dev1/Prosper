import { chromium } from 'playwright';
import { logger } from '../logger.js';
import { applyStealth, attachResourceBlocking, contextOptions, pickProxy } from './stealth.js';
const MAX_PAGES_PER_CONTEXT = 25;
/**
 * Pooled Playwright browser with context recycling:
 * - contexts are recycled after MAX_PAGES_PER_CONTEXT pages
 * - each new context gets stealth patches + resource blocking + UA/proxy rotation
 */
export class BrowserPool {
    browser = null;
    launching = null;
    contextPages = new Map();
    closed = false;
    async ensureBrowser() {
        if (this.browser?.isConnected())
            return this.browser;
        if (this.launching)
            return this.launching;
        const launchArgs = [
            '--no-sandbox',
            '--disable-dev-shm-usage',
            '--disable-blink-features=AutomationControlled',
        ];
        // Prefer bundled chromium; fall back to system Chrome/Chromium when the
        // playwright-managed browser build isn't present for this version.
        const launchStrategies = [
            () => chromium.launch({ headless: true, args: launchArgs }),
            () => chromium.launch({ headless: true, args: launchArgs, channel: 'chrome' }),
            () => chromium.launch({
                headless: true,
                args: launchArgs,
                executablePath: '/usr/bin/google-chrome',
            }),
            () => chromium.launch({
                headless: true,
                args: launchArgs,
                executablePath: '/usr/bin/chromium-browser',
            }),
        ];
        this.launching = (async () => {
            let lastErr;
            for (const strategy of launchStrategies) {
                try {
                    const b = await strategy();
                    this.browser = b;
                    logger.info('browser launched');
                    return b;
                }
                catch (err) {
                    lastErr = err;
                }
            }
            throw lastErr instanceof Error ? lastErr : new Error(String(lastErr));
        })().catch((err) => {
            this.launching = null;
            throw err;
        });
        return this.launching;
    }
    /**
     * Acquire a fresh page from a (possibly new) context.
     * Caller MUST call `release(page)`.
     */
    async acquirePage() {
        const browser = await this.ensureBrowser();
        // recycle exhausted contexts
        for (const [ctx, count] of this.contextPages) {
            if (count >= MAX_PAGES_PER_CONTEXT) {
                await ctx.close().catch(() => { });
                this.contextPages.delete(ctx);
            }
        }
        let context = [...this.contextPages.keys()][0];
        let pageCount = context ? (this.contextPages.get(context) ?? 0) : 0;
        if (!context || pageCount >= MAX_PAGES_PER_CONTEXT) {
            context = await browser.newContext(contextOptions({ proxy: pickProxy() }));
            pageCount = 0;
            this.contextPages.set(context, 0);
        }
        const page = await context.newPage();
        await applyStealth(page);
        await attachResourceBlocking(page);
        this.contextPages.set(context, pageCount + 1);
        return { page, context };
    }
    async release(page) {
        await page.close().catch(() => { });
    }
    async close() {
        if (this.closed)
            return;
        this.closed = true;
        for (const ctx of this.contextPages.keys()) {
            await ctx.close().catch(() => { });
        }
        this.contextPages.clear();
        if (this.browser) {
            await this.browser.close().catch(() => { });
            this.browser = null;
        }
        logger.info('browser pool closed');
    }
}
