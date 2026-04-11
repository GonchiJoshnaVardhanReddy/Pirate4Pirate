from __future__ import annotations

import sys
from pathlib import Path

try:
    from scripts.ip_blocker import block_ip as raw_block_ip
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from scripts.ip_blocker import block_ip as raw_block_ip

BLOCKABLE_SEVERITIES = {"HIGH", "CRITICAL"}


def block_ip(ip: str, severity: str = "LOW", dry_run: bool = False) -> dict:
    normalized_severity = str(severity or "LOW").strip().upper()
    safe_ip = str(ip or "").strip()

    if not safe_ip:
        return {
            "status": "skipped",
            "executed": False,
            "reason": "No IP address was provided.",
            "ip": None,
            "severity": normalized_severity,
        }

    if normalized_severity not in BLOCKABLE_SEVERITIES:
        return {
            "status": "skipped",
            "executed": False,
            "reason": f"Severity {normalized_severity} does not allow automatic blocking.",
            "ip": safe_ip,
            "severity": normalized_severity,
        }

    try:
        execution_result = raw_block_ip(safe_ip, dry_run=dry_run)
        if dry_run:
            return {
                "status": "dry_run",
                "executed": False,
                "ip": safe_ip,
                "severity": normalized_severity,
                "command": str(execution_result),
            }

        stdout = getattr(execution_result, "stdout", "")
        stderr = getattr(execution_result, "stderr", "")
        return {
            "status": "executed",
            "executed": True,
            "ip": safe_ip,
            "severity": normalized_severity,
            "stdout": stdout,
            "stderr": stderr,
        }
    except Exception as exc:
        return {
            "status": "error",
            "executed": False,
            "ip": safe_ip,
            "severity": normalized_severity,
            "error": str(exc),
        }
