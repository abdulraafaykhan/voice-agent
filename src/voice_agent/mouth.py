import os
import sys 
import time 

import queue
import threading
import requests 
import sounddevice as sd
from dotenv import load_dotenv 

load_dotenv()

DEEPGRAM_API_KEY = os.environ["DEEPGRAM_API_KEY"]
URL = "https://api.deepgram.com/v1/speak"
VOICE = os.getenv("DEEPGRAM_VOICE", "aura-2-thalia-en")

def tts(text: str, out_path: str = "outputs/reply.wav") -> str:
    start = time.perf_counter()
    response = requests.post(
        URL,
        params={"model": VOICE, "encoding": "linear16", "container": "wav"},
        #params={"model": VOICE, "encoding": "mp3"},
        headers={
            "Authorization": f"Token {DEEPGRAM_API_KEY}",
            "Content-Type": "application/json",
        },
        json={"text": text},
        timeout=30,
    )
    response.raise_for_status()
    total = time.perf_counter() - start

    print(
        f"tts: {len(text)} chars -> {len(response.content) / 1024:.0f} KB | "
        f"server replied after {response.elapsed.total_seconds():.2f}s | "
        f"total with download {total:.2f}s"
    )

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(response.content)
    return out_path

STREAM_RATE = 16000


def speak_stream(text: str, prebuffer_seconds: float = 1.0, stop_event=None) -> float:
    start = time.perf_counter()
    response = requests.post(
        URL,
        params={
            "model": VOICE,
            "encoding": "linear16",
            "container": "none",
            "sample_rate": STREAM_RATE,
        },
        headers={
            "Authorization": f"Token {DEEPGRAM_API_KEY}",
            "Content-Type": "application/json",
        },
        json={"text": text},
        stream=True,
        timeout=60,
    )
    response.raise_for_status()

    audio_q: queue.Queue = queue.Queue()

    def stopped() -> bool:
        return stop_event is not None and stop_event.is_set()

    def download():
        leftover = b""
        try:
            for chunk in response.iter_content(chunk_size=4096):
                if stopped():
                    break
                if not chunk:
                    continue
                chunk = leftover + chunk
                usable = len(chunk) - (len(chunk) % 2)
                audio_q.put(chunk[:usable])
                leftover = chunk[usable:]
        finally:
            audio_q.put(None)
            response.close()

    threading.Thread(target=download, daemon=True).start()

    bytes_per_second = STREAM_RATE * 2
    buffered = []
    buffered_bytes = 0
    finished = False
    while buffered_bytes < prebuffer_seconds * bytes_per_second:
        chunk = audio_q.get()
        if chunk is None:
            finished = True
            break
        buffered.append(chunk)
        buffered_bytes += len(chunk)

    started = time.perf_counter() - start
    print(f"started playing after {started:.2f}s")
    with sd.RawOutputStream(samplerate=STREAM_RATE, channels=1, dtype="int16") as speaker:
        interrupted = False
        for chunk in buffered:
            if stopped():
                interrupted = True
                break
            speaker.write(chunk)
        while not interrupted and not finished:
            chunk = audio_q.get()
            if chunk is None:
                break
            if stopped():
                interrupted = True
                break
            speaker.write(chunk)
        if interrupted:
            speaker.abort()
            print("interrupted")
    print(f"finished after {time.perf_counter() - start:.2f}s")
    return started

if __name__ == "__main__":
    args = sys.argv[1:]
    probe = "--probe" in args
    stream = "--stream" in args
    args = [a for a in args if a not in ("--stream", "--probe")]
    text = " ".join(args) or "Hello! This is a test of the text to speech."

    if probe:
        probe_stream(text)
    elif stream:
        speak_stream(text)
    else:
        start = time.perf_counter()
        path = tts(text)
        print(f"saved {path} in {time.perf_counter() - start:.2f}s")