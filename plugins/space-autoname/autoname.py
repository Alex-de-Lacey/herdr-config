#!/usr/bin/env python3
"""Name herdr spaces after their agent's session title.

Agents supply a terminal title; the plugin checks it on each
pane.agent_status_changed event. A space is only renamed while it still has
its default (cwd-derived) label or the last name this plugin gave it, so
names you set by hand stick.

  autoname.py event   pane.agent_status_changed hook
  autoname.py sync    name every space now
  autoname.py adopt   hand the current space back to auto-naming
"""

import contextlib
import fcntl
import json
import os
import subprocess
import sys

HERDR = os.environ.get("HERDR_BIN_PATH") or "herdr"
STATE_DIR = os.environ.get("HERDR_PLUGIN_STATE_DIR") or os.path.expanduser(
    "~/.local/state/herdr-space-autoname"
)
STATE_PATH = os.path.join(STATE_DIR, "auto-names.json")
HOME = os.path.expanduser("~")
MAX_LEN = 60  # fills two 29-column sidebar lines (see herdr-space-wrap)
# Titles agents show before they have a real one.
PLACEHOLDERS = {"claude code", "claude", "codex", "openai codex"}


def herdr(*args):
    proc = subprocess.run([HERDR, *args], capture_output=True, text=True, timeout=10)
    if proc.returncode != 0:
        raise RuntimeError(f"herdr {' '.join(args)}: {proc.stderr.strip()}")
    return json.loads(proc.stdout)["result"]


def clean(title):
    title = " ".join((title or "").split())
    if len(title) > MAX_LEN:
        title = title[: MAX_LEN - 1].rstrip() + "…"
    return title


def agent_title(panes):
    """Title of the first agent pane that has a real one."""
    for pane in panes:
        agent = pane.get("agent")
        if not agent:
            continue
        title = clean(pane.get("terminal_title_stripped"))
        own_names = {agent.lower(), (pane.get("display_agent") or "").lower()}
        if title and title.lower() not in PLACEHOLDERS | own_names:
            return title
    return None


def default_labels(panes):
    labels = {"~"}
    for pane in panes:
        cwd = (pane.get("cwd") or "").rstrip("/")
        if not cwd:
            continue
        labels.add(os.path.basename(cwd))
        if cwd == HOME or cwd.startswith(HOME + "/"):
            labels.add("~" + cwd[len(HOME):])
    return labels


@contextlib.contextmanager
def locked_state():
    """Load the {workspace_id: auto name} map under a lock; save it on exit."""
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(os.path.join(STATE_DIR, "lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            with open(STATE_PATH, encoding="utf-8") as fh:
                state = json.load(fh)
        except (FileNotFoundError, ValueError):
            state = {}
        yield state
        tmp = STATE_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2)
        os.replace(tmp, STATE_PATH)


def name_space(ws_id, adopt=False):
    panes = herdr("pane", "list", "--workspace", ws_id)["panes"]
    title = agent_title(panes)
    if not title:
        return
    with locked_state() as state:
        label = herdr("workspace", "get", ws_id)["workspace"]["label"]
        if label != title:
            named_by_hand = label != state.get(ws_id) and label not in default_labels(panes)
            if named_by_hand and not adopt:
                return
            herdr("workspace", "rename", ws_id, title)
            print(f"{ws_id}: {label!r} -> {title!r}", file=sys.stderr)
        state[ws_id] = title


def event_workspace():
    try:
        event = json.loads(os.environ.get("HERDR_PLUGIN_EVENT_JSON") or "{}")
    except ValueError:
        event = {}
    data = event.get("data") or event
    pane = data.get("pane") or data
    if "agent" in pane and not pane["agent"]:
        return None  # plain shell pane; nothing to name from
    ws_id = pane.get("workspace_id") or data.get("workspace_id")
    if not ws_id and ":" in (pane.get("pane_id") or ""):
        ws_id = pane["pane_id"].split(":")[0]
    return ws_id or os.environ.get("HERDR_WORKSPACE_ID")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "event"
    if mode == "sync":
        for ws in herdr("workspace", "list")["workspaces"]:
            name_space(ws["workspace_id"])
    elif mode == "adopt":
        ws_id = os.environ.get("HERDR_WORKSPACE_ID")
        if ws_id:
            name_space(ws_id, adopt=True)
    else:
        ws_id = event_workspace()
        if ws_id:
            name_space(ws_id)


if __name__ == "__main__":
    main()
