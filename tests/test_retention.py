from datetime import datetime, timedelta, timezone

from compliance.retention import RetentionPolicy


def test_retention_policy_marks_expired_audit_event() -> None:
    policy = RetentionPolicy(audit_event_days=30)
    created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    as_of = created_at + timedelta(days=31)

    assert policy.is_expired(created_at, as_of=as_of, record_type="audit_event") is True
    assert policy.deletion_status(created_at, as_of=as_of)["eligible_for_deletion"] is True


def test_transient_text_can_expire_immediately() -> None:
    policy = RetentionPolicy(transient_text_minutes=0)
    created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)

    assert policy.is_expired(created_at, as_of=created_at, record_type="transient_text") is True
