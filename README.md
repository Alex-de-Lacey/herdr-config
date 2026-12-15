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
| Delete or Backspace | close the selected spaces, or the one under the cursor; asks y/n first |
| Esc or q | quit |

The prompt says how many of the spaces have an agent working. Closing a space kills its panes.

## Install

```sh
herdr plugin link "$HOME/Code/herdr-space-bulk-close" --enabled
```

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
