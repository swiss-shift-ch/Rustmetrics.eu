"""Tests fuer rm_settings.parse_notify_flags (Discord-Benachrichtigungs-Schalter)."""
import pytest

from rm_settings import parse_notify_flags


def test_defaults_when_flags_missing():
    assert parse_notify_flags({}) == (True, False)


def test_real_booleans_are_taken_as_is():
    assert parse_notify_flags({"notify_online": False, "notify_offline": True}) == (False, True)


@pytest.mark.parametrize("value", ["false", "0", "", 0, 1, None, [], {}])
def test_non_boolean_online_flag_is_rejected(value):
    # Vorher: bool("false") == True -> Online-Benachrichtigung blieb an
    with pytest.raises(ValueError):
        parse_notify_flags({"notify_online": value})


@pytest.mark.parametrize("value", ["true", "1", 1])
def test_non_boolean_offline_flag_is_rejected(value):
    with pytest.raises(ValueError):
        parse_notify_flags({"notify_offline": value})
