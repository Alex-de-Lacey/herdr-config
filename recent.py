#!/usr/bin/env python3
"""Keep herdr spaces sorted by when you last used them, most recent first.

On workspace.focused the focused space moves straight to the top. Set DWELL
above 0 to count a space as used only after it stays focused that long: the
hook then hands off to a detached worker that waits and moves the space only
if it is still focused, so stepping through spaces doesn't reshuffle the list.

  recent.py event          workspace.focused hook
  recent.py promote <id>   worker: move <id> to the top if it is still focused
"""

import json
import os
import socket
import subprocess
import sys
import time

DWELL = 0  # seconds a space must stay focused to count as used
SOCKET = os.environ.get("HERDR_SOCKET_PATH") or os.path.expanduser("~/.config/herdr/herdr.sock")
STATE_DIR = os.environ.get("HERDR_PLUGIN_STATE_DIR") or os.path.expanduser(
    "~/.local/state/herdr-space-recent"
)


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


def focused_space(spaces):
    return next((w for w in spaces if w.get("focused")), None)


def event_workspace():
    try:
        event = json.loads(os.environ.get("HERDR_PLUGIN_EVENT_JSON") or "{}")
    except ValueError:
        event = {}
    ws_id = (event.get("data") or event).get("workspace_id")
    if ws_id:
        return ws_id
    space = focused_space(call("workspace.list")["workspaces"])
    return space and space["workspace_id"]


def spawn_worker(ws_id):
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(os.path.join(STATE_DIR, "errors.log"), "a") as log:
        subprocess.Popen(
            [sys.executable, os.path.abspath(__file__), "promote", ws_id],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=log,
            start_new_session=True,
        )


def promote(ws_id, sleep=time.sleep):
    if DWELL:
        sleep(DWELL)
    space = focused_space(call("workspace.list")["workspaces"])
    if not space or space["workspace_id"] != ws_id or space.get("number") == 1:
        return False
    call("workspace.move", {"workspace_id": ws_id, "insert_index": 0})
    return True


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "event"
    if mode == "promote":
        promote(sys.argv[2])
    else:
        ws_id = event_workspace()
        if ws_id:
            spawn_worker(ws_id) if DWELL else promote(ws_id)
            print(ws_id)


if __name__ == "__main__":
    main()
