import json

from rm_game_input import json_int


def test_plain_ints_and_numeric_strings():
    assert json_int(42) == 42
    assert json_int("7") == 7
    assert json_int(0) == 0


def test_floats_are_truncated_like_before():
    assert json_int(12.9) == 12


def test_infinity_from_json_returns_none():
    for raw in ('{"v": 1e999}', '{"v": Infinity}', '{"v": -Infinity}'):
        assert json_int(json.loads(raw)["v"]) is None


def test_nan_and_garbage_return_none():
    assert json_int(float("nan")) is None
    assert json_int("abc") is None
    assert json_int(None) is None
    assert json_int([1]) is None
    assert json_int({"a": 1}) is None


def test_bool_keeps_previous_behaviour():
    assert json_int(True) == 1
