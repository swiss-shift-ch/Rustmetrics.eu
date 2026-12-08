"""Tests fuer rm_sitemap: Top-Server fuer /sitemap.xml."""
from rm_sitemap import SITEMAP_SERVERS_MAX, sitemap_server_paths


def _srv(host, port, players):
    return {"host": host, "port": port, "players_count": players}


def test_sorts_by_players_descending():
    servers = [_srv("1.1.1.1", 28015, 3), _srv("2.2.2.2", 28015, 250), _srv("3.3.3.3", 28015, 40)]
    assert sitemap_server_paths(servers) == [
        "/server/2.2.2.2:28015", "/server/3.3.3.3:28015", "/server/1.1.1.1:28015"]


def test_keeps_only_the_top_n_by_players():
    servers = [_srv(f"10.0.0.{i}", 28015, i) for i in range(1, 151)]
    paths = sitemap_server_paths(servers, limit=100)
    assert len(paths) == 100
    assert paths[0] == "/server/10.0.0.150:28015"
    assert "/server/10.0.0.50:28015" not in paths


def test_default_limit_is_100():
    assert SITEMAP_SERVERS_MAX == 100


def test_encodes_host_like_browser_links():
    paths = sitemap_server_paths([_srv("2a01:4f8::1", 28015, 5), _srv("rust eu.example", 28016, 4)])
    assert paths == ["/server/2a01%3A4f8%3A%3A1:28015", "/server/rust%20eu.example:28016"]


def test_skips_missing_host_and_invalid_port():
    servers = [_srv("", 28015, 9), _srv(None, 28015, 9), _srv("1.1.1.1", 0, 9),
               _srv("1.1.1.1", 70000, 9), _srv("1.1.1.1", "abc", 9), _srv("4.4.4.4", "28015", 1)]
    assert sitemap_server_paths(servers) == ["/server/4.4.4.4:28015"]


def test_unparseable_player_counts_sort_as_zero():
    servers = [_srv("1.1.1.1", 28015, None), _srv("2.2.2.2", 28015, "12"), _srv("3.3.3.3", 28015, "n/a")]
    assert sitemap_server_paths(servers)[0] == "/server/2.2.2.2:28015"


def test_skips_non_dict_entries_and_handles_empty():
    assert sitemap_server_paths([None, "x", 5]) == []
    assert sitemap_server_paths([]) == []


def test_input_is_not_modified():
    servers = [_srv("1.1.1.1", 28015, 1), _srv("2.2.2.2", 28015, 2)]
    before = [dict(s) for s in servers]
    sitemap_server_paths(servers)
    assert servers == before


def test_default_call_caps_at_100():
    servers = [_srv(f"10.0.{i // 250}.{i % 250}", 28015, i) for i in range(130)]
    assert len(sitemap_server_paths(servers)) == SITEMAP_SERVERS_MAX


def test_ties_keep_cache_order():
    servers = [_srv("1.1.1.1", 28015, 7), _srv("2.2.2.2", 28015, 7)]
    assert sitemap_server_paths(servers) == ["/server/1.1.1.1:28015", "/server/2.2.2.2:28015"]
