"""Run: python3 -m unittest test_rm_server_input"""

import sys
import types
import unittest

for _name in ("psycopg2", "psycopg2.pool", "psycopg2.extras"):
    sys.modules.setdefault(_name, types.ModuleType(_name))
sys.modules["psycopg2"].pool = sys.modules["psycopg2.pool"]
sys.modules["psycopg2"].extras = sys.modules["psycopg2.extras"]
if not hasattr(sys.modules["psycopg2.pool"], "ThreadedConnectionPool"):
    sys.modules["psycopg2.pool"].ThreadedConnectionPool = object
if not hasattr(sys.modules["psycopg2.extras"], "RealDictCursor"):
    sys.modules["psycopg2.extras"].RealDictCursor = object

import rustmetrics as rm  # noqa: E402


class NormalizeServerInputTest(unittest.TestCase):
    def test_hostname_is_lowercased(self):
        self.assertEqual(rm.normalize_server_input("EU.Moose.GG", 28015), ("eu.moose.gg", 28015))

    def test_connect_command_with_uppercase_host_and_port(self):
        self.assertEqual(rm.normalize_server_input("connect EU.Moose.gg:28016", 28015), ("eu.moose.gg", 28016))

    def test_mixed_case_variants_map_to_same_server(self):
        variants = ["play.rustafied.com", "Play.Rustafied.com", "PLAY.RUSTAFIED.COM "]
        self.assertEqual({rm.normalize_server_input(v, 28015) for v in variants}, {("play.rustafied.com", 28015)})

    def test_ip_address_unchanged(self):
        self.assertEqual(rm.normalize_server_input(" 79.137.98.16:28015 ", 79), ("79.137.98.16", 28015))


if __name__ == "__main__":
    unittest.main()
