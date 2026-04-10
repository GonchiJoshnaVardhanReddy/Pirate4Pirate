import json
import re
from functools import lru_cache
from pathlib import Path

KNOWLEDGE_PATH = Path(__file__).resolve().parents[1] / "datasets" / "knowledge" / "attack_knowledge.json"
KEYWORD_PATTERNS = (
    ("ddos", re.compile(r"\bddos\b")),
    ("dos", re.compile(r"\bdos\b")),
    ("portscan", re.compile(r"\bportscan\b")),
    ("ssh", re.compile(r"\bssh\b")),
    ("ftp", re.compile(r"\bftp\b")),
    ("sql", re.compile(r"\bsql\b")),
    ("xss", re.compile(r"\bxss\b")),
    ("brute", re.compile(r"\bbrute\b")),
    ("botnet", re.compile(r"\bbotnet\b")),
    ("heartbleed", re.compile(r"\bheartbleed\b")),
)
NORMALIZED_KEYS = ("scenario_description", "solution", "impact", "detection_method")
FALLBACK_RESPONSE = {
    "scenario_description": "No exact knowledge entry found for this log yet.",
    "solution": "Inspect related logs, isolate suspicious systems, and apply security updates.",
    "impact": "Potential security impact requires administrator review.",
    "detection_method": "Correlate firewall, authentication, and web logs for repeated indicators.",
}


def _detect_keyword(log_text: str) -> str | None:
    text = str(log_text or "").lower()
    for keyword, pattern in KEYWORD_PATTERNS:
        if pattern.search(text):
            return keyword
    return None


def _normalize_entry(entry: dict) -> dict:
    normalized = {}
    for key in NORMALIZED_KEYS:
        value = str(entry.get(key, "")).strip()
        normalized[key] = value if value else FALLBACK_RESPONSE[key]
    return normalized


@lru_cache(maxsize=1)
def _load_knowledge_entries_cached() -> tuple[dict, ...]:
    with KNOWLEDGE_PATH.open("r", encoding="utf-8") as knowledge_file:
        data = json.load(knowledge_file)

    if not isinstance(data, list):
        raise ValueError("Knowledge data must be a list.")

    if not all(isinstance(entry, dict) for entry in data):
        raise ValueError("Knowledge list entries must be dictionaries.")

    return tuple(data)


def _load_knowledge_entries() -> tuple[dict, ...] | None:
    try:
        return _load_knowledge_entries_cached()
    except (FileNotFoundError, OSError, json.JSONDecodeError, TypeError, ValueError):
        return None


_load_knowledge_entries.cache_clear = _load_knowledge_entries_cached.cache_clear


def retrieve_attack_info(log_text: str) -> dict:
    keyword = _detect_keyword(log_text)
    if not keyword:
        return dict(FALLBACK_RESPONSE)

    data = _load_knowledge_entries()
    if data is None:
        return dict(FALLBACK_RESPONSE)

    for entry in data:
        if not isinstance(entry, dict):
            return dict(FALLBACK_RESPONSE)
        title = str(entry.get("title", "")).lower()
        attack_type = str(entry.get("attack_type", "")).lower()
        if keyword in title or keyword in attack_type:
            return _normalize_entry(entry)

    return dict(FALLBACK_RESPONSE)
