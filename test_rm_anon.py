"""Run: python3 -m unittest test_rm_anon"""
import unittest

from rm_rust import ANON_DETECTION_MIN_NAMES, detect_name_anonymization

POOL = ["carmelo", "gena", "otis", "lupe", "abel"]


def _pool_names(count: int) -> list[str]:
    return [POOL[i % len(POOL)] for i in range(count)]


class DetectNameAnonymizationTest(unittest.TestCase):
    def test_pool_names_with_duplicates_are_detected(self):
        self.assertTrue(detect_name_anonymization(_pool_names(ANON_DETECTION_MIN_NAMES)))

    def test_too_few_names_are_never_detected(self):
        self.assertFalse(detect_name_anonymization(_pool_names(ANON_DETECTION_MIN_NAMES - 1)))

    def test_pool_names_without_duplicates_are_not_detected(self):
        names = [f"nam{chr(ord('a') + i)}" for i in range(ANON_DETECTION_MIN_NAMES)]
        self.assertEqual(len(set(names)), ANON_DETECTION_MIN_NAMES)
        self.assertFalse(detect_name_anonymization(names))

    def test_mixed_case_real_names_are_not_detected(self):
        names = [f"Player{i}" for i in range(ANON_DETECTION_MIN_NAMES)] + ["Bob"] * 4
        self.assertFalse(detect_name_anonymization(names))

    def test_surrounding_whitespace_does_not_hide_pool_names(self):
        names = [f" {n} " for n in _pool_names(ANON_DETECTION_MIN_NAMES)]
        self.assertTrue(detect_name_anonymization(names))

    def test_blank_and_none_entries_are_ignored(self):
        names = _pool_names(ANON_DETECTION_MIN_NAMES) + ["", "   ", None]
        self.assertTrue(detect_name_anonymization(names))

    def test_blank_entries_do_not_count_towards_minimum(self):
        names = _pool_names(ANON_DETECTION_MIN_NAMES - 1) + ["  ", None]
        self.assertFalse(detect_name_anonymization(names))


if __name__ == "__main__":
    unittest.main()
