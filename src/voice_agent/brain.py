
import os
import time
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(api_key=os.environ["GROQ_API_KEY"])
MODEL = os.getenv("GROQ_MODEL","openai/gpt-oss-20b")

SYSTEM_PROMPT = (
    "You are a friendly voice assistant. "
    "Your replies will be spoken aloud, so keep every answer under 40 words, "
    "in one to three short sentences. "
    "Do not use markdown, bullet points, emojis or special symbols. "
    "If you are not sure of a fact, or it is about something recent or something "
    "you do not recognize, say you are not sure. "
    "Never invent numbers, specifications or names."
)

def reply(history: list[dict], user_text: str) -> str:
    history.append({"role": "user", "content": user_text})
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        reasoning_effort="low",
    )

    answer = response.choices[0].message.content
    history.append({"role": "assistant", "content": answer})
    return answer
    
if __name__ == "__main__":
    history = []
    print("Type 'quit' to stop.")
    while True:
        user_text = input("you> ").strip()
        if user_text.lower() in ("quit", "exit"):
            break
        if not user_text:
            continue
        start = time.perf_counter()
        answer = reply(history, user_text)
        print(f"bot> {answer}   ({time.perf_counter() - start:.2f}s)")