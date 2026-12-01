"""Tests fuer _http_get: entpackte Antworten (gzip/brotli) duerfen die Groessengrenze nicht umgehen."""
from __future__ import annotations

import gzip

import pytest

import rm_skins


class _FakeResponse:
    def __init__(self, body: bytes, encoding: str | None):
        self._body = body
        self.headers = {"Content-Encoding": encoding} if encoding else {}

    def read(self, n: int = -1) -> bytes:
        return self._body if n is None or n < 0 else self._body[:n]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _serve(monkeypatch, body: bytes, encoding: str | None) -> None:
    monkeypatch.setattr(rm_skins.urllib.request, "urlopen",
                        lambda req, timeout=None: _FakeResponse(body, encoding))


class TestHttpGetDecompression:
    def test_plain_body_is_returned_unchanged(self, monkeypatch):
        _serve(monkeypatch, b"hello", None)
        assert rm_skins._http_get("https://x.test/", {}) == b"hello"

    def test_gzip_body_is_decompressed(self, monkeypatch):
        _serve(monkeypatch, gzip.compress(b'{"ok": true}'), "gzip")
        assert rm_skins._http_get("https://x.test/", {}) == b'{"ok": true}'

    def test_gzip_bomb_over_max_bytes_is_rejected(self, monkeypatch):
        # 50 KB komprimiert passen unter max_bytes, entpackt sind es 50 MB
        bomb = gzip.compress(b"\0" * (50 * 1024 * 1024))
        _serve(monkeypatch, bomb, "gzip")
        with pytest.raises(rm_skins.BadCompressedResponse, match="zu gross"):
            rm_skins._http_get("https://x.test/", {}, max_bytes=1024 * 1024)

    def test_gzip_bomb_without_max_bytes_hits_default_cap(self, monkeypatch):
        monkeypatch.setattr(rm_skins, "MAX_DECOMPRESSED_BYTES", 1024 * 1024)
        _serve(monkeypatch, gzip.compress(b"\0" * (8 * 1024 * 1024)), "gzip")
        with pytest.raises(rm_skins.BadCompressedResponse, match="zu gross"):
            rm_skins._http_get("https://x.test/", {})

    def test_gzip_exactly_at_limit_is_accepted(self, monkeypatch):
        payload = b"a" * 4096
        _serve(monkeypatch, gzip.compress(payload), "gzip")
        assert rm_skins._http_get("https://x.test/", {}, max_bytes=4096) == payload

    def test_truncated_gzip_raises(self, monkeypatch):
        _serve(monkeypatch, gzip.compress(b"x" * 10000)[:-12], "gzip")
        with pytest.raises(rm_skins.BadCompressedResponse, match="unvollstaendig"):
            rm_skins._http_get("https://x.test/", {})

    def test_multi_member_gzip_is_rejected_not_truncated(self, monkeypatch):
        _serve(monkeypatch, gzip.compress(b"aa") + gzip.compress(b"bb"), "gzip")
        with pytest.raises(rm_skins.BadCompressedResponse, match="nach dem Ende"):
            rm_skins._http_get("https://x.test/", {})

    def test_errors_are_not_runtime_errors(self):
        # enrich_skin_image_urls() behandelt RuntimeError als Steam-429 und bricht ab
        assert not issubclass(rm_skins.BadCompressedResponse, RuntimeError)


try:
    import brotli
except ImportError:  # pragma: no cover
    brotli = None


@pytest.mark.skipif(brotli is None, reason="brotli nicht installiert")
class TestHttpGetBrotli:
    def test_brotli_body_is_decompressed(self, monkeypatch):
        _serve(monkeypatch, brotli.compress(b"[1, 2, 3]"), "br")
        assert rm_skins._http_get("https://x.test/", {}) == b"[1, 2, 3]"

    def test_brotli_bomb_is_rejected(self, monkeypatch):
        monkeypatch.setattr(rm_skins, "MAX_DECOMPRESSED_BYTES", 1024 * 1024)
        _serve(monkeypatch, brotli.compress(b"\0" * (16 * 1024 * 1024)), "br")
        with pytest.raises(rm_skins.BadCompressedResponse, match="zu gross"):
            rm_skins._http_get("https://x.test/", {})

    def test_brotli_exactly_at_limit_is_accepted(self, monkeypatch):
        payload = bytes(range(256)) * 16
        _serve(monkeypatch, brotli.compress(payload), "br")
        assert rm_skins._http_get("https://x.test/", {}, max_bytes=len(payload)) == payload

    def test_brotli_one_over_limit_is_rejected(self, monkeypatch):
        payload = bytes(range(256)) * 16
        _serve(monkeypatch, brotli.compress(payload), "br")
        with pytest.raises(rm_skins.BadCompressedResponse, match="zu gross"):
            rm_skins._http_get("https://x.test/", {}, max_bytes=len(payload) - 1)

    def test_truncated_brotli_raises(self, monkeypatch):
        data = brotli.compress(bytes(range(256)) * 200)
        _serve(monkeypatch, data[: len(data) // 2], "br")
        with pytest.raises(rm_skins.BadCompressedResponse, match="unvollstaendig"):
            rm_skins._http_get("https://x.test/", {})
