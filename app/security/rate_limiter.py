from __future__ import annotations

import time
from collections import defaultdict, deque
from threading import Lock

from app.utils.config import settings


class InMemoryRateLimiter:
    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()
        self._operation_count = 0

    def allow(self, key: str, limit: int, window_seconds: int = 60) -> tuple[bool, int]:
        now = time.monotonic()
        with self._lock:
            self._operation_count += 1
            if self._operation_count % 256 == 0:
                self._cleanup_stale_keys(now=now, window_seconds=window_seconds)

            bucket = self._events[key]
            cutoff = now - window_seconds
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= limit:
                retry_after = max(1, int(window_seconds - (now - bucket[0])))
                return False, retry_after

            bucket.append(now)
            return True, 0

    def _cleanup_stale_keys(self, now: float, window_seconds: int) -> None:
        cutoff = now - window_seconds
        keys_to_delete = []
        for key, bucket in self._events.items():
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if not bucket:
                keys_to_delete.append(key)
        for key in keys_to_delete:
            del self._events[key]


def resolve_rate_limit_scope(path: str) -> tuple[str, int]:
    normalized = path.lower()
    if normalized.startswith("/api"):
        normalized = normalized[4:] if len(normalized) > 4 else "/"

    if normalized.startswith("/actions/"):
        return "admin-actions", settings.security.admin_rate_limit_per_minute
    if normalized.startswith("/assistant/"):
        return "assistant", settings.security.assistant_rate_limit_per_minute
    if normalized.startswith("/auth/"):
        return "auth", settings.security.auth_rate_limit_per_minute
    return "global", settings.security.global_rate_limit_per_minute
