
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from pydantic import BaseModel
import uvicorn

from processor import process_playlist
from progress import progress_manager
import threading
import uuid
import asyncio

app = FastAPI()

class PlaylistRequest(BaseModel):
	playlist_url: str


def process_playlist_with_progress(playlist_url, session_id=None):
	def progress_callback(video_id, title):
		# Send progress update to WebSocket
		if session_id:
			data = {"video_id": video_id, "title": title, "status": "processing"}
			coro = progress_manager.send_progress(session_id, data)
			asyncio.run(coro)
	return process_playlist(playlist_url, progress_callback=progress_callback)

@app.websocket("/ws/progress/{session_id}")
async def websocket_progress(websocket: WebSocket, session_id: str):
	await progress_manager.connect(websocket, session_id)
	try:
		while True:
			await websocket.receive_text()  # Keep connection alive
	except WebSocketDisconnect:
		progress_manager.disconnect(session_id)

@app.post("/process_playlist")
async def process_playlist_api(req: PlaylistRequest):
	session_id = str(uuid.uuid4())
	# Start processing in a background thread
	def run():
		process_playlist_with_progress(req.playlist_url, session_id=session_id)
	threading.Thread(target=run, daemon=True).start()
	return {"status": "processing started", "playlist_url": req.playlist_url, "session_id": session_id}

if __name__ == "__main__":
	import sys
	if len(sys.argv) > 1:
		playlist_url = sys.argv[1]
		process_playlist(playlist_url)
	else:
		# For quick test, use default playlist
		process_playlist('https://www.youtube.com/playlist?list=PLoa3bHa8CL6GGpBgVDw_-iqaJvJ_Lbx5z')
	# To run API: uvicorn main:app --reload
