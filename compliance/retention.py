from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


@dataclass(frozen=True)
class RetentionPolicy:
    audit_event_days: int = 2555
    session_summary_days: int = 365
    transient_text_minutes: int = 0

    def expires_at(self, created_at: datetime, record_type: str = "audit_event") -> datetime:
        created = _ensure_aware(created_at)
        if record_type == "audit_event":
            return created + timedelta(days=self.audit_event_days)
        if record_type == "session_summary":
            return created + timedelta(days=self.session_summary_days)
        if record_type == "transient_text":
            return created + timedelta(minutes=self.transient_text_minutes)
        raise ValueError(f"unknown record_type: {record_type}")

    def is_expired(
        self,
        created_at: datetime,
        as_of: datetime | None = None,
        record_type: str = "audit_event",
    ) -> bool:
        check_time = _ensure_aware(as_of or datetime.now(timezone.utc))
        return check_time >= self.expires_at(created_at, record_type)

    def deletion_status(
        self,
        created_at: datetime,
        as_of: datetime | None = None,
        record_type: str = "audit_event",
    ) -> dict[str, str | bool]:
        expires = self.expires_at(created_at, record_type)
        expired = self.is_expired(created_at, as_of, record_type)
        return {
            "record_type": record_type,
            "expires_at": expires.isoformat(),
            "eligible_for_deletion": expired,
        }


def _ensure_aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
