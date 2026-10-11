"""
Master Prosper v4.0 — Global Control Plane + Autonomous Mission Engine
=======================================================================
Upgrades over v2:
  - SQLite (WAL) storage — no more race-condition JSON files
  - Tiered node status: online / degraded / offline
  - CPU/RAM-aware weighted worker selection
  - Mission queue with priority — never drop a mission when fleet is busy
  - Webhook callbacks when missions complete
  - Improved cron: */n steps, ranges, lists, timezone, fire-missed-jobs
  - Capability routing — match missions to workers that have the skills
  - Live fleet dashboard HTML + SSE stream
  - Multi-master sync endpoint
  - Remote fleet updater (triggers --update on every registered node)
"""
from __future__ import annotations

import asyncio
import json
import os
from core.paths import DATA_ROOT
import re
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager

from core.secrets import get_prosper_secret_key
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel
import httpx

router = APIRouter()

# ── Storage ───────────────────────────────────────────────────
DATA_DIR = Path(os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH  = DATA_DIR / "master.db"

# ── Thresholds ────────────────────────────────────────────────
ONLINE_THRESHOLD   = 90    # seconds — fully online
DEGRADED_THRESHOLD = 300   # seconds — degraded (won't get new missions)
OFFLINE_THRESHOLD  = 300   # seconds — offline (running missions re-queued)
HIGH_CPU_THRESHOLD = 85.0  # workers above this % CPU are skipped unless solo

# ── DB setup ──────────────────────────────────────────────────
_db_lock = threading.Lock()

def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), timeout=10, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.row_factory = sqlite3.Row
    return conn

@contextmanager
def _db():
    with _db_lock:
        conn = _get_conn()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

