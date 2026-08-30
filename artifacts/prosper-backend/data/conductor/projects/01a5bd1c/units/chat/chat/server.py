"""HTTP server for the chat service."""
import json
import re
import time
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from .storage import ChatStorage

# Rate limiting configuration
RATE_LIMIT_WINDOW = 60  # seconds
RATE_LIMIT_MAX_REQUESTS = 30  # per window per IP


class ChatServer:
    """Main chat server class."""

    def __init__(self, host: str = "0.0.0.0", port: int = 8080):
        self.host = host
        self.port = port
        self.storage = ChatStorage()
        self._rate_limits: dict[str, list[float]] = {}
        self._rate_lock = threading.Lock()

    def _check_rate_limit(self, ip: str) -> bool:
        """Check if the IP is within rate limits. Returns True if allowed."""
        now = time.time()
        with self._rate_lock:
            timestamps = self._rate_limits.get(ip, [])
            # Remove old timestamps
            timestamps = [t for t in timestamps if now - t < RATE_LIMIT_WINDOW]
            if len(timestamps) >= RATE_LIMIT_MAX_REQUESTS:
                self._rate_limits[ip] = timestamps
                return False
            timestamps.append(now)
            self._rate_limits[ip] = timestamps
            return True

    def start(self):
        """Start the HTTP server."""
        handler = self._create_handler()
        server = ThreadingHTTPServer((self.host, self.port), handler)
        print(f"Chat server running on {self.host}:{self.port}")
        server.serve_forever()

    def _create_handler(self):
        """Create a request handler class bound to this server instance."""
        server = self

        class ChatHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                server._handle_request(self, "GET")

            def do_POST(self):
                server._handle_request(self, "POST")

            def log_message(self, format, *args):
                # Suppress default logging to keep output clean
                pass

        return ChatHandler

    def _handle_request(self, handler: BaseHTTPRequestHandler, method: str):
        """Route and handle an HTTP request."""
        ip = handler.client_address[0]
        if not self._check_rate_limit(ip):
            self._send_json(handler, 429, {"error": "Rate limit exceeded"})
            return

        parsed = urlparse(handler.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        # Authentication check (except /login)
        token = None
        auth_header = handler.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header[7:]

        username = None
        if token:
            username = self.storage.validate_token(token)

        if path == "/login" and method == "POST":
            self._handle_login(handler)
            return

        if not username:
            self._send_json(handler, 401, {"error": "Unauthorized"})
            return

        # Route based on path and method
        if path == "/channels" and method == "GET":
            self._handle_list_channels(handler)
        elif path == "/channels" and method == "POST":
            self._handle_create_channel(handler, username)
        elif path.startswith("/channels/") and method == "POST":
            # /channels/{channel_id}/messages
            parts = path.split("/")
            if len(parts) == 4 and parts[3] == "messages":
                channel_id = parts[2]
                self._handle_send_message(handler, channel_id, username)
            else:
                self._send_json(handler, 404, {"error": "Not found"})
        elif path.startswith("/channels/") and method == "GET":
            # /channels/{channel_id}/messages
            parts = path.split("/")
            if len(parts) == 4 and parts[3] == "messages":
                channel_id = parts[2]
                after = float(query.get("after", [0])[0]) if query.get("after") else 0.0
                self._handle_get_messages(handler, channel_id, after)
            else:
                self._send_json(handler, 404, {"error": "Not found"})
        else:
            self._send_json(handler, 404, {"error": "Not found"})

    def _handle_login(self, handler: BaseHTTPRequestHandler):
        """Handle POST /login."""
        try:
            body = self._read_json(handler)
            username = body.get("username", "")
            password = body.get("password", "")
            if not username or not password:
                self._send_json(handler, 400, {"error": "Username and password required"})
                return
            token = self.storage.authenticate(username, password)
            if token:
                self._send_json(handler, 200, {"token": token})
            else:
                self._send_json(handler, 401, {"error": "Invalid credentials"})
        except Exception as e:
            self._send_json(handler, 400, {"error": "Invalid request"})

    def _handle_list_channels(self, handler: BaseHTTPRequestHandler):
        """Handle GET /channels."""
        channels = self.storage.list_channels()
        self._send_json(handler, 200, {"channels": channels})

    def _handle_create_channel(self, handler: BaseHTTPRequestHandler, username: str):
        """Handle POST /channels."""
        try:
            body = self._read_json(handler)
            name = body.get("name", "")
            if not name or len(name) > 50:
                self._send_json(handler, 400, {"error": "Channel name must be 1-50 characters"})
                return
            channel_id = self.storage.create_channel(name, username)
            self._send_json(handler, 201, {"channel_id": channel_id})
        except Exception:
            self._send_json(handler, 400, {"error": "Invalid request"})

    def _handle_send_message(self, handler: BaseHTTPRequestHandler, channel_id: str, username: str):
        """Handle POST /channels/{channel_id}/messages."""
        try:
            body = self._read_json(handler)
            content = body.get("content", "")
            if not content or len(content) > 1000:
                self._send_json(handler, 400, {"error": "Message content must be 1-1000 characters"})
                return
            message_id = self.storage.add_message(channel_id, username, content)
            if message_id:
                self._send_json(handler, 201, {"message_id": message_id})
            else:
                self._send_json(handler, 404, {"error": "Channel not found"})
        except Exception:
            self._send_json(handler, 400, {"error": "Invalid request"})

    def _handle_get_messages(self, handler: BaseHTTPRequestHandler, channel_id: str, after: float):
        """Handle GET /channels/{channel_id}/messages?after=<timestamp>."""
        messages = self.storage.get_messages(channel_id, after)
        self._send_json(handler, 200, {"messages": messages})

    def _read_json(self, handler: BaseHTTPRequestHandler) -> dict:
        """Read and parse JSON from request body."""
        content_length = int(handler.headers.get("Content-Length", 0))
        if content_length == 0:
            return {}
        body = handler.rfile.read(content_length)
        return json.loads(body.decode("utf-8"))

    def _send_json(self, handler: BaseHTTPRequestHandler, status: int, data: dict):
        """Send a JSON response."""
        response = json.dumps(data).encode("utf-8")
        handler.send_response(status)
        handler.send_header("Content-Type", "application/json")
        handler.send_header("Content-Length", str(len(response)))
        handler.end_headers()
        handler.wfile.write(response)


if __name__ == "__main__":
    server = ChatServer()
    server.start()