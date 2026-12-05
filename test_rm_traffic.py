"""Tests fuer rm_traffic.log_day_from_ts: Kalendertag (UTC) aus dem Caddy-"ts"-Feld."""
import pytest

from rm_traffic import log_day_from_ts


@pytest.mark.parametrize("raw,expected", [
    ("1764918000.123", "2025-12-05"),
    ("1764918000", "2025-12-05"),
    ("0", "1970-01-01"),
    ("253402300799", "9999-12-31"),
])
def test_gueltiger_zeitstempel_ergibt_utc_tag(raw, expected):
    assert log_day_from_ts(raw) == expected


@pytest.mark.parametrize("raw", [
    "1.2.3",          # kein Float -> ValueError
    ".",              # kein Float
    "",               # leer
    "9" * 400,        # float -> inf -> gmtime OverflowError
    "1" + "0" * 20,   # endlich, aber ausserhalb time_t -> OverflowError
    "1000000000000",  # gmtime ok, aber Jahr 33658 -> kein gueltiges DATE
    "253402300800",   # 10000-01-01
])
def test_unbrauchbarer_zeitstempel_ergibt_none(raw):
    assert log_day_from_ts(raw) is None


def test_none_ergibt_none():
    assert log_day_from_ts(None) is None
