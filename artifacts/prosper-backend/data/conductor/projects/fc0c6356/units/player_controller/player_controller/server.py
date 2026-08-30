"""HTTP server exposing PlayerController endpoints."""
import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse
from collections import defaultdict
from .player_controller import PlayerController

# Simple in-memory rate limiter (token bucket per IP)
class RateLimiter:
    def __init__(self, max_requests: int = 60, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = defaultdict(list)

    def allow(self, ip: str) -> bool:
        now = time.time()
        # Remove old timestamps
        self.requests[ip] = [t for t in self.requests[ip] if now - t < self.window_seconds]
        if len(self.requests[ip]) >= self.max_requests:
            return False
        self.requests[ip].append(now)
        return True


class PlayerControllerHandler(BaseHTTPRequestHandler):
    controller = PlayerController()
    rate_limiter = RateLimiter()

    def _send_json(self, status: int, data: dict):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _check_auth(self) -> bool:
        # Simple API key check (in production use proper auth)
        auth = self.headers.get("Authorization", "")
        # Hardcoded for demo; in production use env var or secret store
        expected = "sky-colony-dev-key"
        return auth == f"Bearer {expected}"

    def _handle_request(self, method: str):
        # Rate limit
        ip = self.client_address[0]
        if not self.rate_limiter.allow(ip):
            self._send_json(429, {"error": "Too many requests"})
            return

        # Auth
        if not self._check_auth():
            self._send_json(401, {"error": "Unauthorized"})
            return

        parsed = urlparse(self.path)
        path = parsed.path

        if method == "POST" and path == "/register":
            self._handle_register()
        elif method == "POST" and path == "/input":
            self._handle_input()
        elif method == "GET" and path == "/state":
            self._handle_state()
        elif method == "DELETE" and path == "/unregister":
            self._handle_unregister()
        else:
            self._send_json(404, {"error": "Not found"})

    def _read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {}

    def _handle_register(self):
        body = self._read_json_body()
        player_id = body.get("player_id")
        if not player_id or not isinstance(player_id, str):
            self._send_json(400, {"error": "player_id required"})
            return
        if self.controller.register_player(player_id):
            self._send_json(200, {"status": "registered", "player_id": player_id})
        else:
            self._send_json(409, {"error": "player already exists or server full"})

    def _handle_input(self):
        body = self._read_json_body()
        player_id = body.get("player_id")
        if not player_id:
            self._send_json(400, {"error": "player_id required"})
            return
        state = self.controller.process_input(player_id, body)
        if state is None:
            self._send_json(404, {"error": "player not found or invalid input"})
        else:
            self._send_json(200, state.to_dict())

    def _handle_state(self):
        # Optional player_id query param
        parsed = urlparse(self.path)
        from urllib.parse import parse_qs
        query = parse_qs(parsed.query)
        player_id = query.get("player_id", [None])[0]
        if player_id:
            state = self.controller.get_player_state(player_id)
            if state:
                self._send_json(200, state.to_dict())
            else:
                self._send_json(404, {"error": "player not found"})
        else:
            self._send_json(200, self.controller.get_all_states())

    def _handle_unregister(self):
        body = self._read_json_body()
        player_id = body.get("player_id")
        if not player_id:
            self._send_json(400, {"error": "player_id required"})
            return
        if self.controller.unregister_player(player_id):
            self._send_json(200, {"status": "unregistered"})
        else:
            self._send_json(404, {"error": "player not found"})

    def do_POST(self):
        self._handle_request("POST")

    def do_GET(self):
        self._handle_request("GET")

    def do_DELETE(self):
        self._handle_request("DELETE")

    def log_message(self, format, *args):
        # Suppress default logging for cleaner output
        pass


def run_server(host: str = "0.0.0.0", port: int = 8080):
    server = HTTPServer((host, port), PlayerControllerHandler)
    print(f"Player Controller server running on {host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()