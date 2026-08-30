"""Durable source of truth (assessment 2.2).

SQLite+WAL implementation behind a narrow interface; PostgreSQL can slot in
later without touching callers — every write goes through this store, and the
loop never keeps authoritative state in memory.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path
from typing import Any, Iterable

from ..ids import iso, new_id, utcnow

SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;

CREATE TABLE IF NOT EXISTS goals (
  id TEXT PRIMARY KEY,
  description TEXT NOT NULL,
  domain TEXT NOT NULL DEFAULT 'general',
  constraints_json TEXT NOT NULL DEFAULT '[]',
  done_criteria_json TEXT NOT NULL,
  permission_tier TEXT NOT NULL,
  max_duration_hours REAL NOT NULL,
  max_replans INTEGER NOT NULL DEFAULT 8,
  stall_window INTEGER NOT NULL DEFAULT 3,
  cost_limit_usd REAL,
  hard_cost_ceiling_usd REAL NOT NULL,
  resource_limits_json TEXT,
  parent_goal_id TEXT,
  depth INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'created',
  created_by TEXT NOT NULL,
  created_at TEXT NOT NULL,
  started_at TEXT,
  updated_at TEXT,
  finished_at TEXT,
  pause_reason TEXT,
  escalation_json TEXT,
  replan_count INTEGER NOT NULL DEFAULT 0,
  stall_count INTEGER NOT NULL DEFAULT 0,
  iteration INTEGER NOT NULL DEFAULT 0,
  origin_session_id TEXT
);

CREATE TABLE IF NOT EXISTS goal_steps (
  id TEXT PRIMARY KEY,
  goal_id TEXT NOT NULL,
  seq INTEGER NOT NULL,
  kind TEXT NOT NULL,
  summary TEXT NOT NULL DEFAULT '',
  payload_json TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_steps_goal ON goal_steps(goal_id, seq);

CREATE TABLE IF NOT EXISTS action_attempts (
  id TEXT PRIMARY KEY,
  goal_id TEXT NOT NULL,
  idempotency_key TEXT NOT NULL UNIQUE,
  tool_name TEXT NOT NULL,
  tool_version TEXT NOT NULL DEFAULT '1',
  args_canonical_json TEXT NOT NULL,
  args_hash TEXT NOT NULL,
  effective_tier TEXT NOT NULL,
  policy_reasons_json TEXT NOT NULL DEFAULT '[]',
  status TEXT NOT NULL DEFAULT 'pending',
  result_json TEXT,
  error TEXT,
  reserved_cost_usd REAL NOT NULL DEFAULT 0,
  actual_cost_usd REAL NOT NULL DEFAULT 0,
  tokens_used INTEGER NOT NULL DEFAULT 0,
  attempt_seq INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL,
  completed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_attempts_goal ON action_attempts(goal_id);

CREATE TABLE IF NOT EXISTS verification_results (
  id TEXT PRIMARY KEY,
  goal_id TEXT NOT NULL,
  criterion_type TEXT NOT NULL,
  passed INTEGER NOT NULL,
  method TEXT NOT NULL DEFAULT '',
  evidence_json TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_verif_goal ON verification_results(goal_id);

CREATE TABLE IF NOT EXISTS approval_requests (
  id TEXT PRIMARY KEY,
  goal_id TEXT NOT NULL,
  action_id TEXT NOT NULL,
  action_hash TEXT NOT NULL,
  tool_name TEXT NOT NULL,
  args_redacted_json TEXT NOT NULL,
  permission_tier TEXT NOT NULL,
  decision_summary TEXT NOT NULL DEFAULT '',
  risk_summary TEXT NOT NULL DEFAULT '',
  expires_policy TEXT NOT NULL DEFAULT 'deny_on_timeout',
  timeout_minutes INTEGER,
  snooze_used INTEGER NOT NULL DEFAULT 0,
  snooze_extended_until TEXT,
  status TEXT NOT NULL DEFAULT 'pending',
  approver_id TEXT,
  decided_at TEXT,
  created_at TEXT NOT NULL,
  physical_confirmed INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_appr_status ON approval_requests(status);

CREATE TABLE IF NOT EXISTS budget_reservations (
  id TEXT PRIMARY KEY,
  goal_id TEXT NOT NULL,
  operator_id TEXT NOT NULL DEFAULT '',
  kind TEXT NOT NULL,
  estimated_usd REAL NOT NULL,
  actual_usd REAL NOT NULL DEFAULT 0,
  tokens INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'reserved',
  ref_id TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_budget_goal ON budget_reservations(goal_id);

CREATE TABLE IF NOT EXISTS audit_events (
  id TEXT PRIMARY KEY,
  ts TEXT NOT NULL,
  actor TEXT NOT NULL,
  category TEXT NOT NULL,
  action TEXT NOT NULL,
  object_type TEXT NOT NULL DEFAULT '',
  object_id TEXT NOT NULL DEFAULT '',
  detail_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_audit_cat ON audit_events(category, ts);

CREATE TABLE IF NOT EXISTS operators (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  role TEXT NOT NULL,
  max_permission_tier TEXT NOT NULL,
  can_manage_operators INTEGER NOT NULL DEFAULT 0,
  can_edit_identity INTEGER NOT NULL DEFAULT 0,
  can_approve_physical INTEGER NOT NULL DEFAULT 0,
  active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
  token TEXT PRIMARY KEY,
  operator_id TEXT NOT NULL,
  fresh_assurance_until TEXT,
  created_at TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  revoked INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS tools (
  name TEXT PRIMARY KEY,
  description TEXT NOT NULL DEFAULT '',
  baseline_tier TEXT NOT NULL,
  domains_json TEXT NOT NULL DEFAULT '[]',
  source TEXT NOT NULL DEFAULT 'native',
  mcp_server TEXT,
  schema_version TEXT NOT NULL DEFAULT '1',
  enabled INTEGER NOT NULL DEFAULT 1,
  quarantined INTEGER NOT NULL DEFAULT 0,
  read_only INTEGER NOT NULL DEFAULT 0,
  param_policy_json TEXT NOT NULL DEFAULT '[]',
  registered_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS identity_facts (
  id TEXT PRIMARY KEY,
  category TEXT NOT NULL,
  content TEXT NOT NULL,
  source TEXT NOT NULL,
  confirmed_at TEXT,
  confidence REAL NOT NULL DEFAULT 1.0,
  supersedes TEXT,
  active INTEGER NOT NULL DEFAULT 0,
  proposed_inference_json TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS memory_items (
  id TEXT PRIMARY KEY,
  topic TEXT NOT NULL DEFAULT '',
  title TEXT NOT NULL,
  content TEXT NOT NULL,
  tags_json TEXT NOT NULL DEFAULT '[]',
  sources_json TEXT NOT NULL DEFAULT '[]',
  untrusted INTEGER NOT NULL DEFAULT 0,
  access_label TEXT NOT NULL DEFAULT 'operator',
  confidence REAL NOT NULL DEFAULT 0.6,
  content_hash TEXT NOT NULL,
  superseded_by TEXT,
  active INTEGER NOT NULL DEFAULT 1,
  retrieval_count INTEGER NOT NULL DEFAULT 0,
  last_retrieved_at TEXT,
  created_at TEXT NOT NULL,
  provenance TEXT NOT NULL DEFAULT '',
  injection_risk REAL NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_mem_topic ON memory_items(topic);

CREATE TABLE IF NOT EXISTS memory_contradictions (
  id TEXT PRIMARY KEY,
  old_id TEXT NOT NULL,
  new_id TEXT NOT NULL,
  topic TEXT NOT NULL DEFAULT '',
  similarity REAL NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'open',
  resolved_keep TEXT,
  resolved_by TEXT,
  created_at TEXT NOT NULL,
  resolved_at TEXT
);

-- concept graph: crystal -> crystal edges. type is the relation
-- (prereq_of, related_to, contradicts). The learn planner reads
-- prereq_of to decompose a topic; spaced_repetition reads all
-- to schedule resurfacings.
CREATE TABLE IF NOT EXISTS memory_edges (
  id TEXT PRIMARY KEY,
  source_id TEXT NOT NULL,
  target_id TEXT NOT NULL,
  relation TEXT NOT NULL,
  weight REAL NOT NULL DEFAULT 1.0,
  created_at TEXT NOT NULL,
  created_by TEXT NOT NULL DEFAULT 'system'
);
CREATE INDEX IF NOT EXISTS idx_memory_edges_src ON memory_edges(source_id, relation);
CREATE INDEX IF NOT EXISTS idx_memory_edges_tgt ON memory_edges(target_id, relation);

CREATE TABLE IF NOT EXISTS skills (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  path TEXT NOT NULL,
  description TEXT NOT NULL DEFAULT '',
  domain TEXT NOT NULL DEFAULT 'general',
  status TEXT NOT NULL DEFAULT 'quarantined',
  supersedes TEXT,
  success_count INTEGER NOT NULL DEFAULT 0,
  fail_count INTEGER NOT NULL DEFAULT 0,
  last_used_at TEXT,
  flagged_at TEXT,
  created_at TEXT NOT NULL,
  active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS triggers (
  name TEXT PRIMARY KEY,
  detector_kind TEXT NOT NULL,
  config_json TEXT NOT NULL DEFAULT '{}',
  permission_tier TEXT NOT NULL DEFAULT 'read',
  mode TEXT NOT NULL DEFAULT 'dry_run',
  cooldown_minutes INTEGER NOT NULL DEFAULT 60,
  domain TEXT NOT NULL DEFAULT 'general',
  version INTEGER NOT NULL DEFAULT 1,
  enabled INTEGER NOT NULL DEFAULT 1,
  last_fired_at TEXT
);

CREATE TABLE IF NOT EXISTS trigger_events (
  id TEXT PRIMARY KEY,
  trigger_name TEXT NOT NULL,
  trigger_version INTEGER NOT NULL DEFAULT 1,
  fired_at TEXT NOT NULL,
  payload_json TEXT NOT NULL DEFAULT '{}',
  proposed_action_json TEXT NOT NULL DEFAULT '{}',
  executed INTEGER NOT NULL DEFAULT 0,
  verdict TEXT,
  verdict_at TEXT,
  verdict_by TEXT,
  latency_ms INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS operational_logs (
  id TEXT PRIMARY KEY,
  ts TEXT NOT NULL,
  level TEXT NOT NULL DEFAULT 'info',
  component TEXT NOT NULL DEFAULT '',
  message TEXT NOT NULL,
  detail_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_logs_ts ON operational_logs(ts DESC);

CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY,
  value_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS calendar_events (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  start_ts TEXT NOT NULL,
  end_ts TEXT NOT NULL,
  deadline_for TEXT,
  source TEXT NOT NULL DEFAULT 'local'
);

-- chat: persistent sessions with message history. WebSocket subscribers
-- re-read the backlog on connect, then receive live events from a
-- per-session pubsub topic fed by Notifier.
CREATE TABLE IF NOT EXISTS chat_sessions (
  id TEXT PRIMARY KEY,
  operator_id TEXT NOT NULL,
  title TEXT NOT NULL DEFAULT '',
  origin TEXT NOT NULL DEFAULT 'web',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  archived INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_chat_sessions_op ON chat_sessions(operator_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS chat_messages (
  id TEXT PRIMARY KEY,
  session_id TEXT NOT NULL,
  role TEXT NOT NULL,
  kind TEXT NOT NULL DEFAULT 'text',
  content TEXT NOT NULL DEFAULT '',
  payload_json TEXT NOT NULL DEFAULT '{}',
  goal_id TEXT,
  artifact_id TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_chat_msg_session ON chat_messages(session_id, created_at);
CREATE INDEX IF NOT EXISTS idx_chat_msg_goal ON chat_messages(goal_id);

-- artifacts: single source of truth for "things the user can download".
-- Every tool that produces a file registers one row here. The download
-- endpoint and the chat file-cards both read from this table.
CREATE TABLE IF NOT EXISTS artifacts (
  id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL DEFAULT '',
  goal_id TEXT,
  kind TEXT NOT NULL,
  path TEXT NOT NULL,
  filename TEXT NOT NULL,
  mime TEXT NOT NULL DEFAULT 'application/octet-stream',
  bytes INTEGER NOT NULL DEFAULT 0,
  title TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_artifacts_goal ON artifacts(goal_id);
CREATE INDEX IF NOT EXISTS idx_artifacts_kind ON artifacts(kind, created_at DESC);

-- phase 5: first irreversible domain, draft-only by design. The loop
-- can only ever CREATE drafts; sending requires an explicit operator
-- decision through the API (never a tool call).
CREATE TABLE IF NOT EXISTS outbox (
  id TEXT PRIMARY KEY,
  channel TEXT NOT NULL,
  recipient TEXT NOT NULL DEFAULT '',
  body TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'draft',
  idempotency_key TEXT NOT NULL UNIQUE,
  goal_id TEXT,
  created_by TEXT NOT NULL DEFAULT '',
  sent_by TEXT,
  sent_at TEXT,
  created_at TEXT NOT NULL
);
"""


