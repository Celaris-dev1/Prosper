"""HTTP API for the Fruit Catch game service."""
from __future__ import annotations

from typing import Dict, Optional

from flask import Flask, request, jsonify

from .services import GameEngine


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    engine = GameEngine()

    @app.errorhandler(ValueError)
    def handle_value_error(e: ValueError):
        return jsonify({"error": str(e)}), 400

    @app.post("/game/start")
    def start_game():
        data = request.get_json(silent=True) or {}
        try:
            width = float(data.get("width", 800))
            height = float(data.get("height", 600))
            difficulty = float(data.get("difficulty", 1.0))
            state = engine.start_game(width, height, difficulty)
        except (TypeError, ValueError) as e:
            return jsonify({"error": f"Invalid parameters: {e}"}), 400
        return jsonify(state.to_dict()), 201

    @app.post("/game/move")
    def move_basket():
        data = request.get_json(silent=True) or {}
        game_id = data.get("game_id")
        direction = data.get("direction")
        if not game_id or direction is None:
            return jsonify({"error": "game_id and direction are required"}), 400
        try:
            direction = int(direction)
            state = engine.move_basket(game_id, direction)
        except (ValueError, TypeError) as e:
            return jsonify({"error": f"Invalid input: {e}"}), 400
        if state is None:
            return jsonify({"error": "Game not found"}), 404
        return jsonify(state.to_dict())

    @app.post("/game/tick")
    def tick():
        data = request.get_json(silent=True) or {}
        game_id = data.get("game_id")
        dt = data.get("dt")
        if not game_id or dt is None:
            return jsonify({"error": "game_id and dt are required"}), 400
        try:
            dt = float(dt)
            state = engine.tick(game_id, dt)
        except (ValueError, TypeError) as e:
            return jsonify({"error": f"Invalid input: {e}"}), 400
        if state is None:
            return jsonify({"error": "Game not found"}), 404
        return jsonify(state.to_dict())

    @app.get("/game/state")
    def get_state():
        game_id = request.args.get("game_id")
        if not game_id:
            return jsonify({"error": "game_id query parameter is required"}), 400
        state = engine.get_state(game_id)
        if state is None:
            return jsonify({"error": "Game not found"}), 404
        return jsonify(state.to_dict())

    return app