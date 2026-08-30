"""Core player controller logic."""
import time
from typing import Dict, Optional
from .models import InputData, PlayerState, MovementState, AnimationState


class PlayerController:
    """Handles player movement, input validation, and animation state."""

    def __init__(self, max_players: int = 100):
        self._players: Dict[str, PlayerState] = {}
        self._max_players = max_players

    def register_player(self, player_id: str) -> bool:
        """Register a new player. Returns False if max players reached."""
        if player_id in self._players:
            return False
        if len(self._players) >= self._max_players:
            return False
        self._players[player_id] = PlayerState(player_id=player_id)
        return True

    def unregister_player(self, player_id: str) -> bool:
        """Remove a player. Returns True if removed."""
        return self._players.pop(player_id, None) is not None

    def process_input(self, player_id: str, raw_input: dict) -> Optional[PlayerState]:
        """
        Validate and apply player input.
        Returns updated PlayerState or None if player not found / invalid input.
        """
        player = self._players.get(player_id)
        if not player:
            return None

        # Validate input structure
        try:
            move = raw_input.get("move_vector", (0, 0, 0))
            if not isinstance(move, (list, tuple)) or len(move) != 3:
                raise ValueError("move_vector must be a 3-element list/tuple")
            move = tuple(float(v) for v in move)
            jump = bool(raw_input.get("jump_pressed", False))
            sprint = bool(raw_input.get("sprint_pressed", False))
            timestamp = float(raw_input.get("timestamp", time.time()))
        except (TypeError, ValueError):
            return None

        input_data = InputData(
            move_vector=move,
            jump_pressed=jump,
            sprint_pressed=sprint,
            timestamp=timestamp,
        )

        # Update player state based on input
        self._apply_movement(player, input_data)
        self._update_animation(player, input_data)
        player.last_input = input_data
        player.last_update_time = input_data.timestamp
        return player

    def get_player_state(self, player_id: str) -> Optional[PlayerState]:
        return self._players.get(player_id)

    def get_all_states(self) -> Dict[str, dict]:
        return {pid: state.to_dict() for pid, state in self._players.items()}

    def _apply_movement(self, player: PlayerState, input_data: InputData):
        """Update position and velocity based on input."""
        # Simple movement model: velocity = move_vector * speed
        speed = 10.0 if input_data.sprint_pressed else 5.0
        vx, vy, vz = input_data.move_vector
        player.velocity = (vx * speed, vy * speed, vz * speed)

        # Update position (simple Euler integration)
        dt = max(0.0, input_data.timestamp - player.last_update_time)
        px, py, pz = player.position
        player.position = (
            px + player.velocity[0] * dt,
            py + player.velocity[1] * dt,
            pz + player.velocity[2] * dt,
        )

        # Determine movement state
        mag = (vx * vx + vy * vy + vz * vz) ** 0.5
        if input_data.jump_pressed:
            player.movement_state = MovementState.JUMPING
        elif mag > 0.1:
            player.movement_state = MovementState.RUNNING if input_data.sprint_pressed else MovementState.WALKING
        else:
            player.movement_state = MovementState.IDLE

    def _update_animation(self, player: PlayerState, input_data: InputData):
        """Map movement state to animation state."""
        if player.movement_state == MovementState.JUMPING:
            player.animation_state = AnimationState.JUMP
        elif player.movement_state == MovementState.RUNNING:
            player.animation_state = AnimationState.RUN
        elif player.movement_state == MovementState.WALKING:
            player.animation_state = AnimationState.WALK
        else:
            player.animation_state = AnimationState.IDLE