from __future__ import annotations

import re
import sys
from pathlib import Path

try:
    from decision_engine.severity_policy import severity_policy
    from rag_engine.retrieve_attack_info import retrieve_attack_info
    from router.attack_router import route_attack
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from decision_engine.severity_policy import severity_policy
    from rag_engine.retrieve_attack_info import retrieve_attack_info
    from router.attack_router import route_attack

IPV4_PATTERN = re.compile(r"(?:[0-9]{1,3}\.){3}[0-9]{1,3}")


def extract_ip(log_text: str) -> str | None:
    ip_match = re.search(r"(?:\d{1,3}\.){3}\d{1,3}", str(log_text or ""))
    return ip_match.group(0) if ip_match else None


def analyze_log(log_text: str) -> dict:
    print("DEBUG ANALYZE INPUT:", log_text)
    if not str(log_text or "").strip():
        return {
            "category": "unknown",
            "severity": "LOW",
            "ip": None,
            "explanation": "Empty log received",
            "solution": "",
            "detection_method": "",
        }

    category = route_attack(log_text)
    if not category:
        category = "unknown"

    knowledge = retrieve_attack_info(log_text)
    severity = severity_policy(category)
    return {
        "category": category,
        "severity": severity,
        "explanation": knowledge.get("scenario_description", ""),
        "impact": knowledge.get("impact", ""),
        "solution": knowledge.get("solution", ""),
        "detection_method": knowledge.get("detection_method", ""),
        "ip": extract_ip(log_text),
    }
