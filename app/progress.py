from fastapi import WebSocket, WebSocketDisconnect
import threading
import asyncio

class ProgressManager:
    def __init__(self):
        self.connections = {}
        self.lock = threading.Lock()

    async def connect(self, websocket: WebSocket, session_id: str):
        await websocket.accept()
        with self.lock:
            self.connections[session_id] = websocket

    def disconnect(self, session_id: str):
        with self.lock:
            if session_id in self.connections:
                del self.connections[session_id]

    async def send_progress(self, session_id: str, data: dict):
        with self.lock:
            ws = self.connections.get(session_id)
        if ws:
            await ws.send_json(data)

progress_manager = ProgressManager()
