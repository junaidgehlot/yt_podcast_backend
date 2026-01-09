import os
import subprocess
# import whisper

DATA_DIR = "data"
VIDEO_DIR = f"{DATA_DIR}/videos"
AUDIO_DIR = f"{DATA_DIR}/audio"
TRANSCRIPT_DIR = f"{DATA_DIR}/transcripts"
PROCESSED_FILE = f"{DATA_DIR}/processed.txt"

os.makedirs(VIDEO_DIR, exist_ok=True)
os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs(TRANSCRIPT_DIR, exist_ok=True)


import yt_dlp
from tqdm import tqdm

# model = whisper.load_model("medium")
def get_playlist_video_infos(playlist_url):
    ydl_opts = {
        'quiet': True,
        'extract_flat': False,
        'force_generic_extractor': False,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(playlist_url, download=False)
        entries = info.get('entries', [])
        # Each entry is a dict with 'id' and 'title' (and more)
        return [(entry['id'], entry.get('title', entry['id'])) for entry in entries if 'id' in entry]

def process_playlist(playlist_url, progress_callback=None):
    video_infos = get_playlist_video_infos(playlist_url)
    results = []
    with tqdm(total=len(video_infos), desc="Processing videos", unit="video") as pbar:
        for video_id, title in video_infos:
            if already_processed(video_id):
                pbar.write(f"Skipping {video_id}, already processed.")
                pbar.update(1)
                results.append({"video_id": video_id, "title": title, "status": "skipped"})
                continue
            pbar.set_postfix_str(title)
            try:
                download_video(video_id, title)
                audio_path = extract_audio(video_id, title)
                transcribe(audio_path, video_id)
                mark_processed(video_id)
                results.append({"video_id": video_id, "title": title, "status": "processed"})
            except Exception as e:
                pbar.write(f"Error processing {video_id}: {e}")
                results.append({"video_id": video_id, "title": title, "status": f"error: {e}"})
            pbar.update(1)
            if progress_callback:
                progress_callback(video_id, title)
    return results

def already_processed(video_id):
    if not os.path.exists(PROCESSED_FILE):
        return False
    with open(PROCESSED_FILE) as f:
        return video_id in f.read()

def mark_processed(video_id):
    with open(PROCESSED_FILE, "a") as f:
        f.write(video_id + "\n")

import re
def sanitize_filename(name):
    # Remove characters not allowed in filenames
    return re.sub(r'[\\/:*?"<>|]', '', name)

def download_video(video_id, title):
    safe_title = sanitize_filename(title)
    output = f"{VIDEO_DIR}/{video_id}_{safe_title}.%(ext)s"
    subprocess.run([
        "yt-dlp",
        "-f", "bestaudio",
        "-o", output,
        f"https://www.youtube.com/watch?v={video_id}"
    ], check=True)

def extract_audio(video_id, title):
    safe_title = sanitize_filename(title)
    video_file = next(f for f in os.listdir(VIDEO_DIR) if f.startswith(f"{video_id}_"))
    audio_path = f"{AUDIO_DIR}/{video_id}_{safe_title}.mp3"

    subprocess.run([
        "ffmpeg", "-y",
        "-i", f"{VIDEO_DIR}/{video_file}",
        audio_path
    ], check=True)

    return audio_path

def transcribe(audio_path, video_id):
    result = model.transcribe(audio_path, language="ur")
    with open(f"{TRANSCRIPT_DIR}/{video_id}.txt", "w", encoding="utf-8") as f:
        f.write(result["text"])