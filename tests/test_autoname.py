import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import autoname


class NamingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.state_path = Path(self.temp.name) / "auto-names.json"
        self.label = "~"
        self.panes = [{"agent": "claude", "cwd": autoname.HOME,
                       "terminal_title_stripped": "First task"}]
        self.renames = []
        for name, value in (("STATE_DIR", self.temp.name),
                            ("STATE_PATH", str(self.state_path))):
            p = patch.object(autoname, name, value)
            p.start()
            self.addCleanup(p.stop)
        p = patch.object(autoname, "herdr", side_effect=self.api)
        p.start()
        self.addCleanup(p.stop)

    def api(self, *args):
        if args == ("pane", "list", "--workspace", "w1"):
            return {"panes": self.panes}
        if args == ("workspace", "get", "w1"):
            return {"workspace": {"label": self.label}}
        if args[:3] == ("workspace", "rename", "w1"):
            self.label = args[3]
            self.renames.append(self.label)
            return {}
        raise AssertionError(args)

    def test_default_name_follows_later_titles(self):
        autoname.name_space("w1")
        self.panes[0]["terminal_title_stripped"] = "Second task"
        autoname.name_space("w1")
        self.assertEqual(self.renames, ["First task", "Second task"])
        self.assertEqual(json.loads(self.state_path.read_text()), {"w1": "Second task"})

    def test_manual_name_is_preserved_until_adopted(self):
        autoname.name_space("w1")
        self.label = "My chosen name"
        self.panes[0]["terminal_title_stripped"] = "Second task"
        autoname.name_space("w1")
        self.assertEqual(self.label, "My chosen name")
        autoname.name_space("w1", adopt=True)
        self.assertEqual(self.label, "Second task")

    def test_placeholder_does_not_rename(self):
        self.panes[0]["terminal_title_stripped"] = "Claude Code"
        autoname.name_space("w1")
        self.assertEqual(self.renames, [])

    def test_first_eligible_agent_supplies_title(self):
        self.panes = [
            {"terminal_title_stripped": "Shell"},
            {"agent": "codex", "terminal_title_stripped": "Codex"},
            {"agent": "claude", "terminal_title_stripped": "  Fix   the bug  "},
            {"agent": "codex", "terminal_title_stripped": "Later task"},
        ]
        autoname.name_space("w1")
        self.assertEqual(self.label, "Fix the bug")

    def test_long_title_is_truncated(self):
        self.panes[0]["terminal_title_stripped"] = "x" * 100
        autoname.name_space("w1")
        self.assertEqual(self.label, "x" * (autoname.MAX_LEN - 1) + "…")

    def test_event_targets_its_workspace(self):
        event = {"data": {"pane": {"agent": "claude", "workspace_id": "w1"}}}
        with patch.dict(os.environ, {"HERDR_PLUGIN_EVENT_JSON": json.dumps(event)}):
            with patch("sys.argv", ["autoname.py", "event"]):
                autoname.main()
        self.assertEqual(self.label, "First task")

    def test_plain_shell_event_is_ignored(self):
        event = {"data": {"pane": {"agent": None, "workspace_id": "w1"}}}
        with patch.dict(os.environ, {"HERDR_PLUGIN_EVENT_JSON": json.dumps(event)}):
            self.assertIsNone(autoname.event_workspace())


if __name__ == "__main__":
    unittest.main()
