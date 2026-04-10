import sys
from pathlib import Path

try:
    from main import analyze_log
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from main import analyze_log


def build_chat_response(log_text: str) -> str:
    result = analyze_log(log_text)
    return (
        f"Attack category detected: {result['category']}\n\n"
        f"Explanation:\n{result['scenario_description']}\n\n"
        f"Impact:\n{result['impact']}\n\n"
        f"Solution:\n{result['solution']}\n\n"
        f"Detection Method:\n{result['detection_method']}"
    )


def run_chat() -> None:
    print("Offline security chatbot ready. Type 'exit' or 'quit' to stop.")
    while True:
        user_input = input("log> ").strip()
        if user_input.lower() in {"exit", "quit"}:
            print("Goodbye.")
            break
        if not user_input:
            print("Please enter a log line or type 'exit' to quit.")
            continue
        print()
        print(build_chat_response(user_input))
        print()


if __name__ == "__main__":
    run_chat()
