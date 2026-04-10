from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import delete, select

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.models.entities import Event, Playbook
from app.models.session import get_session
from app.utils.config import settings

MARKER = "[demo-seed]"
SUSPICIOUS_IP = "203.0.113.200"


def _write_demo_logs() -> dict[str, Path]:
    nginx_path = settings.logs.nginx
    auth_path = settings.logs.auth
    app_path = settings.logs.application

    nginx_path.parent.mkdir(parents=True, exist_ok=True)
    auth_path.parent.mkdir(parents=True, exist_ok=True)
    app_path.parent.mkdir(parents=True, exist_ok=True)

    now = datetime.now(timezone.utc)
    nginx_lines = []
    for i in range(10):
        ts = (now - timedelta(seconds=i * 6)).strftime("%d/%b/%Y:%H:%M:%S +0000")
        nginx_lines.append(
            f'{SUSPICIOUS_IP} - - [{ts}] "POST /login HTTP/1.1" 401 182 "-" "Mozilla/5.0"'
        )

    auth_lines = []
    for i in range(6):
        ts = (now - timedelta(seconds=i * 8)).strftime("%b %d %H:%M:%S")
        auth_lines.append(
            f"{ts} srv01 sshd[1222]: Failed password for invalid user admin from {SUSPICIOUS_IP} port 54{i:03d} ssh2"
        )

    app_lines = [
        f"{now.isoformat()} ERROR {MARKER} Login anomaly score exceeded for {SUSPICIOUS_IP}",
        f"{now.isoformat()} WARNING {MARKER} Repeated failed session creation from {SUSPICIOUS_IP}",
    ]

    nginx_path.write_text("\n".join(nginx_lines) + "\n", encoding="utf-8")
    auth_path.write_text("\n".join(auth_lines) + "\n", encoding="utf-8")
    app_path.write_text("\n".join(app_lines) + "\n", encoding="utf-8")

    return {"nginx": nginx_path, "auth": auth_path, "application": app_path}


def _seed_playbooks() -> tuple[int, int]:
    playbooks = [
        {
            "name": f"{MARKER} Brute Force Login Response",
            "category": "auth",
            "language": "en",
            "trigger_condition": "Repeated failed login attempts from the same source IP",
            "remediation_steps": "1) Block suspicious IP 2) Reset affected passwords 3) Enable MFA",
        },
        {
            "name": f"{MARKER} Suspicious IP Burst Mitigation",
            "category": "network",
            "language": "en",
            "trigger_condition": "Burst of requests from one IP in a short duration",
            "remediation_steps": "1) Rate-limit endpoint 2) Block abusive IP 3) Inspect logs for impact",
        },
        {
            "name": f"{MARKER} Failed Authentication Spike",
            "category": "auth",
            "language": "en",
            "trigger_condition": "Auth failures spike above normal baseline",
            "remediation_steps": "1) Verify source regions 2) Force password reset 3) Monitor for account lockouts",
        },
    ]

    created = 0
    updated = 0
    with get_session() as session:
        for payload in playbooks:
            existing = session.scalar(select(Playbook).where(Playbook.name == payload["name"]))
            if existing is None:
                session.add(
                    Playbook(
                        name=payload["name"],
                        category=payload["category"],
                        language=payload["language"],
                        trigger_condition=payload["trigger_condition"],
                        remediation_steps=payload["remediation_steps"],
                        is_active=True,
                        version=1,
                    )
                )
                created += 1
            else:
                existing.category = payload["category"]
                existing.language = payload["language"]
                existing.trigger_condition = payload["trigger_condition"]
                existing.remediation_steps = payload["remediation_steps"]
                existing.is_active = True
                existing.version = max(existing.version, 1)
                updated += 1
        session.commit()
    return created, updated


def _seed_events() -> int:
    now = datetime.now(timezone.utc)
    with get_session() as session:
        session.execute(delete(Event).where(Event.message.like(f"{MARKER}%")))
        events = []
        for i in range(8):
            events.append(
                Event(
                    event_type="auth_failure",
                    source="auth",
                    message=f"{MARKER} failed login attempt {i} from {SUSPICIOUS_IP}",
                    ip_address=SUSPICIOUS_IP,
                    raw_payload={"marker": MARKER, "kind": "auth_failure"},
                    occurred_at=now - timedelta(minutes=1, seconds=i * 6),
                )
            )
        for i in range(20):
            events.append(
                Event(
                    event_type="app_activity",
                    source="application",
                    message=f"{MARKER} high request volume burst {i} from {SUSPICIOUS_IP}",
                    ip_address=SUSPICIOUS_IP,
                    raw_payload={"marker": MARKER, "kind": "burst"},
                    occurred_at=now - timedelta(minutes=2, seconds=i * 3),
                )
            )
        session.add_all(events)
        session.commit()
        return len(events)


def main() -> None:
    created, updated = _seed_playbooks()
    event_count = _seed_events()
    log_paths = _write_demo_logs()

    print("Demo seed complete.")
    print(f"Playbooks created: {created}")
    print(f"Playbooks updated: {updated}")
    print(f"Events seeded: {event_count}")
    print(
        "Logs written: "
        + ", ".join(f"{name}={path}" for name, path in log_paths.items())
    )


if __name__ == "__main__":
    main()
