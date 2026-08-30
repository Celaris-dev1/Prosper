import * as cheerio from 'cheerio';
import { collapseWhitespace, htmlToText, wordCount } from '../../utils/text.js';
const BAD_LINK_TEXT = /^(next|previous|more|read more|home|menu|login|sign up|click here|here|share|comment|subscribe|advertisement)$/i;
const NOISE_SELECTORS = 'script, style, noscript, nav, footer, header, aside, iframe, svg, form, ' +
    '[role=navigation], [role=banner], [role=complementary], .nav, .sidebar, .footer, ' +
    '.advertisement, .adsbygoogle, .social-share, .related-posts';
/**
 * Readability-style article extraction with Cheerio:
 * scores candidate containers by text density and picks the best.
 */
export function extractArticle(html, baseUrl) {
    const $ = cheerio.load(html);
    $('script, style, noscript').remove();
    // --- title ---
    const title = collapseWhitespace($('meta[property="og:title"]').attr('content') ?? '') ||
        collapseWhitespace($('title').first().text()) ||
        collapseWhitespace($('h1').first().text()) ||
        baseUrl;
    // --- metadata ---
    const metadata = {};
    const metaMap = [
        ['description', 'meta[name="description"]'],
        ['ogDescription', 'meta[property="og:description"]'],
        ['author', 'meta[name="author"]'],
        ['publishedTime', 'meta[property="article:published_time"]'],
        ['siteName', 'meta[property="og:site_name"]'],
    ];
    for (const [key, sel] of metaMap) {
        const v = $(sel).attr('content');
        if (v && v.trim())
            metadata[key] = collapseWhitespace(v);
    }
    const canonical = $('link[rel=canonical]').attr('href');
    if (canonical)
        metadata.canonical = canonical;
    // --- pick best content container ---
    let bestText = '';
    let bestScore = -1;
    const candidates = [
        ...$('article').toArray(),
        ...$('[role=main]').toArray(),
        ...$('main').toArray(),
        ...$('#content, .content, .post, .entry-content, .article-body').toArray(),
        $('body').get(0),
    ].filter((el) => Boolean(el));
    for (const el of candidates) {
        const $el = $(el);
        const clone = $el.clone();
        clone.find(NOISE_SELECTORS).remove();
        const text = collapseWhitespace(clone.text());
        const pCount = clone.find('p').length;
        // density heuristic: total length + paragraph structure bonus
        const score = text.length + pCount * 120;
        if (text.length > bestScore * 0.5 || score > bestScore) {
            if (score > bestScore) {
                bestScore = score;
                bestText = text;
            }
        }
    }
    const bodyFallback = (() => {
        const clone = $('body').clone();
        clone.find(NOISE_SELECTORS).remove();
        return collapseWhitespace(clone.text());
    })();
    if (bestText.length < 200 && bodyFallback.length > bestText.length) {
        bestText = bodyFallback;
    }
    // --- links ---
    const links = [];
    const seen = new Set();
    for (const el of $('a[href]').toArray()) {
        const href = $(el).attr('href');
        if (!href)
            continue;
        let abs;
        try {
            abs = new URL(href, baseUrl);
        }
        catch {
            continue;
        }
        if (abs.protocol !== 'http:' && abs.protocol !== 'https:')
            continue;
        abs.hash = '';
        const anchor = collapseWhitespace($(el).text()).slice(0, 200);
        const key = abs.toString();
        if (!seen.has(key)) {
            seen.add(key);
            links.push({ url: key, anchorText: anchor });
        }
    }
    return {
        title,
        text: htmlToText(bestText || bodyFallback),
        links,
        metadata,
        wordCount: wordCount(bestText || bodyFallback),
    };
}
export function isJunkAnchor(anchorText) {
    return !anchorText || anchorText.length < 3 || BAD_LINK_TEXT.test(anchorText.trim());
}
