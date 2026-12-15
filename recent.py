#!/usr/bin/env python3
"""Keep herdr spaces sorted by when you last sent them a message, newest first.

On pane.agent_status_changed, when a space's agent starts working while that
space is focused (you just sent it a message), the space moves to the top.
Clicking through spaces leaves the order alone, and so does an agent that
starts work in a space you're not looking at.

  recent.py   pane.agent_status_changed hook
"""

import json
import os
import socket

SOCKET = os.environ.get("HERDR_SOCKET_PATH") or os.path.expanduser("~/.config/herdr/herdr.sock")


def call(method, params=None):
    """One request over herdr's newline-delimited JSON socket API."""
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(5)
        sock.connect(SOCKET)
        request = {"id": "space-recent", "method": method, "params": params or {}}
        sock.sendall((json.dumps(request) + "\n").encode())
        buf = b""
        while not buf.endswith(b"\n"):
            chunk = sock.recv(65536)
            if not chunk:
                break
            buf += chunk
    reply = json.loads(buf)
    if "error" in reply:
        raise RuntimeError(f"{method}: {reply['error'].get('message')}")
    return reply["result"]


def started_working(event):
    """The workspace whose agent the event says just started working, if any."""
    data = event.get("data") or event
    if data.get("agent_status") != "working":
        return None
    return data.get("workspace_id")


def promote(ws_id):
    """Move ws_id to the top if it's the focused space and not already there."""
    spaces = call("workspace.list")["workspaces"]
    space = next((w for w in spaces if w["workspace_id"] == ws_id), None)
    if not space or not space.get("focused") or space.get("number") == 1:
        return False
    call("workspace.move", {"workspace_id": ws_id, "insert_index": 0})
    return True


def main():
    try:
        event = json.loads(os.environ.get("HERDR_PLUGIN_EVENT_JSON") or "{}")
    except ValueError:
        return
    ws_id = started_working(event)
    if ws_id and promote(ws_id):
        print(f"{ws_id} -> top")


if __name__ == "__main__":
    main()
