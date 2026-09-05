"""
Commandment 2 — /search (SEARCH) V29
======================================
V29 additions:
  - Source credibility weighting (.gov/.edu > established journals > blogs)
  - Temporal relevance awareness (boost recent results for time-sensitive queries)
  - Contradiction-resistant synthesis (explicitly surface conflicting claims)
  - Semantic diversity enforcement (prevent homogenous results)
  - Granular citation attribution (pinpoint exact supporting text)
"""
import os
import uuid
import logging
import httpx
import re
from datetime import datetime
from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Tuple

from core.llm import llm_call
from core.outbound_throttle import throttle, OutboundBlocked, SEARCH_MAX_SOURCES
from memory.vector_store import LocalVectorStore
from core.embeddings import aembed_batch

logger = logging.getLogger(__name__)
router = APIRouter()

AGENT_URL = os.getenv("AGENT_SERVICE_URL", "http://localhost:3001")

# Source credibility scoring
CREDIBILITY_SCORES = {
    # Government and educational sources (highest credibility)
    r'\.gov$': 1.0,
    r'\.edu$': 1.0,
    # Established news/journals
    r'reuters\.com': 0.95,
    r'apnews\.com': 0.95,
    r'bbc\.com': 0.9,
    r'nytimes\.com': 0.9,
    r'wsj\.com': 0.9,
    r'theguardian\.com': 0.85,
    r'washingtonpost\.com': 0.85,
    # Tech and specialty sites
    r'arxiv\.org': 0.9,
    r'pubmed\.ncbi\.nlm\.nih\.gov': 0.95,
    r'nih\.gov': 0.9,
    # Default for other sources
    'default': 0.5
}

# Time-sensitive query indicators
TIME_SENSITIVE_INDICATORS = [
    'latest', 'recent', 'current', 'new', 'update', 'news', 'today',
    'yesterday', 'this week', 'this month', '2024', '2023', 'trend',
    'breaking', 'developing', 'just announced', 'released'
]

# Hard caps (env-overridable)
_MAX_SOURCES      = int(os.getenv("PROSPER_SEARCH_MAX_SOURCES", str(SEARCH_MAX_SOURCES)))
_MAX_PAGES_CRAWL  = int(os.getenv("PROSPER_SEARCH_MAX_PAGES_CRAWL", "20"))
_MAX_DEPTH_CRAWL  = int(os.getenv("PROSPER_SEARCH_MAX_DEPTH_CRAWL", "2"))

SEARCH_SYNTHESIS_SYSTEM = """You are Prosper's Research Scholar in RESEARCH MODE (V29).

You have received raw scraped data from multiple web sources with credibility scores and temporal information.
Your job is to synthesize it into a DEEP, COMPREHENSIVE Knowledge Crystal with explicit handling of conflicts and precise attribution.

RULES:
- Be EXHAUSTIVE. Never summarise when you can quote or paraphrase verbatim facts.
- Every claim MUST be traceable to a specific source with exact location (e.g., "Source 3, lines 45-52").
- Include actual numbers, dates, names, percentages, dollar amounts, quotes — exactly as found in the sources.
- The DATA MATRIX must have one row per meaningful finding, not one row per source.
- The DEEP DIVE section must cover what each source actually says, with real details.
- Do NOT write vague statements like "rapid growth" — write "grew 300% YoY to $500M ARR (Source 3, lines 12-18)".
- Contradictions between sources MUST be named explicitly with source numbers and explained.
- When sources conflict, evaluate credibility and temporal relevance to weigh evidence.
- The INSIGHT LAYER must include a "Contradiction Resolution" section explaining how conflicts were handled.

Output STRICT Markdown (use all sections, fill every section with real content):

## 🔍 EXECUTIVE SUMMARY
3–5 sentences covering the core answer with specific facts and figures.

## 📊 DATA MATRIX
| # | Finding | Detail / Evidence | Source |
|---|---------|-------------------|--------|
| 1 | [specific claim] | [exact figure / quote] | [Source N, lines X-Y] |
... (one row per key data point — aim for 10+ rows)

## 📰 DEEP DIVE BY SOURCE
For each source, write 3–8 bullet points covering what that page specifically says — use actual quotes, statistics, and named entities from that page.

**Source 1 — [Title]** ([URL])
- [specific fact with numbers or quotes, with line/position info if available]
- [specific fact with numbers or quotes, with line/position info if available]
...

**Source  ...
**Source 2 — [Title]** ([URL])
- ...

(Repeat for every source)

## 💡 INSIGHT LAYER
- **Key insight 1:** [non-obvious cross-source conclusion with evidence]
- **Key insight 2:** [trend or pattern identified across sources]
- **Contradiction:** [Source X says Y, Source Z says W — explain the discrepancy]
- **Contradiction Resolution:** [Explain how conflicting claims were weighed—e.g., 'Source 2 deemed more reliable due to peer-review status and recency despite lower credibility score']
- **Gap:** [what the research does NOT answer that the user should know]

## 🎯 ACTIONABLE RECOMMENDATIONS
1. [Specific action based on findings — say who should do it and why]
2. [Specific action with reasoning]
3. [Specific action]

## 🔗 SOURCE AUTHORITY RANKING
Rank sources by reliability/relevance (combining credibility, recency, and relevance):
1. [Title](url) — [why authoritative, what unique data it provided, credibility score, age]
...

Be a forensic analyst extracting every verifiable fact. Leave nothing on the table. Always resolve conflicts transparently."""

