"""
Commandment 13 - /autonomous
Self-Directed Task Execution Engine.
"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import List, Optional

from core.autonomous import TaskPriority, TaskStatus

router = APIRouter()


class AutonomousTaskRequest(BaseModel):
    goal: str
    constraints: Optional[List[str]] = []
    duration_hours: Optional[float] = 24.0
    priority: Optional[str] = "normal"


@router.post("/task", summary="Submit autonomous task for background execution")
async def submit_autonomous_task(req: AutonomousTaskRequest, request: Request):
    runner = request.app.state.autonomous_runner
    priority_map = {
        "low": TaskPriority.LOW,
        "normal": TaskPriority.NORMAL,
        "high": TaskPriority.HIGH,
        "critical": TaskPriority.CRITICAL,
    }
    task_id = await runner.start_task(
        goal=req.goal,
        constraints=req.constraints,
        duration_hours=req.duration_hours,
        priority=priority_map.get(req.priority, TaskPriority.NORMAL).value,
    )
    return {
        "task_id": task_id,
        "goal": req.goal,
        "duration_hours": req.duration_hours,
        "status": "STARTED",
        "message": f"Task started. Monitor with /autonomous/task/{task_id}",
    }


@router.get("/task/{task_id}", summary="Get status of autonomous task")
async def get_task_status(task_id: str, request: Request):
    runner = request.app.state.autonomous_runner
    status = await runner.get_task_status(task_id)
    if not status:
        raise HTTPException(404, f"Task {task_id} not found")
    return status


@router.get("/tasks", summary="List all autonomous tasks")
async def list_tasks(request: Request, status: Optional[str] = None):
    runner = request.app.state.autonomous_runner
    status_enum = None
    if status:
        try:
            status_enum = TaskStatus(status)
        except ValueError:
            pass
    tasks = await runner.list_tasks(status_enum)
    return {"count": len(tasks), "tasks": tasks}


@router.delete("/task/{task_id}", summary="Cancel an autonomous task")
async def cancel_task(task_id: str, request: Request):
    runner = request.app.state.autonomous_runner
    cancelled = await runner.cancel_task(task_id)
    if not cancelled:
        raise HTTPException(404, f"Task {task_id} not found")
    return {
        "task_id": task_id,
        "status": "CANCELLED",
        "message": "Task cancellation requested; runner will exit at next checkpoint.",
    }


@router.get("/health", summary="Check autonomous runner health")
async def autonomous_health(request: Request):
    runner = request.app.state.autonomous_runner
    return {
        "status": "healthy",
        "running_tasks": len(runner._running_tasks),
        "shutdown_requested": runner._shutdown,
    }