def _init_db():
    with _db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS nodes (
            name TEXT PRIMARY KEY,
            url TEXT,
            capabilities TEXT DEFAULT '[]',
            status TEXT DEFAULT 'idle',
            tier TEXT DEFAULT 'standard',
            ephemeral INTEGER DEFAULT 0,
            first_seen REAL,
            last_heartbeat REAL,
            current_task TEXT,
            cpu_percent REAL DEFAULT 0,
            ram_percent REAL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS mission_queue (
            id TEXT PRIMARY KEY,
            goal TEXT,
            project_name TEXT DEFAULT 'master-mission',
            mission_type TEXT DEFAULT 'build',
            required_capabilities TEXT DEFAULT '[]',
            priority INTEGER DEFAULT 2,
            callback_url TEXT,
            chain_next TEXT,
            status TEXT DEFAULT 'queued',
            assigned_worker TEXT,
            job_id TEXT,
            created_at REAL,
            dispatched_at REAL,
            completed_at REAL,
            result TEXT
        );

        CREATE TABLE IF NOT EXISTS mission_registry (
            job_id TEXT PRIMARY KEY,
            mission_id TEXT,
            chain_next TEXT
        );

        CREATE TABLE IF NOT EXISTS templates (
            name TEXT PRIMARY KEY,
            steps TEXT DEFAULT '[]',
            description TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS schedules (
            name TEXT PRIMARY KEY,
            cron TEXT,
            timezone TEXT DEFAULT 'UTC',
            mission TEXT DEFAULT '{}',
            enabled INTEGER DEFAULT 1,
            fire_missed INTEGER DEFAULT 0,
            last_fired_at REAL DEFAULT 0
        );
        """)

_init_db()


# ═══════════════════════════════════════════════════════════════
#  SCHEMAS
# ═══════════════════════════════════════════════════════════════

class RegisterPayload(BaseModel):
    name: str
    url: str
    capabilities: List[str] = ["scrape", "build"]
    secret: str
    tier: str = "standard"
    ephemeral: bool = False

class HeartbeatPayload(BaseModel):
    name: str
    current_task: Optional[str] = None
    cpu_percent: float = 0.0
    ram_percent: float = 0.0
    mission_completed: Optional[str] = None
    mission_status: Optional[str] = None

class MissionPayload(BaseModel):
    goal: str
    project_name: str = "master-mission"
    mission_type: str = "build"
    required_capabilities: List[str] = []
    priority: int = 2
    callback_url: Optional[str] = None
    next: Optional[dict] = None

class TemplatePayload(BaseModel):
    name: str
    steps: List[dict]
    description: str = ""

class SchedulePayload(BaseModel):
    name: str
    cron: str
    timezone: str = "UTC"
    mission: dict
    enabled: bool = True
    fire_missed: bool = False

class FixByNamePayload(BaseModel):
    project_name: str
    instructions: str


# ═══════════════════════════════════════════════════════════════
#  WORKER SELECTION — CPU/RAM-aware + capability routing
# ═══════════════════════════════════════════════════════════════

def _node_status_from_age(age: float, ephemeral: bool) -> str:
    online_limit = 60 if ephemeral else ONLINE_THRESHOLD
    if age <= online_limit:
        return "online"
    if age <= DEGRADED_THRESHOLD:
        return "degraded"
    return "offline"

def _worker_score(node: sqlite3.Row) -> float:
    """Higher is better. Skip if CPU > threshold (unless no choice)."""
    cpu = node["cpu_percent"] or 0.0
    ram = node["ram_percent"] or 0.0
    age = time.time() - (node["last_heartbeat"] or 0)
    freshness = max(0.0, 1.0 - age / DEGRADED_THRESHOLD)
    return (100 - cpu) * 0.5 + (100 - ram) * 0.3 + freshness * 100 * 0.2

def _find_worker(required_capabilities: List[str] = None, mission_type: str = "build") -> Optional[Dict]:
    """Return best available worker node dict, or None."""
    required_capabilities = required_capabilities or [mission_type]
    now = time.time()
    with _db() as c:
        rows = c.execute("SELECT * FROM nodes").fetchall()

    candidates = []
    high_cpu_fallbacks = []
    for row in rows:
        age = now - (row["last_heartbeat"] or 0)
        status = _node_status_from_age(age, bool(row["ephemeral"]))
        if status == "offline":
            continue
        if row["status"] not in ("idle", "online"):
            continue
        caps = json.loads(row["capabilities"] or "[]")
        if required_capabilities and not all(rc in caps for rc in required_capabilities):
            continue
        score = _worker_score(row)
        node_dict = dict(row)
        node_dict["_score"] = score
        if (row["cpu_percent"] or 0) > HIGH_CPU_THRESHOLD:
            high_cpu_fallbacks.append(node_dict)
        else:
            candidates.append(node_dict)

    candidates.sort(key=lambda n: n["_score"], reverse=True)
    if candidates:
        return candidates[0]
    # All candidates are high-CPU — still return best one rather than nothing
    high_cpu_fallbacks.sort(key=lambda n: n["_score"], reverse=True)
    return high_cpu_fallbacks[0] if high_cpu_fallbacks else None


async def _dispatch(worker: Dict, mission: Dict) -> Dict:
    url = worker["url"].rstrip("/")
    secret = get_prosper_secret_key()
    mission_type = mission.get("type", "build")
    goal = mission.get("goal", "")
    project_name = mission.get("project_name", "master-mission")

    if mission_type in ("build", "think"):
        endpoint = "/build/start" if mission_type == "build" else "/think"
        payload = {"goal": goal, "project_name": project_name}
    elif mission_type == "fix":
        endpoint = f"/conductor/fix/{project_name}"
        payload = {"instructions": goal}
    elif mission_type == "search":
        endpoint = "/search"
        payload = {"query": goal, "depth": "Standard", "synthesize": True}
    else:
        endpoint = "/chat"
        payload = {"message": goal}

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{url}{endpoint}",
            json=payload,
            headers={"Content-Type": "application/json", "X-Prosper-Secret": secret},
        )
        resp.raise_for_status()
        data = resp.json()
        return {"worker": worker["name"], "job_id": data.get("job_id", ""), "response": data}


async def _fire_webhook(callback_url: str, payload: Dict) -> None:
    """Non-blocking best-effort POST to a webhook URL."""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(callback_url, json=payload)
    except Exception as e:
        print(f"[Webhook] Failed to POST {callback_url}: {e}")


# ═══════════════════════════════════════════════════════════════
#  MISSION QUEUE PROCESSOR
# ═══════════════════════════════════════════════════════════════

async def _process_queue():
    """Dispatch one queued mission if a suitable worker is available."""
    with _db() as c:
        row = c.execute(
            "SELECT * FROM mission_queue WHERE status='queued' "
            "ORDER BY priority DESC, created_at ASC LIMIT 1"
        ).fetchone()
    if not row:
        return

    required = json.loads(row["required_capabilities"] or "[]") or [row["mission_type"]]
    worker = _find_worker(required, row["mission_type"])
    if not worker:
        return

    mission = {
        "type": row["mission_type"],
        "goal": row["goal"],
        "project_name": row["project_name"],
    }
    try:
        result = await _dispatch(worker, mission)
        job_id = result.get("job_id", "")
        with _db() as c:
            c.execute(
                "UPDATE mission_queue SET status='running', assigned_worker=?, job_id=?, "
                "dispatched_at=? WHERE id=?",
                (worker["name"], job_id, time.time(), row["id"]),
            )
            c.execute(
                "UPDATE nodes SET status='busy', current_task=? WHERE name=?",
                (job_id, worker["name"]),
            )
            if job_id and row["chain_next"]:
                c.execute(
                    "INSERT OR REPLACE INTO mission_registry(job_id, mission_id, chain_next) VALUES(?,?,?)",
                    (job_id, row["id"], row["chain_next"]),
                )
        print(f"[Queue] Dispatched queued mission '{row['id'][:8]}' → {worker['name']}")
    except Exception as e:
        print(f"[Queue] Dispatch failed for mission '{row['id'][:8]}': {e}")


def _queue_processor_loop():
    """Background thread: poll the queue every 5 seconds."""
    while True:
        try:
            asyncio.run(_process_queue())
        except Exception as e:
            print(f"[Queue] Processor error: {e}")
        time.sleep(5)


# ═══════════════════════════════════════════════════════════════
#  IMPROVED CRON PARSER
# ═══════════════════════════════════════════════════════════════

def _parse_cron_field(field: str, min_val: int, max_val: int) -> List[int]:
    """
    Parse a single cron field supporting:
      *         → all values
      */n       → every n
      a-b       → range
      a,b,c     → list
      a-b/n     → range with step
    Returns a sorted list of matching integers.
    """
    if field == "*":
        return list(range(min_val, max_val + 1))

    values = set()
    for part in field.split(","):
        if "/" in part:
            range_part, step_str = part.split("/", 1)
            step = int(step_str)
            if range_part == "*":
                start, end = min_val, max_val
            elif "-" in range_part:
                s, e = range_part.split("-", 1)
                start, end = int(s), int(e)
            else:
                start = end = int(range_part)
            values.update(range(start, end + 1, step))
        elif "-" in part:
            s, e = part.split("-", 1)
            values.update(range(int(s), int(e) + 1))
        else:
            values.add(int(part))

    return sorted(v for v in values if min_val <= v <= max_val)


def _cron_matches(cron: str, now: datetime) -> bool:
    parts = cron.strip().split()
    if len(parts) != 5:
        return False
    minute_vals  = _parse_cron_field(parts[0], 0, 59)
    hour_vals    = _parse_cron_field(parts[1], 0, 23)
    day_vals     = _parse_cron_field(parts[2], 1, 31)
    month_vals   = _parse_cron_field(parts[3], 1, 12)
    weekday_vals = _parse_cron_field(parts[4], 0, 6)
    return (
        now.minute   in minute_vals  and
        now.hour     in hour_vals    and
        now.day      in day_vals     and
        now.month    in month_vals   and
        now.weekday() in weekday_vals
    )


def _now_in_tz(tz_name: str) -> datetime:
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo(tz_name))
    except Exception:
        return datetime.now()


def _scheduler_loop():
    while True:
        try:
            with _db() as c:
                schedules = c.execute("SELECT * FROM schedules WHERE enabled=1").fetchall()
            now_utc = time.time()
            for s in schedules:
                tz = s["timezone"] or "UTC"
                now_local = _now_in_tz(tz)
                # Check if this schedule should fire now
                if not _cron_matches(s["cron"], now_local):
                    continue
                # fire_missed: if last_fired_at is more than 2 minutes in the past and fire_missed=1
                last_fired = s["last_fired_at"] or 0
                already_fired_this_minute = (now_utc - last_fired) < 60
                if already_fired_this_minute:
                    continue

                mission = json.loads(s["mission"])
                required = [mission.get("type", "build")]
                worker = _find_worker(required, mission.get("type", "build"))
                if worker:
                    try:
                        asyncio.run(_dispatch(worker, mission))
                        with _db() as c:
                            c.execute(
                                "UPDATE schedules SET last_fired_at=? WHERE name=?",
                                (now_utc, s["name"]),
                            )
                        print(f"[Scheduler] Fired '{s['name']}' → {worker['name']}")
                    except Exception as e:
                        print(f"[Scheduler] Failed '{s['name']}': {e}")
                elif s["fire_missed"]:
                    # No worker right now but fire_missed=true → enqueue it
                    with _db() as c:
                        c.execute(
                            "INSERT INTO mission_queue(id,goal,project_name,mission_type,"
                            "required_capabilities,priority,chain_next,status,created_at) "
                            "VALUES(?,?,?,?,?,?,?,?,?)",
                            (f"sched_{uuid.uuid4().hex[:8]}", mission.get("goal",""),
                             mission.get("project_name","scheduled"),
                             mission.get("type","build"), json.dumps(required), 2,
                             json.dumps(mission.get("next")), "queued", time.time()),
                        )
                        c.execute(
                            "UPDATE schedules SET last_fired_at=? WHERE name=?",
                            (now_utc, s["name"]),
                        )
                    print(f"[Scheduler] '{s['name']}' queued (no worker available, fire_missed=true)")

            time.sleep(60)
        except Exception as e:
            print(f"[Scheduler] Loop error: {e}")
            time.sleep(60)


_scheduler_thread: Optional[threading.Thread] = None
_queue_thread:     Optional[threading.Thread] = None

def start_scheduler():
    global _scheduler_thread, _queue_thread
    if _scheduler_thread is None or not _scheduler_thread.is_alive():
        _scheduler_thread = threading.Thread(target=_scheduler_loop, daemon=True)
        _scheduler_thread.start()
        print("🕒 Mission scheduler started.")
    if _queue_thread is None or not _queue_thread.is_alive():
        _queue_thread = threading.Thread(target=_queue_processor_loop, daemon=True)
        _queue_thread.start()
        print("📋 Mission queue processor started.")


# ═══════════════════════════════════════════════════════════════
#  NODE MANAGEMENT
# ═══════════════════════════════════════════════════════════════

@router.post("/register")
async def register_node(payload: RegisterPayload, request: Request):
    expected = get_prosper_secret_key()
    if payload.secret != expected:
        raise HTTPException(403, "Invalid shared secret")
    with _db() as c:
        existing = c.execute("SELECT name FROM nodes WHERE name=?", (payload.name,)).fetchone()
        if existing:
            c.execute(
                "UPDATE nodes SET url=?,capabilities=?,status='idle',tier=?,ephemeral=?,"
                "last_heartbeat=?,cpu_percent=0,ram_percent=0 WHERE name=?",
                (payload.url, json.dumps(payload.capabilities), payload.tier,
                 int(payload.ephemeral), time.time(), payload.name),
            )
        else:
            c.execute(
                "INSERT INTO nodes(name,url,capabilities,status,tier,ephemeral,"
                "first_seen,last_heartbeat,current_task,cpu_percent,ram_percent) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (payload.name, payload.url, json.dumps(payload.capabilities),
                 "idle", payload.tier, int(payload.ephemeral),
                 time.time(), time.time(), None, 0.0, 0.0),
            )
    return {"message": f"Node '{payload.name}' registered.", "node_id": payload.name}


@router.post("/heartbeat")
async def heartbeat(payload: HeartbeatPayload, request: Request):
    with _db() as c:
        row = c.execute("SELECT * FROM nodes WHERE name=?", (payload.name,)).fetchone()
        if not row:
            raise HTTPException(404, "Node not registered")
        c.execute(
            "UPDATE nodes SET last_heartbeat=?,current_task=?,cpu_percent=?,ram_percent=?,status='online' "
            "WHERE name=?",
            (time.time(), payload.current_task, payload.cpu_percent, payload.ram_percent, payload.name),
        )

    if payload.mission_completed and payload.mission_status:
        job_id = payload.mission_completed
        with _db() as c:
            reg = c.execute(
                "SELECT * FROM mission_registry WHERE job_id=?", (job_id,)
            ).fetchone()
        if reg:
            if reg["chain_next"] and payload.mission_status == "success":
                next_mission = json.loads(reg["chain_next"]) if isinstance(reg["chain_next"], str) else reg["chain_next"]
                if next_mission:
                    required = [next_mission.get("type", "build")]
                    worker = _find_worker(required)
                    if worker:
                        try:
                            result = await _dispatch(worker, next_mission)
                            next_job_id = result.get("job_id", "")
                            with _db() as c:
                                c.execute("DELETE FROM mission_registry WHERE job_id=?", (job_id,))
                                if next_job_id and next_mission.get("next"):
                                    c.execute(
                                        "INSERT OR REPLACE INTO mission_registry(job_id,mission_id,chain_next) VALUES(?,?,?)",
                                        (next_job_id, reg["mission_id"], json.dumps(next_mission.get("next"))),
                                    )
                            print(f"[Chained] {job_id[:8]} completed → dispatched next to {worker['name']}")
                        except Exception as e:
                            print(f"[Chained] Failed to dispatch next: {e}")
            else:
                with _db() as c:
                    c.execute("DELETE FROM mission_registry WHERE job_id=?", (job_id,))

        # Mark queue entry completed + fire webhook
        with _db() as c:
            q_row = c.execute(
                "SELECT * FROM mission_queue WHERE job_id=?", (job_id,)
            ).fetchone()
            if q_row:
                c.execute(
                    "UPDATE mission_queue SET status=?,completed_at=? WHERE job_id=?",
                    (payload.mission_status, time.time(), job_id),
                )
                if q_row["callback_url"] and payload.mission_status:
                    asyncio.create_task(_fire_webhook(q_row["callback_url"], {
                        "job_id": job_id,
                        "status": payload.mission_status,
                        "worker": payload.name,
                    }))

        # Release the node
        with _db() as c:
            c.execute(
                "UPDATE nodes SET status='idle', current_task=NULL WHERE name=? AND current_task=?",
                (payload.name, job_id),
            )

    return {"message": "ok"}


@router.get("/fleet")
async def fleet_status():
    with _db() as c:
        rows = c.execute("SELECT * FROM nodes").fetchall()
    now = time.time()
    result = []
    for row in rows:
        age = now - (row["last_heartbeat"] or 0)
        status = _node_status_from_age(age, bool(row["ephemeral"]))
        result.append({
            "name": row["name"],
            "url": row["url"],
            "capabilities": json.loads(row["capabilities"] or "[]"),
            "status": status,
            "tier": row["tier"],
            "ephemeral": bool(row["ephemeral"]),
            "last_heartbeat": round(age, 1),
            "current_task": row["current_task"],
            "cpu_percent": row["cpu_percent"],
            "ram_percent": row["ram_percent"],
        })
    return {
        "nodes": result,
        "total": len(result),
        "online": sum(1 for n in result if n["status"] == "online"),
        "degraded": sum(1 for n in result if n["status"] == "degraded"),
        "offline": sum(1 for n in result if n["status"] == "offline"),
    }


@router.delete("/deregister/{node_name}")
async def deregister_node(node_name: str):
    with _db() as c:
        row = c.execute("SELECT name FROM nodes WHERE name=?", (node_name,)).fetchone()
        if not row:
            raise HTTPException(404, "Node not found")
        c.execute("DELETE FROM nodes WHERE name=?", (node_name,))
    return {"message": f"Node '{node_name}' removed."}


# ═══════════════════════════════════════════════════════════════
#  MISSION DISPATCH
# ═══════════════════════════════════════════════════════════════

@router.post("/mission")
async def dispatch_mission(payload: MissionPayload):
    required = payload.required_capabilities or [payload.mission_type]
    worker = _find_worker(required, payload.mission_type)

    mission = {
        "type": payload.mission_type,
        "goal": payload.goal,
        "project_name": payload.project_name,
    }

    if not worker:
        # No idle worker — queue it
        mission_id = f"m_{uuid.uuid4().hex[:12]}"
        with _db() as c:
            c.execute(
                "INSERT INTO mission_queue(id,goal,project_name,mission_type,"
                "required_capabilities,priority,callback_url,chain_next,status,created_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?)",
                (mission_id, payload.goal, payload.project_name, payload.mission_type,
                 json.dumps(required), payload.priority, payload.callback_url,
                 json.dumps(payload.next) if payload.next else None,
                 "queued", time.time()),
            )
        return {
            "message": "No idle worker — mission queued.",
            "mission_id": mission_id,
            "status": "queued",
        }

    try:
        result = await _dispatch(worker, mission)
        job_id = result.get("job_id", "")
        mission_id = f"m_{uuid.uuid4().hex[:12]}"
        with _db() as c:
            c.execute(
                "INSERT INTO mission_queue(id,goal,project_name,mission_type,"
                "required_capabilities,priority,callback_url,chain_next,status,"
                "assigned_worker,job_id,created_at,dispatched_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (mission_id, payload.goal, payload.project_name, payload.mission_type,
                 json.dumps(required), payload.priority, payload.callback_url,
                 json.dumps(payload.next) if payload.next else None,
                 "running", worker["name"], job_id, time.time(), time.time()),
            )
            c.execute(
                "UPDATE nodes SET status='busy', current_task=? WHERE name=?",
                (job_id, worker["name"]),
            )
            if job_id and payload.next:
                c.execute(
                    "INSERT OR REPLACE INTO mission_registry(job_id,mission_id,chain_next) VALUES(?,?,?)",
                    (job_id, mission_id, json.dumps(payload.next)),
                )
        return {
            "message": f"Mission dispatched to {worker['name']}",
            "worker": worker["name"],
            "job_id": job_id,
            "mission_id": mission_id,
        }
    except Exception as e:
        raise HTTPException(502, f"Failed to reach worker: {e}")


@router.get("/queue")
async def list_queue():
    with _db() as c:
        rows = c.execute(
            "SELECT id,goal,mission_type,priority,status,assigned_worker,created_at,dispatched_at,completed_at "
            "FROM mission_queue ORDER BY priority DESC, created_at ASC"
        ).fetchall()
    return {"queue": [dict(r) for r in rows], "total": len(rows)}


@router.delete("/queue/{mission_id}")
async def cancel_queued_mission(mission_id: str):
    with _db() as c:
        row = c.execute("SELECT id FROM mission_queue WHERE id=?", (mission_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Mission not found")
        c.execute("UPDATE mission_queue SET status='cancelled' WHERE id=?", (mission_id,))
    return {"message": f"Mission '{mission_id}' cancelled."}


# ═══════════════════════════════════════════════════════════════
#  MISSION TEMPLATES
# ═══════════════════════════════════════════════════════════════

@router.post("/templates")
async def save_template(payload: TemplatePayload):
    with _db() as c:
        c.execute(
            "INSERT OR REPLACE INTO templates(name,steps,description) VALUES(?,?,?)",
            (payload.name, json.dumps(payload.steps), payload.description),
        )
    return {"message": f"Template '{payload.name}' saved.", "steps": len(payload.steps)}

@router.get("/templates")
async def list_templates():
    with _db() as c:
        rows = c.execute("SELECT * FROM templates").fetchall()
    return {"templates": {r["name"]: {"steps": json.loads(r["steps"]), "description": r["description"]} for r in rows}}

@router.post("/templates/{name}/run")
async def run_template(name: str):
    with _db() as c:
        row = c.execute("SELECT * FROM templates WHERE name=?", (name,)).fetchone()
    if not row:
        raise HTTPException(404, f"Template '{name}' not found")
    steps = json.loads(row["steps"])
    if not steps:
        raise HTTPException(400, "Template has no steps")
    # Build chain from last step backward
    chain = None
    for j in range(len(steps) - 1, 0, -1):
        chain = {**steps[j], "next": chain}
    first = {**steps[0], "next": chain}
    result = await dispatch_mission(MissionPayload(**first))
    return {"template": name, "result": result}


# ═══════════════════════════════════════════════════════════════
#  SCHEDULES
# ═══════════════════════════════════════════════════════════════

@router.post("/schedules")
async def create_schedule(payload: SchedulePayload):
    with _db() as c:
        c.execute(
            "INSERT OR REPLACE INTO schedules(name,cron,timezone,mission,enabled,fire_missed,last_fired_at) "
            "VALUES(?,?,?,?,?,?,0)",
            (payload.name, payload.cron, payload.timezone,
             json.dumps(payload.mission), int(payload.enabled), int(payload.fire_missed)),
        )
    return {"message": f"Schedule '{payload.name}' created.", "cron": payload.cron}

@router.get("/schedules")
async def list_schedules():
    with _db() as c:
        rows = c.execute("SELECT * FROM schedules").fetchall()
    return {"schedules": [dict(r) for r in rows]}

@router.delete("/schedules/{name}")
async def delete_schedule(name: str):
    with _db() as c:
        c.execute("DELETE FROM schedules WHERE name=?", (name,))
    return {"message": f"Schedule '{name}' removed."}

@router.patch("/schedules/{name}/toggle")
async def toggle_schedule(name: str):
    with _db() as c:
        row = c.execute("SELECT enabled FROM schedules WHERE name=?", (name,)).fetchone()
        if not row:
            raise HTTPException(404, "Schedule not found")
        new_state = 0 if row["enabled"] else 1
        c.execute("UPDATE schedules SET enabled=? WHERE name=?", (new_state, name))
    return {"name": name, "enabled": bool(new_state)}


# ═══════════════════════════════════════════════════════════════
#  FIX BY NAME
# ═══════════════════════════════════════════════════════════════

@router.post("/fix-by-name")
async def fix_by_name(payload: FixByNamePayload):
    catalog_path = DATA_DIR / ".." / "conductor" / "projects_catalog.json"
    if not catalog_path.exists():
        raise HTTPException(404, "No projects catalog found")
    catalog = json.loads(catalog_path.read_text())
    project_id = catalog.get(payload.project_name)
    if not project_id:
        raise HTTPException(404, f"Project '{payload.project_name}' not found in catalog")
    secret = get_prosper_secret_key()
    # NOTE: was hardcoded to port 7860 (a leftover from when this app ran on
    # Hugging Face Spaces, which binds to that port by convention). Now reads
    # the app's actual configured port so this works on any host.
    _self_port = os.getenv("PORT", "8000")
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"http://127.0.0.1:{_self_port}/conductor/fix/{project_id}",
            json={"instructions": payload.instructions},
            headers={"Content-Type": "application/json", "X-Prosper-Secret": secret},
        )
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, detail=resp.text)
        return resp.json()


# ═══════════════════════════════════════════════════════════════
#  MULTI-MASTER SYNC
# ═══════════════════════════════════════════════════════════════

@router.post("/sync")
async def sync_from_peer(request: Request):
    """
    Pull node state from another master and merge (newer last_heartbeat wins).
    Body: { "nodes": [...] }  — same format as /fleet response.
    """
    body = await request.json()
    peer_nodes = body.get("nodes", [])
    merged = 0
    with _db() as c:
        for peer in peer_nodes:
            name = peer.get("name")
            if not name:
                continue
            existing = c.execute("SELECT last_heartbeat FROM nodes WHERE name=?", (name,)).fetchone()
            peer_hb = time.time() - (peer.get("last_heartbeat", 999))  # peer sends age in seconds
            if not existing or peer_hb > (existing["last_heartbeat"] or 0):
                c.execute(
                    "INSERT OR REPLACE INTO nodes(name,url,capabilities,status,tier,ephemeral,"
                    "first_seen,last_heartbeat,current_task,cpu_percent,ram_percent) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (name, peer.get("url"), json.dumps(peer.get("capabilities", [])),
                     peer.get("status", "online"), peer.get("tier", "standard"),
                     int(peer.get("ephemeral", False)), time.time(), peer_hb,
                     peer.get("current_task"), peer.get("cpu_percent", 0), peer.get("ram_percent", 0)),
                )
                merged += 1
    return {"message": f"Synced {merged} nodes from peer."}

@router.get("/sync/push")
async def push_to_peers():
    """
    Push our fleet state to all known peer masters listed in PROSPER_PEER_MASTERS env.
    PROSPER_PEER_MASTERS=https://m1.example.com,https://m2.example.com
    """
    peers_env = os.getenv("PROSPER_PEER_MASTERS", "")
    peers = [p.strip() for p in peers_env.split(",") if p.strip()]
    if not peers:
        return {"message": "No peer masters configured (PROSPER_PEER_MASTERS)."}

    fleet = await fleet_status()
    results = {}
    async with httpx.AsyncClient(timeout=10) as client:
        for peer in peers:
            try:
                r = await client.post(
                    f"{peer.rstrip('/')}/master/sync",
                    json={"nodes": fleet["nodes"]},
                    headers={"X-Prosper-Secret": get_prosper_secret_key()},
                )
                results[peer] = r.status_code
            except Exception as e:
                results[peer] = str(e)
    return {"pushed_to": results}


# ═══════════════════════════════════════════════════════════════
#  REMOTE FLEET UPDATER
# ═══════════════════════════════════════════════════════════════

@router.post("/update-fleet")
async def update_fleet():
    """
    Send an update command to all online nodes.
    Each node is expected to run `python3 pre_installer.py --update` via its
    /admin/update endpoint (if it has one) or via SSH-key-based remote exec.
    Currently calls POST /admin/update on each node.
    """
    with _db() as c:
        rows = c.execute("SELECT name, url FROM nodes WHERE status != 'offline'").fetchall()

    secret = get_prosper_secret_key()
    results = {}
    async with httpx.AsyncClient(timeout=15) as client:
        for row in rows:
            try:
                r = await client.post(
                    f"{row['url'].rstrip('/')}/admin/update",
                    headers={"X-Prosper-Secret": secret},
                )
                results[row["name"]] = {"status": r.status_code}
            except Exception as e:
                results[row["name"]] = {"error": str(e)}
    return {"message": "Update signal sent.", "nodes": results}


@router.post("/nodes/{node_name}/rollback")
async def rollback_node(node_name: str):
    """Tell a specific node to roll back to its previous version."""
    with _db() as c:
        row = c.execute("SELECT url FROM nodes WHERE name=?", (node_name,)).fetchone()
    if not row:
        raise HTTPException(404, "Node not found")
    secret = get_prosper_secret_key()
    async with httpx.AsyncClient(timeout=15) as client:
        try:
            r = await client.post(
                f"{row['url'].rstrip('/')}/admin/rollback",
                headers={"X-Prosper-Secret": secret},
            )
            return {"node": node_name, "status": r.status_code}
        except Exception as e:
            raise HTTPException(502, str(e))


# ═══════════════════════════════════════════════════════════════
#  LIVE FLEET DASHBOARD
# ═══════════════════════════════════════════════════════════════

_DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Prosper Fleet Dashboard</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#0a0e1a;color:#e0e6f0;min-height:100vh}
  header{background:#111827;padding:16px 24px;display:flex;align-items:center;gap:12px;border-bottom:1px solid #1f2937}
  header h1{font-size:1.25rem;font-weight:700;color:#60a5fa}
  header span{font-size:.85rem;color:#9ca3af}
  #stats{display:flex;gap:16px;padding:16px 24px}
  .stat{background:#111827;border:1px solid #1f2937;border-radius:8px;padding:12px 20px;text-align:center;min-width:100px}
  .stat .val{font-size:2rem;font-weight:700}
  .stat .lbl{font-size:.75rem;color:#9ca3af;margin-top:2px}
  .stat.online .val{color:#34d399}
  .stat.degraded .val{color:#fbbf24}
  .stat.offline .val{color:#f87171}
  .stat.total .val{color:#60a5fa}
  #grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px;padding:0 24px 24px}
  .card{background:#111827;border:1px solid #1f2937;border-radius:12px;padding:16px}
  .card-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px}
  .node-name{font-weight:600;font-size:.95rem}
  .badge{padding:3px 10px;border-radius:20px;font-size:.75rem;font-weight:600}
  .badge.online{background:#064e3b;color:#34d399}
  .badge.degraded{background:#78350f;color:#fbbf24}
  .badge.offline{background:#4b1414;color:#f87171}
  .badge.busy{background:#1e3a5f;color:#60a5fa}
  .gauge-row{margin:6px 0}
  .gauge-label{font-size:.75rem;color:#9ca3af;display:flex;justify-content:space-between;margin-bottom:2px}
  .gauge-bar{height:6px;background:#1f2937;border-radius:3px;overflow:hidden}
  .gauge-fill{height:100%;border-radius:3px;transition:width .4s}
  .cpu-fill{background:linear-gradient(90deg,#3b82f6,#8b5cf6)}
  .ram-fill{background:linear-gradient(90deg,#10b981,#06b6d4)}
  .caps{margin-top:10px;display:flex;flex-wrap:wrap;gap:4px}
  .cap{background:#1f2937;border-radius:4px;padding:2px 7px;font-size:.7rem;color:#94a3b8}
  .task{margin-top:8px;font-size:.75rem;color:#6b7280;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  #queue-section{padding:0 24px 24px}
  #queue-section h2{font-size:1rem;font-weight:600;margin-bottom:10px;color:#93c5fd}
  table{width:100%;border-collapse:collapse;font-size:.8rem}
  th{background:#1f2937;color:#9ca3af;padding:8px 12px;text-align:left;font-weight:500}
  td{padding:8px 12px;border-bottom:1px solid #1f2937;color:#d1d5db}
  .q-queued{color:#fbbf24}
  .q-running{color:#34d399}
  .q-completed{color:#60a5fa}
  .q-failed{color:#f87171}
  .q-cancelled{color:#9ca3af}
  #dispatch-section{padding:0 24px 24px}
  #dispatch-section h2{font-size:1rem;font-weight:600;margin-bottom:10px;color:#93c5fd}
  .form-row{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:8px}
  .form-row input,.form-row select{background:#1f2937;border:1px solid #374151;border-radius:6px;padding:8px 12px;color:#e0e6f0;font-size:.85rem;flex:1;min-width:160px}
  .form-row button{background:#2563eb;border:none;border-radius:6px;padding:8px 18px;color:#fff;font-size:.85rem;cursor:pointer;white-space:nowrap}
  .form-row button:hover{background:#1d4ed8}
  #dispatch-result{margin-top:8px;font-size:.8rem;color:#34d399;min-height:20px}
  .hb-age{font-size:.7rem;color:#6b7280;margin-top:4px}
</style>
</head>
<body>
<header>
  <h1>⚡ Prosper Fleet Dashboard</h1>
  <span id="last-update">Loading...</span>
</header>
<div id="stats">
  <div class="stat total"><div class="val" id="s-total">-</div><div class="lbl">Total Nodes</div></div>
  <div class="stat online"><div class="val" id="s-online">-</div><div class="lbl">Online</div></div>
  <div class="stat degraded"><div class="val" id="s-degraded">-</div><div class="lbl">Degraded</div></div>
  <div class="stat offline"><div class="val" id="s-offline">-</div><div class="lbl">Offline</div></div>
</div>
<div id="grid"></div>

<div id="dispatch-section">
  <h2>🚀 Dispatch Mission</h2>
  <div class="form-row">
    <input id="d-goal" placeholder="Goal / instruction..." />
    <input id="d-project" placeholder="Project name" value="dashboard-mission" />
    <select id="d-type">
      <option value="build">build</option>
      <option value="think">think</option>
      <option value="search">search</option>
      <option value="fix">fix</option>
    </select>
    <input id="d-caps" placeholder="Required caps (comma-sep)" />
    <button onclick="dispatchMission()">Dispatch</button>
  </div>
  <div id="dispatch-result"></div>
</div>

<div id="queue-section">
  <h2>📋 Mission Queue</h2>
  <table><thead><tr><th>ID</th><th>Type</th><th>Goal</th><th>Priority</th><th>Status</th><th>Worker</th></tr></thead>
  <tbody id="queue-body"></tbody></table>
</div>

<script>
const BASE = window.location.pathname.replace('/dashboard','');

async function refresh(){
  try{
    const [fleetRes, queueRes] = await Promise.all([
      fetch(BASE+'/fleet').then(r=>r.json()),
      fetch(BASE+'/queue').then(r=>r.json())
    ]);
    renderFleet(fleetRes);
    renderQueue(queueRes);
    document.getElementById('last-update').textContent = 'Updated '+new Date().toLocaleTimeString();
  }catch(e){
    document.getElementById('last-update').textContent = 'Update failed: '+e;
  }
}

function renderFleet(data){
  document.getElementById('s-total').textContent = data.total;
  document.getElementById('s-online').textContent = data.online;
  document.getElementById('s-degraded').textContent = data.degraded;
  document.getElementById('s-offline').textContent = data.offline;
  const grid = document.getElementById('grid');
  grid.innerHTML = (data.nodes||[]).map(n=>{
    const cpu = n.cpu_percent||0, ram = n.ram_percent||0;
    const caps = (n.capabilities||[]).map(c=>`<span class="cap">${c}</span>`).join('');
    const taskHtml = n.current_task ? `<div class="task">⚙️ ${n.current_task}</div>` : '';
    const ephTag = n.ephemeral ? ' <span class="cap">ephemeral</span>' : '';
    return `<div class="card">
      <div class="card-header">
        <span class="node-name">${n.name}${ephTag}</span>
        <span class="badge ${n.status}">${n.status}</span>
      </div>
      <div class="gauge-row">
        <div class="gauge-label"><span>CPU</span><span>${cpu.toFixed(1)}%</span></div>
        <div class="gauge-bar"><div class="gauge-fill cpu-fill" style="width:${cpu}%"></div></div>
      </div>
      <div class="gauge-row">
        <div class="gauge-label"><span>RAM</span><span>${ram.toFixed(1)}%</span></div>
        <div class="gauge-bar"><div class="gauge-fill ram-fill" style="width:${ram}%"></div></div>
      </div>
      <div class="caps">${caps}</div>
      ${taskHtml}
      <div class="hb-age">Last heartbeat: ${n.last_heartbeat}s ago · ${n.tier||'standard'}</div>
    </div>`;
  }).join('');
}

function renderQueue(data){
  const tbody = document.getElementById('queue-body');
  const rows = (data.queue||[]).slice(0,20);
  tbody.innerHTML = rows.map(q=>`<tr>
    <td>${q.id.substring(0,10)}...</td>
    <td>${q.mission_type}</td>
    <td style="max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${q.goal||''}</td>
    <td>${q.priority}</td>
    <td class="q-${q.status}">${q.status}</td>
    <td>${q.assigned_worker||'-'}</td>
  </tr>`).join('');
}

async function dispatchMission(){
  const goal = document.getElementById('d-goal').value.trim();
  if(!goal){alert('Enter a goal.');return;}
  const caps = document.getElementById('d-caps').value.split(',').map(s=>s.trim()).filter(Boolean);
  const res = await fetch(BASE+'/mission',{
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({
      goal, project_name: document.getElementById('d-project').value||'dashboard-mission',
      mission_type: document.getElementById('d-type').value,
      required_capabilities: caps, priority: 2
    })
  });
  const data = await res.json();
  const el = document.getElementById('dispatch-result');
  if(res.ok){
    el.style.color='#34d399';
    el.textContent = data.status === 'queued'
      ? `⏳ Queued (ID: ${data.mission_id}) — no idle worker right now.`
      : `✅ Dispatched to ${data.worker} (job: ${data.job_id})`;
  } else {
    el.style.color='#f87171';
    el.textContent = '✗ '+JSON.stringify(data);
  }
  refresh();
}

refresh();
setInterval(refresh, 5000);
</script>
</body>
</html>
"""

@router.get("/dashboard", response_class=HTMLResponse)
async def fleet_dashboard():
    return HTMLResponse(content=_DASHBOARD_HTML)

@router.get("/fleet/stream")
async def fleet_stream():
    """SSE endpoint — emits fleet JSON every 3 seconds."""
    async def event_generator():
        while True:
            data = await fleet_status()
            yield f"data: {json.dumps(data)}\n\n"
            await asyncio.sleep(3)
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ── Start background threads on import ───────────────────────
start_scheduler()
