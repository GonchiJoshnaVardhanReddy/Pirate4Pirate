from __future__ import annotations

import ipaddress
import json
import re
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.entities import Event
from app.models.session import get_session
from app.schemas.events import IngestionResponse, LogSource, NormalizedEvent, ParsedLogBatch
from app.utils.config import settings

IPV4_PATTERN = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
NGINX_LOG_PATTERN = re.compile(
    r'(?P<ip>\S+)\s+\S+\s+\S+\s+\[(?P<time>[^\]]+)\]\s+"(?P<request>[^"]*)"\s+'
    r"(?P<status>\d{3})\s+(?P<body_bytes>\S+)\s+"
    r'"(?P<referrer>[^"]*)"\s+"(?P<user_agent>[^"]*)"'
)
AUTH_SYSLOG_PATTERN = re.compile(
    r"^(?P<timestamp>[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+"
    r"(?P<host>\S+)\s+(?P<process>[\w\-/]+)(?:\[\d+\])?:\s+(?P<message>.+)$"
)
APP_LOG_PATTERN = re.compile(
    r"^(?:(?P<timestamp>\d{4}-\d{2}-\d{2}[ T][0-9:,.\-+Z:]+)\s+)?"
    r"(?:(?P<level>[A-Z]+)\s+)?(?P<message>.+)$"
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _extract_ip(text: str) -> str | None:
    for candidate in IPV4_PATTERN.findall(text):
        try:
            ipaddress.ip_address(candidate)
            return candidate
        except ValueError:
            continue
    return None


def _parse_iso_datetime(value: str) -> datetime | None:
    normalized = value.strip().replace(",", ".")
    if normalized.endswith("Z"):
        normalized = f"{normalized[:-1]}+00:00"

    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None

    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


class NginxLogParser:
    def parse_line(self, line: str) -> NormalizedEvent | None:
        match = NGINX_LOG_PATTERN.match(line)
        if not match:
            return None

        status = int(match.group("status"))
        timestamp = datetime.strptime(match.group("time"), "%d/%b/%Y:%H:%M:%S %z")
        request_line = match.group("request")
        method, path, protocol = ("", "", "")
        request_parts = request_line.split()
        if len(request_parts) == 3:
            method, path, protocol = request_parts

        if status in {401, 403}:
            event_type = "nginx_auth_failure"
        elif status >= 500:
            event_type = "nginx_server_error"
        elif status == 404:
            event_type = "nginx_not_found"
        else:
            event_type = "nginx_access"

        message = f"Nginx {method} {path} returned HTTP {status}"

        return NormalizedEvent(
            source=LogSource.nginx,
            event_type=event_type,
            message=message,
            ip_address=match.group("ip"),
            occurred_at=timestamp,
            raw_payload={
                "request": request_line,
                "method": method,
                "path": path,
                "protocol": protocol,
                "status": status,
                "body_bytes": match.group("body_bytes"),
                "referrer": match.group("referrer"),
                "user_agent": match.group("user_agent"),
            },
        )


class AuthLogParser:
    def parse_line(self, line: str) -> NormalizedEvent | None:
        match = AUTH_SYSLOG_PATTERN.match(line)
        timestamp = _utc_now()
        message = line
        payload: dict[str, str] = {}

        if match:
            parsed = datetime.strptime(match.group("timestamp"), "%b %d %H:%M:%S")
            timestamp = parsed.replace(year=_utc_now().year, tzinfo=timezone.utc)
            message = match.group("message")
            payload = {
                "host": match.group("host"),
                "process": match.group("process"),
            }

        message_lower = message.lower()
        if "failed password" in message_lower or "authentication failure" in message_lower:
            event_type = "auth_failure"
        elif "invalid user" in message_lower:
            event_type = "auth_invalid_user"
        elif "accepted password" in message_lower or "session opened" in message_lower:
            event_type = "auth_success"
        else:
            event_type = "auth_activity"

        ip_address = _extract_ip(message)
        normalized_message = f"Auth log: {message}"

        return NormalizedEvent(
            source=LogSource.auth,
            event_type=event_type,
            message=normalized_message,
            ip_address=ip_address,
            occurred_at=timestamp,
            raw_payload={
                "raw_message": message,
                **payload,
            },
        )


class ApplicationLogParser:
    def parse_line(self, line: str) -> NormalizedEvent | None:
        stripped = line.strip()
        if not stripped:
            return None

        if stripped.startswith("{") and stripped.endswith("}"):
            event = self._parse_json_line(stripped)
            if event:
                return event

        return self._parse_plain_line(stripped)

    def _parse_json_line(self, line: str) -> NormalizedEvent | None:
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            return None

        if not isinstance(payload, dict):
            return None

        timestamp_candidate = (
            payload.get("timestamp") or payload.get("time") or payload.get("ts")
        )
        timestamp = _utc_now()
        if isinstance(timestamp_candidate, str):
            parsed = _parse_iso_datetime(timestamp_candidate)
            if parsed:
                timestamp = parsed

        message_candidate = payload.get("message") or payload.get("msg")
        message = message_candidate if isinstance(message_candidate, str) else line

        event_type_candidate = payload.get("event_type")
        level_candidate = payload.get("level") or payload.get("severity")
        level = level_candidate.lower() if isinstance(level_candidate, str) else ""
        if isinstance(event_type_candidate, str):
            event_type = event_type_candidate
        elif level in {"error", "critical"}:
            event_type = "app_error"
        elif level in {"warning", "warn"}:
            event_type = "app_warning"
        else:
            event_type = "app_activity"

        ip_field = payload.get("ip") or payload.get("ip_address") or payload.get("client_ip")
        ip_address = ip_field if isinstance(ip_field, str) else _extract_ip(message)

        return NormalizedEvent(
            source=LogSource.application,
            event_type=event_type,
            message=f"Application log: {message}",
            ip_address=ip_address,
            occurred_at=timestamp,
            raw_payload=payload,
        )

    def _parse_plain_line(self, line: str) -> NormalizedEvent | None:
        match = APP_LOG_PATTERN.match(line)
        if not match:
            return None

        timestamp = _utc_now()
        timestamp_candidate = match.group("timestamp")
        if timestamp_candidate:
            parsed = _parse_iso_datetime(timestamp_candidate)
            if parsed:
                timestamp = parsed

        level_candidate = match.group("level")
        level = level_candidate.lower() if level_candidate else ""
        message = match.group("message")

        if level in {"error", "critical"}:
            event_type = "app_error"
        elif level in {"warning", "warn"}:
            event_type = "app_warning"
        else:
            event_type = "app_activity"

        return NormalizedEvent(
            source=LogSource.application,
            event_type=event_type,
            message=f"Application log: {message}",
            ip_address=_extract_ip(message),
            occurred_at=timestamp,
            raw_payload={"level": level if level else "unknown", "raw_line": line},
        )


class LogIngestionService:
    def __init__(self) -> None:
        self._source_paths: dict[LogSource, Path] = {
            LogSource.nginx: settings.logs.nginx,
            LogSource.auth: settings.logs.auth,
            LogSource.application: settings.logs.application,
        }
        self._parsers = {
            LogSource.nginx: NginxLogParser(),
            LogSource.auth: AuthLogParser(),
            LogSource.application: ApplicationLogParser(),
        }

    def ingest_logs(
        self,
        source: LogSource | None = None,
        max_lines_per_file: int | None = None,
        persist: bool = False,
        include_events: bool = True,
    ) -> IngestionResponse:
        selected_sources = [source] if source else list(self._source_paths.keys())
        batches: list[ParsedLogBatch] = []
        total_parsed = 0
        total_skipped = 0
        persisted_count = 0

        with get_session() as session:
            for current_source in selected_sources:
                parsed_events, total_lines, skipped_count = self._parse_source(
                    source=current_source,
                    max_lines_per_file=max_lines_per_file,
                )
                if persist and parsed_events:
                    persisted_count += len(self._persist_events(session=session, events=parsed_events))

                parsed_count = len(parsed_events)
                total_parsed += parsed_count
                total_skipped += skipped_count

                batches.append(
                    ParsedLogBatch(
                        source=current_source,
                        file_path=str(self._source_paths[current_source]),
                        total_lines=total_lines,
                        parsed_count=parsed_count,
                        skipped_count=skipped_count,
                        events=parsed_events if include_events else [],
                    )
                )

            if persist:
                session.commit()

        return IngestionResponse(
            batches=batches,
            total_parsed=total_parsed,
            total_skipped=total_skipped,
            persisted_count=persisted_count,
        )

    def _parse_source(
        self,
        source: LogSource,
        max_lines_per_file: int | None,
    ) -> tuple[list[NormalizedEvent], int, int]:
        file_path = self._source_paths[source]
        if not file_path.exists():
            raise FileNotFoundError(f"Configured log file for '{source.value}' not found: {file_path}")

        parser = self._parsers[source]
        lines = self._read_lines(file_path=file_path, max_lines=max_lines_per_file)
        events: list[NormalizedEvent] = []
        skipped_count = 0

        for line in lines:
            if not line.strip():
                skipped_count += 1
                continue

            parsed_event = parser.parse_line(line)
            if parsed_event is None:
                skipped_count += 1
                continue

            events.append(parsed_event)

        return events, len(lines), skipped_count

    @staticmethod
    def _read_lines(file_path: Path, max_lines: int | None) -> list[str]:
        with file_path.open("r", encoding="utf-8", errors="replace") as log_file:
            if max_lines is None:
                return [line.rstrip("\n") for line in log_file]
            if max_lines <= 0:
                raise ValueError("max_lines must be greater than 0 when provided.")
            return [line.rstrip("\n") for line in deque(log_file, maxlen=max_lines)]

    @staticmethod
    def _persist_events(session: Session, events: list[NormalizedEvent]) -> list[int]:
        db_events = [
            Event(
                event_type=event.event_type,
                source=event.source.value,
                message=event.message,
                ip_address=event.ip_address,
                raw_payload=event.raw_payload,
                occurred_at=event.occurred_at,
            )
            for event in events
        ]
        session.add_all(db_events)
        session.flush()

        persisted_ids = [event.id for event in db_events]
        for normalized_event, persisted_id in zip(events, persisted_ids, strict=True):
            normalized_event.event_id = persisted_id

        return persisted_ids