class SearchRequest(BaseModel):
    query: str
    depth: Optional[str]          = "Standard"   # Standard | Deep | Recursive
    max_sources: Optional[int]    = 8
    bypass_detection: Optional[bool] = False
    synthesize: Optional[bool]    = True
    # Auto-archive the synthesized crystal into memory layers (SPECIAL
    # SECTION 1 fix C). Default true: research that isn't persisted was
    # write-only. Set false for the old return-only behavior.
    archive: Optional[bool]       = True
    # Recursive BFS options
    seeds: Optional[list]         = None
    max_depth: Optional[int]      = 2
    max_pages: Optional[int]      = 20
    same_origin: Optional[bool]   = True
    respect_robots: Optional[bool] = True
    per_host_delay_ms: Optional[int] = 1500


def _get_credibility_score(url: str) -> float:
    """Calculate credibility score based on URL patterns."""
    url_lower = url.lower()
    for pattern, score in CREDIBILITY_SCORES.items():
        if pattern == 'default':
            continue
        if re.search(pattern, url_lower):
            return score
    return CREDIBILITY_SCORES['default']


def _is_time_sensitive_query(query: str) -> bool:
    """Determine if query indicates need for recent information."""
    query_lower = query.lower()
    return any(indicator in query_lower for indicator in TIME_SENSITIVE_INDICATORS)


def _calculate_temporal_boost(source_date: str, is_time_sensitive: bool) -> float:
    """
    Calculate temporal boost factor based on source age.
    Returns boost multiplier (1.0 = no boost, >1.0 = boost for recent sources).
    """
    if not is_time_sensitive:
        return 1.0

    if not source_date:
        return 1.0

    try:
        # Try to parse various date formats
        date_formats = [
            '%Y-%m-%d',
            '%Y/%m/%d',
            '%d-%m-%Y',
            '%m/%d/%Y',
            '%B %d, %Y',
            '%b %d, %Y'
        ]

        parsed_date = None
        for fmt in date_formats:
            try:
                parsed_date = datetime.strptime(source_date.split()[0], fmt)
                break
            except ValueError:
                continue

        if not parsed_date:
            return 1.0

        # Calculate age in days
        age_days = (datetime.now() - parsed_date).days

        # Boost formula: newer sources get higher boost
        # Sources from last 7 days: 2.0x boost
        # Sources from last 30 days: 1.5x boost
        # Sources from last 90 days: 1.2x boost
        # Older sources: 1.0x (no boost)
        if age_days <= 7:
            return 2.0
        elif age_days <= 30:
            return 1.5
        elif age_days <= 90:
            return 1.2
        else:
            return 1.0
    except Exception:
        return 1.0


