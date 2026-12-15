# Recent Spaces First for Herdr

Keeps Herdr spaces (workspaces) sorted by when you last used them, with the most recent at the top. It works like alt-tab for the sidebar.

## How it works

On `workspace.focused`, the hook moves the focused space to the top with the socket API's `workspace.move` (`insert_index: 0`). Herdr's CLI has no `workspace move` command.

There's no delay by default. If stepping through spaces with the keyboard reshuffles them under you, set `DWELL` in `recent.py` to a number of seconds, such as `1.5`. The hook then starts a detached worker that waits that long and moves the space only if it is still focused, so flicking past a space leaves the order alone.

Some things to know:

- Numbered workspace keys (`switch_workspace`, `keys.workspaces`) follow sidebar position, so with this on, 2 means "the previous space", like alt-tab.
- Spaces you haven't visited since installing keep their old relative order below the ones you have.
- Focusing a space that is already focused fires no event and does nothing.

## Install

```sh
herdr plugin link "$HOME/Code/herdr-space-recent" --enabled
```

It needs Herdr 0.9.0+, Linux or macOS, and `python3` with no packages. Herdr runs the plugin from this folder, so keep it here.

## Disable

```sh
herdr plugin disable local.space-recent   # or: herdr plugin unlink local.space-recent
```

The sidebar keeps whatever order it has when you disable the plugin.

## Troubleshooting

```sh
herdr plugin log list --plugin local.space-recent   # hook runs; stdout is the space id
cat ~/.local/state/herdr/plugins/local.space-recent/errors.log   # worker errors, if any
```

## Development

```sh
python3 -m unittest discover -s tests -v
```
