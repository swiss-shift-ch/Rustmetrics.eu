"""SEO helpers: canonical-host redirect and the server-rendered /browser page."""

from html import escape
from urllib.parse import quote

BROWSER_ROWS_MAX = 100
PORT_MIN = 1
PORT_MAX = 65535
INT_TEXT_MAX_DIGITS = 9

_HOME_TITLE = "<title>RustMetrics — Rust Server &amp; Player Tracker</title>"
_BROWSER_TITLE = "<title>Rust Server Browser — Live Pop, Wipes &amp; Filters | RustMetrics</title>"
_HOME_DESCRIPTION = (
    '<meta name="description" content="RustMetrics — focused, ad-free server &amp; player '
    "tracker for Facepunch Rust. Watchlist with Discord webhook notifications, live server "
    'browser, wipe countdown, population charts. Steam login, no email needed." />'
)
_BROWSER_DESCRIPTION = (
    '<meta name="description" content="Live Rust server browser: thousands of servers with '
    "population, queue, map and next wipe. Filter by region, vanilla/modded, solo/duo/trio "
    'and fresh wipes." />'
)


def canonical_redirect_location(host_header: str | None, request_path: str, origin: str) -> str | None:
    """Target for a 301 when the request arrived on the www host, otherwise None."""
    host = (host_header or "").strip().lower()
    if not host.startswith("www."):
        return None
    path = request_path if request_path.startswith("/") else "/"
    return f"{origin.rstrip('/')}{path}"


def _as_int(value: object) -> int | None:
    """Whole number from cache data (int, integral float or short digit string); None otherwise, incl. bool."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value) if value.is_integer() else None
    if isinstance(value, str):
        text = value.strip()
        if text.isascii() and text.isdigit() and len(text) <= INT_TEXT_MAX_DIGITS:
            return int(text)
    return None


def _valid_port(server: dict) -> int | None:
    port = _as_int(server.get("port"))
    return port if port is not None and PORT_MIN <= port <= PORT_MAX else None


def _count(server: dict, key: str) -> int:
    return max(_as_int(server.get(key)) or 0, 0)


def _browser_row_html(server: dict, port: int) -> str:
    href = f"/server/{quote(str(server['host']), safe='')}:{port}"
    return (
        '<div class="browse-row">'
        f'<div class="brow-name"><a class="brow-link" href="{escape(href)}">'
        f"<strong>{escape(str(server.get('name') or ''))}</strong></a></div>"
        f'<div class="brow-pop">{_count(server, "players_count")}'
        f'<span class="max">/{_count(server, "max_players")}</span></div>'
        f'<div class="brow-map">{escape(str(server.get("map") or "—"))}</div>'
        '<div class="brow-wipe">—</div>'
        '<div class="brow-actions"></div></div>'
    )


def browser_rows_html(servers: list[dict], limit: int = BROWSER_ROWS_MAX) -> str:
    valid = ((s, _valid_port(s)) for s in servers if s.get("host"))
    ranked = sorted(
        ((s, port) for s, port in valid if port is not None),
        key=lambda pair: _count(pair[0], "players_count"),
        reverse=True,
    )
    return "".join(_browser_row_html(s, port) for s, port in ranked[:limit])


def render_browser_page(index_html: str, servers: list[dict], origin: str) -> str:
    """index.html with the browser view active, its own title/canonical and crawlable server links."""
    base = origin.rstrip("/")
    replacements = [
        (_HOME_TITLE, _BROWSER_TITLE),
        (_HOME_DESCRIPTION, _BROWSER_DESCRIPTION),
        (f'<link rel="canonical" href="{base}/" />', f'<link rel="canonical" href="{base}/browser" />'),
        (f'<meta property="og:url" content="{base}/" />', f'<meta property="og:url" content="{base}/browser" />'),
        ('<button class="nav-item is-active" data-tab="watchlist"', '<button class="nav-item" data-tab="watchlist"'),
        ('<button class="nav-item" data-tab="browse"', '<button class="nav-item is-active" data-tab="browse"'),
        (
            '<section class="view view-watchlist is-active" data-view="watchlist">',
            '<section class="view view-watchlist" data-view="watchlist" hidden>',
        ),
        (
            '<section class="view view-browse" data-view="browse" hidden>',
            '<section class="view view-browse is-active" data-view="browse">',
        ),
        (
            '<div id="browse-results" class="browse-results"></div>',
            f'<div id="browse-results" class="browse-results">{browser_rows_html(servers)}</div>',
        ),
    ]
    missing = [old for old, _ in replacements if index_html.count(old) != 1]
    if missing:
        raise ValueError(f"index.html markers not found exactly once: {missing}")
    html = index_html
    for old, new in replacements:
        html = html.replace(old, new, 1)
    return html
