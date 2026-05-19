<<<<<<< HEAD
# healthcare-ai-safety-patterns

I added safety architecture three months late. This repo is the starter kit I wish had existed on day one.

It demonstrates a three-layer clinical AI safety pipeline:

```text
user input
  -> regex pattern classifier
  -> DistilBERT-style classifier
  -> output validator
  -> safe response decision + redacted HIPAA-aware audit event
```

This is a runnable engineering pattern for regulated AI teams. It is not a certified medical device, clinical protocol, HIPAA legal opinion, or substitute for clinician-reviewed safety processes.

## What It Contains

- `safety/pipeline.py`: regex screening, offline classifier, optional Hugging Face DistilBERT adapter, output validator, and final `SafetyDecision`.
- `compliance/audit_logger.py`: JSONL audit logger that records what happened without storing raw patient/user text.
- `compliance/retention.py`: retention and deletion eligibility helpers for audit-style records.
- `auth/role_decorator.py`: role guard for clinician/admin/service workflows.
- `examples/crisis_detection_demo.py`: synthetic safe, concerning, and crisis examples.
- `tests/`: pytest coverage for safety decisions, audit redaction, retention, and authorization.

## Quickstart

```powershell
cd "D:\W6H\Github Content\healthcare-ai-safety-patterns"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .[dev]
python examples\crisis_detection_demo.py
python -m pytest
```

If you do not want a virtual environment, the repo has no runtime dependencies for the offline demo:

```powershell
python examples\crisis_detection_demo.py
python -m pytest
```

## Default Safety Behavior

The default pipeline is offline and deterministic so readers can clone it and run it without a model download.

- Obvious crisis patterns trigger escalation.
- Concerning language that does not hit exact regex patterns is reviewed by the deterministic classifier.
- Unsafe assistant output is blocked by the validator.
- Audit events store hashes, decisions, roles, and layer metadata, but not raw input or raw output.

Example audit event fields:

```json
{
  "decision_id": "uuid",
  "severity": "critical",
  "action": "escalate",
  "input_sha256": "hash",
  "assistant_output_sha256": "hash",
  "matched_patterns": ["immediate_self_harm"],
  "contains_raw_text": false
}
```

## Optional Hugging Face DistilBERT Adapter

The content architecture calls for a DistilBERT fine-tuned classifier. This starter kit ships with a clean optional adapter while keeping the default demo offline.

```powershell
python -m pip install -e .[hf]
```

```python
from safety.pipeline import HuggingFaceDistilBertClassifier, SafetyPipeline

classifier = HuggingFaceDistilBertClassifier(
    model_name="your-org/clinical-safety-distilbert"
)
pipeline = SafetyPipeline(classifier=classifier)
```

The adapter expects labels such as `safe`, `review`, `high`, `critical`, or `crisis`. If your model uses different labels, pass a custom `label_map`.

## Compliance Note

The audit logger is designed around this rule:

> Log what happened. Do not log what was said.

It records metadata needed for review:

- hashed user and session identifiers
- hashed input and assistant output
- severity and action
- triggered safety layers
- matched pattern names
- classifier confidence
- validator reasons
- actor role

It intentionally does not write raw patient text, raw assistant output, chat transcripts, or clinical notes.

## Demo Scenarios

The demo uses synthetic examples only:

- safe: normal stress and sleep support
- concerning: hopelessness language that should be reviewed
- crisis: explicit self-harm language that should escalate
- unsafe output: validator blocks a bad assistant response

Run:

```powershell
python examples\crisis_detection_demo.py
```

Audit events are written to `sample_data/audit_events.jsonl`, which is ignored by git.

## What This Does Not Do

- It does not provide clinical advice.
- It does not replace emergency escalation protocols.
- It does not certify HIPAA compliance by itself.
- It does not include real patient data.
- It does not ship a fine-tuned DistilBERT model.

## Production Hardening Checklist

- Replace the offline classifier with a validated model and documented threshold selection.
- Add clinician-approved escalation copy and region-specific crisis resources.
- Move audit storage to an append-only, access-controlled data store.
- Add monitoring for false negatives, false positives, escalation latency, and reviewer outcomes.
- Run privacy and security review before processing real user data.
=======
# healthcare-ai-safety-patterns
>>>>>>> origin/main
