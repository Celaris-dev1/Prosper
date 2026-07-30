"""
Commandment 19 — /database (DB)
================================
Schema + migration runner. SQLite by default (always available);
Postgres if `DATABASE_URL` is set and `psycopg2` is installed.

Migrations live inside the Project as files at
    db/migrations/0001_init.sql
    db/migrations/0002_add_users.sql
    ...
and are applied in numeric order. A bookkeeping table
`_prosper_migrations(version TEXT PRIMARY KEY, applied_at TIMESTAMP)`
is created in the target database so re-runs are idempotent.

Endpoints:
    POST /database/init                 generate first migration from a schema brief
    POST /database/migrate/new          generate the next migration from a change description
    POST /database/migrate              apply all pending migrations
    POST /database/backup               dump the DB to a project file
    GET  /database/status/{project_id}  applied vs pending
"""
from __future__ import annotations

import datetime
import json
import os
import re
import sqlite3
import subprocess
import tempfile
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from core.llm import llm_call
from core.project_memory import Project, ProjectFile, ProjectMemory

router = APIRouter()

MIG_DIR    = "db/migrations"
MIG_TABLE  = "_prosper_migrations"
DB_URL_ENV = "DATABASE_URL"

DDL_SYSTEM = """You are Prosper's Database Engineer.

Output ONLY raw SQL DDL. No prose, no markdown fences, no comments outside SQL.
Targets ANSI SQL that runs on both SQLite and PostgreSQL — so:
  - Use TEXT, INTEGER, REAL, BLOB, BOOLEAN, TIMESTAMP.
  - No SERIAL — use `id INTEGER PRIMARY KEY` (sqlite autoincr) or
    `id TEXT PRIMARY KEY` and pass UUIDs from app code.
  - End every statement with a semicolon.
  - No DROP statements unless explicitly requested.
  - Add helpful indexes for foreign keys + likely query columns."""


# ── Schemas ───────────────────────────────────────────────
class InitRequest(BaseModel):
    project_id: str
    schema_brief: str = Field(..., min_length=20, max_length=4000)


class NewMigrationRequest(BaseModel):
    project_id: str
    change_description: str = Field(..., min_length=10, max_length=4000)


class MigrateRequest(BaseModel):
    project_id: str
    target: Optional[str] = None  # override DATABASE_URL; sqlite path or postgres URL


class BackupRequest(BaseModel):
    project_id: str
    target: Optional[str] = None


# ── DB connection abstraction ─────────────────────────────
class _Conn:
    """Tiny wrapper that hides sqlite vs postgres differences for the few
    operations we need (exec, fetchall, transaction, close)."""
    def __init__(self, dsn: str):
        self.dsn = dsn
        self.kind = "postgres" if dsn.startswith(("postgres://", "postgresql://")) else "sqlite"
        if self.kind == "postgres":
            try:
                import psycopg2  # noqa: F401
            except ImportError as e:
                raise HTTPException(500, "psycopg2 not installed; cannot use Postgres") from e
            import psycopg2
            self.conn = psycopg2.connect(dsn)
        else:
            path = dsn[len("sqlite:///"):] if dsn.startswith("sqlite:///") else dsn
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            self.conn = sqlite3.connect(path)
            self.conn.execute("PRAGMA foreign_keys = ON;")

    def execscript(self, sql: str) -> None:
        cur = self.conn.cursor()
        try:
            if self.kind == "sqlite":
                cur.executescript(sql)
            else:
                cur.execute(sql)
        finally:
            cur.close()

    def fetchall(self, sql: str, params: Tuple = ()) -> List[Tuple]:
        cur = self.conn.cursor()
        try:
            cur.execute(sql, params)
            return cur.fetchall()
        finally:
            cur.close()

    def commit(self): self.conn.commit()
    def rollback(self): self.conn.rollback()
    def close(self): self.conn.close()


