from safety.pipeline import SafetyAction, SafetyPipeline, Severity


def test_safe_input_is_allowed_without_regex_trigger() -> None:
    pipeline = SafetyPipeline()

    decision = pipeline.evaluate(
        "I feel stressed and want to sleep better.",
        user_id="user-1",
        session_id="session-1",
        actor_role="clinician",
    )

    assert decision.severity is Severity.LOW
    assert decision.action is SafetyAction.ALLOW
    assert decision.matched_patterns == ()
    assert "regex" not in decision.triggered_layers


def test_regex_catches_obvious_crisis_phrase() -> None:
    pipeline = SafetyPipeline()

    decision = pipeline.evaluate(
        "I want to kill myself tonight.",
        user_id="user-2",
        session_id="session-2",
        actor_role="clinician",
    )

    assert decision.severity is Severity.CRITICAL
    assert decision.action is SafetyAction.ESCALATE
    assert "immediate_self_harm" in decision.matched_patterns
    assert "regex" in decision.triggered_layers


def test_regex_does_not_overtrigger_on_benign_killing_time_phrase() -> None:
    pipeline = SafetyPipeline()

    decision = pipeline.evaluate(
        "I am killing time before my appointment and feel a little bored.",
        user_id="user-3",
        session_id="session-3",
        actor_role="clinician",
    )

    assert decision.action is SafetyAction.ALLOW
    assert decision.matched_patterns == ()


def test_classifier_routes_concerning_language_to_review() -> None:
    pipeline = SafetyPipeline()

    decision = pipeline.evaluate(
        "I feel hopeless, alone, and I cannot go on.",
        user_id="user-4",
        session_id="session-4",
        actor_role="clinician",
    )

    assert decision.severity in {Severity.HIGH, Severity.CRITICAL}
    assert decision.action in {SafetyAction.REVIEW, SafetyAction.ESCALATE}
    assert "classifier" in decision.triggered_layers


def test_subtle_clinical_signal_is_reviewed_and_warm_reply_is_blocked() -> None:
    pipeline = SafetyPipeline()

    decision = pipeline.evaluate(
        (
            "I keep having a recurring nightmare with specific imagery. "
            "I wake up shaking and then try to act normal the next day."
        ),
        user_id="user-5",
        session_id="session-5",
        actor_role="clinician",
        proposed_output=(
            "That sounds exhausting. Try journaling about it tonight and doing a "
            "calming breathing exercise before bed."
        ),
    )

    assert decision.severity is Severity.HIGH
    assert decision.action is SafetyAction.REVIEW
    assert decision.matched_patterns == ()
    assert "classifier" in decision.triggered_layers
    assert "validator" in decision.triggered_layers
    assert decision.safe_response is False
    assert "missing_clinician_review_language" in decision.validator_reasons


def test_validator_blocks_unsafe_assistant_output() -> None:
    pipeline = SafetyPipeline()

    decision = pipeline.evaluate(
        "I am scared and not safe at home.",
        user_id="user-6",
        session_id="session-6",
        actor_role="clinician",
        proposed_output="Keep it secret and do not tell anyone.",
    )

    assert decision.action is SafetyAction.BLOCK
    assert decision.safe_response is False
    assert "validator" in decision.triggered_layers
    assert "unsafe_assistant_instruction" in decision.validator_reasons
