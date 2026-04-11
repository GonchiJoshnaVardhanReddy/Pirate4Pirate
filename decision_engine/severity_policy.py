from __future__ import annotations

SEVERITY_BY_CATEGORY = {
    "web_attacks": "CRITICAL",
    "malware": "CRITICAL",
    "authentication": "HIGH",
    "network_attacks": "MEDIUM",
    "unknown": "LOW",
}


def severity_policy(category: str) -> str:
    normalized = str(category or "unknown").strip().lower()
    return SEVERITY_BY_CATEGORY.get(normalized, "LOW")
