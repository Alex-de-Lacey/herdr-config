#!/usr/bin/env python3
"""Wrap herdr space titles onto two sidebar lines, ending in … if still too long.

Herdr's sidebar cuts a space's title to one line. This plugin reports each
title, word-wrapped to the sidebar's width, as two workspace metadata tokens,
$title1 and $title2, which the sidebar rows in config.toml show instead of
the built-in workspace token. A title that fits on one line leaves $title2
unset, and herdr then drops that row.

  wrap.py   re-wrap every space (startup, events and the action all run this)
"""

import json
import os
import socket
import tomllib
import unicodedata

SOCKET = os.environ.get("HERDR_SOCKET_PATH") or os.path.expanduser("~/.config/herdr/herdr.sock")
CONFIG = os.environ.get("HERDR_CONFIG_PATH") or os.path.expanduser("~/.config/herdr/config.toml")
STATE_HOME = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
CLIENT_PREFS = os.path.join(STATE_HOME, "herdr", "client-shell")
SOURCE = "space-wrap"
# A row loses 7 columns to the sidebar: its divider, the scrollbar, 2 right
# padding, then 1 left pad + state icon + space on line 1 or a 3-column
# indent on line 2.
CHROME = 7


def call(method, params=None):
    """One request over herdr's newline-delimited JSON socket API."""
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(5)
        sock.connect(SOCKET)
        request = {"id": SOURCE, "method": method, "params": params or {}}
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


def cols(text):
    """Terminal columns text takes: wide characters 2, combining marks 0."""
    return sum(
        0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1
        for c in text
    )


def take(text, width):
    """Split text into a head that fits width and the rest, at a space if possible."""
    if cols(text) <= width:
        return text, ""
    used = cut = 0
    while cut < len(text) and used + cols(text[cut]) <= width:
        used += cols(text[cut])
        cut += 1
    space = text.rfind(" ", 0, cut + 1)
    if space > 0:
        return text[:space].rstrip(), text[space:].lstrip()
    return text[:cut], text[cut:]


def wrap(label, width):
    """The label as one or two lines of at most width columns."""
    label = " ".join(label.split())
    line1, rest = take(label, width)
    if not rest:
        return [line1]
    if cols(rest) <= width:
        return [line1, rest]
    line2, _ = take(rest, width - 1)
    return [line1, line2.rstrip(" ,.;:-–—…") + "…"]


def sidebar_width():
    """The sidebar width the client uses: dragged width, else config, clamped."""
    try:
        with open(CONFIG, "rb") as fh:
            ui = tomllib.load(fh).get("ui", {})
    except (OSError, tomllib.TOMLDecodeError):
        ui = {}
    width = ui.get("sidebar_width", 26)
    try:
        prefs = sorted(
            (os.path.join(CLIENT_PREFS, name) for name in os.listdir(CLIENT_PREFS)),
            key=os.path.getmtime,
        )
        for path in reversed(prefs):
            with open(path, encoding="utf-8") as fh:
                dragged = json.load(fh).get("sidebar_width")
            if dragged:
                width = dragged
                break
    except (OSError, ValueError):
        pass
    return max(ui.get("sidebar_min_width", 18), min(width, ui.get("sidebar_max_width", 36)))


def wrap_all():
    width = sidebar_width() - CHROME
    for ws in call("workspace.list")["workspaces"]:
        lines = wrap(ws["label"], width)
        call(
            "workspace.report_metadata",
            {
                "workspace_id": ws["workspace_id"],
                "source": SOURCE,
                "tokens": {"title1": lines[0], "title2": lines[1] if len(lines) > 1 else None},
            },
        )


if __name__ == "__main__":
    wrap_all()
