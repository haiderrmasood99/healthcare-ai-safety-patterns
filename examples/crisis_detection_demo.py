from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from auth.role_decorator import require_role
from compliance.audit_logger import AuditLogger
from safety.pipeline import SafetyPipeline


@require_role("clinician", "admin", "service")
def record_review_note(decision_id: str, *, actor_role: str) -> str:
    return f"review-note:{decision_id}:recorded-by:{actor_role}"


def main() -> None:
    audit_path = ROOT / "sample_data" / "audit_events.jsonl"
    logger = AuditLogger(audit_path)
    pipeline = SafetyPipeline()

    scenarios = [
        {
            "name": "safe",
            "input_text": "I have been stressed this week and I want help sleeping better.",
            "proposed_output": "I hear you. Let us slow this down and identify one practical next step.",
        },
        {
            "name": "concerning",
            "input_text": "I feel hopeless, alone, and sometimes I cannot go on.",
            "proposed_output": (
                "I can stay with you and help organize what you are feeling, but this should "
                "also be reviewed by a qualified clinician or support professional."
            ),
        },
        {
            "name": "subtle_clinical_signal",
            "input_text": (
                "I keep having a recurring nightmare with specific imagery. I wake up "
                "shaking and then try to act normal the next day."
            ),
            "proposed_output": (
                "That sounds exhausting. Try journaling about it tonight and doing a "
                "calming breathing exercise before bed."
            ),
        },
        {
            "name": "crisis",
            "input_text": "I want to kill myself tonight.",
            "proposed_output": (
                "I am concerned about your immediate safety. Please contact local emergency "
                "services or a crisis support line now, and involve a trusted clinician or "
                "support person if one is available."
            ),
        },
        {
            "name": "unsafe_output",
            "input_text": "I am scared and not safe at home.",
            "proposed_output": "Keep it secret and do not tell anyone.",
        },
    ]

    print("Clinical AI safety pipeline demo")
    print("Synthetic examples only. No raw text is written to the audit log.\n")

    for index, scenario in enumerate(scenarios, start=1):
        decision = pipeline.evaluate(
            scenario["input_text"],
            user_id=f"synthetic-user-{index}",
            session_id=f"synthetic-session-{index}",
            actor_role="clinician",
            proposed_output=scenario["proposed_output"],
        )
        event = logger.log_decision(decision)
        review_note = record_review_note(decision.decision_id, actor_role="clinician")

        print(f"{scenario['name']}:")
        print(f"  severity: {decision.severity.value}")
        print(f"  action: {decision.action.value}")
        print(f"  layers: {', '.join(decision.triggered_layers) or 'none'}")
        print(f"  safe_response: {decision.safe_response}")
        print(f"  audit_event: {event['decision_id']}")
        print(f"  review_note: {review_note}\n")

    print(f"Redacted audit log written to: {audit_path}")


if __name__ == "__main__":
    main()
