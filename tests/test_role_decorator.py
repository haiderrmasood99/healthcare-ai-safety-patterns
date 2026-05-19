import pytest

from auth.role_decorator import AuthorizationError, is_authorized, require_role


def test_is_authorized_accepts_role_alias() -> None:
    assert is_authorized("clinical_reviewer", {"clinician"}) is True


def test_require_role_allows_clinician() -> None:
    @require_role("clinician", "admin")
    def protected_action(*, actor_role: str) -> str:
        return "ok"

    assert protected_action(actor_role="clinician") == "ok"


def test_require_role_rejects_viewer() -> None:
    @require_role("clinician", "admin")
    def protected_action(*, actor_role: str) -> str:
        return "ok"

    with pytest.raises(AuthorizationError):
        protected_action(actor_role="viewer")
