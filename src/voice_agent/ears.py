import mimetypes
import os
import sys
import time

import requests
from dotenv import load_dotenv

load_dotenv()

DEEPGRAM_API_KEY = os.environ["DEEPGRAM_API_KEY"]
URL = "https://api.deepgram.com/v1/listen"

def transcribe_raw(audio_path: str, language: str = "en") -> dict:
    content_type = mimetypes.guess_type(audio_path)[0] or "application/octet-stream"
    with open(audio_path, "rb") as f:
        audio_bytes = f.read()

    response = requests.post(
        URL,
        params={"model": "nova-3", "language": language, "smart_format": "true"},
        headers={
            "Authorization": f"Token {DEEPGRAM_API_KEY}",
            "Content-Type": content_type,
        },
        data=audio_bytes,
        timeout=30
    )
    response.raise_for_status()
    return response.json()

def stt(audio_path: str, language: str = "en") -> str:
    raw = transcribe_raw(audio_path, language)
    return raw["results"]["channels"][0]["alternatives"][0]["transcript"]


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "samples/hello.wav"
    start = time.perf_counter()
    raw = transcribe_raw(path)
    elapsed = time.perf_counter() - start

    best = raw["results"]["channels"][0]["alternatives"][0]
    print("text:      ", best["transcript"])
    print("confidence:", best["confidence"])
    print(f"time:       {elapsed:.2f}s")