def _d(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, default=str)


def _l(raw: str | None, default=None):
    if raw is None or raw == "":
        return default if default is not None else {}
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return default if default is not None else {}


class StoreBase:
    """Backend-neutral store logic (assessment 2.2: PostgreSQL slots in
    without touching callers). Subclasses implement the six primitives
    — execute/query/one/insert/update/close — plus schema bootstrap;
    every helper above the primitives is shared verbatim."""

    # -- low-level (implemented per backend) --------------------------------

    def execute(self, sql: str, params: tuple = ()) -> None:
        raise NotImplementedError

    def query(self, sql: str, params: tuple = ()) -> list[dict]:
        raise NotImplementedError

    def one(self, sql: str, params: tuple = ()) -> dict | None:
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def insert(self, table: str, row: dict) -> dict:
        row = dict(row)
        cols = set()
        for r in self._table_columns(table):
            if isinstance(r, dict):
                cols.add(r.get("column_name") or r.get("name"))
            else:
                cols.add(r[1])
        cols.discard(None)
        if "id" in cols:
            row.setdefault("id", new_id(table[:-1]))
        else:
            unknown = set(row) - cols
            if unknown:
                raise ValueError(f"{table}: unknown columns {unknown}")
        names = ", ".join(row.keys())
        ph = ", ".join(self._ph() for _ in row)
        self.execute(f"INSERT INTO {table} ({names}) VALUES ({ph})",
                     tuple(row.values()))
        return row

    def update(self, table: str, row_id: str, changes: dict) -> None:
        sets = ", ".join(f"{k}={self._ph()}" for k in changes)
        self.execute(f"UPDATE {table} SET {sets} WHERE id={self._ph()}",
                     (*changes.values(), row_id))

    # backend hooks ---------------------------------------------------------

    def _ph(self) -> str:
        """Parameter placeholder style ('?' sqlite, '%s' postgres)."""
        return "?"

    def _table_columns(self, table: str) -> list:
        raise NotImplementedError

    @staticmethod
    def now() -> str:
        return iso()

    # -- goals -----------------------------------------------------------

    def create_goal(self, **kw) -> dict:
        row = {
            "id": kw["id"],
            "description": kw["description"],
            "domain": kw.get("domain", "general"),
            "constraints_json": _d(kw.get("constraints", [])),
            "done_criteria_json": _d(kw["done_criteria"]),
            "permission_tier": kw["permission_tier"],
            "max_duration_hours": kw.get("max_duration_hours", 24.0),
            "max_replans": kw.get("max_replans", 8),
            "stall_window": kw.get("stall_window", 3),
            "cost_limit_usd": kw.get("cost_limit_usd"),
            "hard_cost_ceiling_usd": kw.get("hard_cost_ceiling_usd",
                                            50.0),
            "resource_limits_json": _d(kw.get("resource_limits") or {}),
            "parent_goal_id": kw.get("parent_goal_id"),
            "depth": kw.get("depth", 0),
            "status": kw.get("status", "created"),
            "created_by": kw.get("created_by", "system"),
            "created_at": iso(),
            "origin_session_id": kw.get("origin_session_id"),
        }
        self.insert("goals", row)
        return self.get_goal(kw["id"])

    def get_goal(self, goal_id: str) -> dict | None:
        g = self.one("SELECT * FROM goals WHERE id=?", (goal_id,))
        if not g:
            return None
        g = self._hydrate_goal(g)
        return g

    def list_goals(self, statuses=None) -> list[dict]:
        if statuses:
            qs = ",".join(self._ph() for _ in statuses)
            rows = self.query(
                f"SELECT * FROM goals WHERE status IN ({qs}) "
                "ORDER BY created_at DESC", tuple(statuses))
        else:
            rows = self.query(
                "SELECT * FROM goals ORDER BY created_at DESC")
        return [self._hydrate_goal(r) for r in rows]

    @staticmethod
    def _hydrate_goal(g: dict) -> dict:
        g["constraints"] = _l(g.pop("constraints_json"), [])
        g["done_criteria"] = _l(g.pop("done_criteria_json"), [])
        g["resource_limits"] = _l(g.pop("resource_limits_json"), {})
        return g

    def set_goal_fields(self, goal_id: str, **fields) -> None:
        fields["updated_at"] = iso()
        mapped = {k: (_d(v) if k.endswith("_json") else v)
                  for k, v in fields.items()}
        self.update("goals", goal_id, mapped)

    def add_step(self, goal_id: str, kind: str, summary: str = "",
                 payload: dict | None = None) -> None:
        seq = self.one("SELECT COALESCE(MAX(seq),0)+1 AS n FROM "
                       "goal_steps WHERE goal_id=?",
                       (goal_id,))["n"]
        self.insert("goal_steps", {
            "id": new_id("step"), "goal_id": goal_id, "seq": seq,
            "kind": kind, "summary": summary[:500],
            "payload_json": _d(payload or {}), "created_at": iso()})

    def trace(self, goal_id: str) -> list[dict]:
        rows = self.query(
            "SELECT * FROM goal_steps WHERE goal_id=? ORDER BY seq",
            (goal_id,))
        for r in rows:
            r["payload"] = _l(r.pop("payload_json"), {})
        return rows

    def audit(self, actor: str, category: str, action: str,
              object_type: str = "", object_id: str = "",
              detail: dict | None = None) -> None:
        self.insert("audit_events", {
            "ts": iso(), "actor": actor, "category": category,
            "action": action, "object_type": object_type,
            "object_id": object_id, "detail_json": _d(detail or {})})

    def log(self, component: str, message: str, level: str = "info",
            detail: dict | None = None) -> None:
        self.insert("operational_logs", {
            "ts": iso(), "level": level, "component": component,
            "message": message[:4000], "detail_json": _d(detail or {}),
        })

    def get_setting(self, key: str, default=None):
        row = self.one("SELECT value_json FROM settings WHERE key=?",
                       (key,))
        if not row:
            return default
        try:
            return json.loads(row["value_json"])
        except (TypeError, ValueError):
            return default

    def set_setting(self, key: str, value) -> None:
        self.execute(
            "INSERT INTO settings (key, value_json) VALUES (?,?) "
            "ON CONFLICT(key) DO UPDATE SET value_json=excluded."
            "value_json", (key, _d(value)))

    # -- chat sessions ----------------------------------------------------

    def create_chat_session(self, operator_id: str, title: str = "",
                            origin: str = "web") -> dict:
        sid = new_id("chat")
        now = iso()
        self.insert("chat_sessions", {
            "id": sid, "operator_id": operator_id,
            "title": title[:200], "origin": origin[:40],
            "created_at": now, "updated_at": now,
        })
        return self.get_chat_session(sid)

    def get_chat_session(self, session_id: str) -> dict | None:
        return self.one("SELECT * FROM chat_sessions WHERE id=?",
                        (session_id,))

    def list_chat_sessions(self, operator_id: str,
                           include_archived: bool = False) -> list[dict]:
        if include_archived:
            return self.query(
                "SELECT * FROM chat_sessions WHERE operator_id=? "
                "ORDER BY updated_at DESC", (operator_id,))
        return self.query(
            "SELECT * FROM chat_sessions WHERE operator_id=? AND "
            "archived=0 ORDER BY updated_at DESC", (operator_id,))

    def touch_chat_session(self, session_id: str) -> None:
        self.execute(
            "UPDATE chat_sessions SET updated_at=? WHERE id=?",
            (iso(), session_id))

    def rename_chat_session(self, session_id: str, title: str) -> None:
        self.execute(
            "UPDATE chat_sessions SET title=?, updated_at=? WHERE id=?",
            (title[:200], iso(), session_id))

    def archive_chat_session(self, session_id: str,
                             archived: bool = True) -> None:
        self.execute(
            "UPDATE chat_sessions SET archived=?, updated_at=? WHERE id=?",
            (1 if archived else 0, iso(), session_id))

    def delete_chat_session(self, session_id: str) -> None:
        # cascade: messages first, then session
        self.execute("DELETE FROM chat_messages WHERE session_id=?",
                     (session_id,))
        self.execute("DELETE FROM chat_sessions WHERE id=?",
                     (session_id,))

    def add_chat_message(self, session_id: str, role: str, content: str,
                         kind: str = "text", payload: dict | None = None,
                         goal_id: str = "", artifact_id: str = "") -> dict:
        from .store import _d as _jd
        mid = new_id("msg")
        self.insert("chat_messages", {
            "id": mid, "session_id": session_id, "role": role,
            "kind": kind, "content": content,
            "payload_json": _jd(payload or {}),
            "goal_id": goal_id or None, "artifact_id": artifact_id or None,
            "created_at": iso(),
        })
        self.touch_chat_session(session_id)
        return self.get_chat_message(mid)

    def get_chat_message(self, message_id: str) -> dict | None:
        r = self.one("SELECT * FROM chat_messages WHERE id=?",
                     (message_id,))
        if r:
            r["payload"] = _l(r.pop("payload_json"), {})
        return r

    def list_chat_messages(self, session_id: str,
                           since_id: str = "",
                           limit: int = 500) -> list[dict]:
        if since_id:
            anchor = self.one(
                "SELECT created_at FROM chat_messages WHERE id=?",
                (since_id,))
            if anchor:
                rows = self.query(
                    "SELECT * FROM chat_messages WHERE session_id=? "
                    "AND created_at > ? ORDER BY created_at LIMIT ?",
                    (session_id, anchor["created_at"], limit))
            else:
                rows = []
        else:
            rows = self.query(
                "SELECT * FROM chat_messages WHERE session_id=? "
                "ORDER BY created_at LIMIT ?", (session_id, limit))
        for r in rows:
            r["payload"] = _l(r.pop("payload_json"), {})
        return rows

    def list_chat_messages_by_goal(self, goal_id: str) -> list[dict]:
        rows = self.query(
            "SELECT * FROM chat_messages WHERE goal_id=? "
            "ORDER BY created_at", (goal_id,))
        for r in rows:
            r["payload"] = _l(r.pop("payload_json"), {})
        return rows

    # -- artifacts --------------------------------------------------------

    def create_artifact(self, owner_id: str, kind: str, path: str,
                        filename: str, mime: str = "application/octet-stream",
                        bytes_: int = 0, title: str = "",
                        goal_id: str = "") -> dict:
        from pathlib import Path as _P
        try:
            real = str(_P(path).resolve())
        except (OSError, ValueError):
            real = path
        aid = new_id("art")
        self.insert("artifacts", {
            "id": aid, "owner_id": owner_id, "goal_id": goal_id or None,
            "kind": kind, "path": real, "filename": filename[:200],
            "mime": mime, "bytes": int(bytes_), "title": title[:200],
            "created_at": iso(),
        })
        return self.get_artifact(aid)

    def get_artifact(self, artifact_id: str) -> dict | None:
        return self.one("SELECT * FROM artifacts WHERE id=?",
                        (artifact_id,))

    def list_artifacts(self, goal_id: str = "", kind: str = "",
                       owner_id: str = "", limit: int = 200) -> list[dict]:
        clauses, params = [], []
        if goal_id:
            clauses.append("goal_id=?")
            params.append(goal_id)
        if kind:
            clauses.append("kind=?")
            params.append(kind)
        if owner_id:
            clauses.append("owner_id=?")
            params.append(owner_id)
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        params.append(limit)
        return self.query(
            f"SELECT * FROM artifacts {where} "
            f"ORDER BY created_at DESC LIMIT ?", tuple(params))

    # -- concept graph edges ----------------------------------------------

    def add_memory_edge(self, source_id: str, target_id: str,
                        relation: str, weight: float = 1.0,
                        created_by: str = "system") -> dict:
        from .ids import new_id
        eid = new_id("edge")
        self.insert("memory_edges", {
            "id": eid, "source_id": source_id,
            "target_id": target_id, "relation": relation,
            "weight": float(weight),
            "created_at": iso(),
            "created_by": created_by,
        })
        return {"id": eid, "source_id": source_id,
                "target_id": target_id, "relation": relation,
                "weight": weight}

    def list_memory_edges(self, source_id: str = "",
                          target_id: str = "",
                          relation: str = "") -> list[dict]:
        clauses, params = [], []
        if source_id:
            clauses.append("source_id=?")
            params.append(source_id)
        if target_id:
            clauses.append("target_id=?")
            params.append(target_id)
        if relation:
            clauses.append("relation=?")
            params.append(relation)
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        return self.query(
            f"SELECT * FROM memory_edges {where} "
            f"ORDER BY created_at DESC", tuple(params))

    def delete_memory_edge(self, edge_id: str) -> bool:
        self.execute("DELETE FROM memory_edges WHERE id=?",
                     (edge_id,))
        return True