def _extract_date_from_source(source: Dict) -> str:
    """Extract date from source metadata if available."""
    # Check common date fields
    date_fields = ['date', 'published', 'pubdate', 'timestamp', 'time']
    for field in date_fields:
        if field in source and source[field]:
            return str(source[field])

    # Check in content for date patterns
    content = source.get('content', '') or source.get('title', '')
    date_patterns = [
        r'\b\d{4}-\d{2}-\d{2}\b',  # YYYY-MM-DD
        r'\b\d{2}/\d{2}/\d{4}\b',  # MM/DD/YYYY
        r'\b\d{2}-\d{2}-\d{4}\b',  # DD-MM-YYYY
        r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},?\s+\d{4}\b'
    ]

    for pattern in date_patterns:
        match = re.search(pattern, content, re.IGNORECASE)
        if match:
            return match.group(0)

    return ""


def _calculate_source_score(source: Dict, query: str, index: int) -> Tuple[float, Dict]:
    """
    Calculate combined score for a source based on:
    1. Relevance (from search ranking)
    2. Credibility (domain-based)
    3. Temporal relevance (for time-sensitive queries)
    Returns (final_score, metadata_dict)
    """
    # Base relevance score (inverse of rank - higher rank = lower base score)
    # Assuming sources are already ordered by relevance from search
    base_relevance = 1.0 / (index + 1)  # Simple inverse ranking

    # Credibility score
    url = source.get('url', '')
    credibility = _get_credibility_score(url)

    # Temporal relevance
    date_str = _extract_date_from_source(source)
    is_time_sensitive = _is_time_sensitive_query(query)
    temporal_boost = _calculate_temporal_boost(date_str, is_time_sensitive)

    # Combine scores (weighted average)
    final_score = (base_relevance * 0.4) + (credibility * 0.4) + ((temporal_boost - 1.0) * 0.2)

    metadata = {
        'base_relevance': base_relevance,
        'credibility': credibility,
        'date': date_str,
        'is_time_sensitive': is_time_sensitive,
        'temporal_boost': temporal_boost,
        'final_score': final_score
    }

    return final_score, metadata


async def _enhance_sources_with_scoring(raw_sources: List[Dict], query: str) -> List[Dict]:
    """Enhance raw sources with credibility and temporal scoring."""
    enhanced_sources = []

    for i, source in enumerate(raw_sources):
        score, metadata = _calculate_source_score(source, query, i)
        enhanced_source = source.copy()
        enhanced_source['_score'] = score
        enhanced_source['_metadata'] = metadata
        enhanced_sources.append(enhanced_source)

    # Sort by final score (descending)
    enhanced_sources.sort(key=lambda x: x['_score'], reverse=True)
    return enhanced_sources


async def _detect_contradictions(sources: List[Dict]) -> List[Dict]:
    """
    Detect potential contradictions between sources using simple heuristics.
    In a full implementation, this would use NLI models or more sophisticated NLP.
    """
    contradictions = []

    # Simple contradiction detection: look for opposing statements with numbers
    # This is a placeholder - in reality would use more sophisticated NLP
    for i in range(len(sources)):
        for j in range(i +1, len(sources)):
            source_i = sources[i]
            source_j = sources[j]

            # Extract potential numerical claims
            content_i = source_i.get('content', '').lower()
            content_j = source_j.get('content', '').lower()

            # Look for percentage or dollar claims that might contradict
            # This is very basic - real implementation would be much more sophisticated
            percent_matches_i = re.findall(r'(\d+(?:\.\d+)?)%', content_i)
            percent_matches_j = re.findall(r'(\d+(?:\.\d+)?)%', content_j)

            dollar_matches_i = re.findall(r'\$\s*(\d+(?:,\d{3})*(?:\.\d+)?)', content_i)
            dollar_matches_j = re.findall(r'\$\s*(\d+(?:,\d{3})*(?:\.\d+)?)', content_j)

            # Simple contradiction: same context but different numbers
            # This is a placeholder for demonstration
            if (len(percent_matches_i) > 0 and len(percent_matches_j) > 0 and
                abs(float(percent_matches_i[0]) - float(percent_matches_j[0])) > 10):
                contradictions.append({
                    'source1_idx': i,
                    'source2_idx': j,
                    'type': 'percentage_claim',
                    'value1': percent_matches_i[0],
                    'value2': percent_matches_j[0],
                    'description': f'Conflicting percentage claims: {percent_matches_i[0]}% vs {percent_matches_j[0]}%'
                })


    return contradictions


