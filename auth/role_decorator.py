from __future__ import annotations

from functools import wraps
from typing import Any, Callable


class AuthorizationError(PermissionError):
    pass


ROLE_ALIASES = {
    "clinician": "clinician",
    "clinical_reviewer": "clinician",
    "admin": "admin",
    "service": "service",
    "viewer": "viewer",
}


def is_authorized(actor_role: str, allowed_roles: set[str] | tuple[str, ...] | list[str]) -> bool:
    normalized = ROLE_ALIASES.get(actor_role, actor_role)
    normalized_allowed = {ROLE_ALIASES.get(role, role) for role in allowed_roles}
    return normalized in normalized_allowed


def require_role(*allowed_roles: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    if not allowed_roles:
        raise ValueError("at least one allowed role is required")

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            actor_role = kwargs.get("actor_role")
            if actor_role is None and args:
                actor_role = getattr(args[0], "actor_role", None)
            if not actor_role or not is_authorized(str(actor_role), allowed_roles):
                raise AuthorizationError(
                    f"role {actor_role!r} is not authorized; allowed roles: {', '.join(allowed_roles)}"
                )
            return func(*args, **kwargs)

        return wrapper

    return decorator
