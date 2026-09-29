"""SQLite-backed durable state for the Conductor.

A crash mid-build must not lose the plan, the per-unit status, or the event
log. Everything goes through this store.

CC0 Merge: Extended with game job fields for GameBuildJob persistence.
"""
from __future__ import annotations
import json
from datetime import datetime
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

from .models import (
    BuildEvent, ContractChangeRequest, ProjectPlan, ProjectSpec,
    Unit, UnitState,
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    id                  TEXT PRIMARY KEY,
    title               TEXT NOT NULL,
    spec_json           TEXT NOT NULL,
    genre               TEXT,
    platform            TEXT,
    multiplayer         INTEGER DEFAULT 0,
    design_spec_json    TEXT,
    balance_report_json TEXT,
    economy_report_json TEXT,
    frontend_plan_json  TEXT,
    created_at          TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS units (
    project_id          TEXT NOT NULL,
    unit_id             TEXT NOT NULL,
    body_json           TEXT NOT NULL,
    state               TEXT NOT NULL DEFAULT 'pending',
    patch_rounds        INTEGER DEFAULT 0,
    verify_result_json  TEXT,
    vision_score        REAL,
    updated_at          TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (project_id, unit_id),
    FOREIGN KEY (project_id) REFERENCES projects(id)
);

CREATE TABLE IF NOT EXISTS events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id  TEXT NOT NULL,
    unit_id     TEXT,
    kind        TEXT NOT NULL,
    payload     TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS contract_change_requests (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id    TEXT NOT NULL,
    unit_id       TEXT NOT NULL,
    contract_id   TEXT NOT NULL,
    body_json     TEXT NOT NULL,
    resolved      INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


class Store:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        with self._conn() as c:
            c.executescript(_SCHEMA)
            # Migration: add game columns if they don't exist
            self._migrate(c)

    @contextmanager
    def _conn(self):
        with self._lock:
            con = sqlite3.connect(self.path, isolation_level=None)
            con.row_factory = sqlite3.Row
            con.execute("PRAGMA journal_mode = WAL;")
            con.execute("PRAGMA foreign_keys = ON;")
            try:
                yield con
            finally:
                con.close()

    def _migrate(self, c):
        """Add game columns if they don't exist (additive migration)."""
        # Check projects table for new columns
        cols = [row[1] for row in c.execute("PRAGMA table_info(projects)").fetchall()]
        if "genre" not in cols:
            c.execute("ALTER TABLE projects ADD COLUMN genre TEXT")
        if "platform" not in cols:
            c.execute("ALTER TABLE projects ADD COLUMN platform TEXT")
        if "multiplayer" not in cols:
            c.execute("ALTER TABLE projects ADD COLUMN multiplayer INTEGER DEFAULT 0")
        if "design_spec_json" not in cols:
            c.execute("ALTER TABLE projects ADD COLUMN design_spec_json TEXT")
        if "balance_report_json" not in cols:
            c.execute("ALTER TABLE projects ADD COLUMN balance_report_json TEXT")
        if "economy_report_json" not in cols:
            c.execute("ALTER TABLE projects ADD COLUMN economy_report_json TEXT")
        if "frontend_plan_json" not in cols:
            c.execute("ALTER TABLE projects ADD COLUMN frontend_plan_json TEXT")

        # Check units table for new columns
        unit_cols = [row[1] for row in c.execute("PRAGMA table_info(units)").fetchall()]
        if "patch_rounds" not in unit_cols:
            c.execute("ALTER TABLE units ADD COLUMN patch_rounds INTEGER DEFAULT 0")
        if "verify_result_json" not in unit_cols:
            c.execute("ALTER TABLE units ADD COLUMN verify_result_json TEXT")
        if "vision_score" not in unit_cols:
            c.execute("ALTER TABLE units ADD COLUMN vision_score REAL")

    def save_plan(self, plan: ProjectPlan) -> None:
        with self._conn() as c:
            # Persist the scene-graph contract (frontend_plan) alongside the
            # spec so a reconstructed plan (continue_build / resume / UI) keeps
            # the same boot + scene keys that post-merge scenes.json and the
            # browser gate depend on. Empty dict → NULL keeps the row clean.
            fp = getattr(plan, "frontend_plan", None) or {}
            fp_json = json.dumps(fp, default=str) if fp else None
            c.execute(
                "INSERT OR REPLACE INTO projects (id, title, spec_json, frontend_plan_json) VALUES (?, ?, ?, ?)",
                (plan.spec.id, plan.spec.title, plan.spec.model_dump_json(), fp_json),
            )
            # A plan REPLACES the unit set for its project.  Any units left over
            # from an earlier decomposition of the same project id (e.g. a
            # rebuild after killing a server, or a cheaper re-decompose) would
            # otherwise survive as zombie rows with stale READY/PENDING state —
            # get_plan() would reassemble them and a drive() would never build
            # them, freezing the build at partial completion.  Delete rows not
            # in the incoming plan so the stored plan always matches exactly.
            new_ids = tuple(u.id for u in plan.units) or ("",)  # valid SQL IN ()
            c.execute(
                "DELETE FROM units WHERE project_id = ? AND unit_id NOT IN (%s)"
                % ",".join("?" * len(new_ids)),
                (plan.spec.id, *new_ids),
            )
            for u in plan.units:
                c.execute(
                    """INSERT OR REPLACE INTO units (project_id, unit_id, body_json, state)
                       VALUES (?, ?, ?, COALESCE(
                           (SELECT state FROM units WHERE project_id=? AND unit_id=?),
                           'pending'))""",
                    (plan.spec.id, u.id, u.model_dump_json(), plan.spec.id, u.id),
                )

    def list_projects(self) -> list[ProjectSpec]:
        with self._conn() as c:
            rows = c.execute("SELECT spec_json FROM projects ORDER BY created_at").fetchall()
        return [ProjectSpec.model_validate_json(r["spec_json"]) for r in rows]

    def get_plan(self, project_id: str) -> Optional[ProjectPlan]:
        with self._conn() as c:
            spec_row = c.execute(
                "SELECT spec_json, frontend_plan_json FROM projects WHERE id = ?", (project_id,)
            ).fetchone()
            if not spec_row:
                return None
            unit_rows = c.execute(
                "SELECT body_json FROM units WHERE project_id = ?", (project_id,)
            ).fetchall()
        spec = ProjectSpec.model_validate_json(spec_row["spec_json"])
        units = [Unit.model_validate_json(r["body_json"]) for r in unit_rows]
        fp = {}
        if spec_row["frontend_plan_json"]:
            try:
                fp = json.loads(spec_row["frontend_plan_json"])
            except Exception:
                fp = {}
        # Restore the scene-graph contract so the reconstructed plan carries the
        # same boot + scene keys used by scenes.json emission and the gate.
        return ProjectPlan(spec=spec, units=units, frontend_plan=fp)

    def get_unit_state(self, project_id: str, unit_id: str) -> Optional[UnitState]:
        with self._conn() as c:
            row = c.execute(
                "SELECT state FROM units WHERE project_id = ? AND unit_id = ?",
                (project_id, unit_id),
            ).fetchone()
        return UnitState(row["state"]) if row else None

    def all_unit_states(self, project_id: str) -> dict[str, UnitState]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT unit_id, state FROM units WHERE project_id = ?", (project_id,)
            ).fetchall()
        return {r["unit_id"]: UnitState(r["state"]) for r in rows}

    def set_unit_state(self, project_id: str, unit_id: str, state: UnitState) -> None:
        with self._conn() as c:
            c.execute(
                "UPDATE units SET state = ?, updated_at = datetime('now') WHERE project_id = ? AND unit_id = ?",
                (state.value, project_id, unit_id),
            )

    def append_event(self, ev: BuildEvent) -> None:
        with self._conn() as c:
            c.execute(
                "INSERT INTO events (project_id, unit_id, kind, payload) VALUES (?, ?, ?, ?)",
                (ev.project_id, ev.unit_id, ev.kind, json.dumps(ev.payload, default=str)),
            )

    def verification_summary(self, project_id: str) -> Dict[str, Any]:
        """Per-unit verification summary for the UI: verdicts + notes + failing checks.

        Builds from per-unit events (unit.review, security, L1/L2/L3 notes in
        payload) and any stored verify_result_json (the L1-L4 records column —
        currently unpopulated by builders, but read if present)."""
        states = self.all_unit_states(project_id)
        out: Dict[str, Any] = {}
        for unit_id, state in states.items():
            evs = self.get_unit_events(project_id, unit_id)
            notes: list[str] = []
            verdicts: Dict[str, str] = {}
            failed: list[str] = []
            auto_approved = False

            for ev in evs:
                kind = ev.kind or ""
                payload = ev.payload or {}
                if kind == "unit.review":
                    if payload.get("parked"):
                        verdicts["review"] = "PARKED"
                    elif payload.get("approved"):
                        verdicts["review"] = "APPROVED"
                    else:
                        verdicts["review"] = "REJECTED"
                if kind == "unit.auto_approved":
                    auto_approved = True
                    verdicts["review"] = "AUTO_APPROVED"
                if kind == "unit.failed":
                    verdicts["build"] = "FAILED"
                if kind == "unit.security_fail":
                    verdicts["security"] = "HARD"
                if kind == "unit.security_soft_fail":
                    verdicts["security"] = "SOFT"
                if "notes" in payload and payload["notes"]:
                    notes.append(str(payload["notes"]))

            out[unit_id] = {
                "state": state.value,
                "verdicts": verdicts,
                "notes": list(dict.fromkeys(notes))[-5:],  # dedupe, keep recent
                "failed": failed,
                "auto_approved": auto_approved,
            }
        return out

    def recent_events(self, project_id: str, limit: int = 50) -> list[BuildEvent]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT * FROM events WHERE project_id = ? ORDER BY id DESC LIMIT ?",
                (project_id, limit),
            ).fetchall()
        out = []
        for r in rows:
            ev = BuildEvent(project_id=r["project_id"], unit_id=r["unit_id"], kind=r["kind"],
                            payload=json.loads(r["payload"]))
            # Keep the stored time and id: the UI orders and ages events by them.
            try:
                ev.created_at = datetime.fromisoformat(str(r["created_at"]).replace(" ", "T"))
            except Exception:
                pass
            ev.__dict__["event_id"] = r["id"]
            out.append(ev)
        return out

    def project_summaries(self) -> list[dict]:
        """Every project with its latest play verdict and repair activity."""
        with self._conn() as c:
            rows = c.execute(
                "SELECT id, title, genre, platform, created_at, frontend_plan_json, spec_json FROM projects "
                "ORDER BY created_at DESC").fetchall()
            out = []
            for r in rows:
                last = {}
                for kind in ("browser.play", "repair.start", "repair.done", "build.failed", "build.completed"):
                    e = c.execute("SELECT id, payload, created_at FROM events WHERE project_id = ? AND kind = ? "
                                  "ORDER BY id DESC LIMIT 1", (r["id"], kind)).fetchone()
                    if e:
                        last[kind] = {"id": e["id"], "created_at": e["created_at"],
                                      "payload": json.loads(e["payload"] or "{}")}
                try:
                    scale = json.loads(r["frontend_plan_json"] or "{}").get("scale")
                except Exception:
                    scale = None
                try:
                    spec = json.loads(r["spec_json"] or "{}")
                except Exception:
                    spec = {}
                out.append({"id": r["id"], "title": r["title"], "genre": r["genre"] or spec.get("genre"),
                            "platform": r["platform"] or spec.get("platform"),
                            "scale": scale, "created_at": r["created_at"], "last": last})
        return out

    def get_unit_events(self, project_id: str, unit_id: str) -> list[BuildEvent]:
        """Get events for a specific unit."""
        with self._conn() as c:
            rows = c.execute(
                "SELECT * FROM events WHERE project_id = ? AND unit_id = ? ORDER BY id",
                (project_id, unit_id),
            ).fetchall()
        return [
            BuildEvent(
                project_id=r["project_id"],
                unit_id=r["unit_id"],
                kind=r["kind"],
                payload=json.loads(r["payload"]),
            )
            for r in rows
        ]

    def file_change_request(self, project_id: str, unit_id: str, ccr: ContractChangeRequest) -> int:
        with self._conn() as c:
            cur = c.execute(
                """INSERT INTO contract_change_requests
                   (project_id, unit_id, contract_id, body_json) VALUES (?, ?, ?, ?)""",
                (project_id, unit_id, ccr.contract_id, ccr.model_dump_json()),
            )
            return cur.lastrowid or 0

    def open_change_requests(self, project_id: str) -> list[tuple[int, ContractChangeRequest]]:
        with self._conn() as c:
            rows = c.execute(
                """SELECT id, body_json FROM contract_change_requests
                   WHERE project_id = ? AND resolved = 0 ORDER BY id""",
                (project_id,),
            ).fetchall()
        return [(r["id"], ContractChangeRequest.model_validate_json(r["body_json"])) for r in rows]

    def reset_stale_units(self, project_id: str, max_age_minutes: int = 30) -> list[str]:
        """BUILDING units older than max_age → back to PENDING. Returns reset ids."""
        with self._conn() as c:
            rows = c.execute(
                """SELECT unit_id FROM units\n                   WHERE project_id = ? AND state = 'building'\n                   AND updated_at < datetime('now', '-' || ? || ' minutes')""",
                (project_id, str(max_age_minutes)),
            ).fetchall()
            ids = [r["unit_id"] for r in rows]
            if ids:
                c.executemany(
                    "UPDATE units SET state='pending', updated_at=datetime('now') WHERE project_id=? AND unit_id=?",
                    [(project_id, uid) for uid in ids],
                )
        return ids

    def resolve_change_request(self, ccr_id: int) -> None:
        with self._conn() as c:
            c.execute("UPDATE contract_change_requests SET resolved = 1 WHERE id = ?", (ccr_id,))
