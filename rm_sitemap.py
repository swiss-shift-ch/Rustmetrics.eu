"""Server entries for /sitemap.xml: most populated servers, with links encoded like /browser."""
from __future__ import annotations

from urllib.parse import quote

SITEMAP_SERVERS_MAX = 100


def _as_int(value, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return default


def sitemap_server_paths(servers: list, limit: int = SITEMAP_SERVERS_MAX) -> list[str]:
    """`/server/<host>:<port>` paths of the `limit` most populated servers.

    The browse cache keeps Valve's arbitrary order, so without sorting the
    sitemap would list a random slice instead of the top servers.
    """
    valid = [s for s in servers
             if isinstance(s, dict) and s.get("host") and 1 <= _as_int(s.get("port")) <= 65535]
    ranked = sorted(valid, key=lambda s: _as_int(s.get("players_count")), reverse=True)
    return [f"/server/{quote(str(s['host']), safe='')}:{_as_int(s['port'])}" for s in ranked[:limit]]
