#!/usr/bin/env python3
"""Pick several herdr spaces and close them at once.

Runs in a herdr popup. ↑/↓ move, the spacebar selects or unselects one space,
Shift+↑/↓ does the same for a range, a selects all or none, Enter switches to
the space under the cursor, Delete or Backspace closes the selection (or the
space under the cursor) straight away, Esc or q quits.
"""

import curses
import json
import os
import signal
import socket
import subprocess
import time

SOCKET = os.environ.get("HERDR_SOCKET_PATH") or os.path.expanduser("~/.config/herdr/herdr.sock")
DELETE_KEYS = {curses.KEY_DC, curses.KEY_BACKSPACE, 127, 8}
QUIT_KEYS = {27, ord("q")}
STATUS_ICONS = {"working": "●", "blocked": "!", "done": "✓", "idle": "○"}
HELP = ("↑↓ move   spacebar select/unselect   shift+↑↓ range",
        "a all/none   ⏎ go to   ⌫ close   esc quit")
GRACE = 0.25  # seconds between signals, the same as herdr's own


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
    """Cursor plus selected rows, with Shift+arrow ranges from an anchor.

    The first Shift+arrow acts on the cursor's row alone; further ones stretch
    or shrink the range. Starting on a selected row unselects instead.
    """

    def __init__(self, count, cursor=0):
        self.count, self.cursor = count, cursor
        self.selected, self.anchor, self.base = set(), None, set()
        self.adding = True

    def move(self, step, extend=False):
        if not extend:
            self.anchor = None
        elif self.anchor is None:
            self.anchor, self.base = self.cursor, set(self.selected)
            self.adding = self.cursor not in self.selected
            step = 0
        if extend:
            self.cursor = max(0, min(self.count - 1, self.cursor + step))
            low, high = sorted((self.anchor, self.cursor))
            rows = set(range(low, high + 1))
            self.selected = self.base | rows if self.adding else self.base - rows
        else:  # wrap around at the ends; ranges stop there instead
            self.cursor = (self.cursor + step) % self.count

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


def session_members(leaders):
    """Processes in the terminal sessions led by leaders, without the leaders."""
    pids = subprocess.run(["ps", "-axo", "pid="], capture_output=True, text=True).stdout.split()
    members = set()
    for pid in map(int, pids):
        try:
            if pid not in leaders and os.getsid(pid) in leaders:
                members.add(pid)
        except OSError:  # already gone, or not ours to look at
            pass
    return members


def stop_programs(workspace_ids):
    """Stop everything running in these spaces, except the shells themselves.

    Herdr closes spaces one by one and waits up to half a second in each for
    programs that ignore the hangup. Sending the same signals to all of the
    spaces together means that wait happens once, not once per space.
    """
    leaders = set()
    for pane in call("pane.list")["panes"]:
        if pane["workspace_id"] in workspace_ids:
            try:
                info = call("pane.process_info", {"pane_id": pane["pane_id"]})["process_info"]
            except RuntimeError:  # pane just went away
                continue
            if info.get("shell_pid"):
                leaders.add(info["shell_pid"])
    leaders.discard(os.getsid(0))  # never this picker
    for sig in (signal.SIGHUP, signal.SIGTERM, signal.SIGKILL):
        members = session_members(leaders)
        if not members:
            return
        for pid in members:
            try:
                os.kill(pid, sig)
            except OSError:
                pass
        deadline = time.monotonic() + GRACE
        while time.monotonic() < deadline and session_members(leaders):
            time.sleep(0.02)


def close_spaces(workspace_ids, progress=lambda done: None):
    """Close the spaces; returns the error for any that wouldn't close."""
    progress(0)
    try:
        stop_programs(set(workspace_ids))
    except (OSError, RuntimeError):
        pass  # only a head start; herdr stops whatever is left
    errors = []
    for done, workspace_id in enumerate(workspace_ids, 1):
        try:
            call("workspace.close", {"workspace_id": workspace_id})
        except (OSError, RuntimeError) as error:
            errors.append((workspace_id, str(error)))
        progress(done)
    if errors:  # a space that closed by itself meanwhile is not a failure
        open_ids = {space["workspace_id"] for space in load_spaces()}
        errors = [message for workspace_id, message in errors if workspace_id in open_ids]
    return errors


def draw(screen, spaces, sel, status=None):
    screen.erase()
    height, width = screen.getmaxyx()
    for row, line in enumerate(HELP):
        screen.addnstr(row, 0, line, width - 1, curses.A_DIM)
    visible = max(1, height - 5)  # help, blank, list, blank, status
    top = max(0, sel.cursor - visible + 1)
    for row, index in enumerate(range(top, min(len(spaces), top + visible))):
        space = spaces[index]
        mark = "■" if index in sel.selected else "□"
        icon = STATUS_ICONS.get(space.get("agent_status"), " ")
        here = "  (current)" if space.get("focused") else ""
        line = f" {mark} {icon} {space['label']}{here}"
        attr = curses.A_REVERSE if index == sel.cursor else curses.A_NORMAL
        if index in sel.selected:
            attr |= curses.A_BOLD
        screen.addnstr(row + 3, 0, line.ljust(width - 1), width - 1, attr)
    if status is None:
        status = (f"{len(sel.selected)} selected" if sel.selected
                  else "None selected: ⌫ closes the highlighted space")
    screen.addnstr(height - 1, 0, status, width - 1, curses.A_BOLD)
    screen.refresh()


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
    status = None
    while spaces:
        draw(screen, spaces, sel, status)
        status = None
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
            ids = [spaces[index]["workspace_id"] for index in sel.targets()]
            errors = close_spaces(ids, lambda done: draw(
                screen, spaces, sel, f"Closing… {done}/{len(ids)}"))
            if errors:
                status = f"{len(errors)} not closed: {errors[0]}"
            curses.flushinp()  # a repeated ⌫ must not close the next space too
            spaces = load_spaces()
            sel = Selection(len(spaces), min(sel.cursor, max(0, len(spaces) - 1)))


if __name__ == "__main__":
    os.environ.setdefault("ESCDELAY", "25")  # make Esc quit without a pause
    curses.wrapper(main)
