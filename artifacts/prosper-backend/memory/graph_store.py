"""
Prosper Local Graph Store (v3 — T1-D upgrade)

NetworkX MultiDiGraph with async I/O, debounced incremental persistence,
crystal_id back-references, efficient bidirectional traversal, and entity
seeding for GraphRAG-style retrieval.

Upgrade T1-D: Semantic entity seeding via embedding cosine similarity.

  find_entities_semantic(query) embeds the query and all graph node names
  (lazily, with an in-memory + disk-persisted cache), then returns the
  most semantically similar nodes. This replaces the substring scan that
  missed conceptually related entities with different surface forms.

  The legacy find_entities() substring method is retained for backward
  compatibility and as a fast-path fallback when embeddings are unavailable.

  Entity embeddings are cached in prosper_entity_embeddings.json alongside
  the graph file, and rebuilt incrementally as new nodes are added.
"""

import os
from core.paths import DATA_ROOT
import json
import asyncio
import math
from typing import Optional

import networkx as nx

from core.embeddings import aembed_batch

MEMORY_DIR            = os.getenv("PROSPER_MEMORY_DIR", f"{DATA_ROOT}/memory")
GRAPH_PATH            = os.path.join(MEMORY_DIR, "prosper_graph.json")
ENTITY_EMB_PATH       = os.path.join(MEMORY_DIR, "prosper_entity_embeddings.json")

FLUSH_DEBOUNCE_S      = 5.0
FLUSH_MAX_DIRTY       = 25

# How many entity names to embed in one aembed_batch call during indexing
ENTITY_EMBED_BATCH_SZ = 64

# Minimum cosine score for semantic entity search results
ENTITY_SEMANTIC_THRESHOLD = 0.30


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(x * x for x in b))
    if mag_a == 0.0 or mag_b == 0.0:
        return 0.0
    return dot / (mag_a * mag_b)


