"""Discover HTTP client — the planner-facing API for the Discover
research crawler (Desktop/Prosper/Discover). Replaces Thrive's
inline corpus fallback when THRIVE_DISCOVER_URL is set.

Surfaced tools via the planner path:
  - start_research(query|seedUrls) -> researchId
  - wait_for_report(id) -> {markdown, sections}
  - stop/pause/resume

The client also forwards Discover's live WebSocket crawl stream into
the chat (per-page scraped content published as `tool_output` events)
when a chat service is wired in. WebSocket is opened lazily, one per
research, and closed on completion.

If Discover is unreachable, the caller falls back to the corpus
path — Discover is a non-load-bearing adapter, not a hard dependency.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

LOG = logging.getLogger("thrive.research.discover")


class DiscoverError(Exception):
    pass


class DiscoverClient:
    def __init__(self, base_url: str, token: str = "",
                 chat: Any | None = None, session_id: str = ""):
        self.base = base_url.rstrip("/")
        self.token = token
        self.chat = chat
        self.session_id = session_id
        # httpx imported lazily so this module is usable in unit tests
        # without the dependency
        self._client = None

    async def _http(self):
        if self._client is None:
            import httpx
            headers = {"Content-Type": "application/json"}
            if self.token:
                headers["Authorization"] = f"Bearer {self.token}"
            self._client = httpx.AsyncClient(
                base_url=self.base, headers=headers, timeout=30.0)
        return self._client

    async def aclose(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def start_research(self, query: str = "",
                             seed_urls: list[str] | None = None,
                             max_depth: int = 2,
                             max_pages: int = 20) -> str:
        body: dict = {"maxDepth": max_depth, "maxPages": max_pages,
                      "maxBranchesPerPage": 5, "respectRobots": True}
        if query:
            body["query"] = query
        if seed_urls:
            body["seedUrls"] = seed_urls
        if not query and not seed_urls:
            raise DiscoverError("start_research needs query or seedUrls")
        c = await self._http()
        r = await c.post("/research/start", json=body)
        if r.status_code >= 400:
            raise DiscoverError(
                f"start_research {r.status_code}: {r.text[:200]}")
        data = r.json()
        rid = data["researchId"]
        # open the live stream in the background
        if self.chat is not None and self.session_id:
            asyncio.create_task(self._stream(rid, data.get("websocketUrl",
                                                          "")))
        return rid

    async def get_research(self, research_id: str) -> dict:
        c = await self._http()
        r = await c.get(f"/research/{research_id}")
        r.raise_for_status()
        return r.json()

    async def stop(self, research_id: str) -> dict:
        c = await self._http()
        r = await c.post(f"/research/{research_id}/stop")
        r.raise_for_status()
        return r.json()

    async def wait_for_report(self, research_id: str,
                              timeout_s: float = 600.0,
                              poll_s: float = 2.0) -> dict:
        """Poll the research until status != running, then fetch /
        research/{id}/report. Returns the report dict."""
        started = asyncio.get_event_loop().time()
        c = await self._http()
        while True:
            try:
                meta = await self.get_research(research_id)
            except Exception as e:                # noqa: BLE001
                raise DiscoverError(
                    f"poll research {research_id} failed: {e}") from e
            st = meta.get("status")
            if st != "running":
                break
            if asyncio.get_event_loop().time() - started > timeout_s:
                # give up polling; the orchestrator's tool-level timeout
                # will time us out and the loop will report partial
                raise DiscoverError(
                    f"research {research_id} still {st} after "
                    f"{timeout_s:.0f}s")
            await asyncio.sleep(poll_s)
        # fetch the synthesized report
        try:
            r = await c.post(f"/research/{research_id}/report",
                              json={"force": False}, timeout=120.0)
        except Exception as e:                    # noqa: BLE001
            raise DiscoverError(f"report fetch failed: {e}") from e
        if r.status_code == 404:
            # Discover has no synthesized report path; build one from
            # scraped sections
            sections = await self._scrape_sections(research_id)
            md = self._sections_to_markdown(sections)
            return {"markdown": md, "sections": sections,
                    "sources": self._sources_from_sections(sections)}
        r.raise_for_status()
        data = r.json()
        md = data.get("report", "")
        return {"markdown": md, "sections": [],
                "sources": []}

    async def _scrape_sections(self, research_id: str) -> list[dict]:
        c = await self._http()
        try:
            r = await c.post("/memory/search",
                              json={"query": "", "researchId":
                                    research_id, "limit": 50},
                              timeout=30.0)
            r.raise_for_status()
            rows = r.json()
        except Exception:                          # noqa: BLE001
            rows = []
        sections = []
        for row in (rows if isinstance(rows, list) else
                    rows.get("results", [])):
            text = (row.get("text") or row.get("content") or "").strip()
            if not text:
                continue
            sections.append({
                "title": row.get("title") or row.get("url", "untitled"),
                "content": text[:1500],
                "sources": [row.get("url", "")] if row.get("url") else []})
        return sections

    @staticmethod
    def _sections_to_markdown(sections: list[dict]) -> str:
        if not sections:
            return ("# Research report\n\n"
                    "The crawler finished but produced no scorable "
                    "content. Try broader seeds or higher maxPages.")
        lines = ["# Research report", ""]
        for i, s in enumerate(sections, 1):
            lines.append(f"## {i}. {s['title']}\n")
            lines.append(s["content"][:1200])
            for src in s.get("sources", []):
                if src:
                    lines.append(f"\n[Source]({src})")
            lines.append("")
        return "\n".join(lines)

    @staticmethod
    def _sources_from_sections(sections: list[dict]) -> list[str]:
        out: list[str] = []
        seen: set[str] = set()
        for s in sections:
            for u in s.get("sources", []):
                if u and u not in seen:
                    seen.add(u)
                    out.append(u)
        return out

    async def _stream(self, research_id: str, ws_url: str) -> None:
        """Open Discover's WebSocket and forward content_scraped
        events into the chat as tool_output messages. Best-effort;
        any error just logs and stops — never breaks the caller."""
        if not ws_url:
            return
        try:
            import websockets
        except ImportError:
            LOG.debug("websockets not installed; skipping Discover stream")
            return
        url = ws_url
        if not url.startswith(("ws://", "wss://")):
            # build from base if discover gave a relative path
            url = (self.base.replace("http://", "ws://")
                   .replace("https://", "wss://")) + ws_url
        try:
            async with websockets.connect(url, ping_interval=20) as ws:
                async for raw in ws:
                    try:
                        ev = json.loads(raw)
                    except (TypeError, ValueError):
                        continue
                    if ev.get("type") == "content_scraped":
                        d = ev.get("data") or {}
                        if self.chat is not None and self.session_id:
                            self.chat.add_event(
                                self.session_id, "tool_output",
                                f"📄 {d.get('title', d.get('url', ''))}",
                                payload={"url": d.get("url", ""),
                                         "snippet": (
                                             d.get("text", "")
                                             or d.get("snippet", ""))[:600]},
                                goal_id="")
        except Exception as e:                    # noqa: BLE001
            LOG.debug("discover stream closed: %s", e)
