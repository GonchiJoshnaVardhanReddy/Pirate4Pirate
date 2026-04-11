from __future__ import annotations

import json

import httpx
from sqlalchemy import select

from app.models.entities import Alert, Event
from app.models.session import get_session
from app.schemas.assistant import AssistantExplainRequest, AssistantExplainResponse
from app.services.rag import NonVectorRAGService, RAGEngineError, RAGValidationError
from app.utils.config import settings


class AIAssistantValidationError(ValueError):
    pass


class AIAssistantConnectionError(RuntimeError):
    pass


class AIAssistantResponseError(RuntimeError):
    pass


class AIAssistantService:
    def __init__(self) -> None:
        self._rag_service = NonVectorRAGService()

    def explain(self, request: AssistantExplainRequest) -> AssistantExplainResponse:
        alert_context = self._load_alert_context(request.alert_id)
        event_context = self._load_event_context(request.event_id)
        rag_context = self._load_rag_context(request.context_text, request.language)
        prompt = self._build_prompt(
            request=request,
            alert_context=alert_context,
            event_context=event_context,
            rag_context=rag_context,
        )

        response_text = self._call_ollama(prompt)
        parsed_json = self._parse_json_response(response_text)
        return AssistantExplainResponse.model_validate(parsed_json)

    @staticmethod
    def _load_alert_context(alert_id: int | None) -> str:
        if alert_id is None:
            return "No alert reference provided."

        with get_session() as session:
            alert = session.scalar(select(Alert).where(Alert.id == alert_id))
        if alert is None:
            raise AIAssistantValidationError(f"Alert {alert_id} does not exist.")

        return (
            f"Alert ID: {alert.id}; Source: {alert.source}; Severity: {alert.severity.value}; "
            f"Risk score: {alert.risk_score}; Title: {alert.title}; Description: {alert.description}"
        )

    @staticmethod
    def _load_event_context(event_id: int | None) -> str:
        if event_id is None:
            return "No event reference provided."

        with get_session() as session:
            event = session.scalar(select(Event).where(Event.id == event_id))
        if event is None:
            raise AIAssistantValidationError(f"Event {event_id} does not exist.")

        return (
            f"Event ID: {event.id}; Source: {event.source}; Type: {event.event_type}; "
            f"Message: {event.message}; IP: {event.ip_address}; Occurred at: {event.occurred_at.isoformat()}"
        )

    @staticmethod
    def _build_prompt(
        request: AssistantExplainRequest,
        alert_context: str,
        event_context: str,
        rag_context: str,
    ) -> str:
        return f"""
You are R.O.B.I.N (Risk Observation & Breach Intelligence Node), a cybersecurity explanation assistant.
Your role is to provide plain-language explanation and remediation guidance only.
You must NOT suggest executing commands automatically and must NOT claim actions were performed.

User language: {request.language}
Alert context: {alert_context}
Event context: {event_context}
RAG playbook context (non-vector FTS retrieval): {rag_context}
Additional context from user: {request.context_text}

Return ONLY valid JSON with this exact schema:
{{
  "summary": "short plain-language summary",
  "risk_explanation": "why this situation is risky in non-technical language",
  "remediation_steps": ["step 1", "step 2", "step 3"],
  "safety_note": "important caution for safe manual handling"
}}

Constraints:
- Keep summary concise.
- Remediation steps must be practical and human-executable.
- Do not include markdown.
""".strip()

    def _load_rag_context(self, query_text: str, language: str) -> str:
        try:
            return self._rag_service.build_assistant_context(
                query_text=query_text,
                language=language,
            )
        except RAGValidationError as exc:
            raise AIAssistantValidationError(str(exc)) from exc
        except RAGEngineError as exc:
            raise AIAssistantResponseError(str(exc)) from exc

    @staticmethod
    def _call_ollama(prompt: str) -> str:
        endpoint = f"{settings.model_url.rstrip('/')}/api/generate"
        payload = {
            "model": settings.model_name,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2},
        }

        timeout = settings.ai.request_timeout_seconds
        try:
            response = httpx.post(endpoint, json=payload, timeout=timeout)
        except httpx.RequestError as exc:
            raise AIAssistantConnectionError(
                f"Failed to reach Ollama endpoint at {endpoint}. {exc}"
            ) from exc

        if response.status_code != 200:
            raise AIAssistantResponseError(
                f"Ollama request failed with status {response.status_code}: {response.text}"
            )

        try:
            body = response.json()
        except json.JSONDecodeError as exc:
            raise AIAssistantResponseError("Ollama returned non-JSON response payload.") from exc

        model_text = body.get("response")
        if not isinstance(model_text, str) or not model_text.strip():
            raise AIAssistantResponseError("Ollama response did not include usable 'response' text.")
        return model_text.strip()

    @staticmethod
    def _parse_json_response(response_text: str) -> dict:
        candidate = response_text.strip()
        if candidate.startswith("```"):
            start = candidate.find("{")
            end = candidate.rfind("}")
            if start == -1 or end == -1 or end <= start:
                raise AIAssistantResponseError("Assistant output fence did not include valid JSON.")
            candidate = candidate[start : end + 1]

        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError as exc:
            raise AIAssistantResponseError(
                "Assistant output is not valid JSON for the required schema."
            ) from exc

        if not isinstance(parsed, dict):
            raise AIAssistantResponseError("Assistant output JSON must be an object.")
        return parsed
