import re

ATTACK_PATTERNS = (
    (re.compile(r"\bddos\b|\bdos\b|\bportscan\b"), "network_attacks"),
    (re.compile(r"\bssh\b|\bftp\b"), "authentication"),
    (re.compile(r"\bsql\b|\bxss\b|\bbrute\b"), "web_attacks"),
    (re.compile(r"\bbotnet\b|\bheartbleed\b"), "malware"),
)


def route_attack(log_text: str) -> str:
    text = str(log_text or "").lower()

    for pattern, category in ATTACK_PATTERNS:
        if pattern.search(text):
            return category

    return "unknown"
