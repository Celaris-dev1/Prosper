import asyncio
import websockets
from server import WorldServer
from room import RoomManager
from tick import TickLoop

HOST = "0.0.0.0"
PORT = 8765
TICK_RATE = 20  # Hz
SLOT_HOLD_SECONDS = 30

async def main():
    room_manager = RoomManager()
    world_server = WorldServer(room_manager, slot_hold_seconds=SLOT_HOLD_SECONDS)
    tick_loop = TickLoop(room_manager, tick_rate=TICK_RATE)

    # Start tick loop
    tick_task = asyncio.create_task(tick_loop.run())

    # Start WebSocket server
    async with websockets.serve(world_server.handle_client, HOST, PORT):
        print(f"World server listening on {HOST}:{PORT}")
        await asyncio.Future()  # run forever

    tick_task.cancel()

if __name__ == "__main__":
    asyncio.run(main())