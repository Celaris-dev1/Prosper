const TRACKING_PARAMS = new Set([
    'utm_source',
    'utm_medium',
    'utm_campaign',
    'utm_term',
    'utm_content',
    'gclid',
    'fbclid',
    'msclkid',
    'mc_cid',
    'mc_eid',
    'ref',
    'ref_src',
    'igshid',
]);
/**
 * Normalize a URL for deduplication:
 * - lowercase protocol + host, strip default ports
 * - remove fragment
 * - sort query params, drop tracking params and empty values
 * - collapse trailing slash on non-root paths
 */
export function normalizeUrl(raw) {
    let u;
    try {
        u = new URL(raw.trim());
    }
    catch {
        return null;
    }
    if (u.protocol !== 'http:' && u.protocol !== 'https:')
        return null;
    if (!u.hostname.includes('.') && u.hostname !== 'localhost')
        return null;
    const port = (u.protocol === 'https:' && u.port === '443') || (u.protocol === 'http:' && u.port === '80')
        ? ''
        : u.port
            ? `:${u.port}`
            : '';
    u.hash = '';
    const params = new URLSearchParams(u.search);
    for (const [k, v] of [...params.entries()]) {
        if (TRACKING_PARAMS.has(k.toLowerCase()) || v === '')
            params.delete(k);
    }
    params.sort();
    u.search = params.toString();
    let path = u.pathname.replace(/\/{2,}/g, '/');
    if (path.length > 1 && path.endsWith('/'))
        path = path.slice(0, -1);
    return `${u.protocol}//${u.hostname.toLowerCase()}${port}${path}${u.search}`;
}
export function domainOf(raw) {
    try {
        return new URL(raw).hostname.toLowerCase();
    }
    catch {
        return '';
    }
}
/** Registrable-domain approximation: last two labels (co.uk style TLDs are best-effort). */
export function baseDomainOf(raw) {
    const host = domainOf(raw);
    if (!host)
        return '';
    const parts = host.split('.');
    if (parts.length <= 2)
        return parts.join('.');
    const twoLevelTlds = ['co.uk', 'com.au', 'co.jp', 'org.uk', 'gov.uk', 'ac.uk', 'com.br'];
    const lastTwo = parts.slice(-2).join('.');
    if (twoLevelTlds.includes(lastTwo) && parts.length >= 3) {
        return parts.slice(-3).join('.');
    }
    return lastTwo;
}
export function isSameDomain(a, b) {
    return baseDomainOf(a) === baseDomainOf(b);
}
export function isHttpUrl(raw) {
    try {
        const u = new URL(raw);
        return u.protocol === 'http:' || u.protocol === 'https:';
    }
    catch {
        return false;
    }
}
export function isReddit(url) {
    return /(^|\.)reddit\.com$/i.test(domainOf(url));
}
export function isX(url) {
    return /(^|\.)(twitter\.com|x\.com)$/i.test(domainOf(url));
}
export function isInstagram(url) {
    return /(^|\.)instagram\.com$/i.test(domainOf(url));
}
export function isYouTube(url) {
    const d = domainOf(url);
    return /(^|\.)youtube\.com$/i.test(d) || /(^|\.)youtu\.be$/i.test(d);
}
