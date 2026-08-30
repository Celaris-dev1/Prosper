"""HTTP API for the Asset Manifest service using Flask."""

from flask import Flask, jsonify, request

from .models import Asset
from .service import AssetService

app = Flask(__name__)
service = AssetService()


@app.errorhandler(ValueError)
def handle_value_error(error):
    """Return 400 for validation errors."""
    return jsonify({"error": str(error)}), 400


@app.errorhandler(404)
def handle_not_found(error):
    """Return 404 for missing resources."""
    return jsonify({"error": "Resource not found"}), 404


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({"status": "ok"})


@app.route("/assets", methods=["GET"])
def list_assets():
    """List all assets."""
    assets = service.list_assets()
    return jsonify([asset.to_dict() for asset in assets])


@app.route("/assets", methods=["POST"])
def create_asset():
    """Create a new asset."""
    data = request.get_json(force=True)
    if not data:
        raise ValueError("Request body must be JSON")
    asset = service.create_asset(data)
    return jsonify(asset.to_dict()), 201


@app.route("/assets/<asset_id>", methods=["GET"])
def get_asset(asset_id: str):
    """Get a single asset by ID."""
    asset = service.get_asset(asset_id)
    if not asset:
        return jsonify({"error": "Asset not found"}), 404
    return jsonify(asset.to_dict())


@app.route("/assets/<asset_id>", methods=["PUT"])
def update_asset(asset_id: str):
    """Update an existing asset."""
    data = request.get_json(force=True)
    if not data:
        raise ValueError("Request body must be JSON")
    asset = service.update_asset(asset_id, data)
    if not asset:
        return jsonify({"error": "Asset not found"}), 404
    return jsonify(asset.to_dict())


@app.route("/assets/<asset_id>", methods=["DELETE"])
def delete_asset(asset_id: str):
    """Delete an asset."""
    deleted = service.delete_asset(asset_id)
    if not deleted:
        return jsonify({"error": "Asset not found"}), 404
    return jsonify({"message": "Asset deleted"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)