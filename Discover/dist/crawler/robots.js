import { domainOf } from '../utils/url.js';
import { logger } from '../logger.js';
const CACHE_TTL_MS = 60 * 60 * 1000; // 1h
const cache = new Map();
const pending = new Map();
function matchRule(path, rule) {
    if (rule === '')
        return false;
    // robots.txt patterns: * wildcard, $ end-anchor
    const parts = rule.split('*').map((s) => s.replace(/\$$/, '$'));
    let idx = 0;
    for (let i = 0; i < parts.length; i++) {
        const part = parts[i];
        if (part === '')
            continue;
        const isLast = i === parts.length - 1;
        const endAnchored = isLast && rule.endsWith('$');
        const target = endAnchored ? part.slice(0, -1) : part;
        const found = path.indexOf(target, idx);
        if (found === -1)
            return false;
        idx = found + target.length;
        if (endAnchored && idx !== path.length)
            return false;
    }
    return true;
}
function parseRobots(body) {
    const rules = { disallow: [], allow: [], crawlDelayMs: null, fetchedAt: Date.now() };
    let appliesToUs = false;
    let sawStarGroup = false;
    for (const rawLine of body.split('\n')) {
        const line = rawLine.replace(/#.*$/, '').trim();
        if (!line)
            continue;
        const m = line.match(/^([a-zA-Z-]+)\s*:\s*(.*)$/);
        if (!m)
            continue;
        const key = m[1].toLowerCase();
        const value = m[2].trim();
        if (key === 'user-agent') {
            appliesToUs = value === '*' || /discovery/i.test(value);
            if (value === '*')
                sawStarGroup = true;
            continue;
        }
        if (!appliesToUs)
            continue;
        if (key === 'disallow' && value)
            rules.disallow.push(value);
        else if (key === 'allow' && value)
            rules.allow.push(value);
        else if (key === 'crawl-delay') {
            const s = Number(value);
            if (Number.isFinite(s))
                rules.crawlDelayMs = Math.min(s * 1000, 30000);
        }
    }
    void sawStarGroup;
    return rules;
}
async function fetchRobots(origin, timeoutMs) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
        const res = await fetch(`${origin}/robots.txt`, {
            signal: controller.signal,
            headers: { 'User-Agent': 'discovery-research-bot/0.1' },
            redirect: 'follow',
        });
        if (!res.ok)
            return null; // 404/401/5xx → unconstrained per RFC 9309
        const text = await res.text();
        return parseRobots(text);
    }
    catch {
        return null;
    }
    finally {
        clearTimeout(timer);
    }
}
export async function getRobots(origin, timeoutMs = 8000) {
    const cached = cache.get(origin);
    if (cached && Date.now() - cached.fetchedAt < CACHE_TTL_MS)
        return cached;
    if (cache.has(origin) && cached === null)
        return null; // negative cache
    let p = pending.get(origin);
    if (!p) {
        p = fetchRobots(origin, timeoutMs).then((r) => {
            cache.set(origin, r);
            pending.delete(origin);
            return r;
        });
        pending.set(origin, p);
    }
    return p;
}
/**
 * RFC 9309 evaluation: longest-match wins between Allow and Disallow.
 * Returns null when allowed, or the matched disallow rule when blocked.
 */
export async function robotsCheck(url, respectRobots) {
    if (!respectRobots)
        return { allowed: true };
    let u;
    try {
        u = new URL(url);
    }
    catch {
        return { allowed: false, rule: 'invalid-url' };
    }
    const rules = await getRobots(u.origin).catch(() => null);
    if (!rules || (rules.disallow.length === 0 && rules.allow.length === 0))
        return { allowed: true };
    if (rules.disallow.includes('/') && !rules.allow.some((r) => matchRule(u.pathname, r))) {
        return { allowed: false, rule: '/' };
    }
    const path = u.pathname + u.search;
    let bestLen = -1;
    let bestAllows = false;
    let bestRule = '';
    for (const r of [
        ...rules.allow.map((x) => ({ x, a: true })),
        ...rules.disallow.map((x) => ({ x, a: false })),
    ]) {
        if (matchRule(path, r.x)) {
            const len = r.x.replace(/\*.*$/, '').length + r.x.replace(/^[^*]*\*/, '').replace(/\$$/, '').length;
            if (len > bestLen) {
                bestLen = len;
                bestAllows = r.a;
                bestRule = r.x;
            }
        }
    }
    if (bestLen >= 0 && !bestAllows)
        return { allowed: false, rule: bestRule };
    return { allowed: true };
}
export async function robotsCrawlDelay(url) {
    try {
        const origin = new URL(url).origin;
        const rules = await getRobots(origin).catch(() => null);
        return rules?.crawlDelayMs ?? null;
    }
    catch {
        return null;
    }
}
export function clearRobotsCache() {
    cache.clear();
}
// re-export for tests
export const _internal = { matchRule, parseRobots, domainOf, logger };
