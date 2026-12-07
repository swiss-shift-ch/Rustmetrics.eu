"""Tests für rm_steam_ids: robuste SteamID64 aus Steam-Antworten (Freundesliste, Summaries)."""

import unittest

from rm_steam_ids import parse_friend_ids, parse_steam_id, summaries_by_id

SID_A = "76561198000000001"
SID_B = "76561198000000002"


class ParseSteamIdTest(unittest.TestCase):
    def test_accepts_steamid64_string_and_int(self):
        self.assertEqual(parse_steam_id(SID_A), int(SID_A))
        self.assertEqual(parse_steam_id(int(SID_B)), int(SID_B))
        self.assertEqual(parse_steam_id(f" {SID_A} "), int(SID_A))

    def test_rejects_unusable_values(self):
        for bad in (None, True, 1.5, float(SID_A), "", "abc", "0", "-76561198000000001",
                    "7656119800000000²", "٧٦٥٦١١٩٨٠٠٠٠٠٠٠٠١", "765611980000000011", "12345", [SID_A], {"x": 1},
                    int(SID_A) * 10):
            with self.subTest(bad=bad):
                self.assertIsNone(parse_steam_id(bad))


class ParseFriendIdsTest(unittest.TestCase):
    def test_reads_friend_list(self):
        raw = {"friendslist": {"friends": [{"steamid": SID_A}, {"steamid": SID_B}]}}
        self.assertEqual(parse_friend_ids(raw), [int(SID_A), int(SID_B)])

    def test_skips_broken_entries_instead_of_dropping_list(self):
        raw = {"friendslist": {"friends": [
            "kaputt", {"relationship": "friend"}, {"steamid": None}, {"steamid": "x"},
            {"steamid": SID_A}, {"steamid": SID_A}, {"steamid": SID_B},
        ]}}
        self.assertEqual(parse_friend_ids(raw), [int(SID_A), int(SID_B)])

    def test_unexpected_shapes_give_empty_list(self):
        for raw in (None, [], "x", {"friendslist": None}, {"friendslist": []},
                    {"friendslist": {"friends": None}}, {"friendslist": {"friends": {"a": 1}}}):
            with self.subTest(raw=raw):
                self.assertEqual(parse_friend_ids(raw), [])


class SummariesByIdTest(unittest.TestCase):
    def test_indexes_players_and_skips_broken(self):
        good = {"steamid": SID_A, "personaname": "A"}
        raw = {"response": {"players": ["kaputt", None, {"steamid": None}, {"personaname": "x"},
                                        good, {"steamid": SID_B, "gameid": "252490"}]}}
        out = summaries_by_id(raw)
        self.assertEqual(set(out), {int(SID_A), int(SID_B)})
        self.assertIs(out[int(SID_A)], good)

    def test_unexpected_shapes_give_empty_dict(self):
        for raw in (None, [], {"response": None}, {"response": {"players": None}},
                    {"response": {"players": "x"}}):
            with self.subTest(raw=raw):
                self.assertEqual(summaries_by_id(raw), {})


if __name__ == "__main__":
    unittest.main()
