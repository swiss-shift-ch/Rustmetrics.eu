"""Run: python3 -m unittest test_game_score"""

import io
import sys
import types
import unittest
from unittest import mock

for _name in ("psycopg2", "psycopg2.pool", "psycopg2.extras"):
    sys.modules.setdefault(_name, types.ModuleType(_name))
sys.modules["psycopg2"].pool = sys.modules["psycopg2.pool"]
sys.modules["psycopg2"].extras = sys.modules["psycopg2.extras"]
sys.modules["psycopg2.pool"].ThreadedConnectionPool = object
sys.modules["psycopg2.extras"].RealDictCursor = object

import rustmetrics as rm  # noqa: E402

SECRET_DETAIL = 'relation "game_scores" does not exist at host 10.0.0.5 user rm_app'


class _FailingConn:
    def __enter__(self):
        raise RuntimeError(SECRET_DETAIL)

    def __exit__(self, *exc):
        return False


class _OkCursor:
    def __init__(self):
        self.calls = []

    def execute(self, sql, params):
        self.calls.append((sql, params))


class _OkConn:
    def __init__(self, cursor):
        self.cursor = cursor

    def __enter__(self):
        return (object(), self.cursor)

    def __exit__(self, *exc):
        return False


class SubmitGameScoreDbErrorTest(unittest.TestCase):
    def setUp(self):
        rm._score_buckets.clear()

    def test_db_error_returns_generic_message_without_internals(self):
        stderr = io.StringIO()
        with mock.patch.object(rm, "_Conn", _FailingConn), mock.patch.object(sys, "stderr", stderr):
            ok, err = rm.submit_game_score(91001, "flap", 3, 6000)

        self.assertFalse(ok)
        self.assertEqual(err, "db error")
        self.assertNotIn("10.0.0.5", err)
        self.assertNotIn("RuntimeError", err)

    def test_db_error_is_logged_server_side(self):
        stderr = io.StringIO()
        with mock.patch.object(rm, "_Conn", _FailingConn), mock.patch.object(sys, "stderr", stderr):
            rm.submit_game_score(91002, "flap", 3, 6000)

        log = stderr.getvalue()
        self.assertIn("[game_score]", log)
        self.assertIn("RuntimeError", log)
        self.assertIn(SECRET_DETAIL, log)

    def test_successful_insert_unchanged(self):
        cursor = _OkCursor()
        with mock.patch.object(rm, "_Conn", lambda: _OkConn(cursor)):
            ok, err = rm.submit_game_score(91003, "flap", 3, 6000)

        self.assertTrue(ok)
        self.assertIsNone(err)
        self.assertEqual(len(cursor.calls), 1)
        self.assertEqual(cursor.calls[0][1][:4], (91003, "flap", 3, 6000))


if __name__ == "__main__":
    unittest.main()
