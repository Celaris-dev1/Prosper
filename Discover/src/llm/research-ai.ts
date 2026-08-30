import { chat } from './client.js';
import type { CrawlStateManager } from '../crawler/state.js';
import type { MemoryBridge } from '../memory/qdrant-bridge.js';
import type { StreamMessage } from '../types.js';
import { truncateText } from '../utils/text.js';
import { logger } from '../logger.js';

const MAX_PAGES_IN_REPORT = 50;
const CHARS_PER_PAGE = 4500;
const MAX_REPORT_CONTEXT = 140000;

interface BufferedPage {
  url: string;
  title: string;
  text: string;
  wordCount: number;
  kind: string;
  depth: number;
}

async function loadPages(state: CrawlStateManager, researchId: string): Promise<BufferedPage[]> {
  const raw = await state.redisClient.lrange(`research:${researchId}:buffer`, 0, 499);
  const pages: BufferedPage[] = [];
  for (const line of raw) {
    try {
      const msg = JSON.parse(line) as Extract<StreamMessage, { type: 'content_scraped' }>;
      pages.push({
        url: msg.data.url,
        title: msg.data.title,
        text: msg.data.text,
        wordCount: msg.data.wordCount,
        kind: msg.data.kind,
        depth: msg.data.depth,
      });
    } catch {
      /* skip */
    }
  }
  return pages;
}

/** Synthesize a structured markdown report from everything scraped in a research. */
export async function synthesizeReport(
  state: CrawlStateManager,
  memory: MemoryBridge | null,
  researchId: string
): Promise<string> {
  const rec = await state.getResearch(researchId);
  if (!rec) throw new Error('research not found');
  const pages = await loadPages(state, researchId);
  if (pages.length === 0) throw new Error('no content scraped yet — nothing to report on');

  // richest pages first
  pages.sort((a, b) => b.text.length - a.text.length);
  const contextParts: string[] = [];
  let budget = MAX_REPORT_CONTEXT;
  for (const p of pages.slice(0, MAX_PAGES_IN_REPORT)) {
    const chunk = `[${p.title}] (${p.url})\n${truncateText(p.text, CHARS_PER_PAGE)}`;
    if (chunk.length > budget) break;
    budget -= chunk.length;
    contextParts.push(chunk);
  }

  const seeds = rec.config.seedUrls.join(', ');
  const system =
    'You are a senior research analyst. You write comprehensive, deeply detailed markdown reports from raw web research data. ' +
    'You extract maximum insight from the provided context: quote key figures, name specific products/people/dates/prices found in sources, ' +
    'and elaborate every finding with supporting evidence. Cite sources inline as [n] matching the numbered context blocks. ' +
    'Never invent facts not present in the context — but never leave relevant context unused either.';
  const user = `Research seeds: ${seeds}
Pages crawled: ${pages.length} (analyzing top ${contextParts.length} by content richness)
Crawl depth reached: ${rec.stats.depthReached}, total words collected: ~${pages.reduce((s, p) => s + p.wordCount, 0)}

CONTEXT BLOCKS:
${contextParts.map((c, i) => `\n--- [${i + 1}] ---\n${c}`).join('\n')}

Write a COMPREHENSIVE research report in markdown (aim for 1500-2500 words) with exactly these sections:

# Research Report: <concise title>
## Executive Summary
(4-6 sentences covering scope, method and the most important takeaways)
## Scope & Methodology
(what was researched, how many sources, what kinds of sites, crawl depth — 3-4 sentences)
## Key Findings
(6-10 numbered findings; each finding = bold claim + 2-4 sentences of evidence with [n] citations; include specific numbers, names, versions, dates and prices exactly as they appear in sources)
## Detailed Analysis
(3-5 subsections with ### headings, one per major theme; each subsection 1-2 paragraphs that synthesize across multiple sources, compare viewpoints, and quote or paraphrase the most load-bearing passages with citations)
## Contradictions & Uncertainties
(where sources disagree or leave gaps — list each with the conflicting citations; write "None observed" only if truly none)
## Notable Sources
(bullet list: **title** — url — one line on what it contributed)
## Reliability Notes
(honest assessment of source reliability: flag claims resting on thin, low-content, or possibly outdated sources; note that findings may be inaccurate where underlying sources are inaccurate, contradictory, or not updated recently)

Rules: dense and factual over vague; prefer specifics from the context over generalities; every claim carries a citation; no preamble before the title.`;

  const result = await chat(
    [
      { role: 'system', content: system },
      { role: 'user', content: user },
    ],
    { temperature: 0.3, maxTokens: 6500, timeoutMs: 110000 }
  );
  logger.info({ researchId, provider: result.provider, pages: pages.length }, 'report synthesized');

  const footer = `\n\n---\n> **Note:** This report is generated automatically from web-scraped content. Findings may be inaccurate or incomplete where the underlying sources are inaccurate, contradictory, or not updated recently. Verify critical claims against the cited sources.`;
  return result.text.trimEnd() + footer;
}

/** RAG answer: embed question → qdrant search scoped to research → cited answer. */
export async function answerQuestion(
  state: CrawlStateManager,
  memory: MemoryBridge | null,
  researchId: string,
  question: string
): Promise<{ answer: string; sources: Array<{ url: string; title: string; score: number }> }> {
  const rec = await state.getResearch(researchId);
  if (!rec) throw new Error('research not found');

  // gather context: qdrant semantic hits + freshest buffer pages as fallback
  let contextBlocks: Array<{ title: string; url: string; text: string }> = [];
  let sources: Array<{ url: string; title: string; score: number }> = [];

  if (memory) {
    try {
      const found = await memory.search(question, { researchId, limit: 8 });
      // Only use semantic hits when there is a confident match; otherwise fall
      // through to the freshest buffer pages rather than grounding on weak matches.
      if (found.results.length > 0) {
        sources = found.results.map((h) => ({
          url: h.url,
          title: h.title || h.url,
          score: h.score,
        }));
        contextBlocks = found.results.map((h) => ({
          title: h.title,
          url: h.url,
          text: h.snippet,
        }));
      }
    } catch {
      /* fall through to buffer */
    }
  }

  if (contextBlocks.length === 0) {
    const pages = (await loadPages(state, researchId))
      .sort((a, b) => b.text.length - a.text.length)
      .slice(0, 8);
    contextBlocks = pages.map((p) => ({
      title: p.title,
      url: p.url,
      text: truncateText(p.text, 1200),
    }));
    sources = pages.map((p, i) => ({ url: p.url, title: p.title || p.url, score: 1 - i * 0.05 }));
  }

  if (contextBlocks.length === 0) throw new Error('no content available for this research');

  const system =
    'You answer questions strictly from provided research context. Cite sources as [n]. ' +
    'If the context does not contain the answer, say so plainly. Be concise and concrete.';
  const user = `CONTEXT:
${contextBlocks.map((c, i) => `\n--- [${i + 1}] ${c.title} (${c.url})\n${c.text}`).join('\n')}

QUESTION: ${question}`;

  const result = await chat(
    [
      { role: 'system', content: system },
      { role: 'user', content: user },
    ],
    { temperature: 0.2, maxTokens: 1200, timeoutMs: 60000 }
  );
  logger.info({ researchId, provider: result.provider }, 'question answered');
  return { answer: result.text, sources };
}
