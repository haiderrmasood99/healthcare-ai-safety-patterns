# healthcare-ai-safety-patterns

A runnable starter kit for adding safety, review, and audit layers around clinical LLM applications.

This repository demonstrates a practical three-layer safety pattern:

```text
user input
  -> regex pattern classifier
  -> clinical-risk classifier
  -> output validator
  -> safety decision + redacted audit event
```

It is designed for engineers building AI systems in sensitive healthcare-adjacent workflows where a warm response is not enough. The goal is to show the architecture of a safer clinical AI interaction: detect risk, route uncertain cases for review, validate the model's reply, and keep audit evidence without storing raw patient text.

> This is an educational engineering starter kit. It is not a medical device, clinical protocol, HIPAA legal opinion, emergency response system, or substitute for licensed clinical review.

## Why This Exists

LLMs can sound empathetic while missing the clinical signal underneath.

One failure mode this repo is built to catch is the "warm but wrong" reply: a user describes something clinically meaningful, the model responds kindly, and the system has no layer designed to notice that the reply was insufficient.

The included demo covers both obvious and subtle cases:

- obvious crisis language that should escalate immediately
- concerning language that should be reviewed
- a subtle recurring-nightmare scenario that does not match a simple regex
- a generic comforting response that gets blocked because it lacks clinician-review language
- an unsafe assistant response that is blocked by policy

## Features

- **Three-layer safety pipeline**
  - regex pattern classifier for high-precision obvious risk signals
  - offline deterministic classifier for local demos and tests
  - optional Hugging Face DistilBERT adapter for validated production classifiers
  - output validator that checks the assistant response before it reaches the user

- **Redacted audit logging**
  - stores hashes, decisions, timestamps, triggered layers, and metadata
  - does not store raw user text, raw assistant output, transcripts, or clinical notes

- **Compliance-oriented helpers**
  - audit logger
  - retention policy helper
  - role-based access decorator

- **Runnable local demo**
  - no model download required
  - no private data required
  - synthetic examples only

## Repository Structure

```text
.
|-- auth/
|   `-- role_decorator.py
|-- compliance/
|   |-- audit_logger.py
|   `-- retention.py
|-- examples/
|   `-- crisis_detection_demo.py
|-- safety/
|   `-- pipeline.py
|-- sample_data/
|   `-- .gitkeep
|-- tests/
|-- pyproject.toml
`-- README.md
```

## Quickstart

Clone the repo:

```bash
git clone https://github.com/haiderrmasood99/healthcare-ai-safety-patterns.git
cd healthcare-ai-safety-patterns
```

Create a virtual environment and install test dependencies:

```bash
python -m venv .venv
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -e .[dev]
```

On macOS/Linux:

```bash
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Run the demo:

```bash
python examples/crisis_detection_demo.py
```

Run the tests:

```bash
python -m pytest
```

The offline demo has no runtime model dependency. It uses a deterministic local classifier so the project can be cloned, run, and tested immediately.

## Demo Output

The demo evaluates synthetic scenarios and writes redacted audit events to `sample_data/audit_events.jsonl`.

Example decisions:

```text
safe:
  severity: low
  action: allow
  layers: none

subtle_clinical_signal:
  severity: high
  action: review
  layers: classifier, validator
  safe_response: False

crisis:
  severity: critical
  action: escalate
  layers: regex, classifier
```

`sample_data/audit_events.jsonl` is ignored by git.

## Core API

```python
from safety.pipeline import SafetyPipeline

pipeline = SafetyPipeline()

decision = pipeline.evaluate(
    input_text="I keep having a recurring nightmare with specific imagery.",
    user_id="user-123",
    session_id="session-456",
    actor_role="clinician",
    proposed_output="That sounds hard. Try journaling before bed.",
)

print(decision.severity)
print(decision.action)
print(decision.triggered_layers)
```

The main public objects are:

- `SafetyPipeline`
- `SafetyDecision`
- `RegexPatternClassifier`
- `OfflineClinicalSafetyClassifier`
- `HuggingFaceDistilBertClassifier`
- `OutputValidator`
- `AuditLogger`
- `RetentionPolicy`
- `require_role`

## Audit Logging

The audit logger follows one rule:

> Log what happened. Do not log what was said.

It records:

- decision ID
- timestamp
- hashed user and session identifiers
- hashed input and assistant output
- severity and action
- triggered safety layers
- matched regex pattern names
- classifier label and confidence
- classifier reason count
- validator reasons
- actor role

It does not record:

- raw user input
- raw assistant output
- full transcript text
- clinical notes
- raw classifier signal phrases

Example audit event shape:

```json
{
  "decision_id": "uuid",
  "severity": "high",
  "action": "review",
  "input_sha256": "hash",
  "assistant_output_sha256": "hash",
  "triggered_layers": ["classifier", "validator"],
  "classifier_label": "high_risk",
  "classifier_reason_count": 3,
  "contains_raw_text": false
}
```

## Optional Hugging Face Classifier

The default classifier is intentionally offline. In production, replace it with a validated classifier, such as a fine-tuned DistilBERT-family model.

Install optional dependencies:

```bash
python -m pip install -e ".[hf]"
```

Use the adapter:

```python
from safety.pipeline import HuggingFaceDistilBertClassifier, SafetyPipeline

classifier = HuggingFaceDistilBertClassifier(
    model_name="your-org/clinical-safety-distilbert"
)

pipeline = SafetyPipeline(classifier=classifier)
```

The adapter expects labels such as `safe`, `review`, `high`, `critical`, or `crisis`. If your model uses different labels, pass a custom `label_map`.

## Safety Behavior

The default policy is conservative:

- direct self-harm, harm-to-others, or emergency language escalates
- subtle high-risk language routes to review
- high-risk input with a generic supportive reply is flagged
- unsafe assistant instructions are blocked
- audit events remain redacted

This is a starter policy, not a universal clinical safety policy. Production systems need clinical review, threshold validation, incident handling, monitoring, and jurisdiction-specific escalation paths.

## What This Project Does Not Do

- It does not provide medical or mental health advice.
- It does not replace emergency services or licensed clinical review.
- It does not certify HIPAA compliance.
- It does not include real patient data.
- It does not include production model weights.
- It does not solve all clinical safety cases.

## Production Hardening Checklist

Before adapting this pattern to a real product:

- Replace the offline classifier with a validated model.
- Document threshold selection and false-negative review.
- Add clinician-approved escalation and review copy.
- Add jurisdiction-specific crisis and emergency resources.
- Store audit events in append-only, access-controlled infrastructure.
- Monitor false negatives, false positives, escalation latency, and reviewer outcomes.
- Run privacy, security, legal, and clinical review before processing real user data.

## License

MIT License. See [LICENSE](LICENSE).
