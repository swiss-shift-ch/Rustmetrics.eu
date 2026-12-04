"""Robustes Auslesen der Steam-Antwort von ISteamUserStats/GetUserStatsForGame.

Vorher las ``query_rust_user_stats`` die Antwort ungeprüft: ein JSON-``null``
oder eine Liste als Body, ``playerstats`` ohne Objekt oder ein einzelner
Stats-Eintrag ohne Objekt/mit unbrauchbarem ``value`` warf eine Exception.
Folge: /api/me/stats bzw. /api/player/<id>/stats lieferten 500, nichts wurde
gecacht und jeder weitere Aufruf fragte Steam erneut an. Ein Wert über BIGINT
liess zudem das UPSERT in rust_player_stats scheitern.
"""

from __future__ import annotations

import math

PG_BIGINT_MAX = 2**63 - 1
PG_BIGINT_MIN = -(2**63)
ERROR_MAX_LEN = 200
UNEXPECTED_RESPONSE = "unexpected response from Steam"


def stat_value(value) -> int | None:
    """Wert eines Stats-Eintrags als int im BIGINT-Bereich, sonst None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        number = value
    elif isinstance(value, float):
        if not math.isfinite(value):
            return None
        number = int(value)  # wie bisher int(): Nachkommastellen abschneiden
    elif isinstance(value, str):
        text = value.strip()
        digits = text[1:] if text[:1] == "-" else text
        if not digits or not (digits.isascii() and digits.isdigit()):
            return None
        number = int(text)
    else:
        return None
    if not PG_BIGINT_MIN <= number <= PG_BIGINT_MAX:
        return None
    return number


def parse_user_stats(raw) -> tuple[dict[str, int], str | None]:
    """(stats, error) aus der rohen Steam-Antwort.

    Unbrauchbare Einzeleinträge werden übersprungen; ist die Antwort als
    Ganzes kein erwartetes Objekt, kommt ein kurzer Fehlertext zurück.
    """
    if not isinstance(raw, dict):
        return {}, UNEXPECTED_RESPONSE
    playerstats = raw.get("playerstats", {})
    if not isinstance(playerstats, dict):
        return {}, UNEXPECTED_RESPONSE
    if "error" in playerstats:
        return {}, str(playerstats["error"])[:ERROR_MAX_LEN]
    entries = playerstats.get("stats") or []
    if not isinstance(entries, list):
        return {}, UNEXPECTED_RESPONSE
    stats: dict[str, int] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name")
        if not isinstance(name, str) or not name:
            continue
        number = stat_value(entry.get("value", 0))
        if number is not None:
            stats[name] = number
    return stats, None
