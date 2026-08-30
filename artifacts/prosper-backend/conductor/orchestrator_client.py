"""Thin HTTP client to the Prosper orchestrator.

Conductor talks to the orchestrator the same way the UI does — over HTTP
with the X-Prosper-Secret header. The orchestrator never needs to know it
is being driven by the conductor.

Uses ASYNC httpx to avoid deadlocking the event loop when running in-process.
"""
from __future__ import annotations
import os
from typing import Any, Optional

import httpx


class OrchestratorError(RuntimeError):
    pass


class OrchestratorClient:
    def __init__(
        self,
        base_url: Optional[str] = None,
        secret: Optional[str] = None,
        timeout: float = 600.0,
    ):
        self.base_url = (base_url or os.environ.get("PROSPER_API_BASE", "http://127.0.0.1:8000")).rstrip("/")
        # Use PROSPER_SECRET_KEY (the server's expected header) with fallback to PROSPER_SECRET
        self.secret = secret if secret is not None else os.environ.get("PROSPER_SECRET_KEY") or os.environ.get("PROSPER_SECRET", "")
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        return self._client

    def _headers(self) -> dict[str, str]:
        return {
            "Content-Type":     "application/json",
            "X-Prosper-Secret": self.secret,
        }

    async def _request(self, method: str, path: str, json: Optional[dict] = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        client = await self._get_client()
        try:
            res = await client.request(method, url, json=json, headers=self._headers())
        except httpx.HTTPError as e:
            raise OrchestratorError(f"Network error calling {method} {path}: {e}") from e
        if res.status_code >= 400:
            raise OrchestratorError(f"{method} {path} -> HTTP {res.status_code}: {res.text[:500]}")
        try:
            return res.json()
        except Exception as e:
            raise OrchestratorError(f"{method} {path} returned non-JSON: {e}") from e

    async def health(self) -> dict[str, Any]:
        url = f"{self.base_url}/health"
        client = await self._get_client()
        try:
            res = await client.get(url, timeout=10)
        except httpx.HTTPError as e:
            raise OrchestratorError(f"Cannot reach orchestrator at {self.base_url}: {e}") from e
        if res.status_code >= 400:
            raise OrchestratorError(f"GET /health -> HTTP {res.status_code}")
        return res.json()

    async def status(self) -> dict[str, Any]:
        return await self._request("GET", "/status")

    async def think(self, goal: str, constraints: Optional[list[str]] = None) -> dict[str, Any]:
        return await self._request("POST", "/think", {
            "goal": goal,
            "constraints": constraints or [],
            "stream": False,
        })

    async def code(self, task: str, language: str = "python", run: bool = False) -> dict[str, Any]:
        return await self._request("POST", "/code", {
            "task": task,
            "language": language,
            "run": run,
        })

    async def archive(self, title: Optional[str] = None, tags: Optional[list[str]] = None) -> dict[str, Any]:
        return await self._request("POST", "/archive", {
            "title": title,
            "tags": tags or [],
        })

    async def remember(self, query: str, depth: str = "Working") -> dict[str, Any]:
        return await self._request("POST", "/remember", {
            "query": query,
            "depth": depth,
            "graph_depth": 1,
            "synthesize": True,
        })

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None
