from __future__ import annotations

import ipaddress
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Action, ActionStatus, Alert, BlockedIP
from app.models.session import get_session
from app.schemas.actions import (
    ActionExecutionResponse,
    BlockedIPRecord,
    BlockIPRequest,
    RunScanRequest,
    UnblockIPRequest,
)
from app.schemas.audit import RollbackActionRequest
from app.services.audit import AuditService
from app.utils.config import settings


class ActionValidationError(ValueError):
    pass


class ActionConflictError(RuntimeError):
    pass


class ActionNotFoundError(RuntimeError):
    pass


class ActionExecutionError(RuntimeError):
    pass


@dataclass
class CommandResult:
    command_executed: bool
    success: bool
    message: str


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ActionEngineService:
    def __init__(self) -> None:
        self._audit_service = AuditService()

    def block_ip(self, payload: BlockIPRequest) -> ActionExecutionResponse:
        ip_address = self._normalize_ip(payload.ip_address)
        self._validate_firewall_templates()
        with get_session() as session:
            self._validate_alert_id(session, payload.alert_id)
            return self._execute_block_ip(
                session=session,
                payload=payload,
                ip_address=ip_address,
                rollback_of_action_id=None,
                original_action=None,
            )

    def unblock_ip(self, payload: UnblockIPRequest) -> ActionExecutionResponse:
        ip_address = self._normalize_ip(payload.ip_address)
        self._validate_firewall_templates()
        with get_session() as session:
            self._validate_alert_id(session, payload.alert_id)
            return self._execute_unblock_ip(
                session=session,
                payload=payload,
                ip_address=ip_address,
                rollback_of_action_id=None,
                original_action=None,
            )

    def run_scan(self, payload: RunScanRequest) -> ActionExecutionResponse:
        self._validate_command(settings.firewall.scan_command)
        with get_session() as session:
            self._validate_alert_id(session, payload.alert_id)
            actor_type, actor_id = self._resolve_actor(payload.triggered_by)
            command = settings.firewall.scan_command.strip()

            action = Action(
                alert_id=payload.alert_id,
                action_type="run_scan",
                target=payload.target,
                status=ActionStatus.pending,
                triggered_by=payload.triggered_by,
                reason=payload.reason,
                rollback_of_action_id=None,
                executed_at=utc_now(),
            )
            session.add(action)
            session.flush()

            try:
                command_result = self._execute_command(command, respect_firewall_flag=False)
            except ActionExecutionError as exc:
                action.status = ActionStatus.failed
                action.result_message = str(exc)
                audit_log = self._audit_service.write_log(
                    session=session,
                    actor_type=actor_type,
                    actor_id=actor_id,
                    action="run_scan",
                    entity_type="action",
                    entity_id=str(action.id),
                    reason=payload.reason,
                    evidence={
                        "target": payload.target,
                        "command": command,
                        "command_executed": True,
                        "error": str(exc),
                    },
                    rollback_supported=False,
                    rollback_of_action_id=None,
                    status=action.status.value,
                )
                session.commit()
                raise ActionExecutionError(str(exc)) from exc

            if not command_result.success:
                action.status = ActionStatus.failed
                action.result_message = command_result.message
                self._audit_service.write_log(
                    session=session,
                    actor_type=actor_type,
                    actor_id=actor_id,
                    action="run_scan",
                    entity_type="action",
                    entity_id=str(action.id),
                    reason=payload.reason,
                    evidence={
                        "target": payload.target,
                        "command": command,
                        "command_executed": command_result.command_executed,
                        "error": command_result.message,
                    },
                    rollback_supported=False,
                    rollback_of_action_id=None,
                    status=action.status.value,
                )
                session.commit()
                raise ActionExecutionError(command_result.message)

            action.status = ActionStatus.success
            action.result_message = command_result.message
            audit_log = self._audit_service.write_log(
                session=session,
                actor_type=actor_type,
                actor_id=actor_id,
                action="run_scan",
                entity_type="action",
                entity_id=str(action.id),
                reason=payload.reason,
                evidence={
                    "target": payload.target,
                    "command": command,
                    "command_executed": command_result.command_executed,
                    "result": command_result.message,
                },
                rollback_supported=False,
                rollback_of_action_id=None,
                status=action.status.value,
            )
            session.commit()
            session.refresh(action)

            return ActionExecutionResponse(
                action_id=action.id,
                action_type=action.action_type,
                status=action.status,
                target=action.target,
                result_message=action.result_message or "",
                command_executed=command_result.command_executed,
                rollback_of_action_id=action.rollback_of_action_id,
                audit_log_id=audit_log.id,
                blocked_ip=None,
            )

    def rollback_action(
        self,
        action_id: int,
        payload: RollbackActionRequest,
    ) -> ActionExecutionResponse:
        if action_id <= 0:
            raise ActionValidationError("action_id must be a positive integer.")

        with get_session() as session:
            original_action = session.scalar(select(Action).where(Action.id == action_id))
            if original_action is None:
                raise ActionNotFoundError(f"Action {action_id} does not exist.")
            if original_action.status == ActionStatus.reverted:
                raise ActionConflictError(f"Action {action_id} is already marked as reverted.")
            if original_action.status != ActionStatus.success:
                raise ActionConflictError(
                    f"Action {action_id} cannot be rolled back because status is '{original_action.status.value}'."
                )
            if original_action.rollback_of_action_id is not None:
                raise ActionValidationError("Rollback actions cannot be rolled back again.")
            if original_action.action_type not in {"block_ip", "unblock_ip"}:
                raise ActionValidationError(
                    "Rollback is only supported for successful block_ip/unblock_ip actions."
                )
            if not original_action.target:
                raise ActionValidationError(
                    f"Action {action_id} has no target value and cannot be rolled back."
                )

            existing_rollback = session.scalar(
                select(Action.id).where(
                    Action.rollback_of_action_id == original_action.id,
                    Action.status.in_([ActionStatus.pending, ActionStatus.success]),
                )
            )
            if existing_rollback is not None:
                raise ActionConflictError(
                    f"Action {action_id} already has a rollback operation ({existing_rollback})."
                )

            if original_action.action_type == "block_ip":
                rollback_payload = UnblockIPRequest(
                    ip_address=original_action.target,
                    reason=payload.reason,
                    alert_id=original_action.alert_id,
                    triggered_by=payload.triggered_by,
                )
                return self._execute_unblock_ip(
                    session=session,
                    payload=rollback_payload,
                    ip_address=original_action.target,
                    rollback_of_action_id=original_action.id,
                    original_action=original_action,
                )

            rollback_payload = BlockIPRequest(
                ip_address=original_action.target,
                reason=payload.reason,
                alert_id=original_action.alert_id,
                triggered_by=payload.triggered_by,
            )
            return self._execute_block_ip(
                session=session,
                payload=rollback_payload,
                ip_address=original_action.target,
                rollback_of_action_id=original_action.id,
                original_action=original_action,
            )

    def _execute_block_ip(
        self,
        session: Session,
        payload: BlockIPRequest,
        ip_address: str,
        rollback_of_action_id: int | None,
        original_action: Action | None,
    ) -> ActionExecutionResponse:
        actor_type, actor_id = self._resolve_actor(payload.triggered_by)

        existing = session.scalar(select(BlockedIP).where(BlockedIP.ip_address == ip_address))
        if existing and existing.is_active:
            raise ActionConflictError(f"IP {ip_address} is already blocked.")

        command = settings.firewall.block_command_template.format(ip=ip_address)
        action_type_label = "rollback_unblock_ip" if rollback_of_action_id else "block_ip"
        action = Action(
            alert_id=payload.alert_id,
            action_type="block_ip",
            target=ip_address,
            status=ActionStatus.pending,
            triggered_by=payload.triggered_by,
            reason=payload.reason,
            rollback_of_action_id=rollback_of_action_id,
            executed_at=utc_now(),
        )
        session.add(action)
        session.flush()

        try:
            command_result = self._execute_command(command, respect_firewall_flag=True)
        except ActionExecutionError as exc:
            action.status = ActionStatus.failed
            action.result_message = str(exc)
            self._audit_service.write_log(
                session=session,
                actor_type=actor_type,
                actor_id=actor_id,
                action=action_type_label,
                entity_type="action",
                entity_id=str(action.id),
                reason=payload.reason,
                evidence={
                    "ip_address": ip_address,
                    "command": command,
                    "command_executed": True,
                    "error": str(exc),
                },
                rollback_supported=rollback_of_action_id is None,
                rollback_of_action_id=rollback_of_action_id,
                status=action.status.value,
            )
            session.commit()
            raise ActionExecutionError(str(exc)) from exc

        if not command_result.success:
            action.status = ActionStatus.failed
            action.result_message = command_result.message
            self._audit_service.write_log(
                session=session,
                actor_type=actor_type,
                actor_id=actor_id,
                action=action_type_label,
                entity_type="action",
                entity_id=str(action.id),
                reason=payload.reason,
                evidence={
                    "ip_address": ip_address,
                    "command": command,
                    "command_executed": command_result.command_executed,
                    "error": command_result.message,
                },
                rollback_supported=rollback_of_action_id is None,
                rollback_of_action_id=rollback_of_action_id,
                status=action.status.value,
            )
            session.commit()
            raise ActionExecutionError(command_result.message)

        action.status = ActionStatus.success
        action.result_message = command_result.message

        if existing:
            existing.reason = payload.reason
            existing.blocked_by_action_id = action.id
            existing.blocked_at = utc_now()
            existing.expires_at = None
            existing.is_active = True
            blocked_record = existing
        else:
            blocked_record = BlockedIP(
                ip_address=ip_address,
                reason=payload.reason,
                blocked_by_action_id=action.id,
                blocked_at=utc_now(),
                expires_at=None,
                is_active=True,
            )
            session.add(blocked_record)
            session.flush()

        if original_action is not None:
            original_action.status = ActionStatus.reverted
            original_action.result_message = (
                f"{(original_action.result_message or '').strip()} | Rolled back by action {action.id}"
            ).strip(" |")

        audit_log = self._audit_service.write_log(
            session=session,
            actor_type=actor_type,
            actor_id=actor_id,
            action=action_type_label,
            entity_type="action",
            entity_id=str(action.id),
            reason=payload.reason,
            evidence={
                "ip_address": ip_address,
                "command": command,
                "command_executed": command_result.command_executed,
                "result": command_result.message,
                "blocked_state": True,
            },
            rollback_supported=rollback_of_action_id is None,
            rollback_of_action_id=rollback_of_action_id,
            status=action.status.value,
        )
        session.commit()
        session.refresh(action)
        session.refresh(blocked_record)

        return ActionExecutionResponse(
            action_id=action.id,
            action_type=action.action_type,
            status=action.status,
            target=action.target,
            result_message=action.result_message or "",
            command_executed=command_result.command_executed,
            rollback_of_action_id=action.rollback_of_action_id,
            audit_log_id=audit_log.id,
            blocked_ip=self._to_blocked_record(blocked_record),
        )

    def _execute_unblock_ip(
        self,
        session: Session,
        payload: UnblockIPRequest,
        ip_address: str,
        rollback_of_action_id: int | None,
        original_action: Action | None,
    ) -> ActionExecutionResponse:
        actor_type, actor_id = self._resolve_actor(payload.triggered_by)
        blocked_record = session.scalar(
            select(BlockedIP).where(
                BlockedIP.ip_address == ip_address,
                BlockedIP.is_active.is_(True),
            )
        )
        if blocked_record is None:
            raise ActionNotFoundError(f"IP {ip_address} is not currently blocked.")

        command = settings.firewall.unblock_command_template.format(ip=ip_address)
        action_type_label = "rollback_block_ip" if rollback_of_action_id else "unblock_ip"
        action = Action(
            alert_id=payload.alert_id,
            action_type="unblock_ip",
            target=ip_address,
            status=ActionStatus.pending,
            triggered_by=payload.triggered_by,
            reason=payload.reason,
            rollback_of_action_id=rollback_of_action_id,
            executed_at=utc_now(),
        )
        session.add(action)
        session.flush()

        try:
            command_result = self._execute_command(command, respect_firewall_flag=True)
        except ActionExecutionError as exc:
            action.status = ActionStatus.failed
            action.result_message = str(exc)
            self._audit_service.write_log(
                session=session,
                actor_type=actor_type,
                actor_id=actor_id,
                action=action_type_label,
                entity_type="action",
                entity_id=str(action.id),
                reason=payload.reason,
                evidence={
                    "ip_address": ip_address,
                    "command": command,
                    "command_executed": True,
                    "error": str(exc),
                },
                rollback_supported=rollback_of_action_id is None,
                rollback_of_action_id=rollback_of_action_id,
                status=action.status.value,
            )
            session.commit()
            raise ActionExecutionError(str(exc)) from exc

        if not command_result.success:
            action.status = ActionStatus.failed
            action.result_message = command_result.message
            self._audit_service.write_log(
                session=session,
                actor_type=actor_type,
                actor_id=actor_id,
                action=action_type_label,
                entity_type="action",
                entity_id=str(action.id),
                reason=payload.reason,
                evidence={
                    "ip_address": ip_address,
                    "command": command,
                    "command_executed": command_result.command_executed,
                    "error": command_result.message,
                },
                rollback_supported=rollback_of_action_id is None,
                rollback_of_action_id=rollback_of_action_id,
                status=action.status.value,
            )
            session.commit()
            raise ActionExecutionError(command_result.message)

        blocked_record.is_active = False
        blocked_record.expires_at = utc_now()
        blocked_record.blocked_by_action_id = action.id
        blocked_record.reason = payload.reason

        action.status = ActionStatus.success
        action.result_message = command_result.message

        if original_action is not None:
            original_action.status = ActionStatus.reverted
            original_action.result_message = (
                f"{(original_action.result_message or '').strip()} | Rolled back by action {action.id}"
            ).strip(" |")

        audit_log = self._audit_service.write_log(
            session=session,
            actor_type=actor_type,
            actor_id=actor_id,
            action=action_type_label,
            entity_type="action",
            entity_id=str(action.id),
            reason=payload.reason,
            evidence={
                "ip_address": ip_address,
                "command": command,
                "command_executed": command_result.command_executed,
                "result": command_result.message,
                "blocked_state": False,
            },
            rollback_supported=rollback_of_action_id is None,
            rollback_of_action_id=rollback_of_action_id,
            status=action.status.value,
        )
        session.commit()
        session.refresh(action)
        session.refresh(blocked_record)

        return ActionExecutionResponse(
            action_id=action.id,
            action_type=action.action_type,
            status=action.status,
            target=action.target,
            result_message=action.result_message or "",
            command_executed=command_result.command_executed,
            rollback_of_action_id=action.rollback_of_action_id,
            audit_log_id=audit_log.id,
            blocked_ip=self._to_blocked_record(blocked_record),
        )

    @staticmethod
    def _normalize_ip(value: str) -> str:
        try:
            return str(ipaddress.ip_address(value.strip()))
        except ValueError as exc:
            raise ActionValidationError("ip_address must be a valid IPv4 or IPv6 address.") from exc

    @staticmethod
    def _validate_alert_id(session: Session, alert_id: int | None) -> None:
        if alert_id is None:
            return
        exists = session.scalar(select(Alert.id).where(Alert.id == alert_id))
        if exists is None:
            raise ActionValidationError(f"Alert {alert_id} does not exist.")

    @staticmethod
    def _validate_firewall_templates() -> None:
        block_template = settings.firewall.block_command_template
        unblock_template = settings.firewall.unblock_command_template
        if "{ip}" not in block_template:
            raise ActionValidationError("FIREWALL_BLOCK_CMD must contain the {ip} placeholder.")
        if "{ip}" not in unblock_template:
            raise ActionValidationError("FIREWALL_UNBLOCK_CMD must contain the {ip} placeholder.")

    @staticmethod
    def _validate_command(command: str) -> None:
        if "\n" in command or "\r" in command:
            raise ActionValidationError("Command must be a single-line string.")
        if not command.strip():
            raise ActionValidationError("Command must not be empty.")

    @staticmethod
    def _resolve_actor(triggered_by: str) -> tuple[str, str]:
        actor_id = triggered_by.strip()
        normalized = actor_id.lower()
        if normalized.startswith("system") or normalized in {"automation", "auto", "detector"}:
            return "system", actor_id
        return "user", actor_id

    @staticmethod
    def _to_blocked_record(blocked_ip: BlockedIP) -> BlockedIPRecord:
        return BlockedIPRecord(
            ip_address=blocked_ip.ip_address,
            is_active=blocked_ip.is_active,
            blocked_at=blocked_ip.blocked_at,
            expires_at=blocked_ip.expires_at,
        )

    def _execute_command(self, command: str, respect_firewall_flag: bool) -> CommandResult:
        self._validate_command(command)

        if respect_firewall_flag and not settings.firewall.enabled:
            return CommandResult(
                command_executed=False,
                success=True,
                message="Firewall execution disabled by configuration (FIREWALL_ENABLED=false).",
            )

        timeout_seconds = settings.action_engine.command_timeout_seconds
        try:
            completed = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    command,
                ],
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise ActionExecutionError(
                f"Command timed out after {timeout_seconds}s: {command}"
            ) from exc

        stdout = (completed.stdout or "").strip()
        stderr = (completed.stderr or "").strip()
        output = stdout if stdout else stderr

        if completed.returncode != 0:
            return CommandResult(
                command_executed=True,
                success=False,
                message=output or f"Command failed with exit code {completed.returncode}.",
            )

        return CommandResult(
            command_executed=True,
            success=True,
            message=output or "Command executed successfully.",
        )
