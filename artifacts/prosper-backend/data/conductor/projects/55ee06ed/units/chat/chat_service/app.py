"""Flask application entry point."""
from flask import Flask
from .routes import chat_bp


def create_app() -> Flask:
    """Create and configure the Flask app."""
    app = Flask(__name__)
    app.register_blueprint(chat_bp, url_prefix="/api/chat")
    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)