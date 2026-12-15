import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from wrap import cols, wrap  # noqa: E402


class WrapTest(unittest.TestCase):
    def test_short_title_stays_on_one_line(self):
        self.assertEqual(wrap("AI goal automation", 29), ["AI goal automation"])

    def test_breaks_at_a_word_boundary(self):
        self.assertEqual(
            wrap("Herdr space sorting by recent use", 29),
            ["Herdr space sorting by recent", "use"],
        )

    def test_overlong_second_line_ends_in_ellipsis(self):
        lines = wrap("Balaji Srinivasan's takes and predictions on AI, bitcoin and the network state", 29)
        self.assertEqual(lines, ["Balaji Srinivasan's takes and", "predictions on AI, bitcoin…"])
        self.assertTrue(all(cols(line) <= 29 for line in lines))

    def test_hard_breaks_a_word_too_long_for_a_line(self):
        self.assertEqual(wrap("x" * 40, 29), ["x" * 29, "x" * 11])

    def test_counts_wide_characters_as_two_columns(self):
        lines = wrap("日本語のタイトル " * 4, 20)
        self.assertTrue(all(cols(line) <= 20 for line in lines))

    def test_collapses_whitespace(self):
        self.assertEqual(wrap("  a \n b  ", 29), ["a b"])


if __name__ == "__main__":
    unittest.main()
