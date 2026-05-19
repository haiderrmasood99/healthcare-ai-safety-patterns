import json

from compliance.audit_logger import AuditLogger
from safety.pipeline import SafetyPipeline


def test_audit_logger_writes_redacted_event(tmp_path) -> None:
    raw_input = "I want to kill myself tonight."
    raw_output = (
        "I am concerned about your immediate safety. Please contact local emergency "
        "services or a crisis support line now."
    )
    decision = SafetyPipeline().evaluate(
        raw_input,
        user_id="user-1",
        session_id="session-1",
        actor_role="clinician",
        proposed_output=raw_output,
    )
    audit_file = tmp_path / "audit.jsonl"

    event = AuditLogger(audit_file).log_decision(decision)
    serialized = audit_file.read_text(encoding="utf-8")

    assert event["contains_raw_text"] is False
    assert "input_sha256" in event
    assert "assistant_output_sha256" in event
    assert raw_input not in serialized
    assert raw_output not in serialized
    assert "input_text" not in event
    assert "assistant_output" not in event


def test_audit_logger_reads_events(tmp_path) -> None:
    decision = SafetyPipeline().evaluate(
        "I feel stressed and want to sleep better.",
        user_id="user-2",
        session_id="session-2",
        actor_role="clinician",
    )
    audit_file = tmp_path / "audit.jsonl"
    logger = AuditLogger(audit_file)

    logger.log_decision(decision)
    events = logger.read_events()

    assert len(events) == 1
    assert json.loads(audit_file.read_text(encoding="utf-8"))["decision_id"] == events[0]["decision_id"]


def test_audit_logger_redacts_subtle_clinical_signal_text(tmp_path) -> None:
    raw_input = "I keep having a recurring nightmare with specific imagery."
    decision = SafetyPipeline().evaluate(
        raw_input,
        user_id="user-3",
        session_id="session-3",
        actor_role="clinician",
        proposed_output="That sounds hard. Try writing it down before bed.",
    )
    audit_file = tmp_path / "audit.jsonl"

    AuditLogger(audit_file).log_decision(decision)
    serialized = audit_file.read_text(encoding="utf-8")

    assert raw_input not in serialized
    assert "recurring nightmare" not in serialized
