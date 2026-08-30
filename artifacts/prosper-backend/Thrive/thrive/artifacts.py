"""Artifacts — the single source of truth for things the user can
download. Every tool that produces a file calls register() and the
file gets a row, a download endpoint, and (when linked to a chat
session) a file_card message streamed to the chat.

Kinds: report | code_draft | sandbox_output | outbox_draft |
memory_export | research_artifact | bundle. The kind is informational
— the file path is what gets streamed.
"""
from __future__ import annotations

import json
import mimetypes
import zipfile
from io import BytesIO
from pathlib import Path

from .ids import new_id


class ArtifactsService:
    def __init__(self, store):
        self.store = store

    def register(self, owner_id: str, kind: str, path: str,
                 title: str = "", goal_id: str = "") -> dict:
        p = Path(path)
        try:
            bytes_ = p.stat().st_size if p.exists() else 0
        except OSError:
            bytes_ = 0
        mime, _ = mimetypes.guess_type(str(p))
        if mime is None:
            mime = "text/plain" if kind in (
                "report", "code_draft", "memory_export",
                "research_artifact", "outbox_draft") else \
                "application/octet-stream"
        art = self.store.create_artifact(
            owner_id=owner_id, kind=kind, path=str(p.resolve()) if
            p.exists() else str(p),
            filename=p.name or "artifact", mime=mime,
            bytes_=bytes_, title=title[:200], goal_id=goal_id)
        # if this artifact came from a goal that was launched from a
        # chat session, post a file_card into that session
        self._post_to_chat(art)
        return art

    def _post_to_chat(self, art: dict) -> None:
        """Best-effort: surface a file_card to the chat session that
        owns this goal. No-op if the goal has no origin_session_id
        or chat isn't wired."""
        goal_id = art.get("goal_id") or ""
        if not goal_id:
            return
        chat = getattr(self, "_chat", None)
        if chat is None:
            return
        try:
            goal = self.store.get_goal(goal_id)
        except Exception:                          # noqa: BLE001
            goal = None
        if not goal:
            return
        sess = goal.get("origin_session_id")
        if not sess:
            return
        try:
            chat.add_event(sess, "file_card",
                           f"📄 {art['title'] or art['filename']}",
                           payload={"artifact_id": art["id"],
                                    "title": art["title"],
                                    "filename": art["filename"],
                                    "kind": art["kind"],
                                    "bytes": art["bytes"],
                                    "goal_id": goal_id},
                           goal_id=goal_id)
        except Exception:                          # noqa: BLE001
            pass

    def get(self, artifact_id: str) -> dict | None:
        return self.store.get_artifact(artifact_id)

    def list(self, goal_id: str = "", kind: str = "",
             owner_id: str = "", limit: int = 200) -> list[dict]:
        return self.store.list_artifacts(
            goal_id=goal_id, kind=kind,
            owner_id=owner_id, limit=limit)

    def bundle(self, artifact_ids: list[str], title: str = "") -> dict:
        """Produce a zip of multiple artifacts and register it. Used
        when a goal completes and the chat wants a single download
        covering every file that goal produced."""
        paths: list[tuple[str, Path]] = []
        for aid in artifact_ids:
            row = self.store.get_artifact(aid)
            if not row:
                continue
            p = Path(row["path"])
            if not p.exists():
                continue
            inside = p.name
            # disambiguate duplicates
            n = 1
            while any(inside == q[0] for q in paths):
                n += 1
                inside = f"{p.stem}-{n}{p.suffix}"
            paths.append((inside, p))
        if not paths:
            raise ValueError("no usable artifacts in bundle")
        buf = BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for inside, p in paths:
                zf.write(p, arcname=inside)
            zf.writestr("manifest.json",
                        json.dumps(
                            [{"id": aid, "filename": n, "path": str(p)}
                             for (n, p), aid in zip(
                                 paths, [a for a in artifact_ids
                                         if self.store.get_artifact(a)])],
                            indent=2))
        out_dir = Path(self.store.db_path).parent / "workspace" / "bundles"
        out_dir.mkdir(parents=True, exist_ok=True)
        bundle_name = (title or "bundle").replace("/", "_")[:80] + ".zip"
        out = out_dir / bundle_name
        out.write_bytes(buf.getvalue())
        return self.register(
            owner_id="", kind="bundle", path=str(out),
            title=title or "bundle", goal_id="")
