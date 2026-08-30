"""HTTP API for the Fruit Catch game using Flask."""

from __future__ import annotations

from flask import Flask, jsonify, request

from .models import Direction
from .services import GameService

app = Flask(__name__)
service = GameService()


@app.route("/start", methods=["POST"])
def start_game():
    """Create a new game and return its initial state."""
    game_id = service.create_game()
    engine = service.get_engine(game_id)
    state = engine.get_state()
    return jsonify({"game_id": game_id, "state": _state_to_dict(state)}), 201


@app.route("/move", methods=["POST"])
def move():
    """Move the basket left or right."""
    data = request.get_json(silent=True) or {}
    game_id = data.get("game_id")
    direction_str = data.get("direction")

    if not game_id or not direction_str:
        return jsonify({"error": "game_id and direction are required"}), 400

    try:
        direction = Direction(direction_str)
    except ValueError:
        return jsonify({"error": "direction must be 'left' or 'right'"}), 400

    engine = service.get_engine(game_id)
    if not engine:
        return jsonify({"error": "game not found"}), 404

    state = engine.move(direction)
    return jsonify({"state": _state_to_dict(state)}), 200


@app.route("/tick", methods=["POST"])
def tick():
    """Advance the game by a given delta time."""
    data = request.get_json(silent=True) or {}
    game_id = data.get("game_id")
    dt = data.get("dt")

    if not game_id or dt is None:
        return jsonify({"error": "game_id and dt are required"}), 400

    try:
        dt = float(dt)
        if dt <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"error": "dt must be a positive number"}), 400

    engine = service.get_engine(game_id)
    if not engine:
        return jsonify({"error": "game not found"}), 404

    try:
        state = engine.tick(dt)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    return jsonify({"state": _state_to_dict(state)}), 200


@app.route("/state/<game_id>", methods=["GET"])
def get_state(game_id: str):
    """Get the current state of a game."""
    engine = service.get_engine(game_id)
    if not engine:
        return jsonify({"error": "game not found"}), 404
    state = engine.get_state()
    return jsonify({"state": _state_to_dict(state)}), 200


def _state_to_dict(state) -> dict:
    """Convert GameState to a JSON-serializable dict."""
    return {
        "width": state.width,
        "height": state.height,
        "basket_x": state.basket_x,
        "basket_width": state.basket_width,
        "basket_y": state.basket_y,
        "items": [
            {
                "id": item.id,
                "type": item.type.value,
                "x": item.x,
                "y": item.y,
                "speed": item.speed,
                "radius": item.radius,
            }
            for item in state.items
        ],
        "score": state.score,
        "lives": state.lives,
        "game_over": state.game_over,
        "game_speed": state.game_speed,
        "spawn_interval": state.spawn_interval,
        "time_since_spawn": state.time_since_spawn,
        "time_elapsed": state.time_elapsed,
    }


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)