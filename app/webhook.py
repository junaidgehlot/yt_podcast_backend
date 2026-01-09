from fastapi import APIRouter, Request
import xml.etree.ElementTree as ET
from app.processor import (
    download_video,
    extract_audio,
    transcribe,
    already_processed,
    mark_processed
)

router = APIRouter()

@router.post("/youtube/webhook")
async def youtube_webhook(request: Request):
    body = await request.body()
    root = ET.fromstring(body)

    namespace = {"yt": "http://www.youtube.com/xml/schemas/2015"}
    entry = root.find("entry", namespace)

    if entry is None:
        return "No new video"

    video_id = entry.find("yt:videoId", namespace).text

    if already_processed(video_id):
        return "Already processed"

    print(f"🎬 New video detected: {video_id}")

    download_video(video_id)
    audio = extract_audio(video_id)
    transcribe(audio, video_id)
    mark_processed(video_id)

    return "Processed"