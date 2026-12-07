"""SteamID64 robust aus Steam-Web-API-Antworten lesen (Freundesliste, Player-Summaries).

Vorher las ``fetch_friend_list`` jeden Eintrag per ``int(f["steamid"])``: ein
einziger Eintrag ohne Objekt/ohne steamid/mit Unsinn warf, die Exception wurde
gefangen und die *ganze* Freundesliste ging verloren (/api/me/friends meldete
«private or empty»). ``fetch_player_summaries`` fing nur KeyError/ValueError –
ein Nicht-Objekt oder ``steamid: null`` (TypeError) brach den Rest des
100er-Batches ab, diese Spieler fehlten dann in Presence und Freundesanzeige.
"""

from __future__ import annotations

import re

_STEAMID64_RE = re.compile(r"7656\d{13}")


def parse_steam_id(value) -> int | None:
    """SteamID64 als int (17 Ziffern, beginnt mit 7656), sonst None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        text = str(value)
    elif isinstance(value, str):
        text = value.strip()
    else:
        return None
    if not (text.isascii() and _STEAMID64_RE.fullmatch(text)):
        return None
    return int(text)


def parse_friend_ids(raw) -> list[int]:
    """Gültige, eindeutige SteamIDs aus GetFriendList; kaputte Einträge werden übersprungen."""
    friendslist = raw.get("friendslist") if isinstance(raw, dict) else None
    friends = friendslist.get("friends") if isinstance(friendslist, dict) else None
    if not isinstance(friends, list):
        return []
    ids: list[int] = []
    seen: set[int] = set()
    for entry in friends:
        sid = parse_steam_id(entry.get("steamid")) if isinstance(entry, dict) else None
        if sid is not None and sid not in seen:
            seen.add(sid)
            ids.append(sid)
    return ids


def summaries_by_id(raw) -> dict[int, dict]:
    """GetPlayerSummaries-Antwort → {steam_id: player}; kaputte Einträge werden übersprungen."""
    response = raw.get("response") if isinstance(raw, dict) else None
    players = response.get("players") if isinstance(response, dict) else None
    if not isinstance(players, list):
        return {}
    out: dict[int, dict] = {}
    for player in players:
        sid = parse_steam_id(player.get("steamid")) if isinstance(player, dict) else None
        if sid is not None:
            out[sid] = player
    return out
