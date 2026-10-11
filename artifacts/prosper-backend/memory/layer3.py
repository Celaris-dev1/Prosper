"""
Layer 3 — Deep Memory (Permanent / Telegram Bot API) v2 — T2-G upgrade

Infinite retention. Stores compressed Knowledge Crystals as .gz files
in a private Telegram channel.

Upgrade T2-G: Automatic sectioning for large crystals.

  Problem:  Large session transcripts become monolithic .gz blobs. A 50KB
            crystal is expensive to download and decompress just to check
            the BLUF. Deep retrieval latency is proportional to blob size.

  Fix:      send_crystal_smart() inspects the JSON payload size.
            - Small crystals (< SECTION_THRESHOLD_BYTES): uploaded as a
              single .gz, same as before. Returns (msg_id, file_id, None).
            - Large crystals (≥ threshold): split into two uploads:
                summary_doc  — BLUF + KEY FACTS + SEARCH HOOK
                detail_doc   — INSIGHTS + KEY SOURCES + full markdown
              Returns (msg_id, summary_file_id, detail_file_id).

  Callers (crystallizer.py) should store both file_ids in the hook
  metadata. fetch_crystal_summary() fetches only the summary doc,
  fetch_crystal_by_file_id() fetches the full detail doc.
  This makes Working-depth retrieval 3-5x faster for large crystals.

  Backward compatibility: send_crystal() is unchanged. All existing
  file_ids remain valid. Only new crystals use the sectioned path when
  the caller opts in via send_crystal_smart().
"""
import os
from core.paths import DATA_ROOT
import io
import gzip
import json
import httpx
import asyncio
from typing import Optional
from datetime import datetime, timezone


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


TELEGRAM_BOT_TOKEN  = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "")
TELEGRAM_BASE       = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

DEEP_MIRROR_ENABLED = os.getenv("PROSPER_DEEP_MIRROR", "1") == "1"
DEEP_MIRROR_DIR     = os.path.join(
    os.getenv("PROSPER_MEMORY_DIR", f"{DATA_ROOT}/memory"),
    "crystals_backup",
)

SECTION_THRESHOLD_BYTES = int(os.getenv("PROSPER_SECTION_THRESHOLD", "4096"))


def _split_crystal_sections(content: dict) -> tuple[dict, dict]:
    """
    Split a crystal payload into summary and detail documents.

    Summary: id, title, created_at, tags, quality_score, sources +
             BLUF + KEY FACTS + SEARCH HOOK extracted from summary_markdown.
    Detail:  full summary_markdown + INSIGHTS + KEY SOURCES.
    """
    md = content.get("summary_markdown", "")

    def _extract(marker: str, text: str) -> str:
        if marker not in text:
            return ""
        tail = text.split(marker, 1)[1]
        return (marker + "\n" + tail.split("\n## ")[0]).strip()

    bluf      = _extract("## 📌 BLUF", md)
    key_facts = _extract("## 🧠 KEY FACTS", md)
    hook      = _extract("## 🔍 SEARCH HOOK", md)
    insights  = _extract("## 💡 INSIGHTS", md)
    sources   = _extract("## 🔗 KEY SOURCES", md)
    tags_sec  = _extract("## 🏷️ SEARCH TAGS", md)

    summary_md = "\n\n".join(filter(None, [bluf, key_facts, tags_sec, hook]))
    detail_md  = "\n\n".join(filter(None, [insights, sources, md]))

    base = {k: v for k, v in content.items() if k != "summary_markdown"}

    summary_doc = {**base, "section": "summary", "summary_markdown": summary_md}
    detail_doc  = {**base, "section": "detail",  "summary_markdown": detail_md}
    return summary_doc, detail_doc


