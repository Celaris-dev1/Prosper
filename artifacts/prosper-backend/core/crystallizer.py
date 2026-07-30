"""
Crystallizer V28 — Full Learning Validation pipeline integrated
================================================================
V28 additions on top of V27 (T1-C + T1-E + T1-A):
  - source_ranker: adjusts quality rejection threshold by domain trust
  - staleness_detector: adds freshness_score + stale flag to crystal meta
  - hallucination_guard: fails crystal if >30% KEY FACTS are ungrounded
  - contradiction_resolver: checks new crystal against similar existing ones
  - forget.register: tracks crystal in eviction access log
"""
from __future__ import annotations

import asyncio
import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ValidationError

from core.embeddings import aembed_batch
from core.llm import llm_call

# ── V28 imports ────────────────────────────────────────────
from core.source_ranker import score as rank_source_score, penalise_domain
from core.staleness_detector import compute as compute_freshness
from core.hallucination_guard import check as hallucination_check
from memory.forget import register as forget_register

# ── Quality gate thresholds (tuneable via env) ─────────────────────
import os
QUALITY_REJECT_THRESHOLD = int(os.getenv("PROSPER_QUALITY_REJECT", "30"))
QUALITY_WARN_THRESHOLD   = int(os.getenv("PROSPER_QUALITY_WARN",   "55"))

# ── Graph extraction settings ──────────────────────────────────────
MAX_TRIPLET_RETRIES       = 3
MAX_TRIPLET_SUBJECT_LEN   = 120
MAX_TRIPLETS_PER_CRYSTAL  = 40


CRYSTAL_FROM_SOURCES_SYSTEM = """You are Prosper's Archivist. Compress the
provided source pages into a single Knowledge Crystal. Be dense, factual,
and traceable — every claim must be implicitly supported by one of the
sources.

Output strict Markdown:

## 🔮 KNOWLEDGE CRYSTAL
**ID:** {id}
**Created:** {timestamp}
**Topic:** [one-line topic]

## 📌 BLUF
[3-sentence executive summary]

## 🧠 KEY FACTS
- Fact 1 (one line each, no fluff)
- Fact 2
- Fact 3

## 🔗 KEY SOURCES
- [Source title](url)
- ...

## 💡 INSIGHTS
- Insight 1
- Insight 2

## 🏷️ SEARCH TAGS
[comma, separated, tags]

## 🔍 SEARCH HOOK (100 words max)
[a dense paragraph of keywords + concepts that future Prosper would use
to find this crystal via search]"""


GRAPH_EXTRACT_SYSTEM = (
    "You are a Knowledge Graph Extractor. Extract entities and "
    "relationships from the text as a JSON array. "
    "Each item must have exactly three string fields: "
    "subject, predicate, object. "
    "Keep entity names short (under 8 words). "
    "Use active-voice predicates (e.g. 'uses', 'is_part_of', 'causes'). "
    "Return ONLY the JSON array, no explanation."
)


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _extract_search_hook(markdown: str) -> str:
    marker = "## 🔍 SEARCH HOOK"
    if marker not in markdown:
        return markdown[:500]
    tail = markdown.split(marker, 1)[1]
    return "\n".join(tail.splitlines()[1:]).strip().split("\n## ")[0][:1500]


# ── Quality Gate ──────────────────────────────────────────────────

def score_crystal_quality(markdown: str) -> int:
    score = 0
    hook = _extract_search_hook(markdown)
    if len(hook.split()) >= 50:
        score += 30
    elif len(hook.split()) >= 20:
        score += 15

    facts_section = ""
    if "## 🧠 KEY FACTS" in markdown:
        facts_section = markdown.split("## 🧠 KEY FACTS", 1)[1].split("\n## ")[0]
    bullets = [l for l in facts_section.splitlines() if l.strip().startswith("-")]
    if len(bullets) >= 3:
        score += 25
    elif len(bullets) >= 1:
        score += 10

    insights_section = ""
    if "## 💡 INSIGHTS" in markdown:
        insights_section = markdown.split("## 💡 INSIGHTS", 1)[1].split("\n## ")[0].strip()
    if len(insights_section) > 30:
        score += 20

    sources_section = ""
    if "## 🔗 KEY SOURCES" in markdown:
        sources_section = markdown.split("## 🔗 KEY SOURCES", 1)[1].split("\n## ")[0]
    if re.search(r"https?://", sources_section):
        score += 15

    bluf_section = ""
    if "## 📌 BLUF" in markdown:
        bluf_section = markdown.split("## 📌 BLUF", 1)[1].split("\n## ")[0].strip()
    if len(bluf_section.split()) >= 10:
        score += 10

    return score


# ── Graph Extraction ──────────────────────────────────────────────

class _Triplet(BaseModel):
    subject:   str
    predicate: str
    object:    str


