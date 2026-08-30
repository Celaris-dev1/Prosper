"""Unit tests for PlayerController and server endpoints."""
import unittest
import json
from unittest.mock import patch
from .player_controller import PlayerController
from .models import InputData, MovementState, AnimationState
from .server import PlayerControllerHandler


class TestPlayerController(unittest.TestCase):
    def setUp(self):
        self.controller = PlayerController(max_players=10)

    def test_register_player(self):
        self.assertTrue(self.controller.register_player("p1"))
        self.assertFalse(self.controller.register_player("p1"))  # duplicate
        self.assertTrue(self.controller.register_player("p2"))

    def test_max_players(self):
        for i in range(10):
            self.assertTrue(self.controller.register_player(f"p{i}"))
        self.assertFalse(self.controller.register_player("overflow"))

    def test_process_input_valid(self):
        self.controller.register_player("p1")
        state = self.controller.process_input("p1", {
            "move_vector": [1, 0, 0],
            "jump_pressed": False,
            "sprint_pressed": True,
            "timestamp": 100.0
        })
        self.assertIsNotNone(state)
        self.assertEqual(state.movement_state, MovementState.RUNNING)
        self.assertEqual(state.animation_state, AnimationState.RUN)
        self.assertGreater(state.velocity[0], 0)

    def test_process_input_invalid_move_vector(self):
        self.controller.register_player("p1")
        state = self.controller.process_input("p1", {"move_vector": "bad"})
        self.assertIsNone(state)

    def test_process_input_missing_player(self):
        state = self.controller.process_input("nonexistent", {})
        self.assertIsNone(state)

    def test_unregister_player(self):
        self.controller.register_player("p1")
        self.assertTrue(self.controller.unregister_player("p1"))
        self.assertFalse(self.controller.unregister_player("p1"))

    def test_get_all_states(self):
        self.controller.register_player("p1")
        states = self.controller.get_all_states()
        self.assertIn("p1", states)


class TestServerEndpoints(unittest.TestCase):
    def setUp(self):
        self.handler = PlayerControllerHandler
        self.handler.controller = PlayerController()
        self.handler.rate_limiter = type("RL", (), {"allow": lambda self, ip: True})()

    def _make_request(self, method, path, body=None, auth=True):
        # Simulate a request by calling handler methods directly
        # We'll use a mock request object
        class MockRequest:
            def __init__(self, path, body, headers):
                self.path = path
                self.body = body
                self.headers = headers
                self.client_address = ("127.0.0.1", 0)
                self.rfile = type("RF", (), {"read": lambda self, n: body})()
                self.wfile = type("WF", (), {"write": lambda self, data: None})()
                self.send_response = lambda code: None
                self.send_header = lambda k, v: None
                self.end_headers = lambda: None

        headers = {}
        if auth:
            headers["Authorization"] = "Bearer sky-colony-dev-key"
        req = MockRequest(path, body, headers)
        handler = self.handler()
        handler.path = path
        handler.headers = headers
        handler.client_address = req.client_address
        handler.rfile = req.rfile
        handler.wfile = req.wfile
        handler.send_response = req.send_response
        handler.send_header = req.send_header
        handler.end_headers = req.end_headers

        # Capture response
        captured = {}
        def fake_send_json(status, data):
            captured["status"] = status
            captured["data"] = data
        handler._send_json = fake_send_json

        if method == "POST":
            handler.do_POST()
        elif method == "GET":
            handler.do_GET()
        elif method == "DELETE":
            handler.do_DELETE()
        return captured

    def test_register_endpoint(self):
        body = json.dumps({"player_id": "p1"}).encode()
        resp = self._make_request("POST", "/register", body)
        self.assertEqual(resp["status"], 200)
        self.assertEqual(resp["data"]["status"], "registered")

    def test_input_endpoint(self):
        self._make_request("POST", "/register", json.dumps({"player_id": "p1"}).encode())
        body = json.dumps({"player_id": "p1", "move_vector": [1,0,0]}).encode()
        resp = self._make_request("POST", "/input", body)
        self.assertEqual(resp["status"], 200)
        self.assertIn("position", resp["data"])

    def test_state_endpoint(self):
        self._make_request("POST", "/register", json.dumps({"player_id": "p1"}).encode())
        resp = self._make_request("GET", "/state?player_id=p1")
        self.assertEqual(resp["status"], 200)
        self.assertEqual(resp["data"]["player_id"], "p1")

    def test_unregister_endpoint(self):
        self._make_request("POST", "/register", json.dumps({"player_id": "p1"}).encode())
        body = json.dumps({"player_id": "p1"}).encode()
        resp = self._make_request("DELETE", "/unregister", body)
        self.assertEqual(resp["status"], 200)

    def test_auth_required(self):
        body = json.dumps({"player_id": "p1"}).encode()
        resp = self._make_request("POST", "/register", body, auth=False)
        self.assertEqual(resp["status"], 401)


if __name__ == "__main__":
    unittest.main()