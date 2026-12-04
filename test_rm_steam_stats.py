import pytest

from rm_steam_stats import (
    ERROR_MAX_LEN, PG_BIGINT_MAX, UNEXPECTED_RESPONSE, parse_user_stats, stat_value,
)


def test_normal_response_parsed():
    raw = {"playerstats": {"stats": [{"name": "deaths", "value": 12},
                                     {"name": "kill_player", "value": 3}]}}
    assert parse_user_stats(raw) == ({"deaths": 12, "kill_player": 3}, None)


def test_missing_value_counts_as_zero_like_before():
    assert parse_user_stats({"playerstats": {"stats": [{"name": "x"}]}}) == ({"x": 0}, None)


@pytest.mark.parametrize("raw", [None, [], "x", 5])
def test_non_object_body_is_error_not_exception(raw):
    assert parse_user_stats(raw) == ({}, UNEXPECTED_RESPONSE)


@pytest.mark.parametrize("ps", [None, [], "x"])
def test_non_object_playerstats_is_error(ps):
    assert parse_user_stats({"playerstats": ps}) == ({}, UNEXPECTED_RESPONSE)


def test_stats_not_a_list_is_error():
    assert parse_user_stats({"playerstats": {"stats": {"a": 1}}}) == ({}, UNEXPECTED_RESPONSE)


def test_steam_error_field_kept_and_truncated():
    stats, err = parse_user_stats({"playerstats": {"error": "Requested app has no stats"}})
    assert stats == {} and err == "Requested app has no stats"
    _, long_err = parse_user_stats({"playerstats": {"error": "e" * 5000}})
    assert len(long_err) == ERROR_MAX_LEN


def test_bad_entries_are_skipped_good_ones_kept():
    raw = {"playerstats": {"stats": [
        5, None, "deaths", {"value": 1}, {"name": 7, "value": 1}, {"name": "", "value": 1},
        {"name": "a", "value": "abc"}, {"name": "b", "value": float("inf")},
        {"name": "c", "value": PG_BIGINT_MAX + 1}, {"name": "ok", "value": 9},
    ]}}
    assert parse_user_stats(raw) == ({"ok": 9}, None)


@pytest.mark.parametrize("value,expected", [
    (0, 0), (42, 42), (-3, -3), (7.0, 7), ("15", 15), (" 15 ", 15), ("-2", -2),
    (PG_BIGINT_MAX, PG_BIGINT_MAX),
    (True, None), (12.5, 12), (float("nan"), None), ("1.5", None), ("²", None),
    ("", None), ("-", None), (None, None), ([1], None), (PG_BIGINT_MAX + 1, None),
])
def test_stat_value(value, expected):
    assert stat_value(value) == expected


def test_query_rust_user_stats_handles_list_body(monkeypatch):
    import io
    import rustmetrics

    monkeypatch.setattr(rustmetrics, "STEAM_API_KEY", "dummy")
    monkeypatch.setattr(rustmetrics.urllib.request, "urlopen",
                        lambda *a, **k: io.BytesIO(b"[]"))
    result = rustmetrics.query_rust_user_stats(76561198000000000)
    assert result == {"is_private": False, "stats": {}, "raw": None,
                      "error": UNEXPECTED_RESPONSE}