def _regex_extract_triplets(text: str) -> list[dict]:
    found: list[dict] = []
    arrow_pattern = re.compile(
        r"([A-Z][^\n→]{2,60}?)\s*→\s*([a-z_\s]{2,30}?)\s*→\s*([A-Z][^\n→]{2,60})"
    )
    for m in arrow_pattern.finditer(text):
        found.append({
            "subject":   m.group(1).strip()[:MAX_TRIPLET_SUBJECT_LEN],
            "predicate": m.group(2).strip().replace(" ", "_"),
            "object":    m.group(3).strip()[:MAX_TRIPLET_SUBJECT_LEN],
        })
    fact_pattern = re.compile(
        r"^[-•]\s*([A-Z][^\n:]{2,50}?)\s+(uses|is|causes|enables|supports|requires|"
        r"provides|includes|based_on|part_of|related_to)\s+([A-Z][^\n]{2,60})",
        re.MULTILINE,
    )
    for m in fact_pattern.finditer(text):
        found.append({
            "subject":   m.group(1).strip()[:MAX_TRIPLET_SUBJECT_LEN],
            "predicate": m.group(2).strip(),
            "object":    m.group(3).strip()[:MAX_TRIPLET_SUBJECT_LEN],
        })
    return found[:MAX_TRIPLETS_PER_CRYSTAL]


async def _extract_triplets_robust(crystal_id: str, crystal_md: str) -> list[dict]:
    prompt = (
        f"Crystal text:\n{crystal_md[:6000]}\n\n"
        "Extract knowledge graph triplets as a JSON array of objects "
        "with fields: subject, predicate, object. "
        f"Return at most {MAX_TRIPLETS_PER_CRYSTAL} triplets."
    )
    last_err: Exception | None = None
    for attempt in range(MAX_TRIPLET_RETRIES):
        try:
            raw = await llm_call(prompt, system=GRAPH_EXTRACT_SYSTEM, mode="research", json_mode=True)
            clean = raw.strip()
            if clean.startswith("```"):
                clean = re.sub(r"^```[^\n]*\n?", "", clean)
                clean = re.sub(r"\n?```$", "", clean.rstrip())
            data = json.loads(clean)
            if not isinstance(data, list):
                raise ValueError(f"Expected JSON array, got {type(data)}")
            validated: list[dict] = []
            for item in data[:MAX_TRIPLETS_PER_CRYSTAL]:
                try:
                    t = _Triplet(**item)
                    if (len(t.subject.strip()) >= 2 and len(t.object.strip()) >= 2
                            and len(t.subject) <= MAX_TRIPLET_SUBJECT_LEN
                            and len(t.object) <= MAX_TRIPLET_SUBJECT_LEN):
                        validated.append({
                            "subject":   t.subject.strip(),
                            "predicate": t.predicate.strip().replace(" ", "_"),
                            "object":    t.object.strip(),
                        })
                except (ValidationError, TypeError):
                    continue
            if validated:
                return validated
            raise ValueError("LLM returned zero valid triplets after validation.")
        except Exception as e:
            last_err = e
            if attempt < MAX_TRIPLET_RETRIES - 1:
                await asyncio.sleep(1.5 ** attempt)
            else:
                print(f"⚠️  Graph extraction failed all {MAX_TRIPLET_RETRIES} attempts for {crystal_id}: {last_err}")
                return _regex_extract_triplets(crystal_md)
    return _regex_extract_triplets(crystal_md)


# ── Main Entry Point ───────────────────────────────────────────────

