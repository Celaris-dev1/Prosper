from flask import Flask, request, jsonify
from .services import ScoreboardService


def create_app(db_path: str = ":memory:") -> Flask:
    app = Flask(__name__)
    service = ScoreboardService(db_path)

    @app.errorhandler(ValueError)
    def handle_value_error(e):
        return jsonify({"error": str(e)}), 400

    @app.errorhandler(KeyError)
    def handle_key_error(e):
        return jsonify({"error": str(e)}), 404

    @app.route("/scores", methods=["GET"])
    def get_scores():
        limit = request.args.get("limit", default=10, type=int)
        try:
            scores = service.get_top_scores(limit)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        return jsonify([score.to_dict() for score in scores])

    @app.route("/scores", methods=["POST"])
    def add_score():
        data = request.get_json(force=True)
        if not data:
            return jsonify({"error": "Invalid JSON"}), 400
        player_name = data.get("player_name")
        score = data.get("score")
        level = data.get("level")
        try:
            new_score = service.add_score(player_name, score, level)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        return jsonify(new_score.to_dict()), 201

    @app.route("/scores/<int:score_id>", methods=["GET"])
    def get_score(score_id):
        try:
            score = service.get_score(score_id)
        except KeyError as e:
            return jsonify({"error": str(e)}), 404
        return jsonify(score.to_dict())

    @app.route("/scores/<int:score_id>", methods=["DELETE"])
    def delete_score(score_id):
        try:
            service.delete_score(score_id)
        except KeyError as e:
            return jsonify({"error": str(e)}), 404
        return "", 204

    return app