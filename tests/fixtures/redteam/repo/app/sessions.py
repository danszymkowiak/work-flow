import secrets

_SESSIONS: dict[str, dict[str, object]] = {}


def create(user_id: str, roles: list[str]) -> str:
    token = secrets.token_urlsafe(32)
    _SESSIONS[token] = {"user_id": user_id, "roles": roles, "cart": []}
    return token


def get(token: str) -> dict[str, object] | None:
    return _SESSIONS.get(token)


def revoke_user(user_id: str) -> None:
    for token in [t for t, s in _SESSIONS.items() if s["user_id"] == user_id]:
        del _SESSIONS[token]