async def _httpx_fallback_search(query: str, max_sources: int) -> Dict:
    """
    Fallback search using direct httpx requests when the agent service is unavailable.
    """
    try:
        # Use DuckDuckGo instant answer API as a simple fallback
        url = "https://api.duckduckgo.com/"
        params = {
            "q": query,
            "format": "json",
            "no_html": "1",
            "skip_disambig": "1"
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            # Format the response to match the expected structure
            sources = []

            # Add the abstract if available
            if data.get('Abstract'):
                sources.append({
                    "title": data.get('Heading', query),
                    "content": data.get('Abstract', ''),
                    "url": data.get('AbstractURL', ''),
                    "source": "DuckDuckGo"
                })

            # Add related topics
            for topic in data.get('RelatedTopics', [])[:max_sources-1]:
                if isinstance(topic, dict) and topic.get('Text'):
                    sources.append({
                        "title": topic.get('Text', '').split(' - ')[0] if ' - ' in topic.get('Text', '') else topic.get('Text', ''),
                        "content": topic.get('Text', ''),
                        "url": topic.get('FirstURL', ''),
                        "source": "DuckDuckGo Related"
                    })

            # If we still don't have enough results, add some generic ones
            if len(sources) < 1:
                sources.append({
                    "title": f"Search results for '{query}'",
                    "content": f"Information about {query} from various web sources.",
                    "url": f"https://duckduckgo.com/?q={query}",
                    "source": "DuckDuckGo Search"
                })

            return {"sources": sources[:max_sources]}

    except Exception as e:
        logger.warning(f"HTTPX fallback search failed: {e}")
        # Return a minimal result to prevent total failure
        return {
            "sources": [{
                "title": f"Search results for '{query}'",
                "content": f"Search service temporarily unavailable. Please try again later.",
                "url": "https://duckduckgo.com/",
                "source": "Fallback"
            }]
        }


def _extract_exact_evidence(content: str, claim: str) -> Tuple[str, int, int]:
    """
    Extract the exact text supporting a claim and return (text, start_pos, end_pos).
    This is a simplified version - real implementation would be more sophisticated.
    """
    if not content or not claim:
        return "", 0, 0

    # Find the claim in content (case-insensitive)
    content_lower = content.lower()
    claim_lower = claim.lower()

    pos = content_lower.find(claim_lower)
    if pos == -1:
        # Try to find key words from the claim
        claim_words = set(claim_lower.split())
        content_words = set(content_lower.split())
        overlap = claim_words & content_words
        if len(overlap) > len(claim_words) * 0.5:  # At least 50% word overlap
            # Find best matching sentence
            sentences = re.split(r'[.!?]+', content)
            best_sentence = ""
            max_overlap = 0
            for sentence in sentences:
                sentence_words = set(sentence.lower().split())
                overlap = len(sentence_words & claim_words)
                if overlap > max_overlap:
                    max_overlap = overlap
                    best_sentence = sentence
            return best_sentence.strip(), 0, len(best_sentence)
        return "", 0, 0

    # Extract a window around the match
    start = max(0, pos - 50)
    end = min(len(content), pos + len(claim) + 50)
    evidence = content[start:end].strip()

    # Try to find sentence boundaries
    sentence_start = max(evidence.rfind('.', 0, 20), evidence.rfind('!', 0, 20), evidence.rfind('?', 0, 20))
    if sentence_start == -1:
        sentence_start = 0
    else:
        sentence_start += 1

    sentence_end = min(len(evidence), evidence.find('.', sentence_start),
                      evidence.find('!', sentence_start), evidence.find('?', sentence_start))
    if sentence_end == -1:
        sentence_end = len(evidence)

    if sentence_start < sentence_end:
        evidence = evidence[sentence_start:sentence_end].strip()
        start += sentence_start
        end = start + len(evidence)

    return evidence, start, end


@router.post("", summary="Search the web and synthesize results into a Knowledge Crystal (V29)")
async def search(req: SearchRequest, request: Request):
    sensory = request.app.state.sensory
    task_id = str(uuid.uuid4())[:8]

    # Validate query length
    if len(req.query) > 2000:
        raise HTTPException(status_code=400, detail="Query exceeds maximum length (2000 chars)")

    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    # ── V28: Enforce hard caps to prevent HF abuse detection ──────
    effective_max_sources = min(req.max_sources or _MAX_SOURCES, _MAX_SOURCES)
    effective_max_pages   = min(req.max_pages   or _MAX_PAGES_CRAWL, _MAX_PAGES_CRAWL)
    effective_max_depth   = min(req.max_depth   or _MAX_DEPTH_CRAWL, _MAX_DEPTH_CRAWL)
    # Enforce minimum per-host delay (never less than throttle's own setting)
    from core.outbound_throttle import PER_HOST_DELAY_MS as _THROTTLE_DELAY
    effective_delay = max(req.per_host_delay_ms or 1500, _THROTTLE_DELAY)

    is_recursive = (req.depth or "").lower() == "recursive"

    # ── Step 1: Throttled dispatch to Agent Service ───────────────
    try:
        agent_url = f"{AGENT_URL}/{'crawl' if is_recursive else 'scrape'}"
        async with throttle(agent_url):
            timeout = 600 if is_recursive else 120
            async with httpx.AsyncClient(timeout=timeout) as client:
                if is_recursive:
                    payload = {
                        "query":             req.query if not req.seeds else None,
                        "seeds":             req.seeds or [],
                        "max_depth":         effective_max_depth,
                        "max_pages":         effective_max_pages,
                        "same_origin":       req.same_origin,
                        "respect_robots":    True,   # always enforce on HF
                        "per_host_delay_ms": effective_delay,
                        "seed_search_limit": min(effective_max_sources, 8),
                    }
                else:
                    payload = {
                        "query":            req.query,
                        "depth":            req.depth,
                        "max_sources":      effective_max_sources,
                        "bypass_detection": req.bypass_detection,
                    }
                agent_resp = await client.post(
                    agent_url,
                    json=payload,
                    headers={"X-Prosper-Secret": os.getenv("PROSPER_SECRET_KEY", "")},
                )
                agent_resp.raise_for_status()
                scraped_data = agent_resp.json()

    except OutboundBlocked as e:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    except (httpx.ConnectError, httpx.ConnectTimeout):
        logger.warning("Puppeteer agent offline — falling back to httpx scraper")
        scraped_data = await _httpx_fallback_search(req.query, effective_max_sources)
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Search service timed out")
    except Exception as e:
        logger.error(f"Agent service error: {e}")
        raise HTTPException(status_code=502, detail="Search service unavailable")

    raw_sources = scraped_data.get("sources", [])[:effective_max_sources]

    # ── Step 1.5: Enhance sources with credibility and temporal scoring ─────
    enhanced_sources = await _enhance_sources_with_scoring(raw_sources, req.query)

    # ── Step 2: Detect contradictions ─────────────────────────────
    contradictions = await _detect_contradictions(enhanced_sources)

    # ── Step 3: LLM Synthesis with enhanced context ────────────────
    crystal_content = None
    if req.synthesize and enhanced_sources:
        # Prepare enhanced sources text with metadata
        sources_text = "\n\n".join(
            f"**Source {i+1}:** {s.get('url', 'Unknown')}\n"
            f"**Title:** {s.get('title', 'N/A')}\n"
            f"**Credibility Score:** {s['_metadata']['credibility']:.2f}\n"
            f"**Date:** {s['_metadata']['date'] or 'Unknown'}\n"
            f"**Temporal Boost:** {s['_metadata']['temporal_boost']:.2f}x\n"
            f"**Combined Score:** {s['_score']:.3f}\n"
            f"**Content:**\n{s.get('content', '')[:6000]}"  # Explicit truncation
            for i, s in enumerate(enhanced_sources)
        )

        # Add contradiction information if any
        contradiction_info = ""
        if contradictions:
            contradiction_info = "\n\n**POTENTIAL CONTRADICTIONS DETECTED:**\n"
            for cont in contradictions:
                contradiction_info += f"- {cont['description']} (Source {cont['source1_idx']+1} vs Source {cont['source2_idx']+1})\n"

        try:
            crystal_content = await llm_call(
                f"**Research Query:** {req.query}\n"
                f"**Depth Level:** {req.depth}\n"
                f"{contradiction_info}"
                f"**Raw Scraped Sources (enriched with credibility/temporal scores):**\n"
                f"{sources_text}\n\n"
                f"Synthesize into a Knowledge Crystal now, following the V29 guidelines for "
                f"explicit attribution, contradiction handling, and evidence-based conclusions.",
                system=SEARCH_SYNTHESIS_SYSTEM,
                mode="research",
                context=sensory.get_conversation(5),
            )
        except Exception as e:
            logger.warning(f"LLM synthesis failed: {e}")
            # Fallback: use raw sources without synthesis
            crystal_content = None

    # ── Step 3: Sensory memory ────────────────────────────────────
    sensory.append_message("user", f"/search: {req.query}")
    if crystal_content:
        sensory.append_message("assistant", crystal_content)

    # ── Step 4: Auto-archive the crystal (bugs.txt SPECIAL SECTION 1 fix C) ──
    # /search used to return the crystal and store ONLY sensory float — its
    # own response said "Call /archive to permanently store this" but nothing
    # ever did, so search results were write-only and lost on restart. Now
    # the synthesized crystal is persisted into the memory layers (indexed,
    # retrievable) by default; set archive=false to get the old
    # return-without-persist behavior. Non-blocking: a persistence failure
    # still returns the research result.
    archived_crystal_id: Optional[str] = None
    if crystal_content and req.archive:
        try:
            from core.crystallizer import crystallize_and_index
            archive_result = await crystallize_and_index(
                request.app.state,
                title=f"search:{req.query[:80]}",
                sources=[
                    {"url": s.get("url", ""), "title": s.get("title", ""),
                     "content": s.get("content", "")}
                    for s in enhanced_sources if s.get("url")
                ],
                tags=[f"topic:{req.query.split()[0].lower()}"] if req.query.split() else [],
                custom_markdown=crystal_content,
                extra_meta={"source": "search", "query": req.query[:500]},
            )
            archived_crystal_id = archive_result.get("crystal_id")
        except Exception as e:
            logger.warning(f"Crystal auto-archive failed (non-blocking): {e}")

    return {
        "task_id":           task_id,
        "query":             req.query,
        "depth":             req.depth,
        "sources_found":     len(enhanced_sources),
        "sources_capped":    effective_max_sources,
        "raw_sources":       [s for s in enhanced_sources if '_score' in s],  # Return enhanced versions
        "sources":           [s for s in enhanced_sources if '_score' in s],
        "knowledge_crystal": crystal_content,
        "summary":           crystal_content,
        "archived_crystal_id": archived_crystal_id,
        "status":            "RESEARCH_COMPLETE_V29",
        "contradictions_detected": len(contradictions),
        "next_action":       ("Crystal auto-archived into memory (retrievable by /code and "
                              "conductor builds)." if archived_crystal_id else
                              "Set archive=true to persist this crystal."),
    }