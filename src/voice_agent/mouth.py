import os
import sys 
import time 

import requests 
from dotenv import load_dotenv 

load_dotenv()

DEEPGRAM_API_KEY = os.environ["DEEPGRAM_API_KEY"]
URL = "https://api.deepgram.com/v1/speak"
VOICE = os.getenv("DEEPGRAM_VOICE", "aura-2-thalia-en")

def tts(text: str, out_path: str = "outputs/reply.wav") -> str:
    response = requests.post(
        URL,
        params={"model": VOICE, "encoding": "linear16", "container": "wav"},
        headers={
            "Authorization": f"Token {DEEPGRAM_API_KEY}",
            "Content-Type": "application/json",
        },
        json={"text": text},
        timeout=30,
    )
    response.raise_for_status()

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True )
    with open(out_path, "wb") as f:
        f.write(response.content)
    return out_path 


if __name__ == "__main__":
    text = " ".join(sys.argv[1:]) or "Hello! This is a test for the Text to Speech."
    start = time.perf_counter()
    path = tts(text)
    print(f"saved {path} in {time.perf_counter() - start:.2f}s")