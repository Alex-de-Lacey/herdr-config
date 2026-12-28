import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from picker import Selection  # noqa: E402


class SelectionTest(unittest.TestCase):
    def shift(self, sel, *steps):
        for step in steps:
            sel.move(step, extend=True)

    def test_first_shift_arrow_selects_only_the_current_row(self):
        for step in (1, -1):
            sel = Selection(6, cursor=2)
            self.shift(sel, step)
            self.assertEqual((sel.selected, sel.cursor), ({2}, 2))

    def test_shift_arrows_select_a_range(self):
        sel = Selection(6, cursor=1)
        self.shift(sel, 1, 1, 1)
        self.assertEqual(sel.targets(), [1, 2, 3])

    def test_shift_back_shrinks_the_range_to_one(self):
        sel = Selection(6, cursor=1)
        self.shift(sel, 1, 1, 1, -1)
        self.assertEqual(sel.targets(), [1, 2])
        self.shift(sel, -1)
        self.assertEqual(sel.targets(), [1])

    def test_shift_from_a_selected_row_unselects(self):
        sel = Selection(5)
        sel.toggle_all()
        sel.move(1)
        self.shift(sel, 1, 1)
        self.assertEqual(sel.selected, {0, 3, 4})
        self.shift(sel, -1)
        self.assertEqual(sel.selected, {0, 2, 3, 4})

    def test_toggle_unselects_after_a_shift_select(self):
        sel = Selection(3)
        self.shift(sel, 1)
        sel.toggle()
        self.assertEqual(sel.selected, set())

    def test_new_range_keeps_earlier_selection(self):
        sel = Selection(8, cursor=0)
        self.shift(sel, 1, 1)             # 0-1
        sel.move(3)                       # cursor 4, no extend
        self.shift(sel, 1, 1)             # 4-5
        self.assertEqual(sel.targets(), [0, 1, 4, 5])

    def test_space_toggles_and_nothing_selected_means_cursor(self):
        sel = Selection(3, cursor=2)
        self.assertEqual(sel.targets(), [2])
        sel.toggle()
        sel.move(-2)
        sel.toggle()
        self.assertEqual(sel.targets(), [0, 2])

    def test_plain_arrows_wrap_around(self):
        sel = Selection(4, cursor=0)
        sel.move(-1)
        self.assertEqual(sel.cursor, 3)
        sel.move(1)
        self.assertEqual(sel.cursor, 0)

    def test_ranges_stop_at_the_ends(self):
        sel = Selection(4, cursor=1)
        self.shift(sel, -1, -1, -1, -1)
        self.assertEqual((sel.selected, sel.cursor), ({0, 1}, 0))
        sel = Selection(4, cursor=2)
        self.shift(sel, 1, 1, 1, 1)
        self.assertEqual((sel.selected, sel.cursor), ({2, 3}, 3))

    def test_select_all_toggles(self):
        sel = Selection(3)
        sel.toggle_all()
        self.assertEqual(sel.targets(), [0, 1, 2])
        sel.toggle_all()
        self.assertEqual(sel.selected, set())


if __name__ == "__main__":
    unittest.main()
