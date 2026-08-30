from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Dict, List, Optional

from .models import (
    Faction,
    MatchRequest,
    MatchResult,
    MatchStatus,
    Player,
    World,
)


class MatchmakingService:
    """
    Core matchmaking logic. Thread-safe.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._requests: Dict[str, MatchRequest] = {}
        self._worlds: Dict[str, World] = {}
        self._pending_queue: deque = deque()
        self._rate_limits: Dict[str, deque] = defaultdict(deque)
        self._rate_limit_window = 60.0  # seconds
        self._rate_limit_max = 10  # requests per window

    # ---------- World management ----------
    def register_world(self, world: World) -> None:
        with self._lock:
            if world.world_id in self._worlds:
                raise ValueError(f"world {world.world_id} already exists")
            self._worlds[world.world_id] = world

    def unregister_world(self, world_id: str) -> None:
        with self._lock:
            self._worlds.pop(world_id, None)

    # ---------- Matchmaking ----------
    def enqueue(self, player: Player, criteria: Optional[Dict] = None) -> MatchRequest:
        """
        Add a player to the matchmaking queue.
        Returns a MatchRequest with a request_id.
        """
        with self._lock:
            req = MatchRequest(player=player, criteria=criteria or {})
            self._requests[req.request_id] = req
            self._pending_queue.append(req.request_id)
            return req

    def cancel(self, request_id: str) -> bool:
        with self._lock:
            req = self._requests.get(request_id)
            if not req or req.status != MatchStatus.PENDING:
                return False
            req.status = MatchStatus.CANCELLED
            # Remove from queue (lazy removal)
            return True

    def get_status(self, request_id: str) -> Optional[MatchResult]:
        with self._lock:
            req = self._requests.get(request_id)
            if not req:
                return None
            return MatchResult(
                request_id=req.request_id,
                status=req.status,
                world_id=req.world_id,
            )

    def match(self) -> List[MatchResult]:
        """
        Process pending requests and assign worlds.
        Returns results for all processed requests.
        """
        results: List[MatchResult] = []
        with self._lock:
            # Process up to N requests per call (avoid blocking)
            processed = 0
            while self._pending_queue and processed < 10:
                request_id = self._pending_queue.popleft()
                req = self._requests.get(request_id)
                if not req or req.status != MatchStatus.PENDING:
                    continue  # stale entry
                result = self._try_match(req)
                results.append(result)
                processed += 1
        return results

    def _try_match(self, req: MatchRequest) -> MatchResult:
        # Find a suitable world
        for world in self._worlds.values():
            if world.region != req.player.region:
                continue
            if not world.can_accept(req.player):
                continue
            # Check criteria (simple: faction preference)
            faction_pref = req.criteria.get("faction")
            if faction_pref and world.faction and world.faction != faction_pref:
                continue
            # Assign
            world.current_players += 1
            req.status = MatchStatus.MATCHED
            req.world_id = world.world_id
            return MatchResult(
                request_id=req.request_id,
                status=MatchStatus.MATCHED,
                world_id=world.world_id,
                message=f"Matched to world {world.name}",
            )
        # No world found
        req.status = MatchStatus.FAILED
        return MatchResult(
            request_id=req.request_id,
            status=MatchStatus.FAILED,
            message="No suitable world available",
        )

    # ---------- Rate limiting ----------
    def check_rate_limit(self, client_ip: str) -> bool:
        """
        Returns True if the request is allowed, False if rate limited.
        """
        now = time.time()
        with self._lock:
            timestamps = self._rate_limits[client_ip]
            # Remove old timestamps
            while timestamps and timestamps[0] < now - self._rate_limit_window:
                timestamps.popleft()
            if len(timestamps) >= self._rate_limit_max:
                return False
            timestamps.append(now)
            return True


# ---------------------------------------------------------------------------
# Flask application wrapper (optional, for HTTP exposure)
# ---------------------------------------------------------------------------
def create_app(service: Optional[MatchmakingService] = None) -> "Flask":
    """
    Create a Flask app exposing the matchmaking service via REST.
    Requires Flask to be installed.
    """
    from flask import Flask, jsonify, request

    app = Flask(__name__)
    svc = service or MatchmakingService()

    @app.before_request
    def enforce_rate_limit():
        client_ip = request.remote_addr or "unknown"
        if not svc.check_rate_limit(client_ip):
            return jsonify({"error": "rate limit exceeded"}), 429

    @app.post("/matchmaking/request")
    def create_request():
        data = request.get_json(silent=True) or {}
        try:
            player = Player(
                player_id=data["player_id"],
                name=data["name"],
                faction=data["faction"],
                level=data["level"],
                region=data.get("region", "us-east"),
            )
            criteria = data.get("criteria", {})
            req = svc.enqueue(player, criteria)
            return jsonify({"request_id": req.request_id, "status": req.status.value}), 201
        except (KeyError, ValueError, TypeError) as e:
            return jsonify({"error": str(e)}), 400

    @app.delete("/matchmaking/request/<request_id>")
    def cancel_request(request_id: str):
        if svc.cancel(request_id):
            return jsonify({"status": "cancelled"}), 200
        return jsonify({"error": "request not found or not pending"}), 404

    @app.get("/matchmaking/status/<request_id>")
    def get_status(request_id: str):
        result = svc.get_status(request_id)
        if not result:
            return jsonify({"error": "request not found"}), 404
        return jsonify(result.__dict__), 200

    @app.post("/matchmaking/match")
    def trigger_match():
        results = svc.match()
        return jsonify([r.__dict__ for r in results]), 200

    return app