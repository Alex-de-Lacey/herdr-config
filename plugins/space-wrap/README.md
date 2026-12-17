# Wrap Space Titles for Herdr

Herdr's sidebar shows each space's title on one line and cuts it off. This plugin wraps titles onto two lines at a word break. If a title still doesn't fit, the second line ends in `…`.

## How it works

Herdr can't wrap text in the sidebar itself, but sidebar rows can show custom per-space values. `wrap.py` wraps each space's title to the sidebar width and reports the two lines as workspace metadata tokens `title1` and `title2`. The sidebar rows in `config.toml` show those tokens instead of the built-in `workspace` token. If a title fits on one line, `title2` is left unset and herdr drops that row.

It wraps again on server startup, on `workspace.created`, on `workspace.renamed` and on `workspace.focused`.

**Wrap width.** It wraps at the sidebar width minus 7 columns. That covers the divider, the scrollbar, padding, and the state icon or the second-line indent; see `render_workspace_rows` in herdr's `src/client/shell/sidebar.rs`. The sidebar width is the one you last dragged to (in `~/.local/state/herdr/client-shell/*.json`), otherwise `ui.sidebar_width` in `config.toml`, clamped to its min and max. After you drag the sidebar to a new width, titles re-wrap the next time you switch spaces.

## Install

Installed by the repo's [`install.sh`](../../install.sh), along with the other plugins and `config.toml`. See the [top-level README](../../README.md).

Then add this to `~/.config/herdr/config.toml` and run `herdr server reload-config`:

```toml
[ui.sidebar.spaces]
rows = [
  ["state_icon", { token = "$title1", fg = "#a6adc8" }],
  [{ token = "$title2", fg = "#7f849c" }],
  ["branch", "git_status"],
]
```

Line 1 uses catppuccin's `subtext0`, the colour herdr uses for unfocused space names. Line 2 uses the slightly dimmer `overlay1`, so each space's first line stands out. A blank `row_gap = 1` between spaces was tried and was too heavy.

## Things to know

- If the plugin hasn't run for a space, that space shows only its state icon. Run the action above to fix it.
- The focused space is marked by its row background, not by bold text as with the built-in title.
- The Space Autoname plugin caps titles at 60 characters, which roughly fills two lines.

## Undo

Delete the `[ui.sidebar.spaces]` section, run `herdr server reload-config`, then `herdr plugin unlink local.space-wrap`.

## Development

```sh
python3 -m unittest discover -s tests -v
```
