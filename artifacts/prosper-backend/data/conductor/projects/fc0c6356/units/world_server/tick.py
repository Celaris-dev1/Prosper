import asyncio
import json
import time
from room import RoomManager

class TickLoop:
    def __init__(self, room_manager: RoomManager, tick_rate: int = 20):
        self.room_manager = room_manager
        self.tick_interval = 1.0 / tick_rate
        self.running = False

    async def run(self):
        self.running = True
        while self.running:
            start = time.time()
            self._tick()
            elapsed = time.time() - start
            sleep_time = self.tick_interval - elapsed
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)

    def _tick(self):
        # Update game state (placeholder)
        self.room_manager.update()
        # Send state updates to players
        for room in self.room_manager.rooms.values():
            for player in room.players.values():
                if player.disconnected:
                    continue
                # Interest management: send only players within view distance (e.g., 100 units)
                nearby = room.get_players_in_range(player.position, 100.0)
                state_data = {
                    "type": "state",
                    "data": {
                        "players": [
                            {
                                "id": p.player_id,
                                "x": p.position[0],
                                "y": p.position[1],
                                "z": p.position[2]
                            }
                            for p in nearby if p.player_id != player.player_id
                        ]
                    }
                }
                try:
                    asyncio.get_event_loop().create_task(
                        player.websocket.send(json.dumps(state_data))
                    )
                except Exception:
                    # Connection may be broken; will be handled by server disconnect
                    pass