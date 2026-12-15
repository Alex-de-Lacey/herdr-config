import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from picker import Selection  # noqa: E402


class SelectionTest(unittest.TestCase):
    def test_shift_arrows_select_a_range(self):
        sel = Selection(6, cursor=1)
        sel.move(1, extend=True)
        sel.move(1, extend=True)
        self.assertEqual(sel.targets(), [1, 2, 3])

    def test_shift_back_shrinks_the_range(self):
        sel = Selection(6, cursor=1)
        for _ in range(3):
            sel.move(1, extend=True)
        sel.move(-1, extend=True)
        self.assertEqual(sel.targets(), [1, 2, 3])

    def test_new_range_keeps_earlier_selection(self):
        sel = Selection(8, cursor=0)
        sel.move(1, extend=True)          # 0-1
        sel.move(1)
        sel.move(1)
        sel.move(1)                       # cursor 4, no extend
        sel.move(1, extend=True)          # 4-5
        self.assertEqual(sel.targets(), [0, 1, 4, 5])

    def test_space_toggles_and_nothing_selected_means_cursor(self):
        sel = Selection(3, cursor=2)
        self.assertEqual(sel.targets(), [2])
        sel.toggle()
        sel.move(-2)
        sel.toggle()
        self.assertEqual(sel.targets(), [0, 2])

    def test_cursor_stays_in_bounds(self):
        sel = Selection(2, cursor=0)
        sel.move(-1, extend=True)
        sel.move(5)
        self.assertEqual(sel.cursor, 1)

    def test_select_all_toggles(self):
        sel = Selection(3)
        sel.toggle_all()
        self.assertEqual(sel.targets(), [0, 1, 2])
        sel.toggle_all()
        self.assertEqual(sel.selected, set())


if __name__ == "__main__":
    unittest.main()
