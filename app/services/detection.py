from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models.entities import Alert, AlertStatus, Event, SeverityLevel
from app.models.session import get_session
from app.schemas.detection import DetectionFinding, DetectionResponse
from app.services.audit import AuditService
from app.utils.config import settings

AUTH_FAILURE_EVENT_TYPES = {"auth_failure", "auth_invalid_user", "nginx_auth_failure"}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class DetectionEngineService:
    def __init__(self) -> None:
        self._audit_service = AuditService()

    def run_detection(
        self,
        lookback_minutes: int | None = None,
        persist: bool = False,
    ) -> DetectionResponse:
        configured_minutes = settings.detection.default_lookback_minutes
        lookback = lookback_minutes if lookback_minutes is not None else configured_minutes

        window_end = utc_now()
        window_start = window_end - timedelta(minutes=lookback)

        with get_session() as session:
            events = list(
                session.scalars(
                    select(Event).where(
                        Event.occurred_at >= window_start,
                        Event.occurred_at <= window_end,
                    )
                )
            )

            findings = self._run_rules(events=events, lookback_minutes=lookback)
            alerts_created = 0
            if persist and findings:
                alerts_created = self._persist_findings_as_alerts(
                    session=session,
                    findings=findings,
                    detected_at=window_end,
                )
                session.commit()

        return DetectionResponse(
            lookback_minutes=lookback,
            window_start=window_start,
            window_end=window_end,
            evaluated_events=len(events),
            findings=findings,
            alerts_created=alerts_created,
        )

    def _run_rules(self, events: list[Event], lookback_minutes: int) -> list[DetectionFinding]:
        findings: list[DetectionFinding] = []
        findings.extend(self._detect_bruteforce(events=events, lookback_minutes=lookback_minutes))
        findings.extend(self._detect_suspicious_ip_burst(events=events, lookback_minutes=lookback_minutes))
        findings.extend(
            self._detect_failed_auth_spike(events=events, lookback_minutes=lookback_minutes)
        )
        return findings

    def _detect_bruteforce(
        self,
        events: list[Event],
        lookback_minutes: int,
    ) -> list[DetectionFinding]:
        grouped: dict[str, list[Event]] = defaultdict(list)
        for event in events:
            if event.event_type not in AUTH_FAILURE_EVENT_TYPES:
                continue
            if not event.ip_address:
                continue
            grouped[event.ip_address].append(event)

        threshold = settings.detection.bruteforce_attempt_threshold
        findings: list[DetectionFinding] = []

        for ip_address, ip_events in grouped.items():
            if len(ip_events) < threshold:
                continue

            ordered = sorted(ip_events, key=lambda value: value.occurred_at)
            attempts = len(ordered)
            risk_score = min(
                100,
                60 + ((attempts - threshold + 1) * 6),
            )
            findings.append(
                DetectionFinding(
                    rule_id="bruteforce",
                    title=f"Possible brute-force attack from {ip_address}",
                    description=(
                        f"{attempts} authentication failures were detected from {ip_address} "
                        f"in the last {lookback_minutes} minutes."
                    ),
                    source="detection_engine.auth",
                    risk_score=risk_score,
                    severity=self._map_severity(risk_score),
                    evidence={
                        "ip_address": ip_address,
                        "failed_attempts": attempts,
                        "first_seen": ordered[0].occurred_at.isoformat(),
                        "last_seen": ordered[-1].occurred_at.isoformat(),
                        "threshold": threshold,
                    },
                    related_event_ids=[event.id for event in ordered][
                        : settings.detection.max_related_event_ids
                    ],
                )
            )

        return findings

    def _detect_suspicious_ip_burst(
        self,
        events: list[Event],
        lookback_minutes: int,
    ) -> list[DetectionFinding]:
        grouped: dict[str, list[Event]] = defaultdict(list)
        for event in events:
            if not event.ip_address:
                continue
            grouped[event.ip_address].append(event)

        threshold = settings.detection.ip_burst_event_threshold
        findings: list[DetectionFinding] = []

        for ip_address, ip_events in grouped.items():
            event_count = len(ip_events)
            if event_count < threshold:
                continue

            source_count = len({event.source for event in ip_events})
            risk_score = min(100, 45 + ((event_count - threshold + 1) * 4) + (source_count * 3))
            findings.append(
                DetectionFinding(
                    rule_id="suspicious_ip_burst",
                    title=f"Suspicious activity burst from {ip_address}",
                    description=(
                        f"{event_count} events were generated by {ip_address} across "
                        f"{source_count} log source(s) in {lookback_minutes} minutes."
                    ),
                    source="detection_engine.network",
                    risk_score=risk_score,
                    severity=self._map_severity(risk_score),
                    evidence={
                        "ip_address": ip_address,
                        "event_count": event_count,
                        "source_count": source_count,
                        "threshold": threshold,
                    },
                    related_event_ids=[event.id for event in ip_events][
                        : settings.detection.max_related_event_ids
                    ],
                )
            )

        return findings

    def _detect_failed_auth_spike(
        self,
        events: list[Event],
        lookback_minutes: int,
    ) -> list[DetectionFinding]:
        failed_auth_events = [event for event in events if event.event_type in AUTH_FAILURE_EVENT_TYPES]
        threshold = settings.detection.auth_failure_spike_threshold

        if len(failed_auth_events) < threshold:
            return []

        ip_counter = Counter(event.ip_address for event in failed_auth_events if event.ip_address)
        top_ips = [
            {"ip": ip_address, "failures": count}
            for ip_address, count in ip_counter.most_common(5)
        ]
        risk_score = min(100, 55 + ((len(failed_auth_events) - threshold + 1) * 3))

        return [
            DetectionFinding(
                rule_id="failed_auth_spike",
                title="Failed authentication spike detected",
                description=(
                    f"{len(failed_auth_events)} failed authentication events were detected "
                    f"in the last {lookback_minutes} minutes."
                ),
                source="detection_engine.auth",
                risk_score=risk_score,
                severity=self._map_severity(risk_score),
                evidence={
                    "failed_auth_events": len(failed_auth_events),
                    "unique_ips": len(ip_counter),
                    "top_ips": top_ips,
                    "threshold": threshold,
                },
                related_event_ids=[event.id for event in failed_auth_events][
                    : settings.detection.max_related_event_ids
                ],
            )
        ]

    def _persist_findings_as_alerts(
        self,
        session,
        findings: list[DetectionFinding],
        detected_at: datetime,
    ) -> int:
        alerts: list[Alert] = []
        for finding in findings:
            alert = Alert(
                title=finding.title,
                description=f"{finding.description} | Evidence: {finding.evidence}",
                source=finding.source,
                severity=finding.severity,
                risk_score=finding.risk_score,
                status=AlertStatus.open,
                detected_at=detected_at,
            )
            alerts.append(alert)

        session.add_all(alerts)
        session.flush()

        for finding, alert in zip(findings, alerts, strict=True):
            finding.generated_alert_id = alert.id
            self._audit_service.write_log(
                session=session,
                actor_type="system",
                actor_id="detection_engine",
                action="alert_generated",
                entity_type="alert",
                entity_id=str(alert.id),
                reason=finding.description,
                evidence={
                    "rule_id": finding.rule_id,
                    "source": finding.source,
                    "risk_score": finding.risk_score,
                    "severity": finding.severity.value,
                    "related_event_ids": finding.related_event_ids,
                    "finding_evidence": finding.evidence,
                },
                rollback_supported=False,
                rollback_of_action_id=None,
                status="success",
            )

        return len(alerts)

    @staticmethod
    def _map_severity(risk_score: int) -> SeverityLevel:
        thresholds = settings.risk_thresholds
        if risk_score >= thresholds.critical:
            return SeverityLevel.critical
        if risk_score >= thresholds.high:
            return SeverityLevel.high
        if risk_score >= thresholds.medium:
            return SeverityLevel.medium
        return SeverityLevel.low
