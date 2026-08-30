import time
import uuid
from typing import Dict, List, Optional

from .models import MatchStatus, MatchStatusResponse, PlayerJoinRequest, PlayerJoinResponse


class Matchmaker:
    def __init__(self, worlds: List[dict], max_queue_size: int = 1000):
        self.worlds = worlds  # list of dicts with id, capacity, region
        self.requests: Dict[str, dict] = {}  # request_id -> request data
        self.queue: List[str] = []  # pending request IDs in FIFO order
        self.max_queue_size = max_queue_size

    def request_join(self, req: PlayerJoinRequest) -> PlayerJoinResponse:
        if len(self.queue) >= self.max_queue_size:
            return PlayerJoinResponse(
                request_id="",
                status=MatchStatus.CANCELLED,
                message="Queue is full",
            )

        request_id = uuid.uuid4().hex
        world_id = self._find_world(req)

        if world_id:
            status = MatchStatus.MATCHED
            message = "Matched to world"
        else:
            status = MatchStatus.PENDING
            message = "Queued for matchmaking"
            self.queue.append(request_id)

        self.requests[request_id] = {
            "player_id": req.player_id,
            "status": status,
            "world_id": world_id,
            "created_at": time.time(),
            "preferred_world_id": req.preferred_world_id,
            "region": req.region,
        }

        return PlayerJoinResponse(
            request_id=request_id,
            status=status,
            world_id=world_id,
            message=message,
        )

    def get_status(self, request_id: str) -> Optional[MatchStatusResponse]:
        if request_id not in self.requests:
            return None

        req = self.requests[request_id]
        position = None
        if req["status"] == MatchStatus.PENDING:
            position = self.queue.index(request_id) + 1

        return MatchStatusResponse(
            request_id=request_id,
            status=req["status"],
            world_id=req["world_id"],
            position_in_queue=position,
        )

    def cancel_request(self, request_id: str) -> bool:
        if request_id not in self.requests:
            return False

        req = self.requests[request_id]
        if req["status"] == MatchStatus.PENDING:
            self.queue.remove(request_id)

        req["status"] = MatchStatus.CANCELLED
        return True

    def _find_world(self, req: PlayerJoinRequest) -> Optional[str]:
        for world in self.worlds:
            if world["capacity"] <= 0:
                continue
            if req.preferred_world_id and world["id"] != req.preferred_world_id:
                continue
            if req.region and world.get("region") != req.region:
                continue
            world["capacity"] -= 1
            return world["id"]
        return None