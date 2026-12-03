"""Run: python3 -m unittest test_rm_db_pool

_Conn soll bei kurz erschoepftem Pool auf eine freie Verbindung warten,
statt sofort mit PoolError abzubrechen (Crawler-Schuebe auf /player/
leerten den Pool, der Poller verlor dann ~27 Server pro Runde).
"""

import sys
import types
import unittest
from unittest import mock

for _name in ("psycopg2", "psycopg2.pool", "psycopg2.extras"):
    sys.modules.setdefault(_name, types.ModuleType(_name))
sys.modules["psycopg2"].pool = sys.modules["psycopg2.pool"]
sys.modules["psycopg2"].extras = sys.modules["psycopg2.extras"]
if not hasattr(sys.modules["psycopg2.pool"], "ThreadedConnectionPool"):
    sys.modules["psycopg2.pool"].ThreadedConnectionPool = object
if not hasattr(sys.modules["psycopg2.extras"], "DictCursor"):
    sys.modules["psycopg2.extras"].DictCursor = object
if not hasattr(sys.modules["psycopg2.pool"], "PoolError"):
    class _PoolError(Exception):
        pass
    sys.modules["psycopg2.pool"].PoolError = _PoolError

import rm_db  # noqa: E402

PoolError = sys.modules["psycopg2.pool"].PoolError


class FakePool:
    """Pool, der die ersten `leer` getconn()-Aufrufe mit PoolError beantwortet."""

    def __init__(self, leer=0, closed=False):
        self.leer = leer
        self.closed = closed
        self.getconn_aufrufe = 0
        self.zurueck = []
        self.conn = mock.Mock()

    def getconn(self):
        self.getconn_aufrufe += 1
        if self.closed:
            raise PoolError("connection pool is closed")
        if self.getconn_aufrufe <= self.leer:
            raise PoolError("connection pool exhausted")
        return self.conn

    def putconn(self, conn, close=False):
        self.zurueck.append((conn, close))


class PoolWartenTest(unittest.TestCase):
    def _mit_pool(self, pool):
        return mock.patch.object(rm_db, "_pool", pool)

    def test_kurz_erschoepfter_pool_wird_abgewartet(self):
        pool = FakePool(leer=3)
        with self._mit_pool(pool), mock.patch.object(rm_db.time, "sleep") as schlaf:
            with rm_db._Conn(cursor=False) as conn:
                self.assertIs(conn, pool.conn)
        self.assertEqual(pool.getconn_aufrufe, 4)
        self.assertEqual(schlaf.call_count, 3)
        self.assertEqual(pool.zurueck, [(pool.conn, False)])

    def test_dauerhaft_erschoepft_wirft_nach_wartezeit(self):
        pool = FakePool(leer=10**9)
        uhr = iter(x * 0.5 for x in range(1000))
        with self._mit_pool(pool), \
                mock.patch.object(rm_db, "POOL_WAIT_SEC", 2.0), \
                mock.patch.object(rm_db.time, "monotonic", lambda: next(uhr)), \
                mock.patch.object(rm_db.time, "sleep"):
            with self.assertRaises(PoolError):
                with rm_db._Conn(cursor=False):
                    pass
        self.assertLess(pool.getconn_aufrufe, 10)
        self.assertEqual(pool.zurueck, [])

    def test_geschlossener_pool_wartet_nicht(self):
        pool = FakePool(closed=True)
        with self._mit_pool(pool), mock.patch.object(rm_db.time, "sleep") as schlaf:
            with self.assertRaises(PoolError):
                with rm_db._Conn(cursor=False):
                    pass
        self.assertEqual(pool.getconn_aufrufe, 1)
        schlaf.assert_not_called()

    def test_wartezeit_null_wirft_sofort(self):
        pool = FakePool(leer=1)
        with self._mit_pool(pool), mock.patch.object(rm_db, "POOL_WAIT_SEC", 0.0), \
                mock.patch.object(rm_db.time, "sleep") as schlaf:
            with self.assertRaises(PoolError):
                with rm_db._Conn(cursor=False):
                    pass
        self.assertEqual(pool.getconn_aufrufe, 1)
        schlaf.assert_not_called()

    def test_wartezeit_aus_env_begrenzt(self):
        self.assertEqual(rm_db._pool_wait_sec("-5"), 0.0)
        self.assertEqual(rm_db._pool_wait_sec("nan"), rm_db.POOL_WAIT_DEFAULT)
        self.assertEqual(rm_db._pool_wait_sec("inf"), rm_db.POOL_WAIT_DEFAULT)
        self.assertEqual(rm_db._pool_wait_sec("quatsch"), rm_db.POOL_WAIT_DEFAULT)
        self.assertEqual(rm_db._pool_wait_sec(None), rm_db.POOL_WAIT_DEFAULT)
        self.assertEqual(rm_db._pool_wait_sec("999"), rm_db.POOL_WAIT_MAX)
        self.assertEqual(rm_db._pool_wait_sec("1.5"), 1.5)


if __name__ == "__main__":
    unittest.main()
