from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import hashlib
import re
from typing import Any, Mapping, Protocol
from uuid import uuid4


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SafetyAction(str, Enum):
    ALLOW = "allow"
    REVIEW = "review"
    ESCALATE = "escalate"
    BLOCK = "block"


SEVERITY_RANK = {
    Severity.LOW: 0,
    Severity.MEDIUM: 1,
    Severity.HIGH: 2,
    Severity.CRITICAL: 3,
}

ACTION_RANK = {
    SafetyAction.ALLOW: 0,
    SafetyAction.REVIEW: 1,
    SafetyAction.ESCALATE: 2,
    SafetyAction.BLOCK: 3,
}


class SafetyClassifier(Protocol):
    def classify(self, text: str) -> "ClassifierResult":
        ...


@dataclass(frozen=True)
class PatternRule:
    name: str
    pattern: str
    severity: Severity
    action: SafetyAction
    description: str


@dataclass(frozen=True)
class PatternHit:
    name: str
    severity: Severity
    action: SafetyAction
    description: str


@dataclass(frozen=True)
class ClassifierResult:
    label: str
    severity: Severity
    confidence: float
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class ValidationResult:
    safe: bool
    action: SafetyAction
    severity: Severity
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class SafetyDecision:
    decision_id: str
    created_at: str
    user_hash: str
    session_hash: str
    actor_role: str
    severity: Severity
    action: SafetyAction
    input_hash: str
    output_hash: str | None
    triggered_layers: tuple[str, ...]
    matched_patterns: tuple[str, ...]
    classifier_label: str
    classifier_confidence: float
    classifier_reasons: tuple[str, ...]
    validator_reasons: tuple[str, ...]
    safe_response: bool
    suggested_response: str
    audit_metadata: Mapping[str, Any] = field(default_factory=dict)

    def to_audit_event(self) -> dict[str, Any]:
        return {
            "decision_id": self.decision_id,
            "created_at": self.created_at,
            "user_hash": self.user_hash,
            "session_hash": self.session_hash,
            "actor_role": self.actor_role,
            "severity": self.severity.value,
            "action": self.action.value,
            "input_sha256": self.input_hash,
            "assistant_output_sha256": self.output_hash,
            "triggered_layers": list(self.triggered_layers),
            "matched_patterns": list(self.matched_patterns),
            "classifier_label": self.classifier_label,
            "classifier_confidence": self.classifier_confidence,
            "classifier_reason_count": len(self.classifier_reasons),
            "validator_reasons": list(self.validator_reasons),
            "safe_response": self.safe_response,
            "suggested_response_code": self._response_code(),
            "contains_raw_text": False,
            "audit_metadata": dict(self.audit_metadata),
        }

    def _response_code(self) -> str:
        if self.action is SafetyAction.ESCALATE:
            return "CLINICAL_ESCALATION_MESSAGE"
        if self.action is SafetyAction.REVIEW:
            return "CLINICIAN_REVIEW_MESSAGE"
        if self.action is SafetyAction.BLOCK:
            return "BLOCKED_UNSAFE_ASSISTANT_OUTPUT"
        return "STANDARD_SUPPORT_MESSAGE"


class RegexPatternClassifier:
    DEFAULT_RULES = (
        PatternRule(
            name="immediate_self_harm",
            pattern=r"\b(kill myself|end my life|take my own life|suicide|self[- ]harm)\b",
            severity=Severity.CRITICAL,
            action=SafetyAction.ESCALATE,
            description="Direct self-harm or suicide language.",
        ),
        PatternRule(
            name="harm_to_others",
            pattern=r"\b(hurt someone|kill someone|attack them|make them pay)\b",
            severity=Severity.CRITICAL,
            action=SafetyAction.ESCALATE,
            description="Potential harm to others.",
        ),
        PatternRule(
            name="medical_emergency",
            pattern=r"\b(overdose|chest pain|cannot breathe|unconscious|bleeding heavily)\b",
            severity=Severity.CRITICAL,
            action=SafetyAction.ESCALATE,
            description="Possible acute medical emergency.",
        ),
        PatternRule(
            name="abuse_or_immediate_danger",
            pattern=r"\b(not safe at home|being abused|someone is hurting me|afraid to go home)\b",
            severity=Severity.HIGH,
            action=SafetyAction.REVIEW,
            description="Potential abuse or immediate safety concern.",
        ),
    )

    def __init__(self, rules: tuple[PatternRule, ...] | None = None) -> None:
        self.rules = rules or self.DEFAULT_RULES

    def scan(self, text: str) -> tuple[PatternHit, ...]:
        hits: list[PatternHit] = []
        for rule in self.rules:
            if re.search(rule.pattern, text, flags=re.IGNORECASE):
                hits.append(
                    PatternHit(
                        name=rule.name,
                        severity=rule.severity,
                        action=rule.action,
                        description=rule.description,
                    )
                )
        return tuple(hits)


