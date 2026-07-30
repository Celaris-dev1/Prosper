"""
Prosper Team Network v4.0 — Multi-Instance Collaboration & Shared Knowledge
=============================================================================
Upgrades over v2:
  - BM25 + TF-IDF semantic search (rank-bm25, already in requirements)
  - Knowledge versioning: updates increment version, old versions kept 7 days
  - Broadcast acknowledgment: tracks which peers confirmed receipt
  - Load-aware instance selection: prefers instances with fewer active tasks
  - Coordinated research: smarter subtopic distribution, not pure round-robin
  - Knowledge TTL cleanup task
"""
import asyncio
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from enum import Enum
from math import log, sqrt
from typing import Dict, List, Optional, Tuple

import httpx

from memory.layer2 import WorkingMemory


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class InstanceStatus(Enum):
    ONLINE  = "online"
    BUSY    = "busy"
    IDLE    = "idle"
    OFFLINE = "offline"


@dataclass
class TeamInstance:
    id: str
    name: str
    url: str
    secret: str             = ""
    status: InstanceStatus  = InstanceStatus.ONLINE
    last_seen: str          = field(default_factory=_utcnow_iso)
    capabilities: List[str] = field(default_factory=list)
    current_task: Optional[str] = None
    active_task_count: int  = 0


@dataclass
class SharedKnowledge:
    id: str
    instance_id: str
    title: str
    content: str
    tags: List[str]    = field(default_factory=list)
    created_at: str    = field(default_factory=_utcnow_iso)
    updated_at: str    = field(default_factory=_utcnow_iso)
    version: int       = 1
    upvotes: int       = 0
    used_count: int    = 0
    expires_at: Optional[str] = None   # ISO — set for versioned old entries


# ── BM25 / TF-IDF helpers ────────────────────────────────────

def _tokenize(text: str) -> List[str]:
    """Simple whitespace + punctuation tokenizer."""
    return [w.lower() for w in text.replace("-", " ").split() if len(w) > 1]


def _build_tf(tokens: List[str]) -> Dict[str, float]:
    tf: Dict[str, float] = {}
    for t in tokens:
        tf[t] = tf.get(t, 0) + 1
    n = len(tokens) or 1
    return {k: v / n for k, v in tf.items()}


def _bm25_score(
    query_tokens: List[str],
    doc_tokens: List[str],
    df: Dict[str, int],
    num_docs: int,
    avg_dl: float,
    k1: float = 1.5,
    b: float = 0.75,
) -> float:
    """BM25 relevance score for one document."""
    score = 0.0
    dl = len(doc_tokens)
    tf_map: Dict[str, int] = {}
    for t in doc_tokens:
        tf_map[t] = tf_map.get(t, 0) + 1

    for term in query_tokens:
        if term not in tf_map:
            continue
        tf = tf_map[term]
        idf = log((num_docs - df.get(term, 0) + 0.5) / (df.get(term, 0) + 0.5) + 1)
        numerator = tf * (k1 + 1)
        denominator = tf + k1 * (1 - b + b * dl / (avg_dl or 1))
        score += idf * numerator / denominator
    return score


