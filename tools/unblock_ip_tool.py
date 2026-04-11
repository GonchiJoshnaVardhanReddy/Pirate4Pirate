from __future__ import annotations

import sys
from pathlib import Path

try:
    from scripts.ip_blocker import unblock_ip as raw_unblock_ip
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from scripts.ip_blocker import unblock_ip as raw_unblock_ip


def unblock_ip(ip: str, dry_run: bool = False) -> dict:
    safe_ip = str(ip or "").strip()
    if not safe_ip:
        return {
            "status": "skipped",
            "executed": False,
            "reason": "No IP address was provided.",
            "ip": None,
        }

    try:
        execution_result = raw_unblock_ip(safe_ip, dry_run=dry_run)
        if dry_run:
            return {
                "status": "dry_run",
                "executed": False,
                "ip": safe_ip,
                "command": str(execution_result),
            }

        stdout = getattr(execution_result, "stdout", "")
        stderr = getattr(execution_result, "stderr", "")
        return {
            "status": "executed",
            "executed": True,
            "ip": safe_ip,
            "stdout": stdout,
            "stderr": stderr,
        }
    except Exception as exc:
        return {
            "status": "error",
            "executed": False,
            "ip": safe_ip,
            "error": str(exc),
        }
