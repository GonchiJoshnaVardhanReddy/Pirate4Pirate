from __future__ import annotations

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.entities import Alert, AlertStatus, Event, SeverityLevel
from app.schemas.monitoring import AlertListResponse, AlertRecord, EventListResponse, EventRecord


class MonitoringService:
    def list_alerts(
        self,
        session: Session,
        limit: int,
        offset: int = 0,
        status: AlertStatus | None = None,
        severity: SeverityLevel | None = None,
        source: str | None = None,
    ) -> AlertListResponse:
        filters = []
        if status is not None:
            filters.append(Alert.status == status)
        if severity is not None:
            filters.append(Alert.severity == severity)
        if source:
            filters.append(Alert.source == source)

        base_query: Select = select(Alert)
        count_query = select(func.count(Alert.id))
        if filters:
            base_query = base_query.where(*filters)
            count_query = count_query.where(*filters)

        total = session.scalar(count_query) or 0
        alerts = list(
            session.scalars(
                base_query.order_by(Alert.detected_at.desc()).offset(offset).limit(limit)
            )
        )
        return AlertListResponse(
            total=total,
            items=[AlertRecord.model_validate(alert) for alert in alerts],
        )

    def list_events(
        self,
        session: Session,
        limit: int,
        offset: int = 0,
        source: str | None = None,
        event_type: str | None = None,
        alert_id: int | None = None,
    ) -> EventListResponse:
        filters = []
        if source:
            filters.append(Event.source == source)
        if event_type:
            filters.append(Event.event_type == event_type)
        if alert_id is not None:
            filters.append(Event.alert_id == alert_id)

        base_query: Select = select(Event)
        count_query = select(func.count(Event.id))
        if filters:
            base_query = base_query.where(*filters)
            count_query = count_query.where(*filters)

        total = session.scalar(count_query) or 0
        events = list(
            session.scalars(
                base_query.order_by(Event.occurred_at.desc()).offset(offset).limit(limit)
            )
        )
        return EventListResponse(
            total=total,
            items=[EventRecord.model_validate(event) for event in events],
        )
