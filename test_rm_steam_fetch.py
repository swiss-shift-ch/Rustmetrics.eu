"""Einbindung: fetch_friend_list/fetch_player_summaries mit gemocktem urlopen.

Run: python3 -m unittest test_rm_steam_fetch
"""

import io
import json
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

BASE = 76561198000000000


def _resp(payload):
    return io.BytesIO(json.dumps(payload).encode("utf-8"))


class FetchFriendListTest(unittest.TestCase):
    def test_broken_entry_keeps_rest_of_list(self):
        payload = {"friendslist": {"friends": ["kaputt", {"steamid": None},
                                               {"steamid": str(BASE + 1)}, {"steamid": str(BASE + 2)}]}}
        with mock.patch.object(rm, "STEAM_API_KEY", "k"), \
             mock.patch.object(rm.urllib.request, "urlopen", return_value=_resp(payload)):
            self.assertEqual(rm.fetch_friend_list(BASE), [BASE + 1, BASE + 2])


class FetchPlayerSummariesTest(unittest.TestCase):
    def test_broken_entry_and_failed_batch_keep_other_players(self):
        ids = [BASE + i for i in range(150)]
        batch1 = {"response": {"players": ["kaputt", {"steamid": None}]
                               + [{"steamid": str(s), "personaname": f"p{s}"} for s in ids[:100]]}}
        calls = iter([_resp(batch1), OSError("netz weg")])

        def fake_urlopen(*_args, **_kwargs):
            item = next(calls)
            if isinstance(item, Exception):
                raise item
            return item

        with mock.patch.object(rm, "STEAM_API_KEY", "k"), \
             mock.patch.object(rm.urllib.request, "urlopen", side_effect=fake_urlopen):
            out = rm.fetch_player_summaries(ids)
        self.assertEqual(set(out), set(ids[:100]))
        self.assertEqual(out.get(ids[0])["personaname"], f"p{ids[0]}")


if __name__ == "__main__":
    unittest.main()