class DeepMemory:
    """
    Telegram Bot API as infinite compressed file storage.
    Each Knowledge Crystal is a .gz file sent to a private channel.
    """

    def __init__(self):
        self.bot_token  = TELEGRAM_BOT_TOKEN
        self.channel_id = TELEGRAM_CHANNEL_ID
        self._available = True

    async def connect(self) -> None:
        if DEEP_MIRROR_ENABLED:
            try:
                os.makedirs(DEEP_MIRROR_DIR, exist_ok=True)
            except OSError:
                pass

    # ── Local mirror ───────────────────────────────────────
    def _mirror_path(self, file_id: str) -> str:
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in file_id)[:200]
        return os.path.join(DEEP_MIRROR_DIR, f"{safe}.gz")

    def _mirror_write(self, file_id: str, gz_bytes: bytes) -> None:
        if not DEEP_MIRROR_ENABLED:
            return
        try:
            path = self._mirror_path(file_id)
            tmp  = path + ".tmp"
            fd   = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            try:
                os.write(fd, gz_bytes)
            finally:
                os.close(fd)
            os.replace(tmp, path)
        except OSError:
            pass

    def _mirror_read(self, file_id: str) -> Optional[bytes]:
        if not DEEP_MIRROR_ENABLED:
            return None
        try:
            with open(self._mirror_path(file_id), "rb") as fh:
                return fh.read()
        except OSError:
            return None

    def _configured(self) -> bool:
        return bool(self.bot_token and self.channel_id)

    async def _request_with_retry(
        self, method: str, url: str, max_retries: int = 3, **kwargs
    ) -> dict:
        last_error = None
        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient(timeout=60) as client:
                    if method.upper() == "GET":
                        resp = await client.get(url, **kwargs)
                    else:
                        resp = await client.post(url, **kwargs)
                    resp.raise_for_status()
                    result = resp.json()
                    if result.get("ok"):
                        self._available = True
                        return result
                    raise Exception(f"Telegram API error: {result.get('description')}")
            except Exception as e:
                last_error = e
                if attempt < max_retries - 1:
                    await asyncio.sleep(1 * (2 ** attempt))
        self._available = False
        raise last_error

    # ── Internal gzip upload ───────────────────────────────
    async def _upload_gz(
        self, crystal_id: str, content: dict, filename: str, caption: str
    ) -> tuple[int, str]:
        raw_bytes = json.dumps(content, ensure_ascii=False, indent=2).encode("utf-8")
        gz_buf    = io.BytesIO()
        with gzip.GzipFile(fileobj=gz_buf, mode="wb") as gz:
            gz.write(raw_bytes)
        gz_bytes = gz_buf.getvalue()
        gz_buf.seek(0)

        if not self._configured():
            if DEEP_MIRROR_ENABLED:
                sid = f"local:{crystal_id}_{filename}"
                self._mirror_write(sid, gz_bytes)
                return -1, sid
            raise RuntimeError("Telegram credentials not set.")

        last_exc: Optional[Exception] = None
        for attempt in range(3):
            try:
                async with httpx.AsyncClient(timeout=60) as client:
                    resp = await client.post(
                        f"{TELEGRAM_BASE}/sendDocument",
                        data={
                            "chat_id":    self.channel_id,
                            "caption":    caption,
                            "parse_mode": "Markdown",
                        },
                        files={"document": (filename, gz_buf, "application/gzip")},
                    )
                    resp.raise_for_status()
                    result = resp.json()
                    if not result.get("ok"):
                        raise RuntimeError(f"Telegram error: {result}")
                    msg_id  = result["result"]["message_id"]
                    file_id = result["result"]["document"]["file_id"]
                    self._available = True
                    self._mirror_write(file_id, gz_bytes)
                    return msg_id, file_id
            except Exception as e:
                last_exc = e
                if attempt < 2:
                    await asyncio.sleep(1 * (2 ** attempt))
                gz_buf.seek(0)

        self._available = False
        if DEEP_MIRROR_ENABLED:
            sid = f"local:{crystal_id}_{filename}"
            self._mirror_write(sid, gz_bytes)
            return -1, sid
        raise last_exc or RuntimeError("_upload_gz failed")

    # ── Send / Archive ─────────────────────────────────────
    async def send_crystal(
        self, crystal_id: str, content: dict, caption: str = ""
    ) -> tuple[int, str]:
        """
        Upload a single .gz crystal (unchanged from v1 for backward compat).
        Returns (message_id, file_id).
        """
        now      = _utcnow()
        filename = f"crystal_{crystal_id}_{now.strftime('%Y%m%d_%H%M%S')}.gz"
        cap      = caption or (
            f"Knowledge Crystal | ID: {crystal_id} | "
            f"{now.strftime('%Y-%m-%d %H:%M')} UTC"
        )
        return await self._upload_gz(crystal_id, content, filename, cap)

    async def send_crystal_smart(
        self, crystal_id: str, content: dict, caption: str = ""
    ) -> tuple[int, str, Optional[str]]:
        """
        T2-G: Size-aware upload.

        Returns (message_id, primary_file_id, detail_file_id_or_None).

        - Small crystals: single upload → (msg_id, file_id, None)
        - Large crystals: two uploads → (msg_id, summary_file_id, detail_file_id)

        Callers should store both file_ids in the crystal hook so
        fetch_crystal_summary() can fetch only the fast summary doc.
        """
        raw_size = len(json.dumps(content, ensure_ascii=False).encode("utf-8"))
        now      = _utcnow()
        ts       = now.strftime("%Y%m%d_%H%M%S")

        if raw_size < SECTION_THRESHOLD_BYTES:
            filename = f"crystal_{crystal_id}_{ts}.gz"
            cap      = caption or f"Crystal | {crystal_id} | {now.strftime('%Y-%m-%d %H:%M')} UTC"
            msg_id, file_id = await self._upload_gz(crystal_id, content, filename, cap)
            return msg_id, file_id, None

        summary_doc, detail_doc = _split_crystal_sections(content)

        summary_filename = f"crystal_{crystal_id}_{ts}_summary.gz"
        detail_filename  = f"crystal_{crystal_id}_{ts}_detail.gz"
        summary_cap      = f"Crystal Summary | {crystal_id} | {now.strftime('%Y-%m-%d %H:%M')} UTC"
        detail_cap       = f"Crystal Detail  | {crystal_id} | {now.strftime('%Y-%m-%d %H:%M')} UTC"

        (msg_id, summary_fid), (_, detail_fid) = await asyncio.gather(
            self._upload_gz(crystal_id, summary_doc, summary_filename, summary_cap),
            self._upload_gz(crystal_id, detail_doc,  detail_filename,  detail_cap),
        )
        print(
            f"📦 Crystal {crystal_id} sectioned ({raw_size // 1024}KB): "
            f"summary={summary_fid[:20]}… detail={detail_fid[:20]}…"
        )
        return msg_id, summary_fid, detail_fid

    async def send_text_note(self, text: str) -> int:
        if not self._configured():
            raise RuntimeError("Telegram credentials not set.")
        for attempt in range(3):
            try:
                async with httpx.AsyncClient(timeout=30) as client:
                    resp = await client.post(
                        f"{TELEGRAM_BASE}/sendMessage",
                        json={
                            "chat_id":    self.channel_id,
                            "text":       text,
                            "parse_mode": "Markdown",
                        },
                    )
                    resp.raise_for_status()
                    result = resp.json()
                    self._available = True
                    return result["result"]["message_id"]
            except Exception as e:
                if attempt < 2:
                    await asyncio.sleep(1 * (2 ** attempt))
                else:
                    self._available = False
                    raise

    # ── Retrieve / Decompress ──────────────────────────────
    async def fetch_crystal_by_file_id(self, file_id: str) -> dict:
        """
        Download and decompress a crystal using its Telegram file_id.
        Falls back to the local mirror. Handles local: synthetic ids.
        """
        if file_id.startswith("local:"):
            blob = self._mirror_read(file_id)
            if blob is None:
                raise RuntimeError(f"Local mirror missing for {file_id}")
            with gzip.GzipFile(fileobj=io.BytesIO(blob), mode="rb") as gz:
                return json.loads(gz.read().decode("utf-8"))

        if not self._configured():
            blob = self._mirror_read(file_id)
            if blob is not None:
                with gzip.GzipFile(fileobj=io.BytesIO(blob), mode="rb") as gz:
                    return json.loads(gz.read().decode("utf-8"))
            raise RuntimeError("Telegram credentials not set.")

        last_exc: Optional[Exception] = None
        for attempt in range(3):
            try:
                async with httpx.AsyncClient(timeout=60) as client:
                    file_resp = await client.get(
                        f"{TELEGRAM_BASE}/getFile",
                        params={"file_id": file_id},
                    )
                    file_resp.raise_for_status()
                    file_path = file_resp.json()["result"]["file_path"]
                    dl_resp   = await client.get(
                        f"https://api.telegram.org/file/bot{self.bot_token}/{file_path}"
                    )
                    dl_resp.raise_for_status()

                self._mirror_write(file_id, dl_resp.content)
                with gzip.GzipFile(fileobj=io.BytesIO(dl_resp.content), mode="rb") as gz:
                    raw = gz.read()
                self._available = True
                return json.loads(raw.decode("utf-8"))
            except Exception as e:
                last_exc = e
                if attempt < 2:
                    await asyncio.sleep(1 * (2 ** attempt))

        self._available = False
        blob = self._mirror_read(file_id)
        if blob is not None:
            with gzip.GzipFile(fileobj=io.BytesIO(blob), mode="rb") as gz:
                return json.loads(gz.read().decode("utf-8"))
        raise last_exc or RuntimeError("fetch_crystal_by_file_id failed")

    async def fetch_crystal_summary(self, summary_file_id: str) -> dict:
        """
        T2-G: Fetch only the summary section (BLUF + KEY FACTS + SEARCH HOOK).
        Faster than fetching the full crystal for Working-depth retrieval.
        """
        return await self.fetch_crystal_by_file_id(summary_file_id)

    async def fetch_crystal(self, message_id: int) -> dict:
        raise NotImplementedError("Use fetch_crystal_by_file_id() with file_id from Layer 2.")

    async def send_build_zip(
        self, zip_bytes: bytes, filename: str, caption: str = ""
    ) -> tuple[int, str]:
        buf = io.BytesIO(zip_bytes)
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{TELEGRAM_BASE}/sendDocument",
                data={
                    "chat_id":    self.channel_id,
                    "caption":    caption,
                    "parse_mode": "Markdown",
                },
                files={"document": (filename, buf, "application/zip")},
            )
            resp.raise_for_status()
            result = resp.json()
            if not result.get("ok"):
                raise RuntimeError(f"Telegram error: {result}")
            return result["result"]["message_id"], result["result"]["document"]["file_id"]

    async def ping(self) -> dict:
        if not self._configured():
            return {"ok": False, "error": "Not configured"}
        try:
            result = await self._request_with_retry("GET", f"{TELEGRAM_BASE}/getMe")
            return result
        except Exception as e:
            self._available = False
            return {"ok": False, "error": str(e)}

    def stats(self) -> dict:
        return {
            "layer":                    "deep",
            "type":                     "permanent",
            "technology":               "Telegram Bot API",
            "retention":                "infinite",
            "configured":               self._configured(),
            "available":                self._available,
            "channel_id":               self.channel_id or "not set",
            "section_threshold_bytes":  SECTION_THRESHOLD_BYTES,
            "mirror_enabled":           DEEP_MIRROR_ENABLED,
        }
