# Bulk Close Spaces for Herdr

Close several Herdr spaces at once. Herdr's sidebar can't select more than one space, so this opens a popup picker.

**Ctrl+B, then D** (set as `[[keys.command]]` in `~/.config/herdr/config.toml`) opens it:

| Key | Does |
| --- | --- |
| ↑ / ↓ (or k / j) | move, wrapping around at the top and bottom |
| Spacebar | select or unselect one |
| Shift+↑ / Shift+↓ | select a range: the first press takes just the current space, further presses stretch or shrink it. Starting on a selected space unselects instead |
| a | select all / none |
| Enter | switch to the space under the cursor |
| Delete or Backspace | close the selected spaces, or the one under the cursor, straight away |
| Esc or q | quit |

There is no confirmation. Closing a space kills its panes.

Herdr closes spaces one at a time and waits up to half a second for programs that ignore the hangup (agents often do). The picker sends the same signals (hangup, terminate, kill) to all the selected spaces at once first, so that wait happens once.

## Install

Installed by the repo's [`install.sh`](../../install.sh), along with the other plugins and `config.toml`. See the [top-level README](../../README.md).

```toml
[[keys.command]]
key = "prefix+d"
type = "plugin_action"
command = "local.space-bulk-close.open"
description = "close several spaces"
```

Then run `herdr server reload-config`.

## Development

```sh
python3 -m unittest discover -s tests -v
```
