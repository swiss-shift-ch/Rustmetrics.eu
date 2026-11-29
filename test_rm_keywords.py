"""parse_rust_keywords: Version-Feld nur mit ASCII-Ziffern."""
from rm_rust import parse_rust_keywords


def test_version_with_superscript_digit_is_tag_not_crash():
    # "²".isdigit() ist True, int("²") wirft ValueError -> ganzer Browse-Lauf brach ab
    out = parse_rust_keywords("mp200,v²,born1759312800")
    assert "version_kw" not in out
    assert out["tags"] == ["v²"]
    assert out["max_players_kw"] == 200
    assert out["born_ts"] == 1759312800


def test_version_with_arabic_indic_digits_is_tag():
    out = parse_rust_keywords("v٢٥٤٠")
    assert "version_kw" not in out
    assert out["tags"] == ["v٢٥٤٠"]


def test_version_ascii_digits_still_parsed():
    assert parse_rust_keywords("v2540")["version_kw"] == 2540


def test_vanilla_tag_unchanged():
    assert parse_rust_keywords("vanilla")["tags"] == ["vanilla"]
