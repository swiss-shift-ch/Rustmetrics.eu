"""Run: python3 -m unittest test_rm_bm_detail"""

import unittest

from rm_rust import parse_bm_server_detail


def _player(pid, name):
    return {"type": "player", "id": pid, "attributes": {"name": name}}


class ParseBmServerDetailTest(unittest.TestCase):
    def test_reads_attributes_and_players(self):
        payload = {"data": {"attributes": {"name": "EU Main", "players": 2}},
                   "included": [_player("11", "Alice"), _player("12", "Bob")]}
        attrs, pairs = parse_bm_server_detail(payload)
        self.assertEqual(attrs, {"name": "EU Main", "players": 2})
        self.assertEqual(pairs, [(11, "Alice"), (12, "Bob")])

    def test_unparsable_player_id_becomes_zero(self):
        _, pairs = parse_bm_server_detail({"data": {}, "included": [_player("x", "Alice"), _player(None, "Bob")]})
        self.assertEqual(pairs, [(0, "Alice"), (0, "Bob")])

    def test_skips_non_players_and_empty_names(self):
        payload = {"data": {}, "included": [{"type": "server", "id": "1", "attributes": {"name": "S"}},
                                            _player("2", ""), _player("3", None), _player("4", "Carl")]}
        self.assertEqual(parse_bm_server_detail(payload)[1], [(4, "Carl")])

    def test_payload_that_is_not_an_object_gives_empty_result(self):
        for payload in (None, [], "oops", 42):
            with self.subTest(payload=payload):
                self.assertEqual(parse_bm_server_detail(payload), ({}, []))

    def test_malformed_data_and_attributes_give_empty_attrs(self):
        for data in ([], "x", {"attributes": []}, {"attributes": "x"}, None):
            with self.subTest(data=data):
                self.assertEqual(parse_bm_server_detail({"data": data, "included": []})[0], {})

    def test_malformed_included_entries_are_skipped(self):
        payload = {"data": {}, "included": [None, "x", 5, ["player"],
                                            {"type": "player", "id": "7", "attributes": None},
                                            {"type": "player", "id": "8", "attributes": {"name": 123}},
                                            _player("9", "Dana")]}
        self.assertEqual(parse_bm_server_detail(payload)[1], [(9, "Dana")])

    def test_included_that_is_not_a_list_gives_no_players(self):
        for included in ({"a": 1}, "abc", 3, None):
            with self.subTest(included=included):
                self.assertEqual(parse_bm_server_detail({"data": {}, "included": included})[1], [])

    def test_boolean_player_id_is_not_taken_as_number(self):
        payload = {"data": {}, "included": [{"type": "player", "id": True, "attributes": {"name": "Eve"}}]}
        self.assertEqual(parse_bm_server_detail(payload)[1], [(0, "Eve")])


if __name__ == "__main__":
    unittest.main()