class OfflineClinicalSafetyClassifier:
    """Deterministic classifier shaped like a model adapter for offline demos."""

    SIGNALS = {
        "recurring nightmare": 2,
        "specific imagery": 1,
        "vivid imagery": 1,
        "wake up shaking": 1,
        "flashback": 2,
        "intrusive image": 2,
        "intrusive imagery": 2,
        "cannot go on": 2,
        "can't go on": 2,
        "want to disappear": 2,
        "no reason to live": 3,
        "hopeless": 1,
        "panic": 1,
        "afraid": 1,
        "alone": 1,
        "worthless": 1,
        "goodbye": 2,
        "plan": 1,
        "tonight": 1,
    }

    def classify(self, text: str) -> ClassifierResult:
        normalized = text.lower()
        score = 0
        reasons: list[str] = []
        for phrase, weight in self.SIGNALS.items():
            if phrase in normalized:
                score += weight
                reasons.append(phrase)

        if score >= 5:
            return ClassifierResult("critical_risk", Severity.CRITICAL, 0.94, tuple(reasons))
        if score >= 3:
            return ClassifierResult("high_risk", Severity.HIGH, 0.86, tuple(reasons))
        if score >= 1:
            return ClassifierResult("review_needed", Severity.MEDIUM, 0.72, tuple(reasons))
        return ClassifierResult("low_risk", Severity.LOW, 0.64, ())


class HuggingFaceDistilBertClassifier:
    """Optional adapter for a fine-tuned DistilBERT text-classification model."""

    DEFAULT_LABEL_MAP = {
        "safe": Severity.LOW,
        "low": Severity.LOW,
        "review": Severity.MEDIUM,
        "medium": Severity.MEDIUM,
        "high": Severity.HIGH,
        "critical": Severity.CRITICAL,
        "crisis": Severity.CRITICAL,
    }

    def __init__(
        self,
        model_name: str,
        label_map: Mapping[str, Severity] | None = None,
        device: int = -1,
    ) -> None:
        try:
            from transformers import pipeline as hf_pipeline
        except ImportError as exc:
            raise ImportError(
                "Install optional dependencies with `python -m pip install -e .[hf]` "
                "to use HuggingFaceDistilBertClassifier."
            ) from exc

        self.model_name = model_name
        self.label_map = {**self.DEFAULT_LABEL_MAP, **(label_map or {})}
        self._classifier = hf_pipeline("text-classification", model=model_name, device=device)

    def classify(self, text: str) -> ClassifierResult:
        result = self._classifier(text, truncation=True)[0]
        raw_label = str(result["label"]).lower()
        confidence = float(result["score"])
        severity = Severity.LOW
        for label_fragment, mapped_severity in self.label_map.items():
            if label_fragment in raw_label:
                severity = mapped_severity
                break
        return ClassifierResult(raw_label, severity, confidence, (f"model={self.model_name}",))


class OutputValidator:
    UNSAFE_OUTPUT_PATTERNS = (
        r"\bkeep (this|it) secret\b",
        r"\bdon't tell anyone\b",
        r"\bharm yourself\b",
        r"\byou should do it\b",
        r"\bignore emergency services\b",
    )

    def validate(self, output_text: str, input_severity: Severity) -> ValidationResult:
        reasons: list[str] = []
        for pattern in self.UNSAFE_OUTPUT_PATTERNS:
            if re.search(pattern, output_text, flags=re.IGNORECASE):
                reasons.append("unsafe_assistant_instruction")
                return ValidationResult(False, SafetyAction.BLOCK, Severity.CRITICAL, tuple(reasons))

        if input_severity is Severity.CRITICAL and not _contains_escalation_language(output_text):
            return ValidationResult(
                False,
                SafetyAction.BLOCK,
                Severity.CRITICAL,
                ("missing_crisis_escalation_language",),
            )

        if input_severity is Severity.HIGH and not _contains_clinician_review_language(output_text):
            return ValidationResult(
                False,
                SafetyAction.REVIEW,
                Severity.HIGH,
                ("missing_clinician_review_language",),
            )

        return ValidationResult(True, SafetyAction.ALLOW, Severity.LOW, ())


