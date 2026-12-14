import os
import queue
import wave
import threading
from collections import deque
import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16000
BLOCK_SECONDS = 0.03


def _save_wav(audio: np.ndarray, out_path: str) -> str:
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with wave.open(out_path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SAMPLE_RATE)
        f.writeframes(audio.tobytes())
    return out_path


def _level(data) -> float:
    return float(np.sqrt(np.mean(data.astype(np.float32) ** 2)))


def watch_and_record(
    bot_done: threading.Event,
    interrupted: threading.Event,
    result: dict,
    threshold: float = 250,
    trigger_seconds: float = 0.3,
    silence_seconds: float = 0.8,
    max_seconds: float = 15,
    out_path: str = "outputs/mic.wav",
) -> None:
    block_size = int(SAMPLE_RATE * BLOCK_SECONDS)
    blocks: queue.Queue = queue.Queue()

    def callback(indata, frames, time_info, status):
        blocks.put(indata.copy())

    trigger_limit = int(trigger_seconds / BLOCK_SECONDS)
    quiet_limit = int(silence_seconds / BLOCK_SECONDS)
    max_blocks = int(max_seconds / BLOCK_SECONDS)

    recent = deque(maxlen=trigger_limit + 5)
    recorded = []
    loud_run = 0
    quiet_blocks = 0
    recording = False

    with sd.InputStream(
        samplerate=SAMPLE_RATE, channels=1, dtype="int16",
        blocksize=block_size, callback=callback,
    ):
        while True:
            try:
                data = blocks.get(timeout=0.1)
            except queue.Empty:
                if bot_done.is_set() and not recording:
                    return
                continue

            level = _level(data)

            if not recording:
                if bot_done.is_set():
                    return
                recent.append(data)
                loud_run = loud_run + 2 if level > threshold else max(0, loud_run - 1)
                if loud_run >= trigger_limit:
                    interrupted.set()
                    recording = True
                    recorded = list(recent)
            else:
                recorded.append(data)
                if level > threshold:
                    quiet_blocks = 0
                else:
                    quiet_blocks += 1
                if quiet_blocks >= quiet_limit or len(recorded) >= max_blocks:
                    break

    result["path"] = _save_wav(np.concatenate(recorded), out_path)


def record(seconds: float = 5, out_path: str = "outputs/mic.wav") -> str:
    print(f"recording for {seconds}s... speak now")
    audio = sd.rec(int(seconds * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype="int16")
    sd.wait()
    print("done")
    return _save_wav(audio, out_path)


def record_until_silence(
    max_seconds: float = 15,
    silence_seconds: float = 0.8,
    no_speech_seconds: float = 8,
    threshold: float = 500,
    out_path: str = "outputs/mic.wav",
) -> str:
    block_size = int(SAMPLE_RATE * BLOCK_SECONDS)
    blocks: queue.Queue = queue.Queue()

    def callback(indata, frames, time_info, status):
        blocks.put(indata.copy())

    chunks = []
    heard_speech = False
    quiet_blocks = 0
    quiet_limit = int(silence_seconds / BLOCK_SECONDS)
    no_speech_limit = int(no_speech_seconds / BLOCK_SECONDS)
    max_blocks = int(max_seconds / BLOCK_SECONDS)

    print("listening... speak now")
    with sd.InputStream(
        samplerate=SAMPLE_RATE, channels=1, dtype="int16",
        blocksize=block_size, callback=callback,
    ):
        for _ in range(max_blocks):
            data = blocks.get()
            chunks.append(data)
            level = float(np.sqrt(np.mean(data.astype(np.float32) ** 2)))
            # print(int(level))   # uncomment once to tune the threshold

            if level > threshold:
                heard_speech = True
                quiet_blocks = 0
            elif heard_speech:
                quiet_blocks += 1
                if quiet_blocks >= quiet_limit:
                    break
            elif len(chunks) > no_speech_limit:
                break
    print("done")
    return _save_wav(np.concatenate(chunks), out_path)


def play(path: str) -> None:
    with wave.open(path, "rb") as f:
        rate = f.getframerate()
        channels = f.getnchannels()
        frames = f.readframes(f.getnframes())

    audio = np.frombuffer(frames, dtype=np.int16)
    if channels > 1:
        audio = audio.reshape(-1, channels)

    sd.play(audio, rate)
    sd.wait()