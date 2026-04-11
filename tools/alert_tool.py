from __future__ import annotations

import os
from datetime import datetime
from typing import Any

import requests

ALERT_ENDPOINT = os.getenv("DASHBOARD_ALERT_ENDPOINT", "http://127.0.0.1:8000/alerts")


def _build_alert_payload(result: dict[str, Any]) -> dict[str, Any]:
    return {
        "title": "Security Incident Detected",
        "description": result.get("explanation"),
        "severity": result.get("severity"),
        "category": result.get("category"),
        "source_ip": result.get("ip"),
        "blocked": bool(result.get("blocked", False)),
        "recommended_action": result.get("solution", ""),
        "timestamp": datetime.utcnow().isoformat(),
    }


def send_alert(alert_data: dict[str, Any], endpoint: str | None = None, timeout_seconds: float = 5.0) -> dict:
    target_endpoint = (endpoint or ALERT_ENDPOINT).strip()
    alert_payload = _build_alert_payload(alert_data)
    try:
        response = requests.post(target_endpoint, json=alert_payload, timeout=timeout_seconds)
        response.raise_for_status()
        return {"status": "alert_sent"}
    except requests.RequestException as exc:
        print(
            f"alert failed to send due to a network issue with the dashboard endpoint: {exc}"
        )
        return {"status": "alert_failed", "error": str(exc)}


def test_alert() -> dict:
    return send_alert(
        {
            "category": "test",
            "severity": "LOW",
            "explanation": "dashboard alert pipeline working",
            "solution": "No action required",
            "blocked": False,
        }
    )
