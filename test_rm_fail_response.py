"""Run: python3 -m unittest test_rm_fail_response"""

import contextlib
import io
import sys
import types
import unittest

for _name in ("psycopg2", "psycopg2.pool", "psycopg2.extras"):
    sys.modules.setdefault(_name, types.ModuleType(_name))
sys.modules["psycopg2"].pool = sys.modules["psycopg2.pool"]
sys.modules["psycopg2"].extras = sys.modules["psycopg2.extras"]
sys.modules["psycopg2.pool"].ThreadedConnectionPool = object
sys.modules["psycopg2.extras"].RealDictCursor = object

import rustmetrics as rm  # noqa: E402


class _BrokenSocketFile(io.BytesIO):
    """Accepts `good_writes` writes, then behaves like a socket whose client is gone."""

    def __init__(self, good_writes: int):
        super().__init__()
        self._good_writes = good_writes

    def write(self, data) -> int:
        if self._good_writes <= 0:
            raise BrokenPipeError(32, "Broken pipe")
        self._good_writes -= 1
        return super().write(data)


def _handler(wfile) -> rm.Handler:
    handler = rm.Handler.__new__(rm.Handler)  # ohne Socket: __init__ wuerde sofort eine Anfrage lesen
    handler.wfile = wfile
    handler.request_version = "HTTP/1.1"
    handler.path = "/api/me/friends?token=secret"
    handler.requestline = "GET /api/me/friends HTTP/1.1"
    handler.client_address = ("203.0.113.9", 1234)
    handler.close_connection = False
    return handler


class FailResponseTest(unittest.TestCase):
    def _respond(self, handler, action, ctx="friends") -> str:
        """Same shape as the routes: try the answer, hand any error to _fail. Returns the stderr log."""
        log = io.StringIO()
        with contextlib.redirect_stderr(log):
            try:
                action()
            except Exception as e:
                handler._fail(e, ctx)
        return log.getvalue()

    def test_sends_500_when_nothing_was_sent_yet(self):
        handler = _handler(io.BytesIO())

        def action():
            raise ConnectionResetError("upstream closed the connection")

        log = self._respond(handler, action)
        self.assertIn(b" 500 ", handler.wfile.getvalue())
        self.assertIn("[err ", log)

    def test_client_disconnect_while_answering_is_one_log_line_without_second_answer(self):
        for good_writes in (0, 1):  # Abbruch beim Header bzw. beim Body
            with self.subTest(good_writes=good_writes):
                handler = _handler(_BrokenSocketFile(good_writes))
                log = self._respond(handler, lambda h=handler: h._json({"friends": []}))
                self.assertEqual(log, "[http] client disconnect friends: BrokenPipeError\n")
                self.assertTrue(handler.close_connection)

    def test_client_already_gone_when_sending_the_500_does_not_raise(self):
        handler = _handler(_BrokenSocketFile(0))

        def action():
            raise ValueError("db failure")

        log = self._respond(handler, action)
        self.assertIn("ValueError: db failure", log)
        self.assertIn("[http] client disconnect friends", log)
        self.assertTrue(handler.close_connection)

    def test_log_falls_back_to_path_without_query(self):
        handler = _handler(_BrokenSocketFile(0))
        log = self._respond(handler, lambda: handler._json({}), ctx="")
        self.assertIn("client disconnect /api/me/friends:", log)
        self.assertNotIn("secret", log)

    def test_other_error_after_response_start_is_logged_but_not_answered_twice(self):
        handler = _handler(io.BytesIO())

        def action():
            handler._json({"ok": True})
            raise ValueError("late failure")

        log = self._respond(handler, action)
        self.assertEqual(handler.wfile.getvalue().count(b"HTTP/1."), 1)
        self.assertIn("ValueError: late failure", log)
        self.assertTrue(handler.close_connection)


if __name__ == "__main__":
    unittest.main()
