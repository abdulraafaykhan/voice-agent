import threading
import time

from voice_agent.audio_io import record_until_silence, watch_and_record
from voice_agent.brain import reply
from voice_agent.ears import stt
from voice_agent.mouth import speak_stream

INTERRUPT = True


def speak_with_interruption(answer: str):
    if not INTERRUPT:
        return speak_stream(answer), None

    bot_done = threading.Event()
    interrupted = threading.Event()
    result: dict = {}

    watcher = threading.Thread(
        target=watch_and_record,
        args=(bot_done, interrupted, result),
        daemon=True,
    )
    watcher.start()

    first_sound = speak_stream(answer, stop_event=interrupted)
    bot_done.set()
    watcher.join()
    return first_sound, result.get("path")


def main():
    history = []
    mic_path = None
    print("Press Enter, then speak. I stop when you pause. Interrupt me any time (use headphones). Type q then Enter to quit.")
    while True:
        if mic_path is None:
            if input("> ").strip().lower() == "q":
                break
            mic_path = record_until_silence()

        t0 = time.perf_counter()
        user_text = stt(mic_path)
        mic_path = None
        t1 = time.perf_counter()

        if not user_text.strip():
            print("heard nothing, try again")
            continue

        answer = reply(history, user_text)
        t2 = time.perf_counter()
        print(f"you said : {user_text}")
        print(f"bot says : {answer}")

        first_sound, mic_path = speak_with_interruption(answer)
        print(
            f"ears {t1 - t0:.2f}s | brain {t2 - t1:.2f}s | first sound {first_sound:.2f}s | "
            f"wait before hearing {t2 - t0 + first_sound:.2f}s"
        )
        if mic_path:
            print("(interrupted, listening to you)")


if __name__ == "__main__":
    main()