class LocalGraphStore:
    """Directed multi-graph of (subject, predicate, object) triplets."""

    def __init__(self):
        self.graph: nx.MultiDiGraph                 = nx.MultiDiGraph()
        self._dirty: int                            = 0
        self._lock                                  = asyncio.Lock()
        self._flush_task: Optional[asyncio.Task]    = None

        # T1-D: entity embedding cache { node_name: [float, ...] }
        self._entity_embeddings: dict[str, list[float]] = {}
        self._embed_dirty: set[str]                     = set()   # nodes needing embedding
        self._embed_lock                                = asyncio.Lock()
        self._embed_task: Optional[asyncio.Task]        = None

        self._init_store()

    # ── Lifecycle ─────────────────────────────────────────
    def _init_store(self):
        os.makedirs(MEMORY_DIR, exist_ok=True)
        if not os.path.exists(GRAPH_PATH):
            print("🆕 Creating new graph memory.")
        else:
            try:
                with open(GRAPH_PATH, "r") as f:
                    data = json.load(f)
                g = nx.node_link_graph(data)
                if not g.is_multigraph():
                    upgraded = nx.MultiDiGraph()
                    upgraded.add_nodes_from(g.nodes(data=True))
                    for u, v, d in g.edges(data=True):
                        pred = d.get("predicate") or "related_to"
                        upgraded.add_edge(u, v, key=pred, **d)
                    g = upgraded
                self.graph = g
                print(
                    f"📊 Graph loaded: {g.number_of_nodes()} nodes, "
                    f"{g.number_of_edges()} edges."
                )
            except Exception as e:
                print(f"⚠️ Graph load failed ({e}); starting fresh.")
                self.graph = nx.MultiDiGraph()

        # Load entity embedding cache
        if os.path.exists(ENTITY_EMB_PATH):
            try:
                with open(ENTITY_EMB_PATH, "r") as f:
                    self._entity_embeddings = json.load(f)
                print(
                    f"🔢 Entity embedding cache loaded: "
                    f"{len(self._entity_embeddings)} nodes."
                )
            except Exception as e:
                print(f"⚠️ Entity embedding cache load failed ({e}); rebuilding.")
                self._entity_embeddings = {}

        # Mark nodes that are in the graph but not yet embedded
        for node in self.graph.nodes:
            if node not in self._entity_embeddings:
                self._embed_dirty.add(node)

        if self._embed_dirty:
            print(
                f"🔄 {len(self._embed_dirty)} entity nodes queued for embedding."
            )

    async def _persist(self):
        async with self._lock:
            data = nx.node_link_data(self.graph)
            await asyncio.to_thread(_atomic_write_json, GRAPH_PATH, data)
            self._dirty = 0

    async def _persist_embeddings(self):
        async with self._embed_lock:
            await asyncio.to_thread(
                _atomic_write_json, ENTITY_EMB_PATH, self._entity_embeddings
            )

    async def _maybe_flush(self):
        self._dirty += 1
        if self._dirty >= FLUSH_MAX_DIRTY:
            await self._persist()
            return
        if self._flush_task and not self._flush_task.done():
            return

        async def _debounced():
            try:
                await asyncio.sleep(FLUSH_DEBOUNCE_S)
                if self._dirty:
                    await self._persist()
            except asyncio.CancelledError:
                pass

        self._flush_task = asyncio.create_task(_debounced())

    async def flush(self):
        if self._flush_task and not self._flush_task.done():
            self._flush_task.cancel()
        await self._persist()
        await self._persist_embeddings()

    # ── T1-D: Entity embedding maintenance ────────────────
    def _schedule_entity_embed(self, *nodes: str):
        """Queue node names for background embedding."""
        for n in nodes:
            if n not in self._entity_embeddings:
                self._embed_dirty.add(n)

        if self._embed_task and not self._embed_task.done():
            return  # already scheduled

        async def _background_embed():
            try:
                await asyncio.sleep(2.0)  # short debounce
                await self._embed_pending()
            except asyncio.CancelledError:
                pass
            except Exception as e:
                print(f"⚠️ Background entity embedding failed: {e}")

        self._embed_task = asyncio.create_task(_background_embed())

    async def _embed_pending(self):
        """Embed all queued node names in batches."""
        if not self._embed_dirty:
            return

        pending = list(self._embed_dirty)
        self._embed_dirty.clear()

        for i in range(0, len(pending), ENTITY_EMBED_BATCH_SZ):
            batch = pending[i : i + ENTITY_EMBED_BATCH_SZ]
            try:
                vecs = await aembed_batch(batch)
                for name, vec in zip(batch, vecs):
                    self._entity_embeddings[name] = (
                        vec.tolist() if hasattr(vec, "tolist") else list(vec)
                    )
            except Exception as e:
                print(f"⚠️ Entity embed batch failed: {e}")
                # re-queue on failure
                self._embed_dirty.update(batch)

        await self._persist_embeddings()

    # ── Mutations ─────────────────────────────────────────
    async def add_triplet(
        self,
        subject: str,
        predicate: str,
        obj: str,
        metadata: dict | None = None,
    ) -> None:
        if not subject or not predicate or not obj:
            return
        s, p, o = subject.strip(), predicate.strip(), obj.strip()
        if not s or not p or not o:
            return

        if not self.graph.has_node(s):
            self.graph.add_node(s, type="entity")
        if not self.graph.has_node(o):
            self.graph.add_node(o, type="entity")

        attrs = {"predicate": p, **(metadata or {})}
        self.graph.add_edge(s, o, key=p, **attrs)

        crystal_id = (metadata or {}).get("source_crystal_id")
        if crystal_id:
            for node in (s, o):
                cids = self.graph.nodes[node].setdefault("crystal_ids", [])
                if crystal_id not in cids:
                    cids.append(crystal_id)

        # T1-D: queue new nodes for background embedding
        self._schedule_entity_embed(s, o)

        await self._maybe_flush()

    async def remove_by_crystal(self, crystal_id: str) -> int:
        edges_to_drop = [
            (u, v, k) for u, v, k, d in self.graph.edges(keys=True, data=True)
            if d.get("source_crystal_id") == crystal_id
        ]
        for u, v, k in edges_to_drop:
            self.graph.remove_edge(u, v, key=k)

        for node in list(self.graph.nodes):
            cids = self.graph.nodes[node].get("crystal_ids", [])
            if crystal_id in cids:
                remaining = [c for c in cids if c != crystal_id]
                if remaining:
                    self.graph.nodes[node]["crystal_ids"] = remaining
                else:
                    self.graph.nodes[node].pop("crystal_ids", None)
            if (
                self.graph.degree(node) == 0
                and not self.graph.nodes[node].get("crystal_ids")
            ):
                self.graph.remove_node(node)
                self._entity_embeddings.pop(node, None)

        if edges_to_drop:
            await self._maybe_flush()
        return len(edges_to_drop)

    async def add_triplets(self, crystal_id: str, triplets: list[dict]) -> int:
        """Add multiple triplets at once. Each triplet should have subject, predicate, object."""
        if not triplets:
            return 0

        count = 0
        for t in triplets:
            subject = t.get("subject")
            predicate = t.get("predicate")
            obj = t.get("object")
            if subject and predicate and obj:
                await self.add_triplet(
                    subject=subject,
                    predicate=predicate,
                    obj=obj,
                    metadata={"source_crystal_id": crystal_id}
                )
                count += 1
        return count

    # ── Queries ───────────────────────────────────────────
    async def get_related(self, entity: str, depth: int = 1) -> list[dict]:
        """BFS in both directions up to ``depth`` hops."""
        if not entity or entity not in self.graph:
            return []

        results: list[dict]  = []
        seen: set[tuple]     = set()
        frontier: set[str]   = {entity}
        visited: set[str]    = {entity}

        for _ in range(max(1, depth)):
            next_frontier: set[str] = set()
            for node in frontier:
                for _, target, key, data in self.graph.out_edges(
                    node, keys=True, data=True
                ):
                    sig = (node, key, target, "out")
                    if sig in seen:
                        continue
                    seen.add(sig)
                    results.append({
                        "source":       node,
                        "relationship": data.get("predicate", key),
                        "target":       target,
                        "metadata": {
                            k: v for k, v in data.items() if k != "predicate"
                        },
                    })
                    if target not in visited:
                        next_frontier.add(target)

                for source, _, key, data in self.graph.in_edges(
                    node, keys=True, data=True
                ):
                    sig = (source, key, node, "in")
                    if sig in seen:
                        continue
                    seen.add(sig)
                    results.append({
                        "source":       source,
                        "relationship": data.get("predicate", key),
                        "target":       node,
                        "metadata": {
                            k: v for k, v in data.items() if k != "predicate"
                        },
                    })
                    if source not in visited:
                        next_frontier.add(source)

            visited |= next_frontier
            frontier = next_frontier
            if not frontier:
                break
        return results

    def find_entities(self, query: str, limit: int = 10) -> list[str]:
        """Legacy substring scan. Used as fallback when embeddings unavailable."""
        q = (query or "").lower().strip()
        if not q:
            return []
        words = [w for w in q.split() if len(w) > 2]
        scored: list[tuple[float, str]] = []
        for node in self.graph.nodes:
            n_lower = node.lower()
            if q == n_lower:
                scored.append((1000.0, node))
                continue
            if q in n_lower:
                scored.append((100.0 + len(q) / max(1, len(n_lower)), node))
                continue
            hits = sum(1 for w in words if w in n_lower)
            if hits:
                scored.append((float(hits), node))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [n for _, n in scored[:limit]]

    async def find_entities_semantic(self, query: str, limit: int = 10) -> list[str]:
        """
        T1-D: Semantic entity search via embedding cosine similarity.

        Embeds the query and scores all cached node embeddings. Falls back
        to embedding any un-cached nodes on-demand in a single batch call.
        Falls back to substring find_entities() if no embeddings exist yet.
        """
        if not query or not self.graph.number_of_nodes():
            return []

        # Flush any pending embeddings before searching
        if self._embed_dirty:
            await self._embed_pending()

        if not self._entity_embeddings:
            # No embeddings available yet — use substring fallback
            return self.find_entities(query, limit=limit)

        try:
            q_vecs = await aembed_batch([query])
            q_vec = (
                q_vecs[0].tolist()
                if hasattr(q_vecs[0], "tolist")
                else list(q_vecs[0])
            )
        except Exception as e:
            print(f"⚠️ Query embedding failed in find_entities_semantic: {e}")
            return self.find_entities(query, limit=limit)

        scored: list[tuple[float, str]] = []
        for node, emb in self._entity_embeddings.items():
            if node not in self.graph:
                continue
            sim = _cosine(q_vec, emb)
            if sim >= ENTITY_SEMANTIC_THRESHOLD:
                scored.append((sim, node))

        # Blend with exact substring matches to keep precision
        exact_matches = set(self.find_entities(query, limit=5))
        for node in exact_matches:
            if not any(n == node for _, n in scored):
                scored.append((0.95, node))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [n for _, n in scored[:limit]]

    def crystals_for_entity(self, entity: str) -> list[str]:
        if entity not in self.graph:
            return []
        return list(self.graph.nodes[entity].get("crystal_ids", []))

    def stats(self) -> dict:
        return {
            "layer":              "graph",
            "type":               "local",
            "technology":         "NetworkX MultiDiGraph + entity embeddings (T1-D)",
            "nodes":              self.graph.number_of_nodes(),
            "edges":              self.graph.number_of_edges(),
            "embedded_entities":  len(self._entity_embeddings),
            "pending_embed":      len(self._embed_dirty),
            "memory_dir":         MEMORY_DIR,
            "pending_writes":     self._dirty,
        }


def _atomic_write_json(path: str, data) -> None:
    tmp = f"{path}.tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)
