"""Validierung der Benutzer-Einstellungen aus POST /api/me/settings."""

NOTIFY_ONLINE_DEFAULT = True
NOTIFY_OFFLINE_DEFAULT = False


def _bool_flag(body: dict, key: str, default: bool) -> bool:
    value = body.get(key, default)
    # Nur echte JSON-Booleans: bool("false") waere True, 0/1 sind keine Schalter.
    if not isinstance(value, bool):
        raise ValueError(f"{key} must be a boolean")
    return value


def parse_notify_flags(body: dict) -> tuple[bool, bool]:
    """(notify_online, notify_offline); fehlende Schalter = Standard, alles ausser true/false = ValueError."""
    return (
        _bool_flag(body, "notify_online", NOTIFY_ONLINE_DEFAULT),
        _bool_flag(body, "notify_offline", NOTIFY_OFFLINE_DEFAULT),
    )
