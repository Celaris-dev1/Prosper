import threading
from datetime import datetime, timezone
from typing import Optional
from .models import PauseStatus

class PauseService:
    def __init__(self):
        self._store = {}
        self._lock = threading.Lock()

    def set_pause(self, game_id: str, paused: bool) -> PauseStatus:
        with self._lock:
            status = PauseStatus(
                game_id=game_id,
                paused=paused,
                updated_at=datetime.now(timezone.utc)
            )
            self._store[game_id] = status
            return status

    def get_pause(self, game_id: str) -> Optional[PauseStatus]:
        with self._lock:
            return self._store.get(game_id)

    def clear_pause(self, game_id: str) -> bool:
        with self._lock:
            if game_id in self._store:
                del self._store[game_id]
                return True
            return False