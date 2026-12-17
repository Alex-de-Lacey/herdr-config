import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import recent  # noqa: E402


class FakeHerdr:
    def __init__(self, order, focused):
        self.order, self.focused, self.moves = list(order), focused, []

    def __call__(self, method, params=None):
        if method == "workspace.list":
            return {
                "workspaces": [
                    {"workspace_id": ws, "number": i + 1, "focused": ws == self.focused}
                    for i, ws in enumerate(self.order)
                ]
            }
        if method == "workspace.move":
            self.moves.append(params["workspace_id"])
            self.order.remove(params["workspace_id"])
            self.order.insert(params["insert_index"], params["workspace_id"])
            return {}
        raise AssertionError(method)


def status_event(ws_id, status):
    return {
        "event": "pane_agent_status_changed",
        "data": {"type": "pane_agent_status_changed", "workspace_id": ws_id,
                 "pane_id": f"{ws_id}:p1", "agent_status": status},
    }


class StartedWorkingTest(unittest.TestCase):
    def test_working_status_names_its_workspace(self):
        self.assertEqual(recent.started_working(status_event("w5", "working")), "w5")

    def test_other_statuses_are_ignored(self):
        for status in ("idle", "done", "blocked", "unknown"):
            self.assertIsNone(recent.started_working(status_event("w5", status)))


class PromoteTest(unittest.TestCase):
    def promote(self, herdr, ws_id):
        with mock.patch.object(recent, "call", herdr):
            return recent.promote(ws_id)

    def test_moves_the_focused_space_to_top(self):
        herdr = FakeHerdr(["a", "b", "c"], focused="c")
        self.assertTrue(self.promote(herdr, "c"))
        self.assertEqual(herdr.order, ["c", "a", "b"])

    def test_leaves_a_background_space_alone(self):
        herdr = FakeHerdr(["a", "b", "c"], focused="a")
        self.assertFalse(self.promote(herdr, "c"))
        self.assertEqual(herdr.moves, [])

    def test_leaves_the_top_space_alone(self):
        herdr = FakeHerdr(["a", "b"], focused="a")
        self.assertFalse(self.promote(herdr, "a"))
        self.assertEqual(herdr.moves, [])


if __name__ == "__main__":
    unittest.main()
