from rag_engine.retrieve_attack_info import retrieve_attack_info
from router.attack_router import route_attack

EXAMPLE_LOGS = (
    "SQL injection attempt detected from IP 192.168.1.10",
    "Multiple brute login attempts over SSH from 10.10.2.41",
    "portscan detected against internal subnet",
    "Normal backup completed successfully",
)


def analyze_log(log_text: str) -> dict:
    category = route_attack(log_text)
    retrieval = retrieve_attack_info(log_text)
    return {"category": category, **retrieval}


def print_advice(log_text: str) -> None:
    result = analyze_log(log_text)
    print(f"Attack category detected: {result['category']}")
    print()
    print("Explanation:")
    print(result["scenario_description"])
    print()
    print("Impact:")
    print(result["impact"])
    print()
    print("Solution:")
    print(result["solution"])
    print()
    print("Detection Method:")
    print(result["detection_method"])


if __name__ == "__main__":
    for sample in EXAMPLE_LOGS:
        print(f"Log: {sample}")
        print_advice(sample)
        print("-" * 60)
