import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import recent  # noqa: E402


def spaces(order, focused):
    return [
        {"workspace_id": ws, "number": i + 1, "focused": ws == focused}
        for i, ws in enumerate(order)
    ]


class FakeHerdr:
    def __init__(self, order, focused):
        self.order, self.focused, self.moves = list(order), focused, []

    def __call__(self, method, params=None):
        if method == "workspace.list":
            return {"workspaces": spaces(self.order, self.focused)}
        if method == "workspace.move":
            self.moves.append((params["workspace_id"], params["insert_index"]))
            self.order.remove(params["workspace_id"])
            self.order.insert(params["insert_index"], params["workspace_id"])
            return {}
        raise AssertionError(method)


class PromoteTest(unittest.TestCase):
    def run_promote(self, herdr, ws_id):
        with mock.patch.object(recent, "call", herdr):
            return recent.promote(ws_id, sleep=lambda _: None)

    def test_moves_still_focused_space_to_top(self):
        herdr = FakeHerdr(["a", "b", "c"], focused="c")
        self.assertTrue(self.run_promote(herdr, "c"))
        self.assertEqual(herdr.order, ["c", "a", "b"])

    def test_skips_space_you_already_left(self):
        herdr = FakeHerdr(["a", "b", "c"], focused="b")
        self.assertFalse(self.run_promote(herdr, "c"))
        self.assertEqual(herdr.moves, [])

    def test_skips_space_already_on_top(self):
        herdr = FakeHerdr(["a", "b"], focused="a")
        self.assertFalse(self.run_promote(herdr, "a"))
        self.assertEqual(herdr.moves, [])


class EventWorkspaceTest(unittest.TestCase):
    def workspace_for(self, event, herdr=None):
        env = {"HERDR_PLUGIN_EVENT_JSON": json.dumps(event)}
        with mock.patch.dict(os.environ, env), mock.patch.object(recent, "call", herdr):
            return recent.event_workspace()

    def test_reads_id_from_event_data(self):
        self.assertEqual(self.workspace_for({"event": "workspace_focused", "data": {"type": "workspace_focused", "workspace_id": "w5"}}), "w5")

    def test_falls_back_to_focused_space(self):
        herdr = FakeHerdr(["a", "b"], focused="b")
        self.assertEqual(self.workspace_for({"event": "workspace.focused"}, herdr), "b")


if __name__ == "__main__":
    unittest.main()
