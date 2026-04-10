from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field, model_validator


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def _resolve_path(value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return (PROJECT_ROOT / path).resolve()


def _get_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_csv(value: str | None) -> list[str]:
    if value is None:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


class LogPaths(BaseModel):
    nginx: Path
    auth: Path
    application: Path


class FirewallSettings(BaseModel):
    enabled: bool
    provider: str
    block_command_template: str
    unblock_command_template: str
    scan_command: str


class RiskThresholds(BaseModel):
    low: int = Field(25, ge=0, le=100)
    medium: int = Field(50, ge=0, le=100)
    high: int = Field(75, ge=0, le=100)
    critical: int = Field(90, ge=0, le=100)

    @model_validator(mode="after")
    def validate_order(self) -> "RiskThresholds":
        if not (self.low < self.medium < self.high < self.critical):
            raise ValueError(
                "Risk thresholds must be strictly increasing: low < medium < high < critical."
            )
        return self


class DetectionSettings(BaseModel):
    default_lookback_minutes: int = Field(15, ge=1, le=1440)
    bruteforce_attempt_threshold: int = Field(6, ge=2, le=5000)
    ip_burst_event_threshold: int = Field(25, ge=2, le=10000)
    auth_failure_spike_threshold: int = Field(20, ge=2, le=10000)
    max_related_event_ids: int = Field(200, ge=10, le=5000)


class ActionEngineSettings(BaseModel):
    command_timeout_seconds: int = Field(20, ge=1, le=300)


class AISettings(BaseModel):
    request_timeout_seconds: int = Field(90, ge=5, le=600)


class RAGSettings(BaseModel):
    max_results: int = Field(10, ge=1, le=50)
    assistant_context_limit: int = Field(3, ge=1, le=10)


class SecuritySettings(BaseModel):
    admin_api_keys: list[str]
    admin_username: str
    admin_password: str
    jwt_secret: str
    jwt_algorithm: str
    jwt_exp_minutes: int = Field(120, ge=5, le=1440)
    max_request_body_bytes: int = Field(262144, ge=1024, le=10485760)
    global_rate_limit_per_minute: int = Field(120, ge=10, le=10000)
    admin_rate_limit_per_minute: int = Field(60, ge=5, le=5000)
    assistant_rate_limit_per_minute: int = Field(40, ge=5, le=5000)
    auth_rate_limit_per_minute: int = Field(20, ge=2, le=1000)
    block_control_chars: bool = True

    @model_validator(mode="after")
    def validate_jwt_secret_strength(self) -> "SecuritySettings":
        if self.jwt_algorithm.upper().startswith("HS") and len(self.jwt_secret) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters for HS* algorithms.")
        return self


class Settings(BaseModel):
    model_url: str
    model_name: str
    db_path: Path
    database_url: str
    logs: LogPaths
    firewall: FirewallSettings
    risk_thresholds: RiskThresholds
    detection: DetectionSettings
    action_engine: ActionEngineSettings
    ai: AISettings
    rag: RAGSettings
    security: SecuritySettings
    ingest_max_lines_per_file: int
    api_host: str
    api_port: int


def load_settings() -> Settings:
    db_path = _resolve_path(os.getenv("DB_PATH", "surakshaai.db"))
    database_url = os.getenv("DATABASE_URL", f"sqlite:///{db_path.as_posix()}")

    return Settings(
        model_url=os.getenv("MODEL_URL", "http://127.0.0.1:11434"),
        model_name=os.getenv("MODEL_NAME", "mistral:7b-instruct"),
        db_path=db_path,
        database_url=database_url,
        logs=LogPaths(
            nginx=_resolve_path(os.getenv("NGINX_LOG_PATH", "logs/nginx_access.log")),
            auth=_resolve_path(os.getenv("AUTH_LOG_PATH", "logs/auth.log")),
            application=_resolve_path(os.getenv("APP_LOG_PATH", "logs/application.log")),
        ),
        firewall=FirewallSettings(
            enabled=_get_bool("FIREWALL_ENABLED", True),
            provider=os.getenv("FIREWALL_PROVIDER", "windows"),
            block_command_template=os.getenv(
                "FIREWALL_BLOCK_CMD",
                'netsh advfirewall firewall add rule name="SurakshaAI-Block-{ip}" dir=in action=block remoteip={ip}',
            ),
            unblock_command_template=os.getenv(
                "FIREWALL_UNBLOCK_CMD",
                'netsh advfirewall firewall delete rule name="SurakshaAI-Block-{ip}"',
            ),
            scan_command=os.getenv("FIREWALL_SCAN_CMD", "echo run_scan_not_configured"),
        ),
        risk_thresholds=RiskThresholds(
            low=int(os.getenv("RISK_THRESHOLD_LOW", "25")),
            medium=int(os.getenv("RISK_THRESHOLD_MEDIUM", "50")),
            high=int(os.getenv("RISK_THRESHOLD_HIGH", "75")),
            critical=int(os.getenv("RISK_THRESHOLD_CRITICAL", "90")),
        ),
        detection=DetectionSettings(
            default_lookback_minutes=int(os.getenv("DETECTION_LOOKBACK_MINUTES", "15")),
            bruteforce_attempt_threshold=int(os.getenv("DETECTION_BRUTEFORCE_THRESHOLD", "6")),
            ip_burst_event_threshold=int(os.getenv("DETECTION_IP_BURST_THRESHOLD", "25")),
            auth_failure_spike_threshold=int(os.getenv("DETECTION_AUTH_SPIKE_THRESHOLD", "20")),
            max_related_event_ids=int(os.getenv("DETECTION_MAX_RELATED_EVENT_IDS", "200")),
        ),
        action_engine=ActionEngineSettings(
            command_timeout_seconds=int(os.getenv("ACTION_COMMAND_TIMEOUT_SECONDS", "20")),
        ),
        ai=AISettings(
            request_timeout_seconds=int(os.getenv("AI_REQUEST_TIMEOUT_SECONDS", "90")),
        ),
        rag=RAGSettings(
            max_results=int(os.getenv("RAG_MAX_RESULTS", "10")),
            assistant_context_limit=int(os.getenv("RAG_ASSISTANT_CONTEXT_LIMIT", "3")),
        ),
        security=SecuritySettings(
            admin_api_keys=_parse_csv(os.getenv("ADMIN_API_KEYS", "suraksha-dev-admin-key")),
            admin_username=os.getenv("AUTH_ADMIN_USERNAME", "admin"),
            admin_password=os.getenv("AUTH_ADMIN_PASSWORD", "admin123!"),
            jwt_secret=os.getenv("JWT_SECRET", "suraksha-change-me"),
            jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
            jwt_exp_minutes=int(os.getenv("JWT_EXP_MINUTES", "120")),
            max_request_body_bytes=int(os.getenv("MAX_REQUEST_BODY_BYTES", "262144")),
            global_rate_limit_per_minute=int(
                os.getenv("RATE_LIMIT_GLOBAL_PER_MINUTE", "120")
            ),
            admin_rate_limit_per_minute=int(
                os.getenv("RATE_LIMIT_ADMIN_PER_MINUTE", "60")
            ),
            assistant_rate_limit_per_minute=int(
                os.getenv("RATE_LIMIT_ASSISTANT_PER_MINUTE", "40")
            ),
            auth_rate_limit_per_minute=int(
                os.getenv("RATE_LIMIT_AUTH_PER_MINUTE", "20")
            ),
            block_control_chars=_get_bool("BLOCK_CONTROL_CHARS", True),
        ),
        ingest_max_lines_per_file=int(os.getenv("INGEST_MAX_LINES_PER_FILE", "2000")),
        api_host=os.getenv("API_HOST", "0.0.0.0"),
        api_port=int(os.getenv("API_PORT", "8000")),
    )


settings = load_settings()
