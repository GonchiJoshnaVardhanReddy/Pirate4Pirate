"""API layer: route registration and endpoint modules."""

from fastapi import APIRouter

from app.api.actions import router as actions_router
from app.api.alerts import router as alerts_router
from app.api.assistant import router as assistant_router
from app.api.auth import router as auth_router
from app.api.audit import router as audit_router
from app.api.detection import router as detection_router
from app.api.events import router as events_router
from app.api.ingestion import router as ingestion_router
from app.api.rag import router as rag_router
from app.api.realtime import router as realtime_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(alerts_router)
api_router.include_router(events_router)
api_router.include_router(ingestion_router)
api_router.include_router(detection_router)
api_router.include_router(actions_router)
api_router.include_router(audit_router)
api_router.include_router(assistant_router)
api_router.include_router(rag_router)
api_router.include_router(realtime_router)

core_router = APIRouter()
core_router.include_router(auth_router)
core_router.include_router(alerts_router)
core_router.include_router(events_router)
core_router.include_router(actions_router)
core_router.include_router(assistant_router)
core_router.include_router(realtime_router)

__all__ = ["api_router", "core_router"]
