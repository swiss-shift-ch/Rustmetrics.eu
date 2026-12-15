"""Run: python3 -m unittest test_rm_watch_server

Runs the real watchlist statements against SQLite, which shares Postgres' ON CONFLICT syntax.
"""

import sqlite3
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

USER, OTHER_USER = 1, 2
LIMIT = 2

SCHEMA = """
CREATE TABLE servers (
    id INTEGER PRIMARY KEY, host TEXT NOT NULL, port INTEGER NOT NULL,
    first_seen BIGINT, UNIQUE(host, port));
CREATE TABLE watched_servers (
    user_id BIGINT NOT NULL, server_id INTEGER NOT NULL, added_at BIGINT,
    UNIQUE(user_id, server_id));
"""


class _PgStyleCursor:
    """SQLite cursor that accepts psycopg2's %s placeholders."""

    def __init__(self, cursor: sqlite3.Cursor):
        self._cursor = cursor

    def execute(self, sql: str, params: tuple = ()) -> None:
        self._cursor.execute(sql.replace("%s", "?"), params)

    def fetchone(self):
        return self._cursor.fetchone()


class AddWatchServerLimitTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        conn = mock.MagicMock()
        conn.return_value.__enter__.side_effect = lambda: (self.db, _PgStyleCursor(self.db.cursor()))
        conn.return_value.__exit__.return_value = False
        for target, value in (
            ("_Conn", conn),
            ("MAX_WATCHED_SERVERS", LIMIT),
            ("validate_public_host", mock.MagicMock()),
            ("threading", mock.MagicMock()),   # kein Sofort-Poll im Test
        ):
            patcher = mock.patch.object(rm, target, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def _watched(self, user_id: int) -> int:
        return self.db.execute(
            "SELECT COUNT(*) FROM watched_servers WHERE user_id=?", (user_id,)).fetchone()[0]

    def _fill_watchlist(self, user_id: int = USER) -> list:
        return [rm.add_watch_server(user_id, f"8.8.8.{i}", 28015) for i in range(LIMIT)]

    def test_readding_watched_server_at_limit_returns_its_id(self):
        ids = self._fill_watchlist()
        self.assertEqual(rm.add_watch_server(USER, "8.8.8.0", 28015), ids[0])
        self.assertEqual(self._watched(USER), LIMIT)

    def test_new_server_at_limit_is_still_rejected(self):
        self._fill_watchlist()
        with self.assertRaises(PermissionError):
            rm.add_watch_server(USER, "8.8.4.4", 28015)
        self.assertEqual(self._watched(USER), LIMIT)

    def test_server_watched_by_someone_else_counts_against_own_limit(self):
        self._fill_watchlist()
        rm.add_watch_server(OTHER_USER, "8.8.4.4", 28015)
        with self.assertRaises(PermissionError):
            rm.add_watch_server(USER, "8.8.4.4", 28015)

    def test_below_limit_server_is_added(self):
        sid = rm.add_watch_server(USER, "8.8.8.8", 28015)
        self.assertIsInstance(sid, int)
        self.assertEqual(self._watched(USER), 1)


if __name__ == "__main__":
    unittest.main()
