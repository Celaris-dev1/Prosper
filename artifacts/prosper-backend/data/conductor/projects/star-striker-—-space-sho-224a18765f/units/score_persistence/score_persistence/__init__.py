"""Score Persistence service package.

Exposes the FastAPI router and the ScoreService for external use.
"""

from .api import router
from .services import ScoreService

__all__ = ["router", "ScoreService"]