# Bulk Close Spaces for Herdr

Close several Herdr spaces at once. Herdr's sidebar can't select more than one space, so this opens a popup picker.

**Ctrl+B, then D** (set as `[[keys.command]]` in `~/.config/herdr/config.toml`) opens it:

| Key | Does |
| --- | --- |
| ↑ / ↓ (or k / j) | move |
| Shift+↑ / Shift+↓ | select a range |
| Space | select or deselect one |
| a | select all / none |
| Enter | switch to the space under the cursor |
| Delete or Backspace | close the selected spaces, or the one under the cursor, straight away |
| Esc or q | quit |

There is no confirmation. Closing a space kills its panes.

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
