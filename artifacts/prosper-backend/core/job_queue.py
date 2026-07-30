"""
Async Job Queue System — Prosper 4.0
======================================
Decouples job submission from execution using an async queue.
Supports:
  - Background workers processing jobs in parallel
  - Job prioritization
  - Automatic retry on failure
  - Progress tracking
  - Job cancellation

Can use in-memory queue (dev) or Redis (prod).
"""
from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
from uuid import uuid4

logger = logging.getLogger(__name__)


class JobPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class QueuedJob:
    """A job in the queue."""

    job_id: str
    job_type: str  # conductor | game_conductor | build
    priority: JobPriority = JobPriority.NORMAL
    payload: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    retry_count: int = 0
    max_retries: int = 3


class JobQueue:
    """
    In-memory async job queue (suitable for single-instance deployment).
    For multi-instance, use RedisQueue instead.
    """

    def __init__(self):
        self._queue: asyncio.PriorityQueue = asyncio.PriorityQueue()
        self._job_callbacks: Dict[str, asyncio.Event] = {}

    async def enqueue(
        self,
        job_id: str,
        job_type: str,
        payload: Dict[str, Any],
        priority: JobPriority = JobPriority.NORMAL,
    ) -> str:
        """Add a job to the queue."""
        job = QueuedJob(
            job_id=job_id,
            job_type=job_type,
            priority=priority,
            payload=payload,
        )

        # Priority queue uses lower values first
        priority_value = {
            JobPriority.CRITICAL: 0,
            JobPriority.HIGH: 1,
            JobPriority.NORMAL: 2,
            JobPriority.LOW: 3,
        }[priority]

        await self._queue.put((priority_value, job_id, job))
        logger.info(f"✓ Enqueued {job_type} job {job_id} ({priority.value})")
        return job_id

    async def dequeue(self, timeout: float = 1.0) -> Optional[QueuedJob]:
        """Get next job from queue."""
        try:
            _, _, job = await asyncio.wait_for(self._queue.get(), timeout=timeout)
            return job
        except asyncio.TimeoutError:
            return None

    async def wait_for_job(self, job_id: str, timeout: float = 60.0):
        """Wait until job is processed (signaled via callback)."""
        event = asyncio.Event()
        self._job_callbacks[job_id] = event

        try:
            await asyncio.wait_for(event.wait(), timeout=timeout)
        finally:
            self._job_callbacks.pop(job_id, None)

    def signal_job_complete(self, job_id: str):
        """Signal that a job has completed processing."""
        event = self._job_callbacks.get(job_id)
        if event:
            event.set()

    def qsize(self) -> int:
        """Get queue size."""
        return self._queue.qsize()


class JobWorker:
    """
    Background worker that processes jobs from the queue.
    Can run multiple instances for parallel processing.
    """

    def __init__(
        self,
        queue: JobQueue,
        job_handlers: Dict[str, Callable],
        worker_id: str = None,
    ):
        self.queue = queue
        self.job_handlers = job_handlers
        self.worker_id = worker_id or f"worker-{uuid4().hex[:8]}"
        self.running = False
        self.processed_count = 0

    async def start(self):
        """Start processing jobs."""
        self.running = True
        logger.info(f"🚀 Worker {self.worker_id} started")

        try:
            while self.running:
                job = await self.queue.dequeue(timeout=2.0)

                if not job:
                    continue

                logger.info(f"Processing {job.job_type} job {job.job_id}")

                handler = self.job_handlers.get(job.job_type)
                if not handler:
                    logger.error(
                        f"No handler for job type {job.job_type}"
                    )
                    continue

                try:
                    await handler(job)
                    self.processed_count += 1
                    self.queue.signal_job_complete(job.job_id)

                except Exception as e:
                    logger.error(f"Job {job.job_id} failed: {e}")
                    job.retry_count += 1

                    if job.retry_count < job.max_retries:
                        # Re-enqueue for retry
                        priority = (
                            JobPriority.HIGH
                            if job.retry_count >= 2
                            else JobPriority.NORMAL
                        )
                        await self.queue.enqueue(
                            job.job_id,
                            job.job_type,
                            job.payload,
                            priority=priority,
                        )
                        logger.warning(
                            f"Re-enqueued {job.job_id} "
                            f"(retry {job.retry_count}/{job.max_retries})"
                        )
                    else:
                        logger.error(
                            f"Job {job.job_id} failed permanently "
                            f"after {job.max_retries} retries"
                        )

        except asyncio.CancelledError:
            logger.info(f"Worker {self.worker_id} cancelled")
        finally:
            self.running = False
            logger.info(
                f"✓ Worker {self.worker_id} stopped "
                f"(processed {self.processed_count} jobs)"
            )

    async def stop(self):
        """Stop processing jobs."""
        self.running = False


class WorkerPool:
    """Manages multiple workers for parallel job processing."""

    def __init__(
        self,
        queue: JobQueue,
        job_handlers: Dict[str, Callable],
        num_workers: int = 4,
    ):
        self.queue = queue
        self.job_handlers = job_handlers
        self.num_workers = num_workers
        self.workers: List[JobWorker] = []
        self.worker_tasks: List[asyncio.Task] = []

    async def start(self):
        """Start the worker pool."""
        for i in range(self.num_workers):
            worker = JobWorker(
                self.queue,
                self.job_handlers,
                worker_id=f"worker-{i+1}",
            )
            self.workers.append(worker)
            task = asyncio.create_task(worker.start())
            self.worker_tasks.append(task)

        logger.info(f"✓ Worker pool started ({self.num_workers} workers)")

    async def stop(self):
        """Stop all workers."""
        for worker in self.workers:
            await worker.stop()

        # Wait for all tasks to complete
        await asyncio.gather(*self.worker_tasks, return_exceptions=True)
        logger.info("✓ Worker pool stopped")

    def get_stats(self) -> Dict[str, Any]:
        """Get pool statistics."""
        return {
            "num_workers": self.num_workers,
            "active_workers": sum(1 for w in self.workers if w.running),
            "queue_size": self.queue.qsize(),
            "total_processed": sum(w.processed_count for w in self.workers),
        }


# ── Global Queue Instance ──────────────────────────────────────────────────────

_global_queue: Optional[JobQueue] = None
_global_pool: Optional[WorkerPool] = None


def get_job_queue() -> JobQueue:
    """Get or create the global job queue."""
    global _global_queue
    if _global_queue is None:
        _global_queue = JobQueue()
    return _global_queue


async def initialize_worker_pool(
    job_handlers: Dict[str, Callable],
    num_workers: int = 4,
) -> WorkerPool:
    """Initialize and start the worker pool."""
    global _global_pool
    queue = get_job_queue()
    _global_pool = WorkerPool(queue, job_handlers, num_workers)
    await _global_pool.start()
    return _global_pool


async def shutdown_worker_pool():
    """Shutdown the worker pool."""
    global _global_pool
    if _global_pool:
        await _global_pool.stop()
        _global_pool = None
