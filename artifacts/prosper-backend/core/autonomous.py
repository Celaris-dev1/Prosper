"""
Autonomous Task Runner V28
===========================
V28 additions on top of v4.0:
  - loop_detector: fingerprints each phase attempt; halts task if STUCK
  - cognitive_checkpoint: saves sub-task results for crash resume
  - task_namespace: prefixes all WorkingMemory keys with task:{id}:
  - progress_score: 0-100 stagnation guard (30-min unchanged → STUCK)
  - 'stuck' added to TaskStatus
  - Event bus notifications for task lifecycle
"""
import asyncio
import json
import os
from core.paths import DATA_ROOT
import re
import sqlite3
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from threading import Lock
from typing import Any, Callable, Dict, List, Optional

from core.llm import llm_call
from memory.layer2 import WorkingMemory

# ── V28 imports ───────────────────────────────────────────────────
from core import loop_detector, cognitive_checkpoint
from core.task_namespace import NamespacedMemory
from core.event_bus import publish_sync


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


MAX_DURATION_HOURS    = float(os.getenv("PROSPER_AUTONOMOUS_MAX_HOURS", "4"))
MAX_CONCURRENT_TASKS  = int(os.getenv("PROSPER_AUTONOMOUS_MAX_CONCURRENT", "3"))
MAX_PARALLEL_SUBTASKS = int(os.getenv("PROSPER_AUTONOMOUS_MAX_PARALLEL_SUBTASKS", "4"))
STAGNATION_MINUTES    = float(os.getenv("PROSPER_STAGNATION_MINUTES", "30"))

_DATA_DIR = Path(os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT))
_DATA_DIR.mkdir(parents=True, exist_ok=True)
_DB_PATH  = _DATA_DIR / "autonomous_tasks.db"
_db_lock  = Lock()

_ERROR_PATTERNS = re.compile(
    r"(error|exception|failed|fatal|traceback|syntaxerror|typeerror|valueerror)",
    re.IGNORECASE,
)


