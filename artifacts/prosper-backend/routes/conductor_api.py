"""
Conductor Job API Endpoints
Handles job submission, polling, and result retrieval
"""
from fastapi import APIRouter, Request, HTTPException, Query
from typing import Optional, List
import uuid
import json
import asyncio
from datetime import datetime

router = APIRouter()

# In-memory job store with concurrency control
_jobs_store = {}
_job_queue = []
_jobs_lock = asyncio.Lock()  # Protect concurrent access


class JobStatus:
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@router.post("/start")
async def start_conductor_job(request: Request, payload: dict):
    """
    Submit a new conductor job
    Returns: {job_id, status, queued_at}
    """
    try:
        # Validate payload isn't too large
        if len(json.dumps(payload)) > 1_000_000:  # 1MB limit
            raise HTTPException(status_code=413, detail="Payload too large (max 1MB)")
        
        job_id = str(uuid.uuid4())
        job = {
            "id": job_id,
            "status": JobStatus.QUEUED,
            "created_at": datetime.utcnow().isoformat(),
            "payload": payload,
            "result": None,
            "error": None,
            "progress": 0
        }
        
        async with _jobs_lock:
            _jobs_store[job_id] = job
            _job_queue.append(job_id)
        
        # Queue into conductor
        try:
            from conductor.queue import BuildQueue
            # Note: BuildQueue expects a plan, store, registry, builder, gate, workspace_root
            # For now, just mark as queued since full integration requires more setup
            # queue = BuildQueue(...)
            # await queue.enqueue(job_id, payload)
            print(f"Job {job_id} queued (BuildQueue integration TODO)")
        except Exception as e:
            async with _jobs_lock:
                job["error"] = f"Job submission failed: {str(e)}"  # More details for debugging
                job["status"] = JobStatus.FAILED
        
        return {
            "job_id": job_id,
            "status": job["status"],
            "queued_at": job["created_at"]
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{job_id}")
async def get_conductor_job_status(job_id: str):
    """
    Poll job status
    Returns: {job_id, status, progress, created_at}
    """
    async with _jobs_lock:
        if job_id not in _jobs_store:
            raise HTTPException(status_code=404, detail="Job not found")
        
        job = _jobs_store[job_id]
        return {
            "job_id": job_id,
            "status": job["status"],
            "progress": job["progress"],
            "created_at": job["created_at"]
        }


@router.get("/{job_id}/result")
async def get_conductor_job_result(job_id: str):
    """
    Get final job output (only when status=completed)
    """
    async with _jobs_lock:
        if job_id not in _jobs_store:
            raise HTTPException(status_code=404, detail="Job not found")
        
        job = _jobs_store[job_id]
        
        if job["status"] == JobStatus.FAILED:
            raise HTTPException(status_code=400, detail="Job failed")
        
        if job["status"] != JobStatus.COMPLETED:
            # Return 202 Accepted (proper usage) instead of raising
            return {
                "job_id": job_id,
                "status": "PENDING",
                "message": "Job still processing"
            }
        
        return {
            "job_id": job_id,
            "result": job["result"],
            "completed_at": job.get("completed_at")
        }


@router.get("/jobs")
async def list_conductor_jobs(
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0)
):
    """
    List all jobs with optional filtering
    """
    async with _jobs_lock:
        jobs = list(_jobs_store.values())
        
        if status:
            jobs = [j for j in jobs if j["status"] == status]
        
        total = len(jobs)
        jobs = jobs[offset:offset+limit]
        
        return {
            "total": total,
            "offset": offset,
            "limit": limit,
            "jobs": jobs
        }


@router.post("/queue/cancel/{job_id}")
async def cancel_queued_job(job_id: str):
    """
    Cancel a queued/running job
    """
    async with _jobs_lock:
        if job_id not in _jobs_store:
            raise HTTPException(status_code=404, detail="Job not found")
        
        job = _jobs_store[job_id]
        if job["status"] in [JobStatus.COMPLETED, JobStatus.FAILED]:
            raise HTTPException(status_code=400, detail="Cannot cancel completed job")
        
        job["status"] = JobStatus.CANCELLED
        if job_id in _job_queue:
            _job_queue.remove(job_id)
        
        return {"job_id": job_id, "status": JobStatus.CANCELLED}


@router.get("/queue/stats")
async def get_queue_stats():
    """
    Get queue depth and worker status
    """
    async with _jobs_lock:
        queued = sum(1 for j in _jobs_store.values() if j["status"] == JobStatus.QUEUED)
        running = sum(1 for j in _jobs_store.values() if j["status"] == JobStatus.RUNNING)
        completed = sum(1 for j in _jobs_store.values() if j["status"] == JobStatus.COMPLETED)
        failed = sum(1 for j in _jobs_store.values() if j["status"] == JobStatus.FAILED)
        
        return {
            "queued": queued,
            "running": running,
            "completed": completed,
            "failed": failed,
            "queue_depth": len(_job_queue),
            "total_jobs": len(_jobs_store)
        }
