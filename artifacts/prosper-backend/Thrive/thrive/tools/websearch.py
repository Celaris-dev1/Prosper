"""Live web research (phase 4) — keyless, deterministic, sandboxed.

Search uses the DuckDuckGo HTML endpoint (no API, no JS); page fetch is
size- and content-type-capped. EVERYTHING returned is untrusted DATA:
it passes through the write-time injection screen when crystallized and
carries [UNTRUSTED SOURCE] tags into reports.

Network failures degrade gracefully — callers fall back to the local
corpus so the goal loop stays offline-capable.
"""
from __future__ import annotations

import re
from urllib.parse import parse_qs, unquote, urlparse

_UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Thrive/0.1 Safari/537.36")

_RESULT_RE = re.compile(
    r'result__a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.S)
_SNIPPET_RE = re.compile(r'result__snippet[^>]*>(.*?)</a>', re.S)
_TAG_RE = re.compile(r"<[^>]+>")
_TITLE_TAG_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.S | re.I)
_SCRIPT_RE = re.compile(
    r"<(script|style|noscript|svg)[^>]*>.*?</\1>", re.S | re.I)

_MAX_FETCH_BYTES = 400_000
_MAX_PAGE_CHARS = 6_000


class WebResearcher:
    def __init__(self, timeout_s: float = 10.0):
        self.timeout_s = timeout_s
        self._client = None   # lazy; keeps import cost off tests

    # -- search -------------------------------------------------------------

    def search(self, query: str, max_results: int = 5) -> list[dict]:
        """Returns [{title,url,snippet}]; raises on network failure."""
        import httpx
        if self._client is None:
            self._client = httpx.Client(
                headers={"User-Agent": _UA}, timeout=self.timeout_s,
                follow_redirects=True)
        r = self._client.get("https://html.duckduckgo.com/html/",
                             params={"q": query})
        r.raise_for_status()
        return self.parse_results(r.text, max_results)

    @staticmethod
    def parse_results(html: str, max_results: int = 5) -> list[dict]:
        """Pure function over DDG html — unit-testable without network."""
        links = _RESULT_RE.findall(html)
        snips = [_TAG_RE.sub("", s).strip() for s in
                 _SNIPPET_RE.findall(html)]
        out = []
        for i, (href, title) in enumerate(links[:max_results]):
            url = WebResearcher._clean_ddg_href(href)
            if not url or not url.startswith(("http://", "https://")):
                continue
            out.append({
                "title": _TAG_RE.sub("", title).strip()[:200],
                "url": url,
                "snippet": snips[i][:500] if i < len(snips) else "",
            })
        return out

    @staticmethod
    def _clean_ddg_href(href: str) -> str:
        """DDG wraps targets as //duckduckgo.com/l/?uddg=<enc>. Unwrap;
        pass through direct hrefs unchanged."""
        href = href.strip()
        if "uddg=" in href:
            q = parse_qs(urlparse(href).query)
            enc = q.get("uddg", [""])[0]
            return unquote(enc) if enc else ""
        return href

    # -- fetch -----------------------------------------------------------------

    def fetch_text(self, url: str) -> str:
        """Page text extraction with hard caps. Raises on non-HTML."""
        import httpx
        if self._client is None:
            self._client = httpx.Client(
                headers={"User-Agent": _UA}, timeout=self.timeout_s,
                follow_redirects=True)
        with self._client.stream("GET", url) as r:
            ctype = r.headers.get("content-type", "")
            if "text/html" not in ctype and "text/plain" not in ctype \
                    and "application/xhtml" not in ctype:
                raise ValueError(f"non-text content-type: {ctype[:60]}")
            chunks, total = [], 0
            for chunk in r.iter_bytes():
                chunks.append(chunk)
                total += len(chunk)
                if total >= _MAX_FETCH_BYTES:
                    break
        raw = b"".join(chunks).decode("utf-8", errors="replace")
        return self.extract_text(raw)[:_MAX_PAGE_CHARS]

    @staticmethod
    def extract_text(html: str) -> str:
        """Pure tag-stripper: drops script/style blocks, collapses
        whitespace. Unit-testable without network."""
        html = _SCRIPT_RE.sub(" ", html)
        m = _TITLE_TAG_RE.search(html)
        body = _TAG_RE.sub(" ", html)
        body = re.sub(r"\s+", " ", body).strip()
        return body

    def close(self):
        if self._client is not None:
            self._client.close()
            self._client = None
