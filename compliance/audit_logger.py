from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any


RAW_TEXT_FIELD_NAMES = {
    "input_text",
    "raw_input",
    "raw_output",
    "assistant_output",
    "transcript",
    "message",
    "clinical_note",
}


class AuditLogger:
    def __init__(self, path: str | Path = "sample_data/audit_events.jsonl") -> None:
        self.path = Path(path)

    def log_decision(self, decision: Any) -> dict[str, Any]:
        event = decision.to_audit_event()
        event["logged_at"] = datetime.now(timezone.utc).isoformat()
        self._validate_redacted(event)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, sort_keys=True) + "\n")
        return event

    def read_events(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        return [
            json.loads(line)
            for line in self.path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    def _validate_redacted(self, event: dict[str, Any]) -> None:
        lowered_keys = {key.lower() for key in event}
        forbidden = lowered_keys.intersection(RAW_TEXT_FIELD_NAMES)
        if forbidden:
            raise ValueError(f"audit event contains raw text fields: {sorted(forbidden)}")
        if event.get("contains_raw_text") is not False:
            raise ValueError("audit event must explicitly mark contains_raw_text as false")