@contextmanager
def _db():
    with _db_lock:
        conn = sqlite3.connect(str(_DB_PATH), timeout=10, check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.row_factory = sqlite3.Row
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
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            goal TEXT,
            constraints TEXT DEFAULT '[]',
            status TEXT DEFAULT 'pending',
            priority INTEGER DEFAULT 2,
            created_at TEXT,
            started_at TEXT,
            completed_at TEXT,
            duration_hours REAL DEFAULT 24.0,
            current_phase INTEGER DEFAULT 0,
            max_phases INTEGER DEFAULT 10,
            retry_count INTEGER DEFAULT 0,
            max_retries INTEGER DEFAULT 5,
            error_log TEXT DEFAULT '[]',
            checkpoints TEXT DEFAULT '[]',
            context TEXT DEFAULT '{}',
            cancel_requested INTEGER DEFAULT 0,
            progress_score REAL DEFAULT 0,
            last_progress_ts REAL DEFAULT 0
        );
        """)


_init_db()


class TaskStatus(Enum):
    PENDING    = "pending"
    RUNNING    = "running"
    CHECKPOINT = "checkpoint"
    COMPLETED  = "completed"
    FAILED     = "failed"
    RETRYING   = "retrying"
    CANCELLED  = "cancelled"
    STUCK      = "stuck"       # V28


class TaskPriority(Enum):
    LOW      = 1
    NORMAL   = 2
    HIGH     = 3
    CRITICAL = 4


@dataclass
class Task:
    id: str
    goal: str
    constraints: List[str]       = field(default_factory=list)
    status: TaskStatus           = TaskStatus.PENDING
    priority: TaskPriority       = TaskPriority.NORMAL
    created_at: str              = field(default_factory=_utcnow_iso)
    started_at: Optional[str]    = None
    completed_at: Optional[str]  = None
    checkpoints: List[Dict]      = field(default_factory=list)
    current_phase: int           = 0
    max_phases: int              = 10
    retry_count: int             = 0
    max_retries: int             = 5
    error_log: List[str]         = field(default_factory=list)
    context: Dict[str, Any]      = field(default_factory=dict)
    duration_hours: float        = 24.0
    cancel_requested: bool       = False
    progress_score: float        = 0.0     # V28
    last_progress_ts: float      = 0.0     # V28


def _task_to_dict(task: Task) -> Dict:
    return {
        "id":                task.id,
        "goal":              task.goal,
        "constraints":       task.constraints,
        "status":            task.status.value,
        "priority":          task.priority.value,
        "created_at":        task.created_at,
        "started_at":        task.started_at,
        "completed_at":      task.completed_at,
        "duration_hours":    task.duration_hours,
        "checkpoints":       task.checkpoints,
        "current_phase":     task.current_phase,
        "max_phases":        task.max_phases,
        "retry_count":       task.retry_count,
        "max_retries":       task.max_retries,
        "error_log":         task.error_log,
        "context":           task.context,
        "cancel_requested":  task.cancel_requested,
        "progress_score":    task.progress_score,
    }


def _task_from_row(row: sqlite3.Row) -> Task:
    return Task(
        id=row["id"],
        goal=row["goal"],
        constraints=json.loads(row["constraints"] or "[]"),
        status=TaskStatus(row["status"]),
        priority=TaskPriority(row["priority"]),
        created_at=row["created_at"],
        started_at=row["started_at"],
        completed_at=row["completed_at"],
        checkpoints=json.loads(row["checkpoints"] or "[]"),
        current_phase=row["current_phase"],
        max_phases=row["max_phases"],
        retry_count=row["retry_count"],
        max_retries=row["max_retries"],
        error_log=json.loads(row["error_log"] or "[]"),
        context=json.loads(row["context"] or "{}"),
        duration_hours=row["duration_hours"],
        cancel_requested=bool(row["cancel_requested"]),
        progress_score=float(row["progress_score"] or 0),
    )


def _save_task_db(task: Task) -> None:
    d = _task_to_dict(task)
    with _db() as c:
        c.execute(
            """INSERT OR REPLACE INTO tasks
               (id, goal, constraints, status, priority, created_at, started_at,
                completed_at, duration_hours, current_phase, max_phases,
                retry_count, max_retries, error_log, checkpoints, context,
                cancel_requested, progress_score, last_progress_ts)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                d["id"], d["goal"],
                json.dumps(d["constraints"]),
                d["status"], d["priority"],
                d["created_at"], d["started_at"], d["completed_at"],
                d["duration_hours"],
                d["current_phase"], d["max_phases"],
                d["retry_count"], d["max_retries"],
                json.dumps(d["error_log"]),
                json.dumps(d["checkpoints"]),
                json.dumps(d["context"], default=str),
                int(d["cancel_requested"]),
                d["progress_score"],
                task.last_progress_ts,
            ),
        )


# ── Prompts ───────────────────────────────────────────────────────

_PHASE_PLANNER_SYSTEM = """You are Prosper's autonomous task planner.
Break down the current phase into parallel sub-tasks.
Output JSON with this schema:
{
  "phase_summary": "...",
  "sub_tasks": [
    {"id": "st0", "description": "...", "action": "research|code|plan|general", "depends_on": []}
  ]
}
Keep sub-tasks independent when possible. Maximum 4 sub-tasks per phase."""


