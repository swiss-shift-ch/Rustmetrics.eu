"""Run: python3 -m unittest test_rm_watch_player

Runs the real upsert statement against SQLite, which shares Postgres' ON CONFLICT syntax.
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

USER, SERVER, NAME = 1, 7, "Bob"
STEAM_ID = 76561198000000001
OTHER_STEAM_ID = 76561198000000002

SCHEMA = """
CREATE TABLE watched_servers (user_id BIGINT, server_id INTEGER);
CREATE TABLE watched_players (
    id INTEGER PRIMARY KEY, user_id BIGINT NOT NULL, server_id INTEGER NOT NULL,
    name TEXT NOT NULL, added_at BIGINT NOT NULL, steam_id BIGINT,
    UNIQUE(user_id, server_id, name));
"""


class _PgStyleCursor:
    """SQLite cursor that accepts psycopg2's %s placeholders."""

    def __init__(self, cursor: sqlite3.Cursor):
        self._cursor = cursor

    def execute(self, sql: str, params: tuple = ()) -> None:
        self._cursor.execute(sql.replace("%s", "?"), params)

    def fetchone(self):
        return self._cursor.fetchone()


class AddWatchPlayerTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self.db.execute("INSERT INTO watched_servers VALUES (?,?)", (USER, SERVER))
        conn = mock.MagicMock()
        conn.return_value.__enter__.side_effect = lambda: (self.db, _PgStyleCursor(self.db.cursor()))
        conn.return_value.__exit__.return_value = False
        patcher = mock.patch.object(rm, "_Conn", conn)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _steam_ids(self) -> list:
        return [r["steam_id"] for r in self.db.execute("SELECT steam_id FROM watched_players")]

    def test_adding_tracked_player_again_by_name_keeps_steam_link(self):
        rm.add_watch_player(USER, SERVER, NAME, steam_id=STEAM_ID)
        rm.add_watch_player(USER, SERVER, NAME)
        self.assertEqual(self._steam_ids(), [STEAM_ID])

    def test_adding_steam_profile_links_existing_name_entry(self):
        rm.add_watch_player(USER, SERVER, NAME)
        rm.add_watch_player(USER, SERVER, NAME, steam_id=STEAM_ID)
        self.assertEqual(self._steam_ids(), [STEAM_ID])

    def test_new_steam_profile_with_same_name_replaces_old_link(self):
        rm.add_watch_player(USER, SERVER, NAME, steam_id=STEAM_ID)
        rm.add_watch_player(USER, SERVER, NAME, steam_id=OTHER_STEAM_ID)
        self.assertEqual(self._steam_ids(), [OTHER_STEAM_ID])

    def test_name_only_entry_has_no_steam_link(self):
        rm.add_watch_player(USER, SERVER, NAME)
        self.assertEqual(self._steam_ids(), [None])


if __name__ == "__main__":
    unittest.main()
