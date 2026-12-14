print("offline.py loaded")

import sys
import time

from voice_agent.brain import reply
from voice_agent.ears import stt
from voice_agent.mouth import tts


def run_turn(history: list[dict], audio_path: str, out_path: str = "outputs/answer.wav") -> str | None:
    t0 = time.perf_counter()
    user_text = stt(audio_path)
    t1 = time.perf_counter()

    if not user_text.strip():
        print("heard nothing, try again")
        return None

    answer = reply(history, user_text)
    t2 = time.perf_counter()
    tts(answer, out_path)
    t3 = time.perf_counter()

    print(f"you said : {user_text}")
    print(f"bot says : {answer}")
    print(f"ears {t1 - t0:.2f}s | brain {t2 - t1:.2f}s | mouth {t3 - t2:.2f}s | total {t3 - t0:.2f}s")
    return out_path


if __name__ == "__main__":
    audio = sys.argv[1] if len(sys.argv) > 1 else "samples/hello.wav"
    run_turn([], audio)