class AutonomousRunner:
    def __init__(self, working: WorkingMemory):
        self.working         = working
        self._running_tasks: Dict[str, Task] = {}
        self._task_futures:  Dict[str, asyncio.Future] = {}
        self._shutdown       = False
        self._semaphore      = asyncio.Semaphore(MAX_CONCURRENT_TASKS)

    async def start_task(
        self,
        goal: str,
        constraints: Optional[List[str]] = None,
        priority: int = 2,
        max_phases: int = 10,
        max_retries: int = 5,
        duration_hours: float = 24.0,
        progress_callback: Optional[Callable] = None,
    ) -> str:
        task = Task(
            id=uuid.uuid4().hex[:16],
            goal=goal,
            constraints=constraints or [],
            priority=TaskPriority(priority),
            max_phases=max_phases,
            max_retries=max_retries,
            duration_hours=duration_hours,
        )
        self._running_tasks[task.id] = task
        _save_task_db(task)
        publish_sync("task.started", task_id=task.id, goal=goal[:80])

        fut = asyncio.ensure_future(
            self._run_task(task, progress_callback=progress_callback)
        )
        self._task_futures[task.id] = fut
        return task.id

    async def cancel_task(self, task_id: str) -> bool:
        task = self._running_tasks.get(task_id)
        if task:
            task.cancel_requested = True
        fut = self._task_futures.get(task_id)
        if fut and not fut.done():
            fut.cancel()
            return True
        return False


    async def get_task_status(self, task_id: str) -> Optional[Dict]:
        """Get status of a specific task by ID."""
        task = self._running_tasks.get(task_id)
        if task:
            return _task_to_dict(task)
        return None
    async def _run_task(self, task: Task, progress_callback=None) -> None:
        async with self._semaphore:
            task.status     = TaskStatus.RUNNING
            task.started_at = _utcnow_iso()
            task.last_progress_ts = time.time()
            await self._save_task(task)

            # V28: Namespaced working memory for this task
            ns_working = NamespacedMemory(self.working, task.id)

            start_time = datetime.now(timezone.utc)
            max_elapsed = task.duration_hours * 3600

            try:
                while task.current_phase < task.max_phases:
                    if task.cancel_requested:
                        task.status = TaskStatus.CANCELLED
                        break

                    elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()
                    if elapsed > max_elapsed:
                        task.error_log.append(f"Time limit exceeded after {elapsed:.0f}s")
                        task.status = TaskStatus.FAILED
                        break

                    # V28: Stagnation check
                    stagnation_s = STAGNATION_MINUTES * 60
                    if (task.last_progress_ts > 0 and
                            time.time() - task.last_progress_ts > stagnation_s and
                            task.current_phase > 0):
                        task.status = TaskStatus.STUCK
                        task.error_log.append(
                            f"Stagnation detected: no progress for {STAGNATION_MINUTES} minutes"
                        )
                        publish_sync("task.stuck", task_id=task.id, phase=task.current_phase,
                                     reason="stagnation")
                        break

                    # V28: Loop detection
                    phase_goals = [f"phase_{task.current_phase}"]
                    if loop_detector.check_and_record(task.id, task.current_phase, phase_goals):
                        task.status = TaskStatus.STUCK
                        task.error_log.append(
                            f"Loop detected: phase {task.current_phase} repeated too many times"
                        )
                        publish_sync("task.stuck", task_id=task.id, phase=task.current_phase,
                                     reason="loop_detected")
                        break

                    # Plan this phase
                    phase_plan = await self._plan_phase(task, ns_working)
                    sub_tasks, summary = self._parse_sub_tasks_structured(phase_plan)

                    # V28: Resume from cognitive checkpoint if available
                    completed_checkpoints = cognitive_checkpoint.load(task.id, task.current_phase)
                    resume_from = cognitive_checkpoint.last_completed_subtask(
                        task.id, task.current_phase
                    ) + 1

                    phase_results = {}
                    # Apply already-completed sub-tasks from checkpoint
                    for st_idx, st_result in completed_checkpoints.items():
                        phase_results[st_idx] = st_result

                    # Execute remaining sub-tasks
                    pending_subtasks = [
                        (i, st) for i, st in enumerate(sub_tasks) if i >= resume_from
                    ]

                    for i, sub_task in pending_subtasks:
                        if task.cancel_requested:
                            break
                        try:
                            result = await self._execute_sub_task(sub_task, task, ns_working)
                        except Exception as e:
                            result = {"type": "error", "result": str(e)}

                        phase_results[i] = result
                        # V28: Save cognitive checkpoint
                        cognitive_checkpoint.save(
                            task.id, task.current_phase, i,
                            sub_task.get("description", ""), result
                        )

                        # Update progress
                        completed_in_phase = len(phase_results)
                        new_score = min(
                            100.0,
                            ((task.current_phase + completed_in_phase / max(1, len(sub_tasks)))
                             / task.max_phases) * 100
                        )
                        if new_score > task.progress_score:
                            task.progress_score  = new_score
                            task.last_progress_ts = time.time()

                    if task.cancel_requested:
                        task.status = TaskStatus.CANCELLED
                        break

                    # Validate phase results
                    valid_results = {
                        k: v for k, v in phase_results.items()
                        if await self._validate_result(v, sub_tasks[k] if k < len(sub_tasks) else {})
                    }

                    if not valid_results and len(phase_results) > 0:
                        task.retry_count += 1
                        task.error_log.append(f"Phase {task.current_phase}: all results invalid")
                        if task.retry_count > task.max_retries:
                            task.status = TaskStatus.FAILED
                            break
                        task.status = TaskStatus.RETRYING
                        await self._self_correct(task)
                        await asyncio.sleep(2 ** min(task.retry_count, 4))
                        continue

                    # Record phase checkpoint
                    checkpoint = {
                        "phase":   task.current_phase,
                        "summary": summary or f"Phase {task.current_phase} completed",
                        "results": {str(k): str(v)[:200] for k, v in valid_results.items()},
                        "ts":      _utcnow_iso(),
                    }
                    task.checkpoints.append(checkpoint)
                    task.context[f"phase_{task.current_phase}"] = checkpoint

                    # Clear cognitive checkpoint for completed phase
                    cognitive_checkpoint.clear_phase(task.id, task.current_phase)

                    task.current_phase += 1
                    task.retry_count    = 0
                    task.status         = TaskStatus.CHECKPOINT
                    await self._save_task(task)

                    if progress_callback:
                        try:
                            await progress_callback(task)
                        except Exception:
                            pass

                    # Goal completion check
                    if task.current_phase >= task.max_phases or await self._is_goal_complete(task):
                        task.status       = TaskStatus.COMPLETED
                        task.completed_at = _utcnow_iso()
                        break

                if task.status == TaskStatus.RUNNING:
                    task.status = TaskStatus.COMPLETED
                    task.completed_at = _utcnow_iso()

            except asyncio.CancelledError:
                task.status = TaskStatus.CANCELLED
            except Exception as e:
                task.status = TaskStatus.FAILED
                task.error_log.append(f"Unhandled: {e}")
            finally:
                # Clean up loop detector fingerprints
                loop_detector.clear_for_task(task.id)
                # Clean cognitive checkpoints for completed tasks
                if task.status == TaskStatus.COMPLETED:
                    cognitive_checkpoint.clear_task(task.id)
                # Clean namespaced memory
                try:
                    await ns_working.clear_namespace()
                except Exception:
                    pass

                await self._save_task(task)
                self._running_tasks.pop(task.id, None)

                status_ev = {
                    TaskStatus.COMPLETED: "task.completed",
                    TaskStatus.FAILED:    "task.failed",
                    TaskStatus.STUCK:     "task.stuck",
                    TaskStatus.CANCELLED: "task.cancelled",
                }.get(task.status, "task.ended")
                publish_sync(status_ev, task_id=task.id, goal=task.goal[:80],
                             phases=task.current_phase)

    async def _plan_phase(self, task: Task, ns_working) -> str:
        context_summary = "\n".join(
            f"Phase {cp['phase']}: {cp['summary']}"
            for cp in task.checkpoints[-3:]
        )
        correction = task.context.get("correction", "")
        prompt = f"""Task: {task.goal}
Constraints: {', '.join(task.constraints) or 'none'}
Current phase: {task.current_phase}/{task.max_phases}
Previous phases:\n{context_summary or '(none)'}
{f'Self-correction note: {correction}' if correction else ''}

Plan the next phase as a set of parallel sub-tasks."""
        return await llm_call(prompt, system=_PHASE_PLANNER_SYSTEM, mode="plan",
                               json_mode=True, trace_id=task.id)

    async def _execute_sub_task(self, sub_task: Dict, task: Task, ns_working) -> Dict:
        action      = sub_task.get("action", "general")
        description = sub_task.get("description", "")

        if action in ("code", "implement", "build", "create"):
            context_str = json.dumps(task.context, default=str)[:1000]
            prompt = f"Implement: {description}\n\nContext:\n{context_str}"
            result = await llm_call(prompt, mode="code", trace_id=task.id)
            return {"type": "code", "result": result}

        if action in ("search", "research", "learn", "investigate"):
            result = await llm_call(
                f"Research and gather information about: {description}",
                system="You are a research assistant. Provide detailed, accurate information.",
                mode="research", trace_id=task.id,
            )
            return {"type": "research", "result": result}

        if action in ("plan", "design", "architect"):
            result = await llm_call(
                f"Create a detailed plan for: {description}",
                system="You are a strategic planner. Break down the goal into clear steps.",
                mode="plan", trace_id=task.id,
            )
            return {"type": "plan", "result": result}

        result = await llm_call(description, mode="default", trace_id=task.id)
        return {"type": "general", "result": result}

    def _parse_sub_tasks_structured(self, plan_text: str) -> tuple[List[Dict], str]:
        json_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", plan_text, re.DOTALL)
        raw_json   = json_match.group(1) if json_match else plan_text.strip()
        if not json_match:
            obj_match = re.search(r"\{.*\}", plan_text, re.DOTALL)
            if obj_match:
                raw_json = obj_match.group(0)
        try:
            data        = json.loads(raw_json)
            sub_tasks   = data.get("sub_tasks", [])
            phase_summary = data.get("phase_summary", "")
            cleaned = []
            for i, st in enumerate(sub_tasks[:MAX_PARALLEL_SUBTASKS]):
                cleaned.append({
                    "id": st.get("id", f"st{i}"),
                    "description": st.get("description", ""),
                    "action": st.get("action", "general"),
                    "depends_on": st.get("depends_on", []),
                })
            return cleaned, phase_summary
        except (json.JSONDecodeError, ValueError):
            pass
        # Bullet fallback
        sub_tasks = []
        for line in plan_text.split("\n"):
            line = line.strip()
            if not line:
                continue
            if line.startswith(("-", "*", "•")) or re.match(r"^\d+[\.\)]", line):
                task_text = re.sub(r"^[-*•\d\.\)]+\s*", "", line).strip()
                if task_text:
                    action = "general"
                    tl = task_text.lower()
                    if any(kw in tl for kw in ("research", "search", "find", "learn")):
                        action = "research"
                    elif any(kw in tl for kw in ("code", "write", "implement", "build", "create")):
                        action = "code"
                    elif any(kw in tl for kw in ("plan", "design", "architect")):
                        action = "plan"
                    sub_tasks.append({
                        "id":         f"st{len(sub_tasks)}",
                        "description": task_text,
                        "action":      action,
                        "depends_on":  [],
                    })
        if not sub_tasks:
            sub_tasks = [{"id": "st0", "description": plan_text, "action": "general", "depends_on": []}]
        return sub_tasks[:MAX_PARALLEL_SUBTASKS], ""

    async def _validate_result(self, result: Dict, sub_task: Dict) -> bool:
        if not result:
            return False
        result_text = str(result.get("result", ""))
        if not result_text or len(result_text) < 10:
            return False
        if _ERROR_PATTERNS.search(result_text):
            return False
        return True

    async def _is_goal_complete(self, task: Task) -> bool:
        if len(task.checkpoints) < 2:
            return False
        recent = "\n".join(cp["summary"] for cp in task.checkpoints[-3:])
        verdict = await llm_call(
            f"GOAL: {task.goal}\n\nRECENT PROGRESS:\n{recent}\n\n"
            "Has the goal been achieved? Reply with ONLY 'YES' or 'NO'.",
            mode="plan",
        )
        return "YES" in verdict.upper()

    async def _self_correct(self, task: Task) -> None:
        error_summary = "\n".join(task.error_log[-8:])
        correction = await llm_call(
            f"Task failed. Goal: {task.goal}\nErrors:\n{error_summary}\n\n"
            "Provide a recovery plan.",
            system="You are Prosper's self-correction engine.",
            mode="plan",
        )
        task.context["correction"] = correction
        if task.retry_count >= 3 and task.current_phase > 0:
            task.current_phase -= 1

    async def _save_task(self, task: Task) -> None:
        _save_task_db(task)
        try:
            await self.working.set_task(task.id, _task_to_dict(task))
        except Exception:
            pass

    async def get_task_status(self, task_id: str) -> Optional[Dict]:
        task = self._running_tasks.get(task_id)
        if task:
            return {
                "id":              task.id,
                "goal":            task.goal,
                "status":          task.status.value,
                "progress":        f"{task.current_phase}/{task.max_phases}",
                "progress_score":  round(task.progress_score, 1),
                "checkpoints":     len(task.checkpoints),
                "elapsed_hours":   self._calculate_elapsed(task),
                "error_count":     len(task.error_log),
                "last_checkpoint": task.checkpoints[-1] if task.checkpoints else None,
            }
        with _db() as c:
            row = c.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        if row:
            return {
                "id":          task_id,
                "goal":        row["goal"],
                "status":      row["status"],
                "progress":    f"{row['current_phase']}/{row['max_phases']}",
                "progress_score": float(row["progress_score"] or 0),
                "checkpoints": len(json.loads(row["checkpoints"] or "[]")),
                "error_count": len(json.loads(row["error_log"] or "[]")),
            }
        return None

    def _calculate_elapsed(self, task: Task) -> float:
        if not task.started_at:
            return 0.0
        start = datetime.fromisoformat(task.started_at)
        return (datetime.now(timezone.utc) - start).total_seconds() / 3600

    async def list_tasks(self, status: Optional[TaskStatus] = None) -> List[Dict]:
        results = []
        for task in self._running_tasks.values():
            if status is None or task.status == status:
                results.append({
                    "id":            task.id,
                    "goal":          (task.goal[:50] + "...") if len(task.goal) > 50 else task.goal,
                    "status":        task.status.value,
                    "progress":      f"{task.current_phase}/{task.max_phases}",
                    "progress_score": round(task.progress_score, 1),
                    "source":        "memory",
                })
        with _db() as c:
            filter_sql = f"AND status='{status.value}'" if status else ""
            rows = c.execute(
                f"SELECT * FROM tasks WHERE id NOT IN ({','.join(['?']*len(self._running_tasks)) or 'NULL'}) "
                f"{filter_sql} ORDER BY created_at DESC LIMIT 50",
                list(self._running_tasks.keys()),
            ).fetchall()
        for row in rows:
            results.append({
                "id":            row["id"],
                "goal":          (row["goal"][:50] + "...") if len(row["goal"]) > 50 else row["goal"],
                "status":        row["status"],
                "progress":      f"{row['current_phase']}/{row['max_phases']}",
                "progress_score": float(row["progress_score"] or 0),
                "source":        "db",
            })
        return results

    async def shutdown(self) -> None:
        self._shutdown = True
        for fut in self._task_futures.values():
            if not fut.done():
                fut.cancel()
        self._task_futures.clear()
