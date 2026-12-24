"""Connection manager WebSocket + server push 5 detik (Materi 9)."""
import asyncio
import json
from datetime import datetime
from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []
        self._push_task: asyncio.Task | None = None
        self._counter = 0

    def online_count(self) -> int:
        return len(self.active)

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)
        await self.broadcast({
            "type": "presence", "online": self.online_count(),
            "message": "Pengguna baru terhubung", "timestamp": datetime.now().strftime("%H:%M:%S"),
        })

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)

    async def broadcast(self, payload: dict):
        text = json.dumps(payload)
        dead = []
        for ws in list(self.active):
            try:
                await ws.send_text(text)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    async def periodic_push(self, interval: int = 5):
        while True:
            await asyncio.sleep(interval)
            if self.active:
                self._counter += 1
                await self.broadcast({
                    "type": "server_push",
                    "message": f"Update server #{self._counter}: pemantauan destinasi aktif",
                    "online": self.online_count(),
                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                })

    def start(self):
        if self._push_task is None or self._push_task.done():
            self._push_task = asyncio.create_task(self.periodic_push(5))

    def stop(self):
        if self._push_task:
            self._push_task.cancel()