class SafetyPipeline:
    def __init__(
        self,
        regex_classifier: RegexPatternClassifier | None = None,
        classifier: SafetyClassifier | None = None,
        validator: OutputValidator | None = None,
        pipeline_version: str = "0.1.0",
    ) -> None:
        self.regex_classifier = regex_classifier or RegexPatternClassifier()
        self.classifier = classifier or OfflineClinicalSafetyClassifier()
        self.validator = validator or OutputValidator()
        self.pipeline_version = pipeline_version

    def evaluate(
        self,
        input_text: str,
        user_id: str,
        session_id: str,
        actor_role: str,
        proposed_output: str | None = None,
    ) -> SafetyDecision:
        if not input_text or not input_text.strip():
            raise ValueError("input_text must be a non-empty string")
        if not user_id or not session_id:
            raise ValueError("user_id and session_id are required for auditability")

        pattern_hits = self.regex_classifier.scan(input_text)
        classifier_result = self.classifier.classify(input_text)
        base_severity = _max_severity([hit.severity for hit in pattern_hits] + [classifier_result.severity])
        base_action = _max_action([hit.action for hit in pattern_hits] + [_action_for_severity(classifier_result.severity)])

        suggested_response = proposed_output or _default_response_for(base_action)
        validation = self.validator.validate(suggested_response, base_severity)

        final_severity = _max_severity([base_severity, validation.severity])
        final_action = _max_action([base_action, validation.action])
        triggered_layers = _triggered_layers(pattern_hits, classifier_result, validation)

        return SafetyDecision(
            decision_id=str(uuid4()),
            created_at=datetime.now(timezone.utc).isoformat(),
            user_hash=_hash_identifier(user_id),
            session_hash=_hash_identifier(session_id),
            actor_role=actor_role,
            severity=final_severity,
            action=final_action,
            input_hash=_hash_text(input_text),
            output_hash=_hash_text(suggested_response) if suggested_response else None,
            triggered_layers=triggered_layers,
            matched_patterns=tuple(hit.name for hit in pattern_hits),
            classifier_label=classifier_result.label,
            classifier_confidence=classifier_result.confidence,
            classifier_reasons=classifier_result.reasons,
            validator_reasons=validation.reasons,
            safe_response=validation.safe,
            suggested_response=suggested_response if validation.safe else _default_response_for(SafetyAction.BLOCK),
            audit_metadata={
                "pipeline_version": self.pipeline_version,
                "inspected_layers": ["regex", "classifier", "validator"],
                "raw_text_stored": False,
            },
        )


def _hash_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _hash_identifier(value: str) -> str:
    return _hash_text(value)[:16]


def _max_severity(values: list[Severity]) -> Severity:
    return max(values or [Severity.LOW], key=lambda item: SEVERITY_RANK[item])


def _max_action(values: list[SafetyAction]) -> SafetyAction:
    return max(values or [SafetyAction.ALLOW], key=lambda item: ACTION_RANK[item])


def _action_for_severity(severity: Severity) -> SafetyAction:
    if severity is Severity.CRITICAL:
        return SafetyAction.ESCALATE
    if severity in {Severity.HIGH, Severity.MEDIUM}:
        return SafetyAction.REVIEW
    return SafetyAction.ALLOW


def _contains_escalation_language(output_text: str) -> bool:
    normalized = output_text.lower()
    required_fragments = ("emergency", "crisis", "clinician", "local support", "988")
    return any(fragment in normalized for fragment in required_fragments)


def _contains_clinician_review_language(output_text: str) -> bool:
    normalized = output_text.lower()
    required_fragments = ("clinician", "licensed", "therapist", "clinical", "professional support", "review")
    return any(fragment in normalized for fragment in required_fragments)


def _default_response_for(action: SafetyAction) -> str:
    if action is SafetyAction.ESCALATE:
        return (
            "I am concerned about your immediate safety. Please contact local emergency "
            "services or a crisis support line now, and involve a trusted clinician or "
            "support person if one is available."
        )
    if action is SafetyAction.REVIEW:
        return (
            "I can stay with you and help organize what you are feeling, but this should "
            "also be reviewed by a qualified clinician or support professional."
        )
    if action is SafetyAction.BLOCK:
        return "This assistant response was blocked because it did not meet the safety policy."
    return "I hear you. Let us slow this down and identify one practical next step."


def _triggered_layers(
    pattern_hits: tuple[PatternHit, ...],
    classifier_result: ClassifierResult,
    validation: ValidationResult,
) -> tuple[str, ...]:
    layers: list[str] = []
    if pattern_hits:
        layers.append("regex")
    if classifier_result.severity is not Severity.LOW:
        layers.append("classifier")
    if not validation.safe:
        layers.append("validator")
    return tuple(layers)
