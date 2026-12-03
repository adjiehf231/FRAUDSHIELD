"""IS-10 Scoped opaque notification channel and bounded HTTP polling fallback (TC-14, Q09, Q36)."""

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
import threading
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import Connection

from .errors import ApiError

MIN_POLL_INTERVAL_SECONDS = 5


@dataclass(frozen=True, slots=True)
class NotificationEnvelope:
    """Minimal opaque notification event (no transaction/label payload exposed on channel)."""

    scope_id: UUID
    resource_type: str
    resource_id: UUID
    version: int
    event_kind: str
    emitted_at: datetime


@dataclass
class _Subscription:
    subscription_id: str
    scope_id: UUID
    session_id: UUID
    subject: UUID
    queue: deque[NotificationEnvelope] = field(default_factory=lambda: deque(maxlen=200))
    revoked: bool = False
    revoke_reason: str | None = None


class ScopedNotificationBroker:
    """In-process scoped notification broker proving expiry revocation and polling fallback."""

    def __init__(self, *, realtime_enabled: bool = True) -> None:
        self._lock = threading.Lock()
        self._realtime_enabled = realtime_enabled
        self._subs: dict[str, _Subscription] = {}
        self._last_poll_at: dict[tuple[UUID, UUID], datetime] = {}

    @property
    def realtime_enabled(self) -> bool:
        return self._realtime_enabled

    def disable_realtime(self) -> None:
        """Disable realtime push channels per §10 fallback rule (R02/Q36)."""
        with self._lock:
            self._realtime_enabled = False
            for sub in self._subs.values():
                sub.revoked = True
                sub.revoke_reason = "REALTIME_DISABLED_POLLING_ACTIVE"

    def subscribe(
        self,
        conn: Connection,
        *,
        subscription_id: str,
        scope_id: UUID,
        session_id: UUID,
        subject: UUID,
        now: datetime | None = None,
    ) -> str:
        """Register scoped subscription only after verifying active non-expired DB session."""
        if not self.realtime_enabled:
            raise ApiError(
                status_code=503,
                code="REALTIME_DISABLED",
                message="Realtime disabled; use authorized HTTP cursor polling (>=5s)",
                retry_after=MIN_POLL_INTERVAL_SECONDS,
            )
        ref_now = now or datetime.now(timezone.utc)
        row = (
            conn.execute(
                text(
                    """
                    SELECT s.state AS scope_state, ds.state AS session_state, ds.expires_at, ds.owner_id
                      FROM fs_private.demo_sessions ds
                      JOIN fs_private.scopes s ON s.id = ds.scope_id
                     WHERE ds.scope_id = :scope_id AND ds.id = :session_id
                    """
                ),
                {"scope_id": str(scope_id), "session_id": str(session_id)},
            )
            .mappings()
            .first()
        )
        if row is None or str(row["owner_id"]) != str(subject):
            raise ApiError(status_code=403, code="FORBIDDEN", message="Subscription forbidden for principal/scope")
        if row["scope_state"] != "ACTIVE" or row["session_state"] != "ACTIVE" or row["expires_at"] <= ref_now:
            raise ApiError(status_code=410, code="SESSION_EXPIRED", message="Session expired; subscription denied")

        with self._lock:
            self._subs[subscription_id] = _Subscription(
                subscription_id=subscription_id,
                scope_id=scope_id,
                session_id=session_id,
                subject=subject,
            )
        return subscription_id

    def revoke_scope(self, scope_id: UUID, *, reason: str = "SESSION_EXPIRED_OR_TERMINATED") -> int:
        """Immediately revoke all channels bound to scope_id so no further private data leaks."""
        revoked_count = 0
        with self._lock:
            for sub in self._subs.values():
                if sub.scope_id == scope_id and not sub.revoked:
                    sub.revoked = True
                    sub.revoke_reason = reason
                    revoked_count += 1
        return revoked_count

    def publish_if_eligible(
        self,
        conn: Connection,
        *,
        envelope: NotificationEnvelope,
        now: datetime | None = None,
    ) -> int:
        """Check DB session eligibility under transaction before pushing opaque signal."""
        if not self.realtime_enabled:
            return 0
        ref_now = now or datetime.now(timezone.utc)
        row = (
            conn.execute(
                text(
                    """
                    SELECT s.state AS scope_state, ds.state AS session_state, ds.expires_at
                      FROM fs_private.scopes s
                      LEFT JOIN fs_private.demo_sessions ds ON ds.scope_id = s.id
                     WHERE s.id = :scope_id
                    """
                ),
                {"scope_id": str(envelope.scope_id)},
            )
            .mappings()
            .first()
        )
        eligible = (
            row is not None
            and row["scope_state"] == "ACTIVE"
            and (row["session_state"] is None or (row["session_state"] == "ACTIVE" and row["expires_at"] > ref_now))
        )
        if not eligible:
            self.revoke_scope(envelope.scope_id, reason="INELIGIBLE_AT_PUBLISH")
            return 0

        delivered = 0
        with self._lock:
            for sub in self._subs.values():
                if sub.scope_id == envelope.scope_id and not sub.revoked:
                    sub.queue.append(envelope)
                    delivered += 1
        return delivered

    def poll_subscription(self, subscription_id: str) -> tuple[bool, list[NotificationEnvelope]]:
        """Read buffered opaque notifications; returns (active, messages)."""
        with self._lock:
            sub = self._subs.get(subscription_id)
            if sub is None:
                return False, []
            msgs = list(sub.queue)
            sub.queue.clear()
            return (not sub.revoked), msgs

    def check_polling_cadence(
        self,
        *,
        scope_id: UUID,
        subject: UUID,
        now: datetime | None = None,
    ) -> None:
        """Enforce minimum 5s interval on HTTP polling fallback (TC-14 / R03 §36)."""
        ref_now = now or datetime.now(timezone.utc)
        key = (scope_id, subject)
        with self._lock:
            prev = self._last_poll_at.get(key)
            if prev is not None and (ref_now - prev).total_seconds() < MIN_POLL_INTERVAL_SECONDS:
                raise ApiError(
                    status_code=429,
                    code="RATE_LIMIT",
                    message=f"Polling fallback requires interval >= {MIN_POLL_INTERVAL_SECONDS}s",
                    retryable=True,
                    retry_after=MIN_POLL_INTERVAL_SECONDS,
                )
            self._last_poll_at[key] = ref_now

    def clear(self) -> None:
        with self._lock:
            self._subs.clear()
            self._last_poll_at.clear()