class Store(StoreBase):
    """Thread-safe synchronous SQLite store; all services share one."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(
            str(self.db_path), check_same_thread=False, timeout=30)
        self._conn.row_factory = sqlite3.Row
        with self._lock, self._conn:
            self._conn.executescript(SCHEMA)
        self._migrate()

    def _migrate(self) -> None:
        """Additive column migrations for databases created before a
        column existed in SCHEMA (SQLite ALTER ADD is cheap)."""
        migrations = {
            "memory_items": {"injection_risk":
                             "ALTER TABLE memory_items ADD COLUMN "
                             "injection_risk REAL NOT NULL DEFAULT 0"},
            "goals": {"origin_session_id":
                      "ALTER TABLE goals ADD COLUMN "
                      "origin_session_id TEXT"},
        }
        with self._lock:
            for table, cols in migrations.items():
                existing = {r[1] for r in self._conn.execute(
                    f"PRAGMA table_info({table})").fetchall()}
                if not existing:
                    continue
                for col, ddl in cols.items():
                    if col not in existing:
                        self._conn.execute(ddl)
            self._conn.commit()

    # -- low-level -------------------------------------------------------

    def execute(self, sql: str, params: tuple = ()) -> None:
        with self._lock, self._conn:
            self._conn.execute(sql, params)

    def query(self, sql: str, params: tuple = ()) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def _table_columns(self, table: str) -> list:
        with self._lock:
            return [dict(r) for r in self._conn.execute(
                f"PRAGMA table_info({table})").fetchall()]

    # -- maintenance ------------------------------------------------------

    # -- maintenance ------------------------------------------------------

    def close(self) -> None:
        with self._lock:
            self._conn.close()


def parse_dt(s: str | None):
    if not s:
        return None
    try:
        return datetime_fromiso(s)
    except (ValueError, TypeError):
        return None


def datetime_fromiso(s: str):
    from datetime import datetime, timezone
    d = datetime.fromisoformat(s)
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d
