import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
from .services import generate_obstacles, check_collision
from .models import Obstacle

class ObstacleAPIHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/obstacles/generate":
            self.handle_generate(parse_qs(parsed.query))
        elif path == "/obstacles/collision":
            self.handle_collision(parse_qs(parsed.query))
        else:
            self.send_error(404, "Not Found")

    def handle_generate(self, params):
        try:
            level = int(params.get("level", ["1"])[0])
            width = int(params.get("width", ["20"])[0])
            height = int(params.get("height", ["20"])[0])
            seed = params.get("seed", [None])[0]
            if seed is not None:
                seed = int(seed)
            if level < 1 or width < 3 or height < 3:
                raise ValueError("Invalid parameters")
            obstacles = generate_obstacles(level, width, height, seed)
            data = [self.obstacle_to_dict(o) for o in obstacles]
            self.send_json(data)
        except (ValueError, TypeError):
            self.send_error(400, "Bad Request")

    def handle_collision(self, params):
        try:
            x = int(params.get("x", [None])[0])
            y = int(params.get("y", [None])[0])
            level = int(params.get("level", ["1"])[0])
            width = int(params.get("width", ["20"])[0])
            height = int(params.get("height", ["20"])[0])
            seed = params.get("seed", [None])[0]
            if seed is not None:
                seed = int(seed)
            if x is None or y is None:
                raise ValueError("Missing x or y")
            obstacles = generate_obstacles(level, width, height, seed)
            collision = check_collision((x, y), obstacles)
            self.send_json({"collision": collision})
        except (ValueError, TypeError):
            self.send_error(400, "Bad Request")

    def obstacle_to_dict(self, obs: Obstacle) -> dict:
        return {
            "x": obs.x,
            "y": obs.y,
            "type": obs.obstacle_type.value,
            "width": obs.width,
            "height": obs.height
        }

    def send_json(self, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

def run(host="0.0.0.0", port=8000):
    server = HTTPServer((host, port), ObstacleAPIHandler)
    print(f"Obstacle API server running on {host}:{port}")
    server.serve_forever()

if __name__ == "__main__":
    run()