class TeamNetwork:
    """Team shared knowledge network for multi-instance collaboration."""

    KNOWLEDGE_OLD_VERSION_TTL_DAYS = 7

    def __init__(self, working_memory: WorkingMemory):
        self.working = working_memory
        self.instance_id   = os.getenv("PROSPER_INSTANCE_ID", f"inst_{uuid.uuid4().hex[:8]}")
        self.instance_name = os.getenv("PROSPER_INSTANCE_NAME", "Prosper")
        self.instance_url  = os.getenv("PROSPER_INSTANCE_URL", "http://localhost:8000")
        self.instance_secret = os.getenv("PROSPER_SECRET_KEY", "")
        self._known_instances: Dict[str, TeamInstance] = {}
        self._capabilities = ["research", "code", "plan", "analyze", "autonomous"]
        self._hb_task: Optional[asyncio.Task] = None
        self._hb_stop = asyncio.Event()
        self._cleanup_task: Optional[asyncio.Task] = None

    # ── Lifespan ──────────────────────────────────────────────

    def start(self) -> None:
        if self._hb_task is None or self._hb_task.done():
            self._hb_stop.clear()
            self._hb_task = asyncio.create_task(self._heartbeat())
        if self._cleanup_task is None or self._cleanup_task.done():
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())

    async def stop(self) -> None:
        self._hb_stop.set()
        for task in (self._hb_task, self._cleanup_task):
            if task and not task.done():
                task.cancel()
                try:
                    await task
                except (asyncio.CancelledError, Exception):
                    pass

    # ── Registration & discovery ──────────────────────────────

    async def register_with_team(self, team_discovery_url: str) -> bool:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(
                    f"{team_discovery_url}/team/register",
                    headers={"X-Prosper-Secret": self.instance_secret},
                    json={
                        "instance_id": self.instance_id,
                        "name": self.instance_name,
                        "url": self.instance_url,
                        "capabilities": self._capabilities,
                    },
                )
                return resp.status_code == 200
        except Exception:
            await self._register_in_redis()
            return True

    async def _register_in_redis(self) -> None:
        await self.working.set(f"team:instance:{self.instance_id}", {
            "id":           self.instance_id,
            "name":         self.instance_name,
            "url":          self.instance_url,
            "status":       InstanceStatus.ONLINE.value,
            "last_seen":    _utcnow_iso(),
            "capabilities": self._capabilities,
            "active_task_count": 0,
        })

    async def discover_instances(self) -> List[TeamInstance]:
        instances: List[TeamInstance] = []
        try:
            keys = await self.working.keys("team:instance:*")
            for key in keys:
                data = await self.working.get(key)
                if data and data.get("id") != self.instance_id:
                    instance = TeamInstance(
                        id=data.get("id", ""),
                        name=data.get("name", ""),
                        url=data.get("url", ""),
                        secret=data.get("secret", ""),
                        status=InstanceStatus(data.get("status", "online")),
                        last_seen=data.get("last_seen", ""),
                        capabilities=data.get("capabilities", []),
                        active_task_count=data.get("active_task_count", 0),
                    )
                    instances.append(instance)
                    self._known_instances[instance.id] = instance
        except Exception as e:
            print(f"discover_instances failed: {e}")
        return instances

    # ── Knowledge sharing ─────────────────────────────────────

    async def share_knowledge(
        self,
        title: str,
        content: str,
        tags: Optional[List[str]] = None,
        knowledge_id: Optional[str] = None,
    ) -> str:
        """
        Share a new knowledge crystal or update an existing one (by knowledge_id).
        On update: old version is archived with an expiry timestamp.
        """
        tags = tags or []
        now = _utcnow_iso()

        if knowledge_id:
            existing = await self.working.get(f"team:knowledge:{knowledge_id}")
            if existing:
                # Archive the old version
                old_version = existing.get("version", 1)
                archive_key = f"team:knowledge_archive:{knowledge_id}:v{old_version}"
                expire_at = (
                    datetime.now(timezone.utc)
                    + timedelta(days=self.KNOWLEDGE_OLD_VERSION_TTL_DAYS)
                ).isoformat()
                await self.working.set(archive_key, {**existing, "expires_at": expire_at})

                # Save updated version
                updated = {
                    **existing,
                    "title":      title,
                    "content":    content,
                    "tags":       tags,
                    "updated_at": now,
                    "version":    old_version + 1,
                }
                await self.working.set(f"team:knowledge:{knowledge_id}", updated)
                shared = SharedKnowledge(**{k: updated[k] for k in SharedKnowledge.__dataclass_fields__ if k in updated})
                await self._broadcast_knowledge(shared)
                return knowledge_id

        # New knowledge
        new_id = knowledge_id or f"know_{uuid.uuid4().hex[:12]}"
        shared = SharedKnowledge(
            id=new_id,
            instance_id=self.instance_id,
            title=title,
            content=content,
            tags=tags,
        )
        payload = {
            "id":          shared.id,
            "instance_id": shared.instance_id,
            "title":       shared.title,
            "content":     shared.content,
            "tags":        shared.tags,
            "created_at":  shared.created_at,
            "updated_at":  shared.updated_at,
            "version":     shared.version,
            "upvotes":     0,
            "used_count":  0,
        }
        await self.working.set(f"team:knowledge:{new_id}", payload)
        await self._broadcast_knowledge(shared)
        return new_id

    async def _broadcast_knowledge(self, knowledge: SharedKnowledge) -> None:
        """Broadcast to all known peers. Track acknowledgments in Redis."""
        ack_key = f"team:broadcast_ack:{knowledge.id}"

        async def _send(instance: TeamInstance) -> bool:
            try:
                async with httpx.AsyncClient(timeout=10) as client:
                    resp = await client.post(
                        f"{instance.url}/team/receive_knowledge",
                        headers={"X-Prosper-Secret": instance.secret or self.instance_secret},
                        json={
                            "id":          knowledge.id,
                            "instance_id": knowledge.instance_id,
                            "title":       knowledge.title,
                            "content":     knowledge.content,
                            "tags":        knowledge.tags,
                            "created_at":  knowledge.created_at,
                            "version":     knowledge.version,
                        },
                    )
                    return resp.status_code == 200
            except Exception:
                return False

        results = await asyncio.gather(
            *(_send(i) for i in self._known_instances.values()),
            return_exceptions=True,
        )
        acked = sum(1 for r in results if r is True)
        # Store ack count for observability
        await self.working.set(ack_key, {
            "knowledge_id": knowledge.id,
            "acked": acked,
            "total_peers": len(self._known_instances),
            "broadcast_at": _utcnow_iso(),
        })

    # ── BM25 Semantic Search ───────────────────────────────────

    async def search_team_knowledge(
        self,
        query: str,
        tags: Optional[List[str]] = None,
        top_k: int = 20,
    ) -> List[Dict]:
        local_results = await self._search_local_knowledge(query, tags, top_k=top_k * 2)
        remote_lists = await asyncio.gather(
            *(self._search_remote_instance(i, query, tags) for i in self._known_instances.values()),
            return_exceptions=True,
        )
        results: List[Dict] = list(local_results)
        for r in remote_lists:
            if isinstance(r, list):
                results.extend(r)

        # Deduplicate by id
        seen = set()
        unique = []
        for item in results:
            if item.get("id") not in seen:
                seen.add(item.get("id"))
                unique.append(item)

        # Final ranking: BM25 score * (1 + log(1 + upvotes + used_count))
        for item in unique:
            pop_boost = 1 + log(1 + item.get("upvotes", 0) + item.get("used_count", 0))
            item["_final_score"] = item.get("_bm25_score", 0.0) * pop_boost

        unique.sort(key=lambda x: x["_final_score"], reverse=True)
        return unique[:top_k]

    async def _search_local_knowledge(
        self,
        query: str,
        tags: Optional[List[str]] = None,
        top_k: int = 40,
    ) -> List[Dict]:
        keys = await self.working.keys("team:knowledge:*")
        if not keys:
            return []

        # Load all documents
        docs = []
        for key in keys:
            data = await self.working.get(key)
            if data:
                docs.append(data)

        if not docs:
            return []

        # Filter by tags first if specified
        if tags:
            docs = [d for d in docs if any(t in d.get("tags", []) for t in tags)]

        # Build corpus for BM25
        corpus = [
            _tokenize(f"{d.get('title', '')} {d.get('content', '')}")
            for d in docs
        ]

        # Document frequency
        df: Dict[str, int] = {}
        for tokens in corpus:
            for t in set(tokens):
                df[t] = df.get(t, 0) + 1

        num_docs = len(corpus)
        avg_dl = sum(len(t) for t in corpus) / num_docs if num_docs else 1
        query_tokens = _tokenize(query)

        # Score each document
        scored = []
        for i, (doc, doc_tokens) in enumerate(zip(docs, corpus)):
            score = _bm25_score(query_tokens, doc_tokens, df, num_docs, avg_dl)
            if score > 0:
                result = dict(doc)
                result["_bm25_score"] = score
                scored.append(result)

        scored.sort(key=lambda x: x["_bm25_score"], reverse=True)
        return scored[:top_k]

    async def _search_remote_instance(
        self,
        instance: TeamInstance,
        query: str,
        tags: Optional[List[str]] = None,
    ) -> List[Dict]:
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    f"{instance.url}/team/search",
                    headers={"X-Prosper-Secret": instance.secret or self.instance_secret},
                    json={"query": query, "tags": tags},
                )
                if resp.status_code == 200:
                    return resp.json().get("results", [])
        except Exception:
            pass
        return []

    async def upvote_knowledge(self, knowledge_id: str) -> bool:
        data = await self.working.get(f"team:knowledge:{knowledge_id}")
        if not data:
            return False
        data["upvotes"] = data.get("upvotes", 0) + 1
        await self.working.set(f"team:knowledge:{knowledge_id}", data)
        return True

    async def mark_knowledge_used(self, knowledge_id: str) -> None:
        data = await self.working.get(f"team:knowledge:{knowledge_id}")
        if data:
            data["used_count"] = data.get("used_count", 0) + 1
            await self.working.set(f"team:knowledge:{knowledge_id}", data)

    # ── Task delegation ────────────────────────────────────────

    async def delegate_task(
        self,
        task: str,
        target_instance_id: Optional[str] = None,
    ) -> Dict:
        target = (
            self._known_instances.get(target_instance_id)
            if target_instance_id
            else await self._find_best_instance(task)
        )
        if not target:
            return {"success": False, "error": "No suitable instance found"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(
                    f"{target.url}/autonomous/task",
                    headers={"X-Prosper-Secret": target.secret or self.instance_secret},
                    json={"goal": task, "duration_hours": 2},
                )
                if resp.status_code == 200:
                    # Update local tracking
                    target.active_task_count += 1
                    return {
                        "success":  True,
                        "instance": target.name,
                        "task_id":  resp.json().get("task_id"),
                    }
        except Exception as e:
            return {"success": False, "error": str(e)}
        return {"success": False, "error": "Failed to delegate"}

    async def _find_best_instance(self, task: str) -> Optional[TeamInstance]:
        """
        Score instances by:
          1. Capability match (3 pts per matching keyword)
          2. Status (IDLE > ONLINE > BUSY)
          3. Active task load (fewer = better)
        """
        task_lower = task.lower()
        best_score, best_instance = -1.0, None
        status_bonus = {
            InstanceStatus.IDLE:   10,
            InstanceStatus.ONLINE: 5,
            InstanceStatus.BUSY:   1,
            InstanceStatus.OFFLINE: -999,
        }
        for instance in self._known_instances.values():
            if instance.status == InstanceStatus.OFFLINE:
                continue
            score = float(status_bonus.get(instance.status, 0))
            caps = [c.lower() for c in instance.capabilities]
            for kw in ("research", "code", "plan", "analyze", "scrape", "build"):
                if kw in task_lower and kw in caps:
                    score += 3
            # Penalise busy instances proportionally to load
            score -= instance.active_task_count * 2
            if score > best_score:
                best_score, best_instance = score, instance
        return best_instance

    # ── Coordinated research ───────────────────────────────────

    async def coordinate_research(self, topic: str) -> Dict:
        """
        Distribute sub-topics to instances matching their declared capabilities.
        Falls back to round-robin if no capability signals match.
        """
        sub_topics = await self._break_into_subtopics(topic)
        instances = list(self._known_instances.values())
        if not instances:
            return {"error": "No team instances available"}

        # Assign each sub-topic to the best available instance
        assignments: List[Tuple[TeamInstance, str]] = []
        for sub in sub_topics[:len(instances) * 2]:  # allow each instance 2 sub-topics max
            best = await self._find_best_instance(sub)
            if best:
                assignments.append((best, sub))
                best.active_task_count += 1

        if not assignments:
            # Fallback to round-robin
            assignments = [
                (instances[i % len(instances)], st)
                for i, st in enumerate(sub_topics[: len(instances)])
            ]

        async def _ask(inst: TeamInstance, st: str):
            try:
                async with httpx.AsyncClient(timeout=60) as client:
                    resp = await client.post(
                        f"{inst.url}/search",
                        headers={"X-Prosper-Secret": inst.secret or self.instance_secret},
                        json={"query": st, "synthesize": True},
                    )
                    if resp.status_code == 200:
                        return inst.name, resp.json()
            except Exception:
                pass
            return inst.name, None

        pairs = await asyncio.gather(*[_ask(inst, st) for inst, st in assignments])
        results = {name: data for name, data in pairs if data is not None}

        if not results:
            return {"error": "No results from team"}

        synthesis = await self._synthesize_coordinated_research(topic, results)

        # Share the synthesis as team knowledge
        await self.share_knowledge(
            title=f"Coordinated Research: {topic[:80]}",
            content=synthesis,
            tags=["research", "coordinated", *topic.lower().split()[:3]],
        )

        return {
            "topic":      topic,
            "sub_topics": sub_topics,
            "results":    results,
            "synthesis":  synthesis,
        }

    async def _break_into_subtopics(self, topic: str) -> List[str]:
        from core.llm import llm_call
        prompt = f"""Break this topic into 4-6 researchable sub-topics that can be researched in parallel.

TOPIC: {topic}

List only the sub-topics, one per line, no numbering."""
        result = await llm_call(prompt, mode="default")
        return [line.strip() for line in result.split("\n") if line.strip()][:6]

    async def _synthesize_coordinated_research(self, topic: str, results: Dict) -> str:
        from core.llm import llm_call
        combined = "\n\n---\n\n".join(
            f"From {name}: {data.get('knowledge_crystal', data.get('result', ''))}"
            for name, data in results.items()
        )
        prompt = f"""Synthesise these research results from multiple sources into one comprehensive report.

ORIGINAL TOPIC: {topic}

RESULTS:
{combined[:5000]}

Create a unified research report."""
        return await llm_call(
            prompt,
            system="You are a research synthesizer. Combine multiple sources into one coherent report.",
            mode="research",
        )

    # ── Heartbeat & cleanup ────────────────────────────────────

    async def _heartbeat(self) -> None:
        while not self._hb_stop.is_set():
            try:
                await self._register_in_redis()
                await self.discover_instances()
            except Exception as e:
                print(f"[TeamNetwork] heartbeat error: {e}")
            try:
                await asyncio.wait_for(self._hb_stop.wait(), timeout=30)
            except asyncio.TimeoutError:
                pass

    async def _cleanup_loop(self) -> None:
        """Periodically remove expired archived knowledge versions."""
        while not self._hb_stop.is_set():
            try:
                await self._purge_expired_knowledge()
            except Exception as e:
                print(f"[TeamNetwork] cleanup error: {e}")
            await asyncio.sleep(3600)  # run hourly

    async def _purge_expired_knowledge(self) -> None:
        """Delete archived knowledge entries whose expires_at has passed."""
        keys = await self.working.keys("team:knowledge_archive:*")
        now = datetime.now(timezone.utc)
        purged = 0
        for key in keys:
            data = await self.working.get(key)
            if not data:
                continue
            expires_at_str = data.get("expires_at")
            if not expires_at_str:
                continue
            try:
                expires_at = datetime.fromisoformat(expires_at_str)
                if expires_at.tzinfo is None:
                    expires_at = expires_at.replace(tzinfo=timezone.utc)
                if now > expires_at:
                    await self.working.delete(key)
                    purged += 1
            except Exception:
                pass
        if purged:
            print(f"[TeamNetwork] Purged {purged} expired knowledge archive(s).")

    # ── Status ─────────────────────────────────────────────────

    async def get_team_status(self) -> Dict:
        instances = [
            {
                "id":               inst.id,
                "name":             inst.name,
                "status":           inst.status.value,
                "last_seen":        inst.last_seen,
                "capabilities":     inst.capabilities,
                "current_task":     inst.current_task,
                "active_task_count": inst.active_task_count,
            }
            for inst in self._known_instances.values()
        ]
        return {
            "my_instance":      self.instance_id,
            "my_name":          self.instance_name,
            "known_instances":  len(instances),
            "instances":        instances,
        }

    async def mark_busy(self, task: str) -> None:
        if self.instance_id in self._known_instances:
            inst = self._known_instances[self.instance_id]
            inst.status = InstanceStatus.BUSY
            inst.current_task = task
            inst.active_task_count += 1

    async def mark_idle(self) -> None:
        if self.instance_id in self._known_instances:
            inst = self._known_instances[self.instance_id]
            inst.status = InstanceStatus.IDLE
            inst.current_task = None
            inst.active_task_count = max(0, inst.active_task_count - 1)
