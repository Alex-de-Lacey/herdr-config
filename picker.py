#!/usr/bin/env python3
"""Pick several herdr spaces and close them at once.

Runs in a herdr popup. ↑/↓ move, Shift+↑/↓ select a range, Space toggles one,
a selects all, Enter switches to the space under the cursor, Delete or Backspace closes the selection (or the space under
the cursor) after a y/n check, Esc or q quits.
"""

import curses
import json
import os
import socket

SOCKET = os.environ.get("HERDR_SOCKET_PATH") or os.path.expanduser("~/.config/herdr/herdr.sock")
DELETE_KEYS = {curses.KEY_DC, curses.KEY_BACKSPACE, 127, 8}
QUIT_KEYS = {27, ord("q")}
STATUS_ICONS = {"working": "●", "blocked": "!", "done": "✓", "idle": "○"}


def call(method, params=None):
    """One request over herdr's newline-delimited JSON socket API."""
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(5)
        sock.connect(SOCKET)
        request = {"id": "space-bulk-close", "method": method, "params": params or {}}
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


class Selection:
    """Cursor plus selected rows, with Shift+arrow range selection from an anchor."""

    def __init__(self, count, cursor=0):
        self.count, self.cursor = count, cursor
        self.selected, self.anchor, self.base = set(), None, set()

    def move(self, step, extend=False):
        if extend and self.anchor is None:
            self.anchor, self.base = self.cursor, set(self.selected)
        elif not extend:
            self.anchor = None
        self.cursor = max(0, min(self.count - 1, self.cursor + step))
        if extend:
            low, high = sorted((self.anchor, self.cursor))
            self.selected = self.base | set(range(low, high + 1))

    def toggle(self):
        self.anchor = None
        self.selected ^= {self.cursor}

    def toggle_all(self):
        self.anchor = None
        everything = set(range(self.count))
        self.selected = set() if self.selected == everything else everything

    def targets(self):
        return sorted(self.selected) if self.selected else [self.cursor]


def load_spaces():
    return call("workspace.list")["workspaces"]


def draw(screen, spaces, sel, prompt=None):
    screen.erase()
    height, width = screen.getmaxyx()
    help_line = "↑↓ move  shift+↑↓ select  space toggle  a all  ⏎ go  ⌫ close  esc quit"
    screen.addnstr(0, 0, help_line, width - 1, curses.A_DIM)
    top = max(0, sel.cursor - (height - 4))
    for row, index in enumerate(range(top, min(len(spaces), top + height - 3))):
        space = spaces[index]
        mark = "■" if index in sel.selected else "□"
        icon = STATUS_ICONS.get(space.get("agent_status"), " ")
        here = "  (current)" if space.get("focused") else ""
        line = f" {mark} {icon} {space['label']}{here}"
        attr = curses.A_REVERSE if index == sel.cursor else curses.A_NORMAL
        if index in sel.selected:
            attr |= curses.A_BOLD
        screen.addnstr(row + 2, 0, line.ljust(width - 1), width - 1, attr)
    if prompt:
        screen.addnstr(height - 1, 0, prompt, width - 1, curses.A_BOLD)
    screen.refresh()


def confirm(screen, spaces, sel, targets):
    working = sum(spaces[i].get("agent_status") == "working" for i in targets)
    noun = "space" if len(targets) == 1 else "spaces"
    warning = f", {working} with an agent working" if working else ""
    draw(screen, spaces, sel, f"Close {len(targets)} {noun}{warning}? y/n")
    return read_key(screen) in (ord("y"), ord("Y"))


def read_key(screen):
    """Next key; Esc only when nothing follows it, so stray arrow codes still work."""
    key = screen.getch()
    if key != 27:
        return key
    screen.nodelay(True)
    rest = ""
    while (nxt := screen.getch()) != -1:
        rest += chr(nxt)
    screen.nodelay(False)
    return {"": 27, "[A": curses.KEY_UP, "[B": curses.KEY_DOWN,
            "[1;2A": curses.KEY_SR, "[1;2B": curses.KEY_SF, "[3~": curses.KEY_DC}.get(rest, -1)


def main(screen):
    curses.curs_set(0)
    curses.use_default_colors()
    screen.keypad(True)
    spaces = load_spaces()
    focused = next((i for i, w in enumerate(spaces) if w.get("focused")), 0)
    sel = Selection(len(spaces), focused)
    while spaces:
        draw(screen, spaces, sel)
        key = read_key(screen)
        if key in QUIT_KEYS:
            return
        if key in (curses.KEY_UP, ord("k")):
            sel.move(-1)
        elif key in (curses.KEY_DOWN, ord("j")):
            sel.move(1)
        elif key == curses.KEY_SR:  # Shift+↑
            sel.move(-1, extend=True)
        elif key == curses.KEY_SF:  # Shift+↓
            sel.move(1, extend=True)
        elif key == ord(" "):
            sel.toggle()
        elif key == ord("a"):
            sel.toggle_all()
        elif key in (curses.KEY_ENTER, 10, 13):
            call("workspace.focus", {"workspace_id": spaces[sel.cursor]["workspace_id"]})
            return
        elif key in DELETE_KEYS:
            targets = sel.targets()
            if confirm(screen, spaces, sel, targets):
                for index in targets:
                    call("workspace.close", {"workspace_id": spaces[index]["workspace_id"]})
                spaces = load_spaces()
                sel = Selection(len(spaces), min(sel.cursor, max(0, len(spaces) - 1)))


if __name__ == "__main__":
    os.environ.setdefault("ESCDELAY", "25")  # make Esc quit without a pause
    curses.wrapper(main)
