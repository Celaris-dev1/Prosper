"""
Player Controller for Galaxy Frontier MMO v2 (Python service version)
Handles ship/character movement, input, camera (mock), and physics simulation.
Connects to world_server via WebSocket for state sync.
"""

import asyncio
import json
import math
import time
import websockets
from typing import Optional, Dict, Any

class PlayerController:
    """
    Client-side controller for a single player.
    Manages local input, movement physics, and server communication.
    """

    def __init__(self, player_id: str, websocket_url: str, auth_token: str):
        self.player_id = player_id
        self.websocket_url = websocket_url
        self.auth_token = auth_token

        # Position/velocity (2D for simplicity, could be 3D)
        self.position = [0.0, 0.0]  # x, y
        self.velocity = [0.0, 0.0]
        self.heading = 0.0  # radians
        self.speed = 0.0

        # Input state
        self.throttle = 0.0  # -1 to 1 (forward/back)
        self.turn = 0.0      # -1 to 1 (left/right)

        # Physics constants
        self.max_speed = 50.0
        self.acceleration = 10.0
        self.turn_rate = 2.0
        self.drag = 0.98

        # WebSocket connection
        self.ws: Optional[websockets.WebSocketClientProtocol] = None
        self.connected = False
        self.reconnect_delay = 1.0
        self.max_reconnect_delay = 30.0

        # Server tick rate (20Hz)
        self.server_tick = 0.05
        self.last_send_time = 0.0

    async def connect(self) -> None:
        """Establish WebSocket connection with authentication."""
        try:
            self.ws = await websockets.connect(
                self.websocket_url,
                extra_headers={"Authorization": f"Bearer {self.auth_token}"}
            )
            # Send initial join message
            await self.ws.send(json.dumps({
                "type": "join",
                "player_id": self.player_id
            }))
            self.connected = True
            print(f"[PlayerController] Connected to {self.websocket_url}")
        except Exception as e:
            print(f"[PlayerController] Connection failed: {e}")
            self.connected = False

    async def reconnect(self) -> None:
        """Attempt to reconnect with exponential backoff."""
        while not self.connected:
            await asyncio.sleep(self.reconnect_delay)
            print("[PlayerController] Attempting reconnect...")
            await self.connect()
            if self.connected:
                self.reconnect_delay = 1.0
            else:
                self.reconnect_delay = min(self.reconnect_delay * 2, self.max_reconnect_delay)

    def set_input(self, throttle: float, turn: float) -> None:
        """Set raw input values, clamped to valid ranges."""
        self.throttle = max(-1.0, min(1.0, throttle))
        self.turn = max(-1.0, min(1.0, turn))

    def update_physics(self, dt: float) -> None:
        """Simulate ship movement using simple Euler integration."""
        # Turn
        self.heading += self.turn * self.turn_rate * dt
        self.heading %= 2 * math.pi

        # Throttle
        self.speed += self.throttle * self.acceleration * dt
        self.speed = max(0.0, min(self.max_speed, self.speed))

        # Velocity from heading and speed
        self.velocity[0] = math.cos(self.heading) * self.speed
        self.velocity[1] = math.sin(self.heading) * self.speed

        # Apply drag
        self.velocity[0] *= self.drag
        self.velocity[1] *= self.drag

        # Update position
        self.position[0] += self.velocity[0] * dt
        self.position[1] += self.velocity[1] * dt

    async def send_state(self) -> None:
        """Send current state to server at 20Hz."""
        if self.connected and time.time() - self.last_send_time >= self.server_tick:
            state = {
                "type": "player_state",
                "player_id": self.player_id,
                "position": self.position,
                "velocity": self.velocity,
                "heading": self.heading,
                "speed": self.speed
            }
            try:
                await self.ws.send(json.dumps(state))
                self.last_send_time = time.time()
            except Exception as e:
                print(f"[PlayerController] Send error: {e}")
                self.connected = False
                asyncio.create_task(self.reconnect())

    async def receive_state(self) -> None:
        """Receive and process server state updates."""
        if self.connected:
            try:
                message = await self.ws.recv()
                data = json.loads(message)
                if data.get("type") == "world_state":
                    # Update local state from authoritative server
                    self.position = data.get("position", self.position)
                    self.velocity = data.get("velocity", self.velocity)
                    self.heading = data.get("heading", self.heading)
                    self.speed = data.get("speed", self.speed)
            except Exception as e:
                print(f"[PlayerController] Receive error: {e}")
                self.connected = False
                asyncio.create_task(self.reconnect())

    async def run(self) -> None:
        """Main loop: connect, then run physics and network tasks concurrently."""
        await self.connect()
        if not self.connected:
            await self.reconnect()

        # Run physics at 60Hz, network at 20Hz
        physics_dt = 1.0 / 60.0
        last_physics = time.time()

        try:
            while True:
                now = time.time()
                # Physics update
                if now - last_physics >= physics_dt:
                    self.update_physics(physics_dt)
                    last_physics = now

                # Network
                await self.send_state()
                await self.receive_state()

                # Allow other tasks
                await asyncio.sleep(0.001)
        except asyncio.CancelledError:
            print("[PlayerController] Shutting down.")
        finally:
            if self.ws:
                await self.ws.close()
                self.connected = False

    def get_camera_transform(self) -> Dict[str, Any]:
        """Return a mock camera transform (for UI/debug)."""
        return {
            "position": self.position,
            "heading": self.heading
        }

# Usage example:
# async def main():
#     controller = PlayerController("player123", "ws://localhost:8080/ws", "jwt_token")
#     await controller.run()
#
# if __name__ == "__main__":
#     asyncio.run(main())