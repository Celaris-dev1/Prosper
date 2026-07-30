"""
Celery Async Task Queue Configuration
Handles long-running operations in background without blocking API.
"""

import os
import logging
from typing import Optional

try:
    from celery import Celery, Task
    from celery.result import AsyncResult
    HAS_CELERY = True
except ImportError:
    HAS_CELERY = False

logger = logging.getLogger(__name__)

BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")
TASK_TIMEOUT = int(os.getenv("CELERY_TASK_TIMEOUT", "3600"))  # 1 hour
TASK_SOFT_TIMEOUT = int(os.getenv("CELERY_SOFT_TIMEOUT", "3300"))  # 55 minutes


def get_celery_app() -> Optional[Celery]:
    """Get or create Celery application."""
    if not HAS_CELERY:
        logger.warning("Celery not installed. Background tasks disabled.")
        return None

    app = Celery("prosper")

    # Configuration
    app.conf.update(
        broker_url=BROKER_URL,
        result_backend=RESULT_BACKEND,
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone="UTC",
        enable_utc=True,
        # Task execution settings
        task_track_started=True,
        task_time_limit=TASK_TIMEOUT,
        task_soft_time_limit=TASK_SOFT_TIMEOUT,
        # Worker settings
        worker_prefetch_multiplier=4,
        worker_max_tasks_per_child=1000,
        # Retry settings
        task_autoretry_for=(Exception,),
        task_max_retries=3,
        task_default_retry_delay=60,
    )

    logger.info("✅ Celery initialized")
    return app


celery_app = get_celery_app()


# Task definitions
if HAS_CELERY and celery_app:

    @celery_app.task(bind=True, name="prosper.generate_game")
    def generate_game_task(self, user_id: str, prompt: str, game_id: str):
        """Generate game in background."""
        try:
            logger.info(f"🔄 Starting game generation for user {user_id}, game {game_id}")

            from core.game_architect import GameArchitect
            from core.db_pool import get_db_sync
            from models import Game

            # Simulate long operation (replace with actual generation)
            architect = GameArchitect()
            game_code = architect.design(prompt)

            # Save result to database
            db = get_db_sync()
            game = db.query(Game).get(game_id)
            if game:
                game.code = game_code
                game.status = "completed"
                db.commit()

            logger.info(f"✅ Game generation completed for {game_id}")
            return {"game_id": game_id, "status": "completed"}

        except Exception as e:
            logger.error(f"❌ Game generation failed: {e}")
            self.retry(exc=e)

    @celery_app.task(bind=True, name="prosper.verify_code")
    def verify_code_task(self, code: str, language: str, verification_id: str):
        """Verify code in background."""
        try:
            logger.info(f"🔄 Starting code verification for {verification_id}")

            from core.verifier import Verifier
            from core.db_pool import get_db_sync
            from models import Verification

            verifier = Verifier()
            result = verifier.verify(code, language)

            # Save result
            db = get_db_sync()
            verification = db.query(Verification).get(verification_id)
            if verification:
                verification.result = result
                verification.status = "completed"
                db.commit()

            logger.info(f"✅ Code verification completed for {verification_id}")
            return {"verification_id": verification_id, "status": "completed"}

        except Exception as e:
            logger.error(f"❌ Code verification failed: {e}")
            self.retry(exc=e)

    @celery_app.task(bind=True, name="prosper.learn_from_failure")
    def learn_from_failure_task(self, failure_data: dict):
        """Learn from failures in background."""
        try:
            logger.info(f"🔄 Learning from failure: {failure_data.get('id')}")

            from core.learning import LearningEngine

            engine = LearningEngine()
            # Simulate learning (replace with actual /learn logic)
            result = engine.learn_from_failure(failure_data)

            logger.info(f"✅ Learning completed")
            return result

        except Exception as e:
            logger.error(f"❌ Learning failed: {e}")
            self.retry(exc=e)


def queue_task(task_name: str, *args, **kwargs) -> Optional[str]:
    """Queue a background task."""
    if not celery_app:
        logger.warning("Celery not available, task not queued")
        return None

    try:
        task = celery_app.send_task(task_name, args=args, kwargs=kwargs)
        logger.info(f"✓ Task queued: {task_name} (id: {task.id})")
        return task.id
    except Exception as e:
        logger.error(f"Failed to queue task {task_name}: {e}")
        return None


def get_task_status(task_id: str) -> Optional[dict]:
    """Get status of a queued task."""
    if not celery_app or not HAS_CELERY:
        return None

    try:
        result = AsyncResult(task_id, app=celery_app)
        return {
            "id": task_id,
            "status": result.status,
            "result": result.result if result.ready() else None,
            "ready": result.ready(),
            "successful": result.successful() if result.ready() else None,
        }
    except Exception as e:
        logger.error(f"Failed to get task status: {e}")
        return None


__all__ = [
    "celery_app",
    "get_celery_app",
    "queue_task",
    "get_task_status",
    "generate_game_task",
    "verify_code_task",
    "learn_from_failure_task",
]