async def crystallize_and_index(
    app_state,
    *,
    title: str,
    sources: List[Dict[str, str]],
    tags: List[str],
    custom_markdown: Optional[str] = None,
    extra_meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    deep     = app_state.deep
    working  = app_state.working
    semantic = app_state.semantic
    graph    = app_state.graph

    crystal_id = uuid.uuid4().hex[:12]
    timestamp  = _utcnow_iso()
    extra_meta = extra_meta or {}

    # ── V28: Source trust scoring ──────────────────────────
    source_trust_scores = [rank_source_score(s.get("url", "")) for s in sources if s.get("url")]
    avg_trust = sum(source_trust_scores) / max(1, len(source_trust_scores))
    # Lower-trust sources need higher raw quality to pass
    effective_reject = max(QUALITY_REJECT_THRESHOLD, int(QUALITY_REJECT_THRESHOLD * (2.0 - avg_trust)))

    # ── V28: Freshness detection ───────────────────────────
    freshness_score, is_stale = compute_freshness(sources)

    # ── 1. Build the crystal markdown ──────────────────────
    if custom_markdown:
        crystal_md = custom_markdown
    else:
        src_block = "\n\n".join(
            f"### [{s.get('title') or s.get('url')}]({s.get('url')})\n"
            f"{(s.get('content') or '')[:3500]}"
            for s in sources[:10]
        )
        prompt = (
            f"Sources to compress (id={crystal_id}, timestamp={timestamp}):\n\n"
            f"{src_block}\n\n"
            f"Compress into ONE Knowledge Crystal now. "
            f"Tag suggestions: {', '.join(tags) if tags else '(infer from content)'}"
        )
        crystal_md = await llm_call(prompt, system=CRYSTAL_FROM_SOURCES_SYSTEM, mode="research")

    # ── 2. V28: Hallucination guard ────────────────────────
    hg_result = hallucination_check(crystal_md, sources)
    if not hg_result.passed:
        print(f"🚫 Crystal {crystal_id} failed hallucination check: "
              f"{hg_result.ungrounded_count}/{hg_result.total_facts} facts ungrounded")
        # Penalise source domains
        for s in sources:
            url = s.get("url", "")
            if url:
                penalise_domain(url, amount=-0.02)
        raise ValueError(
            f"Crystal hallucination check failed: {hg_result.ungrounded_count} of "
            f"{hg_result.total_facts} KEY FACTS are ungrounded in the source material."
        )

    # ── 3. Quality gate ────────────────────────────────────
    quality_score = score_crystal_quality(crystal_md)
    if quality_score < effective_reject:
        print(f"🚫 Crystal {crystal_id} rejected — quality {quality_score} < effective threshold {effective_reject}")
        raise ValueError(f"Crystal quality too low ({quality_score}/{effective_reject}). Check source content and retry.")

    quality_flag = "ok"
    if quality_score < QUALITY_WARN_THRESHOLD:
        quality_flag = "low_quality"

    # ── 4. Telegram (deep memory) ──────────────────────────
    payload = {
        "id":               crystal_id,
        "title":            title,
        "created_at":       timestamp,
        "tags":             tags,
        "quality_score":    quality_score,
        "quality_flag":     quality_flag,
        "freshness_score":  freshness_score,
        "stale":            is_stale,
        "trust_score":      round(avg_trust, 3),
        "ungrounded_facts": hg_result.ungrounded_facts,
        "summary_markdown": crystal_md,
        "sources": [{"url": s.get("url"), "title": s.get("title")} for s in sources],
        **extra_meta,
    }
    try:
        message_id, file_id = await deep.send_crystal(
            crystal_id=crystal_id,
            content=payload,
            caption=f"🔮 *Knowledge Crystal* | `{crystal_id}` | {title}",
        )
    except Exception as e:
        message_id, file_id = None, None
        print(f"⚠️  Telegram archive failed for {crystal_id}: {e}")

    # ── 5. Redis hook with embedding ──────────────────────
    hook_text = _extract_search_hook(crystal_md)
    hook = {
        "id":                  crystal_id,
        "title":               title,
        "summary":             hook_text,
        "telegram_message_id": message_id,
        "telegram_file_id":    file_id,
        "created_at":          timestamp,
        "tags":                tags,
        "quality_score":       quality_score,
        "quality_flag":        quality_flag,
        "freshness_score":     freshness_score,
        "stale":               is_stale,
        "trust_score":         round(avg_trust, 3),
        "source_urls":         [s.get("url") for s in sources if s.get("url")],
    }
    hook_embedding = None
    try:
        vecs = await aembed_batch([hook_text])
        hook_embedding = vecs[0].tolist() if hasattr(vecs[0], "tolist") else list(vecs[0])
    except Exception as e:
        print(f"⚠️  Hook embedding failed for {crystal_id}: {e}")
    try:
        await working.store_crystal_hook(crystal_id, hook, embedding=hook_embedding)
    except Exception as e:
        print(f"⚠️  Redis hook store failed for {crystal_id}: {e}")

    # ── 6. Vector store ────────────────────────────────────
    try:
        await semantic.add_crystal(crystal_id=crystal_id, title=title, text=crystal_md,
                                    extra_meta={**hook, "quality_score": quality_score})
    except Exception as e:
        print(f"⚠️  Vector store failed for {crystal_id}: {e}")

    # ── 7. Graph triplet extraction ────────────────────────
    triplets = await _extract_triplets_robust(crystal_id, crystal_md)
    try:
        await graph.add_triplets(crystal_id=crystal_id, triplets=triplets)
    except Exception as e:
        print(f"⚠️  Graph store failed for {crystal_id}: {e}")

    # ── 8. V28: Register in forget/access log ─────────────
    try:
        forget_register(crystal_id, float(quality_score))
    except Exception:
        pass

    # ── 9. V28: Contradiction check ───────────────────────
    contradictions = []
    try:
        from memory.contradiction_resolver import check_new_crystal
        contradictions = await check_new_crystal(crystal_id, crystal_md, semantic)
        if contradictions:
            print(f"⚠️  Crystal {crystal_id} contradicts {len(contradictions)} existing crystal(s)")
    except Exception as e:
        print(f"⚠️  Contradiction check failed for {crystal_id}: {e}")

    # ── 10. Event bus notification ─────────────────────────
    try:
        from core.event_bus import publish_sync
        publish_sync("crystal.created", crystal_id=crystal_id, title=title,
                     quality=quality_score, contradictions=len(contradictions))
    except Exception:
        pass

    return {
        **hook,
        "triplets":       len(triplets),
        "contradictions": contradictions,
        "graph_nodes":    len({t["subject"] for t in triplets} | {t["object"] for t in triplets}),
    }