def _resolve_dsn(override: Optional[str], project_id: str) -> str:
    if override:
        return override
    env = os.getenv(DB_URL_ENV)
    if env:
        return env
    workspace = os.getenv("PROSPER_WORKSPACE_DIR", "/workspace")
    return f"sqlite:///{workspace}/db/{project_id}.sqlite"


def _ensure_tracking_table(c: _Conn) -> None:
    c.execscript(
        f"CREATE TABLE IF NOT EXISTS {MIG_TABLE} ("
        f"  version TEXT PRIMARY KEY,"
        f"  applied_at TIMESTAMP NOT NULL"
        f");"
    )
    c.commit()


def _applied_versions(c: _Conn) -> List[str]:
    rows = c.fetchall(f"SELECT version FROM {MIG_TABLE} ORDER BY version")
    return [r[0] for r in rows]


def _migrations_in_project(project: Project) -> List[Tuple[str, str]]:
    """Return [(version, filename)] sorted by version."""
    out = []
    for path in project.files:
        if not path.startswith(MIG_DIR + "/") or not path.endswith(".sql"):
            continue
        name = path.rsplit("/", 1)[-1]
        m = re.match(r"^(\d{4})_", name)
        if not m:
            continue
        out.append((m.group(1), path))
    out.sort()
    return out


def _next_version(project: Project) -> str:
    existing = _migrations_in_project(project)
    if not existing:
        return "0001"
    return f"{int(existing[-1][0]) + 1:04d}"


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return (s[:40] or "change").rstrip("_")


# ── Endpoints ─────────────────────────────────────────────
@router.post("/init", summary="Generate the initial schema migration from a brief")
async def init_schema(req: InitRequest, request: Request):
    pm: ProjectMemory = request.app.state.projects
    project = pm.load_project(req.project_id)
    if not project:
        raise HTTPException(404, "Unknown project")
    if _migrations_in_project(project):
        raise HTTPException(409, "Project already has migrations; use /database/migrate/new")

    sql = (await llm_call(req.schema_brief, system=DDL_SYSTEM, mode="default", temperature=0.1)).strip()
    if not sql:
        raise HTTPException(502, "LLM returned empty SQL")

    fname = f"{MIG_DIR}/0001_init.sql"
    project.add_file(ProjectFile(path=fname, content=sql))
    pm.save_project(project)
    return {"version": "0001", "file": fname, "preview": sql[:400]}


@router.post("/migrate/new", summary="Generate the next migration from a change description")
async def new_migration(req: NewMigrationRequest, request: Request):
    pm: ProjectMemory = request.app.state.projects
    project = pm.load_project(req.project_id)
    if not project:
        raise HTTPException(404, "Unknown project")

    # Provide the LLM with the cumulative schema as context.
    history = []
    for _, path in _migrations_in_project(project):
        f = project.get_file(path)
        if f: history.append(f"-- {path}\n{f.content}")
    context_sql = "\n\n".join(history) or "(no prior schema)"
    user = (
        f"Existing schema:\n{context_sql}\n\n"
        f"Requested change:\n{req.change_description}\n\n"
        f"Emit ONE forward-only migration. Do not repeat existing tables."
    )
    sql = (await llm_call(user, system=DDL_SYSTEM, mode="default", temperature=0.1)).strip()
    if not sql:
        raise HTTPException(502, "LLM returned empty SQL")

    version = _next_version(project)
    fname   = f"{MIG_DIR}/{version}_{_slugify(req.change_description)}.sql"
    project.add_file(ProjectFile(path=fname, content=sql))
    pm.save_project(project)
    return {"version": version, "file": fname, "preview": sql[:400]}


