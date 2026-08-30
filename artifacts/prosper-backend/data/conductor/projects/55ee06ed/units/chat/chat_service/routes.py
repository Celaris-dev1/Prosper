"""API routes for the chat service."""
from flask import Blueprint, request, jsonify
from .models import Message
from .storage import MessageStore
from .security import validate_message_input, rate_limit

chat_bp = Blueprint("chat", __name__)
store = MessageStore()


@chat_bp.route("/health", methods=["GET"])
@rate_limit
def health():
    """Health check."""
    return jsonify({"status": "ok"})


@chat_bp.route("/messages", methods=["POST"])
@rate_limit
def create_message():
    """Create a new chat message."""
    data = request.get_json(silent=True)
    valid, error = validate_message_input(data)
    if not valid:
        return jsonify({"error": error}), 400

    message = Message(
        sender_id=data["sender_id"].strip(),
        content=data["content"].strip(),
        channel=data.get("channel", "global"),
    )
    store.add(message)
    return jsonify(message.to_dict()), 201


@chat_bp.route("/messages", methods=["GET"])
@rate_limit
def list_messages():
    """List messages for a channel."""
    channel = request.args.get("channel", "global")
    if channel not in {"global", "faction", "whisper"}:
        return jsonify({"error": "Invalid channel."}), 400

    try:
        limit = int(request.args.get("limit", 50))
    except ValueError:
        return jsonify({"error": "limit must be an integer."}), 400
    if limit < 1 or limit > 100:
        return jsonify({"error": "limit must be between 1 and 100."}), 400

    before = request.args.get("before")
    messages = store.list_messages(channel=channel, limit=limit, before=before)
    return jsonify([m.to_dict() for m in messages])


@chat_bp.route("/messages/<message_id>", methods=["DELETE"])
@rate_limit
def delete_message(message_id: str):
    """Delete a message by ID."""
    if not store.delete(message_id):
        return jsonify({"error": "Message not found."}), 404
    return jsonify({"status": "deleted"}), 200