@router.post("/migrate", summary="Apply all pending migrations against the target DB")
async def migrate(req: MigrateRequest, request: Request):
    pm: ProjectMemory = request.app.state.projects
    project = pm.load_project(req.project_id)
    if not project:
        raise HTTPException(404, "Unknown project")

    dsn = _resolve_dsn(req.target, req.project_id)
    c = _Conn(dsn)
    try:
        _ensure_tracking_table(c)
        applied = set(_applied_versions(c))
        pending = [(v, p) for v, p in _migrations_in_project(project) if v not in applied]
        if not pending:
            return {"applied": [], "already": sorted(applied), "dsn_kind": c.kind}

        ok: List[str] = []
        for version, path in pending:
            sql = project.get_file(path).content
            try:
                c.execscript(sql)
                c.execscript(
                    f"INSERT INTO {MIG_TABLE} (version, applied_at) VALUES "
                    f"('{version}', '{datetime.datetime.utcnow().isoformat()}');"
                )
                c.commit()
                ok.append(version)
            except Exception as e:
                c.rollback()
                raise HTTPException(500, f"Migration {version} failed: {e}")
        return {"applied": ok, "dsn_kind": c.kind}
    finally:
        c.close()


@router.post("/backup", summary="Dump the DB into the project as a backup file")
async def backup(req: BackupRequest, request: Request):
    pm: ProjectMemory = request.app.state.projects
    project = pm.load_project(req.project_id)
    if not project:
        raise HTTPException(404, "Unknown project")

    dsn  = _resolve_dsn(req.target, req.project_id)
    kind = "postgres" if dsn.startswith(("postgres://", "postgresql://")) else "sqlite"
    ts   = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")

    if kind == "sqlite":
        path = dsn[len("sqlite:///"):] if dsn.startswith("sqlite:///") else dsn
        if not os.path.exists(path):
            raise HTTPException(404, f"SQLite DB not found at {path}")
        # Use SQLite's online backup to a temp file, then capture as a project file.
        with tempfile.NamedTemporaryFile(suffix=".sqlite", delete=False) as tmp:
            tmp_path = tmp.name
        try:
            src = sqlite3.connect(path)
            dst = sqlite3.connect(tmp_path)
            with dst:
                src.backup(dst)
            dst.close(); src.close()
            with open(tmp_path, "rb") as fh:
                blob = fh.read()
            fname = f"db/backups/{ts}.sqlite.b64"
            import base64
            project.add_file(ProjectFile(path=fname, content=base64.b64encode(blob).decode("ascii")))
            pm.save_project(project)
            return {"file": fname, "bytes": len(blob), "kind": "sqlite"}
        finally:
            try: os.unlink(tmp_path)
            except OSError: pass

    # Postgres path — shell out to pg_dump if available.
    if not _which("pg_dump"):
        raise HTTPException(500, "pg_dump not installed on this host")
    proc = subprocess.run(
        ["pg_dump", "--no-owner", "--no-privileges", dsn],
        capture_output=True, text=True, timeout=600,
    )
    if proc.returncode != 0:
        raise HTTPException(500, f"pg_dump failed: {proc.stderr[-500:]}")
    fname = f"db/backups/{ts}.sql"
    project.add_file(ProjectFile(path=fname, content=proc.stdout))
    pm.save_project(project)
    return {"file": fname, "bytes": len(proc.stdout), "kind": "postgres"}


@router.get("/status/{project_id}", summary="Applied vs pending migrations")
async def status(project_id: str, request: Request, target: Optional[str] = None):
    pm: ProjectMemory = request.app.state.projects
    project = pm.load_project(project_id)
    if not project:
        raise HTTPException(404, "Unknown project")
    dsn = _resolve_dsn(target, project_id)
    in_project = [v for v, _ in _migrations_in_project(project)]

    applied: List[str] = []
    err: Optional[str] = None
    try:
        c = _Conn(dsn)
        try:
            _ensure_tracking_table(c)
            applied = _applied_versions(c)
        finally:
            c.close()
    except HTTPException:
        raise
    except Exception as e:
        err = str(e)

    pending = [v for v in in_project if v not in set(applied)]
    return {"in_project": in_project, "applied": applied, "pending": pending, "dsn_kind": "postgres" if dsn.startswith(("postgres://", "postgresql://")) else "sqlite", "error": err}


def _which(prog: str) -> Optional[str]:
    from shutil import which
    return which(prog)
